import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from src.llm import get_llm
from langchain_groq import ChatGroq
from neo4j import GraphDatabase

from src.agents.writer import get_facts
from src.llm_utils import ask_json_retry

load_dotenv()
llm = get_llm()

EXTRACT = """Decoupe la synthese en affirmations factuelles atomiques (une information par affirmation).
Reponds UNIQUEMENT par un tableau JSON: [{"claim": "...", "source": "TCGA|GDC|TCIA|IU"}]
Ignore les titres de section. Ne reformule pas les valeurs."""

JUDGE = """Tu es un verificateur de faits. Pour chaque affirmation, compare-la aux FAITS fournis.
Verdicts: "supported" (confirmee par les faits), "contradicted" (en desaccord avec les faits),
"unverifiable" (absente des faits).
Regles:
- Une valeur differente de celle des faits = contradicted.
- Dans le compte rendu IU, XXXX est un mot masque: une affirmation qui remplace XXXX par un mot precis = contradicted.
- Dire que le compte rendu IU provient d'un autre patient est supported.
Reponds UNIQUEMENT par un tableau JSON: [{"claim": "...", "verdict": "...", "evidence": "..."}]
evidence = courte justification citant le fait."""


def ask_json(system, human):
    return ask_json_retry(llm, system, human)


def ask_json_unused(system, human):
    out = llm.invoke([("system", system), ("human", human)]).content
    m = re.search(r"\[.*\]", out, re.S)
    return json.loads(m.group(0))


def rule_checks(facts, summary):
    body = summary.split("4)")[0]
    d = facts["diagnostic"]
    res = []

    stages = [t for ln in body.splitlines() if re.search(r"stade|stage", ln, re.I) for t in re.findall(r"\b(?:IV|I{1,3})[ABC]?\b", ln)]
    ok = all(s.upper() in (str(d.get("stage")).upper(), str(d.get("stage_group")).upper()) for s in stages)
    res.append({"check": "stade", "expected": d.get("stage"), "found": stages, "ok": bool(stages) and ok})

    tnm = re.findall(r"\b(T[0-4][a-c]?|N[0-3]|M[01])\b", body)
    allowed = {d.get("t"), d.get("n"), d.get("m")}
    res.append({"check": "TNM", "expected": sorted(x for x in allowed if x), "found": tnm,
                "ok": bool(tnm) and all(x in allowed for x in tnm)})

    lat = str(d.get("laterality", "")).lower()
    wrong = "droit" if lat == "left" else "gauche" if lat == "right" else None
    found = bool(wrong and re.search(rf"\b{wrong}", body, re.I))
    res.append({"check": "cote", "expected": lat, "ok": not found})
    src = " ".join(r["texte"] for r in facts["rapports"])
    norm = lambda x: re.sub(r"\s+", " ", x.replace("\u2011", "-").replace("\u2010", "-").replace("\u202f", " ").replace("\u00a0", " ")).strip()
    segs = re.findall(r"[\u00ab\u201c\"]([^\u00bb\u201d\"]{60,})[\u00bb\u201d\"]", summary)
    bad = [x for x in segs if norm(x) not in norm(src)]
    res.append({"check": "fidelite_rapport_IU", "citations": len(segs), "alterees": len(bad), "ok": not bad})
    pt = facts["patient"]
    syms = ["EGFR", "KRAS", "TP53", "STK11", "KEAP1", "BRAF", "NF1", "RB1",
            "SMARCA4", "RBM10", "MET", "ERBB2", "PIK3CA"]
    mine = {m["gene"] for m in facts["mutations"]}
    cited = [g for g in syms if re.search(rf"\b{g}\b", body)]
    wrong_genes = [g for g in cited if g not in mine]
    res.append({"check": "mutations", "cited": cited, "not_in_record": wrong_genes, "ok": not wrong_genes})

    vs = (pt.get("vital_status") or "").lower()
    alive = re.search(r"\b(vivante?|en vie|alive|living)\b", body, re.I)
    dead = re.search(r"\b(d[\u00e9e]c[\u00e9e]d[\u00e9e]e?s?|morte?|dead|deceased)\b", body, re.I)
    bad_vs = (vs == "dead" and alive) or (vs == "alive" and dead)
    res.append({"check": "statut_vital", "expected": vs, "ok": not bad_vs})

    allowed = {int(v) for v in (pt.get("days_to_death"), pt.get("days_to_last_follow_up")) if v is not None}
    nums = [int(re.sub(r"\D", "", x)) for x in
            re.findall(r"(\d{1,3}(?:[\s\u202f\u00a0]\d{3})+|\d+)(?:[.,]\d+)?\s*jours", body)]
    res.append({"check": "jours", "allowed": sorted(allowed), "found": nums,
                "ok": all(n in allowed for n in nums)})
    return res


JUDGE_NOTE = "NOTE: le compte rendu IU est attache a ce dossier mais provient d'un AUTRE patient (dossier composite).\n"


def build_judge_input(facts, claims, rag):
    if not rag:
        return JUDGE_NOTE + f"FAITS:\n{facts}\n\nAFFIRMATIONS:\n{json.dumps(claims, ensure_ascii=False)}"
    from src.agents.rag import retrieve
    items = [{"claim": c["claim"], "faits_pertinents": retrieve(facts, c["claim"])} for c in claims]
    return (JUDGE_NOTE + "Pour chaque affirmation, seuls les faits les plus pertinents (retrouves par similarite) sont fournis. "
            "Si ces faits ne permettent pas de conclure, reponds unverifiable.\n" + json.dumps(items, ensure_ascii=False))


def judge_claims(facts, claims, rag=None):
    if rag is None:
        rag = os.getenv("VERIFIER_RAG", "0") == "1"
    return ask_json(JUDGE, build_judge_input(facts, claims, rag))


def verify(pid):
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
    )
    with driver.session() as s:
        facts = get_facts(s, pid)
    driver.close()

    summary = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
    rules = rule_checks(facts, summary)
    claims = ask_json(EXTRACT, summary)
    verdicts = judge_claims(facts, claims)

    n = len(verdicts)
    count = lambda v: sum(x["verdict"] == v for x in verdicts)
    result = {
        "patient": pid, "rules": rules, "claims": verdicts,
        "n_claims": n, "supported": count("supported"),
        "contradicted": count("contradicted"), "unverifiable": count("unverifiable"),
        "rules_ok": all(r["ok"] for r in rules),
    }
    Path("data/verifications").mkdir(parents=True, exist_ok=True)
    Path(f"data/verifications/{pid}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    r = verify(sys.argv[1] if len(sys.argv) > 1 else "TCGA-50-5051")
    print("REGLES:")
    for x in r["rules"]:
        print("  ", "OK " if x["ok"] else "KO ", x)
    print(f'\nAFFIRMATIONS: {r["n_claims"]} | supported {r["supported"]} | '
          f'contradicted {r["contradicted"]} | unverifiable {r["unverifiable"]}')
    for c in r["claims"]:
        if c["verdict"] != "supported":
            print("\n  [", c["verdict"], "]", c["claim"], "\n     ->", c["evidence"])






