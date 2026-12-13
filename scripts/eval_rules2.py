import glob
import os
import re
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.verifier import rule_checks
from src.agents.writer import get_facts

load_dotenv()


def split(s):
    m = re.search(r"\n\**\s*4\)", s)
    return (s[:m.start()], s[m.start():]) if m else (s, "")


def inj_gene(facts, s):
    body, rest = split(s)
    mine = {m["gene"] for m in facts["mutations"]}
    present = [g for g in sorted(mine) if re.search(rf"\b{g}\b", body)]
    if not present:
        return None
    wrong = next(g for g in ["EGFR", "KRAS", "TP53", "BRAF", "STK11"] if g not in mine)
    return re.sub(rf"\b{present[0]}\b", wrong, body) + rest


def inj_vital(facts, s):
    vs = (facts["patient"].get("vital_status") or "").lower()
    body, rest = split(s)
    if vs == "dead":
        pairs = [(r"\bd\u00e9c\u00e9d\u00e9e\b", "vivante"), (r"\bd\u00e9c\u00e9d\u00e9\b", "vivant"), (r"\bDead\b", "Alive")]
    elif vs == "alive":
        pairs = [(r"\bvivante\b", "d\u00e9c\u00e9d\u00e9e"), (r"\bvivant\b", "d\u00e9c\u00e9d\u00e9"), (r"\bAlive\b", "Dead")]
    else:
        return None
    new = body
    for pat, rep in pairs:
        new = re.sub(pat, rep, new)
    return new + rest if new != body else None


def inj_days(facts, s):
    body, rest = split(s)
    m = re.search(r"(\d{1,3}(?:[\s\u202f\u00a0]\d{3})+|\d+)(?=(?:[.,]\d+)?\s*jours)", body)
    if not m:
        return None
    n = int(re.sub(r"\D", "", m.group(1)))
    return body[:m.start()] + str(n + 137) + body[m.end():] + rest


INJ = {"mutation": (inj_gene, "mutations"), "statut_vital": (inj_vital, "statut_vital"), "jours": (inj_days, "jours")}
stats = defaultdict(lambda: [0, 0])
excluded, n_ok = [], 0

d = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with d.session() as sess:
    for path in sorted(glob.glob("data/summaries/TCGA-*.md")):
        pid = Path(path).stem
        text = Path(path).read_text(encoding="utf-8")
        facts = get_facts(sess, pid)
        bad = [r["check"] for r in rule_checks(facts, text) if not r["ok"]]
        if bad:
            excluded.append((pid, bad))
            continue
        n_ok += 1
        for name, (fn, check) in INJ.items():
            new = fn(facts, text)
            if new is None:
                continue
            hit = any(r["check"] == check and not r["ok"] for r in rule_checks(facts, new))
            stats[name][0] += 1
            stats[name][1] += int(hit)
d.close()

print("syntheses propres:", n_ok, "| ecartees:", excluded)
print(f'\n{"erreur injectee":16s} {"testees":>8s} {"detectees":>10s}')
for name in INJ:
    a, h = stats[name]
    print(f"{name:16s} {a:8d} {h:10d}")
