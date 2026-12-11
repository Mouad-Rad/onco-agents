import os
import re
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.writer import get_facts

load_dotenv()

for pid in ["TCGA-50-5055", "TCGA-50-5941"]:
    s = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
    print("\n=====", pid, "- lignes avec stade/stage")
    for line in s.splitlines():
        if re.search(r"stad|stage", line, re.I):
            print("  ", line[:300])

pid = "TCGA-38-4629"
driver = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with driver.session() as session:
    facts = get_facts(session, pid)
driver.close()

summary = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
src = " ".join(r["texte"] for r in facts["rapports"])
norm = lambda x: re.sub(r"\s+", " ", x.replace("\u2011", "-").replace("\u2010", "-").replace("\u202f", " ").replace("\u00a0", " ")).strip()
segs = re.findall(r"[\u00ab\u201c\"]([^\u00bb\u201d\"]{60,})[\u00bb\u201d\"]", summary)
print("\n=====", pid, "-", len(segs), "citation(s)")
for x in segs:
    print("trouvee dans le rapport:", norm(x) in norm(src))
    print("CITATION:", repr(x))
print("SOURCE:", repr(src))
