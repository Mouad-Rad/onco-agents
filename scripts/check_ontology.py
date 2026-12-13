import os

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()
d = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
with d.session() as s:
    print("== GENES ==")
    for r in s.run("MATCH (g:Gene) RETURN g.symbol AS n, g.ncit AS c ORDER BY n"):
        print(f"  {r['n']:8s} {r['c']}")

    print("\n== DIAGNOSTICS ==")
    for r in s.run("MATCH (p:Patient)-[r:HAS_DIAGNOSIS]->() "
                   "RETURN r.detail AS d, r.onto_id AS c, r.onto_match AS m, count(p) AS n ORDER BY n DESC"):
        print(f"  {r['d']:36s} {r['c']}  [{r['m']}]  x{r['n']}")

    print("\n== TROUVAILLES ==")
    for r in s.run("MATCH (f:Finding) RETURN f.name AS n, f.ncit AS c ORDER BY c IS NULL, n"):
        print(f"  {r['n']:40s} {r['c']}")
    t = s.run("MATCH (f:Finding) RETURN count(f) AS t, count(f.ncit) AS k").single()
    print(f"\n  => {t['k']}/{t['t']} trouvailles avec un code")
d.close()
