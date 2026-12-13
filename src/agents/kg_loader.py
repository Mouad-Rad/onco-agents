import glob
import json
import os

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.normalizer import normalize
from src.schema import PatientCase

load_dotenv()


def load_patient(s, p):
    s.run(
        """
        MERGE (pt:Patient {id: $id})
        SET pt.sex = $sex, pt.age = $age, pt.year = $year, pt.smoking = $smoking,
            pt.vital_status = $vs, pt.days_to_death = $dtd,
            pt.days_to_last_follow_up = $dfu, pt.disease_response = $resp
        MERGE (d:Diagnosis {name: $dx})
        CREATE (pt)-[:HAS_DIAGNOSIS {stage: $stage, stage_group: $sg, t: $t, n: $n, m: $m,
                laterality: $lat, site: $site, icd10: $icd, residual: $res, detail: $detail, onto_id: $dxid, onto_match: $dxmatch}]->(d)
        """,
        id=p["id"], sex=p["sex"], age=p["age"], year=p["year"], smoking=p["smoking"],
        vs=p["vital_status"], dtd=p["days_to_death"], dfu=p["days_to_last_follow_up"],
        resp=p["disease_response"], dx=p["diagnosis"], stage=p["stage"], sg=p["stage_group"],
        t=p["t"], n=p["n"], m=p["m"], lat=p["laterality"], site=p["site"], icd=p["icd10"],
        res=p["residual"], detail=p["dx_detail"],
        dxid=(p["dx_onto"] or {}).get("id"), dxmatch=(p["dx_onto"] or {}).get("match"),
    )
    for m in p["mutations"]:
        s.run(
            """
            MATCH (pt:Patient {id: $id})
            MERGE (g:Gene {symbol: $gene})
            SET g.ncit = $gcode
            CREATE (mu:Mutation {id: $mid, variant: $variant, consequence: $cons})
            CREATE (pt)-[:HAS_MUTATION]->(mu)-[:IN_GENE]->(g)
            """,
            id=p["id"], gene=m["gene"], gcode=m.get("onto_id"), mid=f'{p["id"]}-{m["gene"]}-{m["variant"]}',
            variant=m["variant"], cons=m["consequence"],
        )
    for st in p["studies"]:
        s.run(
            """
            MATCH (pt:Patient {id: $id})
            CREATE (pt)-[:HAS_STUDY]->(:ImagingStudy {id: $sid, date: $date,
                modalities: $mods, n_series: $ns, n_images: $ni})
            """,
            id=p["id"], sid=st["study_uid"], date=st["date"], mods=st["modalities"],
            ns=st["n_series"], ni=st["n_images"],
        )
    for r in p["reports"]:
        s.run(
            """
            MATCH (pt:Patient {id: $id})
            CREATE (pt)-[:HAS_REPORT]->(:Report {id: $rid, exam: $exam, text: $text,
                findings: $findings, impression: $impression, source: 'IU X-Ray'})
            """,
            id=p["id"], rid=r["id"], exam=r["exam"], text=r["text"],
            findings=r["findings"], impression=r["impression"],
        )
        for f in r["mesh"]:
            s.run(
                """
                MATCH (rp:Report {id: $rid})
                MERGE (fi:Finding {name: $name})
                SET fi.ncit = $fcode
                CREATE (rp)-[:MENTIONS {location: $loc, side: $side}]->(fi)
                """,
                rid=r["id"], name=f["finding"], fcode=f.get("onto_id"), loc=f["location"], side=f["side"],
            )


def run():
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
    )
    with driver.session() as s:
        s.run("MATCH (n) DETACH DELETE n")
        s.run("CREATE CONSTRAINT patient_id IF NOT EXISTS FOR (p:Patient) REQUIRE p.id IS UNIQUE")
        for path in sorted(glob.glob("data/cases/TCGA-*.json")):
            case = PatientCase(**json.load(open(path, encoding="utf-8")))
            load_patient(s, normalize(case))
            print("charge", case.patient_id)
        print()
        for label in ["Patient", "Diagnosis", "Gene", "Mutation", "ImagingStudy", "Report", "Finding"]:
            n = s.run(f"MATCH (x:{label}) RETURN count(x) AS n").single()["n"]
            print(f"{label:13s} {n}")
    driver.close()


if __name__ == "__main__":
    run()
