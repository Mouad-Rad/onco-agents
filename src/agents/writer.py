import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from neo4j import GraphDatabase

load_dotenv()

SYSTEM = """Tu es un redacteur de syntheses oncologiques. Tu ecris en francais, de facon factuelle.
REGLES:
- Utilise UNIQUEMENT les faits fournis. N'ajoute aucune valeur, aucun diagnostic, aucune interpretation.
- Si une information manque, ecris "non renseigne".
- Chaque phrase se termine par sa source entre crochets: [TCGA] pour la clinique, [GDC] pour les mutations,
  [TCIA] pour l'imagerie, [IU] pour le compte rendu radiologique.
- Le compte rendu [IU] provient d'un AUTRE patient (dossier composite). Presente-le dans une section
  separee, en precisant qu'il ne decrit pas ce patient, et ne le relie jamais a sa tumeur.
- N'indique aucune date d'examen d'imagerie.
- Dans le compte rendu [IU], XXXX designe un mot masque par l'anonymisation: recopie [mot masque], ne le devine jamais et ne complete aucune phrase tronquee.
- Chaque phrase, y compris dans la section 4, doit se terminer par sa source entre crochets.
- Structure: 1) Profil et diagnostic 2) Biologie (mutations) 3) Imagerie 4) Compte rendu associe (source externe)."""


def get_facts(session, pid):
    p = session.run(
        "MATCH (p:Patient {id:$id})-[r:HAS_DIAGNOSIS]->(d) RETURN p, r, d.name AS dx", id=pid
    ).single()
    facts = {"patient": dict(p["p"]), "diagnostic": dict(p["r"]), "type": p["dx"]}
    facts["mutations"] = [dict(x) for x in session.run(
        "MATCH (:Patient {id:$id})-[:HAS_MUTATION]->(m)-[:IN_GENE]->(g) "
        "RETURN g.symbol AS gene, m.variant AS variant, m.consequence AS consequence", id=pid)]
    facts["imagerie"] = [dict(x) for x in session.run(
        "MATCH (:Patient {id:$id})-[:HAS_STUDY]->(s) "
        "RETURN s.modalities AS modalites, s.n_series AS series, s.n_images AS images", id=pid)]
    facts["rapports"] = []
    for r in session.run(
        "MATCH (:Patient {id:$id})-[:HAS_REPORT]->(r) RETURN r.id AS id, r.exam AS exam, r.text AS text", id=pid
    ):
        finds = [dict(x) for x in session.run(
            "MATCH (:Report {id:$rid})-[m:MENTIONS]->(f) "
            "RETURN f.name AS finding, m.location AS location, m.side AS side", rid=r["id"])]
        facts["rapports"].append({"id": r["id"], "examen": r["exam"], "texte": r["text"], "trouvailles": finds})
    return facts


def write_summary(facts):
    llm = ChatGroq(model=os.getenv("GROQ_MODEL"), temperature=0)
    msg = [("system", SYSTEM), ("human", f"Faits du dossier (JSON):\n{facts}\n\nRedige la synthese.")]
    return llm.invoke(msg).content.strip()


def run(pid):
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
    )
    with driver.session() as s:
        facts = get_facts(s, pid)
    driver.close()
    summary = write_summary(facts)
    Path("data/summaries").mkdir(parents=True, exist_ok=True)
    Path(f"data/summaries/{pid}.md").write_text(summary, encoding="utf-8")
    print(summary)
    return facts, summary


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "TCGA-50-5051")

