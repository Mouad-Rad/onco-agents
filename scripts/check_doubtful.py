import os
import re
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.writer import get_facts

load_dotenv()
d = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with d.session() as s:
    f = get_facts(s, "TCGA-38-A44F")
d.close()

print("== FAITS 38-A44F ==")
for k in ["laterality", "site", "detail", "stage", "icd10"]:
    print(" ", k, ":", f["diagnostic"].get(k))
print("  type:", f["type"])

for pid, pat in [("TCGA-38-A44F", r"diagnos|lobe|lobule|adenocarcinome|acin"), ("TCGA-50-6592", r"XXXX")]:
    print(f"\n== SYNTHESE {pid} : lignes avec {pat!r} ==")
    for line in Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8").splitlines():
        if re.search(pat, line, re.I):
            print("  ", line[:260])
