import os
import re
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.writer import get_facts

load_dotenv()
pid = "TCGA-50-5051"
driver = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with driver.session() as s:
    facts = get_facts(s, pid)
driver.close()

summary = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
src = " ".join(r["texte"] for r in facts["rapports"])
norm = lambda x: re.sub(r"\s+", " ", x.replace("\u2011", "-").replace("\u2010", "-")).strip()
segs = re.findall(r"[\u00ab\u201c\"]([^\u00bb\u201d\"]{20,})[\u00bb\u201d\"]", summary)
for i, x in enumerate(segs):
    print(i, norm(x) in norm(src), repr(x[:150]))
