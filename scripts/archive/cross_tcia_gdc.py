import json
from collections import Counter

import requests

from src.agents.collector import EXPAND, GDC_CASES, to_case

TCIA = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
KEY = ["gender", "age_at_diagnosis_years", "primary_diagnosis", "tumor_site",
       "laterality", "stage", "t_stage", "n_stage", "m_stage",
       "smoking_status", "vital_status", "days_to_last_follow_up"]

tcia = requests.get(f"{TCIA}/getPatient", params={"Collection": "TCGA-LUAD"}, timeout=60).json()
ids = [p["PatientId"] for p in tcia]
tcia_sex = {p["PatientId"]: p["PatientSex"] for p in tcia}

f = {"op": "in", "content": {"field": "submitter_id", "value": ids}}
params = {"filters": json.dumps(f), "expand": EXPAND, "size": 100, "format": "JSON"}
hits = requests.get(GDC_CASES, params=params, timeout=120).json()["data"]["hits"]
cases = [to_case(h) for h in hits]

rows = []
for c in cases:
    cl = c.clinical.model_dump()
    rows.append((sum(cl[k] is not None for k in KEY), c.patient_id, cl["gender"]))

print("patients TCIA:", len(ids), "| trouves dans GDC:", len(cases))
print("repartition (champs remplis sur", len(KEY), "):", sorted(Counter(r[0] for r in rows).items(), reverse=True))
full = [r[1] for r in rows if r[0] == len(KEY)]
print("complets:", len(full))
print(full)

diff = [(pid, tcia_sex.get(pid), g) for _, pid, g in rows
        if g and tcia_sex.get(pid) and g[0].upper() != tcia_sex[pid][0].upper()]
print("sexe different TCIA vs GDC:", diff)
