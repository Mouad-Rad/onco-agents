import glob
import json
import os
import re
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.verifier import rule_checks
from src.agents.writer import get_facts

load_dotenv()
SEG = re.compile(r"[\u00ab\u201c\"]([^\u00bb\u201d\"]{60,})[\u00bb\u201d\"]")


def split(summary):
    m = re.search(r"\n\**\s*4\)", summary)
    return (summary[:m.start()], summary[m.start():]) if m else (summary, "")


def other(options, *exclude):
    return next(o for o in options if o not in exclude)


def inj_stage(facts, summary):
    d = facts["diagnostic"]
    if not d.get("stage"):
        return None
    body, rest = split(summary)
    wrong = other(["IV", "IIB", "IA"], d.get("stage"), d.get("stage_group"))
    new = re.sub(rf"\b{d['stage']}\b", wrong, body)
    return new + rest if new != body else None


def inj_tnm(key, options):
    def f(facts, summary):
        val = facts["diagnostic"].get(key)
        if not val:
            return None
        body, rest = split(summary)
        new = re.sub(rf"\b{val}\b", other(options, val), body)
        return new + rest if new != body else None
    return f


def inj_side(facts, summary):
    lat = str(facts["diagnostic"].get("laterality", "")).lower()
    body, rest = split(summary)
    if lat == "left":
        new = re.sub(r"\bgauche\b", "droit", body, flags=re.I)
    elif lat == "right":
        new = re.sub(r"\bdroite?\b", "gauche", body, flags=re.I)
    else:
        return None
    return new + rest if new != body else None


def inj_citation(facts, summary):
    m = SEG.search(summary)
    if not m:
        return None
    seg = m.group(1)
    return summary.replace(seg, seg[:20] + " severe" + seg[20:], 1)


INJECTIONS = {
    "stade": (inj_stage, "stade"),
    "T": (inj_tnm("t", ["T1", "T3", "T4"]), "TNM"),
    "N": (inj_tnm("n", ["N0", "N1", "N3"]), "TNM"),
    "cote": (inj_side, "cote"),
    "citation": (inj_citation, "fidelite_rapport_IU"),
}

driver = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
stats = defaultdict(lambda: {"applicable": 0, "detected": 0})
rows, excluded, n_ok = [], [], 0

with driver.session() as s:
    for path in sorted(glob.glob("data/summaries/TCGA-*.md")):
        pid = Path(path).stem
        summary = Path(path).read_text(encoding="utf-8")
        facts = get_facts(s, pid)
        bad = [r["check"] for r in rule_checks(facts, summary) if not r["ok"]]
        if bad:
            excluded.append((pid, bad))
            continue
        n_ok += 1
        for name, (fn, check) in INJECTIONS.items():
            new = fn(facts, summary)
            if new is None:
                rows.append({"patient": pid, "injection": name, "applicable": False})
                continue
            hit = any(r["check"] == check and not r["ok"] for r in rule_checks(facts, new))
            stats[name]["applicable"] += 1
            stats[name]["detected"] += int(hit)
            rows.append({"patient": pid, "injection": name, "applicable": True, "detected": hit})
driver.close()

print("syntheses propres (aucune regle en echec):", n_ok)
print("ecartees (regle en echec sans injection):", excluded)
print(f'\n{"erreur injectee":16s} {"testees":>8s} {"detectees":>10s}')
tot_a = tot_d = 0
for name in INJECTIONS:
    a, d = stats[name]["applicable"], stats[name]["detected"]
    tot_a += a
    tot_d += d
    print(f"{name:16s} {a:8d} {d:10d}")
print(f'{"TOTAL":16s} {tot_a:8d} {tot_d:10d}')
Path("data/eval_rules.json").write_text(json.dumps(
    {"clean": n_ok, "excluded": excluded, "stats": stats, "rows": rows}, indent=2), encoding="utf-8")
