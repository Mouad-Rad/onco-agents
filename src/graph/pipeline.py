import json
import os
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from src.llm import get_llm
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from neo4j import GraphDatabase

from src.agents.kg_loader import load_patient
from src.agents.normalizer import normalize
from src.agents.verifier import verify
from src.agents.writer import SYSTEM, get_facts
from src.llm_utils import invoke_retry
from src.schema import PatientCase

load_dotenv()
MAX_WRITES = 2


class State(TypedDict, total=False):
    patient_id: str
    summary: str
    attempts: int
    feedback: str
    verification: dict
    status: str


def neo():
    return GraphDatabase.driver(
        os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
    )


def load_case(pid):
    path = Path(f"data/cases/{pid}.json")
    return PatientCase(**json.loads(path.read_text(encoding="utf-8")))


def collect(state):
    load_case(state["patient_id"])
    return {"attempts": 0, "feedback": ""}


def normalize_node(state):
    pid = state["patient_id"]
    data = normalize(load_case(pid))
    driver = neo()
    with driver.session() as s:
        s.run(
            """
            MATCH (p:Patient {id: $id})
            OPTIONAL MATCH (p)-[:HAS_MUTATION]->(m)
            OPTIONAL MATCH (p)-[:HAS_STUDY]->(st)
            OPTIONAL MATCH (p)-[:HAS_REPORT]->(r)
            DETACH DELETE m, st, r, p
            """,
            id=pid,
        )
        load_patient(s, data)
    driver.close()
    return {}


def write_node(state):
    pid = state["patient_id"]
    driver = neo()
    with driver.session() as s:
        facts = get_facts(s, pid)
    driver.close()
    human = f"Faits du dossier (JSON):\n{facts}\n\nRedige la synthese."
    if state.get("feedback"):
        human += ("\n\nUne verification a releve ces erreurs dans ta version precedente. "
                  "Corrige-les en respectant strictement les faits:\n" + state["feedback"])
    llm = get_llm()
    summary = invoke_retry(llm, [("system", SYSTEM), ("human", human)]).strip()
    Path("data/summaries").mkdir(parents=True, exist_ok=True)
    Path(f"data/summaries/{pid}.md").write_text(summary, encoding="utf-8")
    return {"summary": summary, "attempts": state.get("attempts", 0) + 1}


def issues_of(result):
    out = []
    for r in result["rules"]:
        if not r["ok"]:
            out.append("Regle en echec: " + json.dumps(r, ensure_ascii=False))
    for c in result["claims"]:
        if c["verdict"] == "contradicted":
            out.append(f"Affirmation contredite: {c['claim']} (preuve: {c['evidence']})")
    return out


def verify_node(state):
    result = verify(state["patient_id"])
    issues = issues_of(result)
    if not issues:
        status = "verified" if state["attempts"] == 1 else "corrected"
    elif state["attempts"] < MAX_WRITES:
        status = "retry"
    else:
        status = "flagged"
    return {"verification": result, "feedback": "\n".join(issues), "status": status}


def route(state):
    return "write" if state["status"] == "retry" else "end"


def build():
    g = StateGraph(State)
    g.add_node("collect", collect)
    g.add_node("normalize", normalize_node)
    g.add_node("write", write_node)
    g.add_node("verify", verify_node)
    g.add_edge(START, "collect")
    g.add_edge("collect", "normalize")
    g.add_edge("normalize", "write")
    g.add_edge("write", "verify")
    g.add_conditional_edges("verify", route, {"write": "write", "end": END})
    return g.compile()


def run_patient(pid):
    return build().invoke({"patient_id": pid})


