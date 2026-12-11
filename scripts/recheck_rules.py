import glob
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.verifier import rule_checks
from src.agents.writer import get_facts

load_dotenv()
driver = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with driver.session() as s:
    for p in sorted(glob.glob("data/summaries/TCGA-*.md")):
        pid = Path(p).stem
        facts = get_facts(s, pid)
        bad = [r for r in rule_checks(facts, Path(p).read_text(encoding="utf-8")) if not r["ok"]]
        print(pid, "OK" if not bad else bad)
driver.close()
