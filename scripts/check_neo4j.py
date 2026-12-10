from neo4j import GraphDatabase
d = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "oncopassword123"))
with d.session() as s:
    print("OK", s.run("RETURN 1 AS x").single()["x"])
