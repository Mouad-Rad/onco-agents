import os
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.rag import retrieve
from src.agents.verifier import EXTRACT, ask_json, build_judge_input, judge_claims
from src.agents.writer import get_facts

load_dotenv()
pid = sys.argv[1] if len(sys.argv) > 1 else "TCGA-50-5051"
d = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with d.session() as s:
    facts = get_facts(s, pid)
d.close()

summary = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
claims = ask_json(EXTRACT, summary)
print("patient:", pid, "| affirmations:", len(claims))

print("\nfaits retrouves pour les 2 premieres affirmations:")
for c in claims[:2]:
    print(" -", c["claim"][:110])
    for x in retrieve(facts, c["claim"]):
        print("     *", x[:120])

res = {}
for rag in (False, True):
    size = len(build_judge_input(facts, claims, rag))
    v = judge_claims(facts, claims, rag)
    res[rag] = v
    print(f"\nRAG={rag} | taille envoyee au juge: {size} caracteres | verdicts: {dict(Counter(x['verdict'] for x in v))}")

a, b = res[False], res[True]
print("\naffirmations jugees differemment:")
if len(a) == len(b):
    for x, y in zip(a, b):
        if x["verdict"] != y["verdict"]:
            print(f'  sans RAG: {x["verdict"]} | avec RAG: {y["verdict"]} | {x["claim"][:130]}')
else:
    print("  (listes de longueurs differentes, non alignees)")
