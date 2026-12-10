import json
import sys

import requests

pid = sys.argv[1] if len(sys.argv) > 1 else "TCGA-05-4395"
EXPAND = ",".join([
    "demographic", "diagnoses", "diagnoses.treatments", "diagnoses.pathology_details",
    "exposures", "follow_ups", "follow_ups.molecular_tests", "family_histories",
    "samples", "project", "summary", "summary.data_categories",
    "summary.experimental_strategies", "tissue_source_site",
])
f = {"op": "in", "content": {"field": "submitter_id", "value": [pid]}}
r = requests.get("https://api.gdc.cancer.gov/cases",
                 params={"filters": json.dumps(f), "expand": EXPAND, "format": "JSON"}, timeout=60)
print("HTTP", r.status_code)
r.raise_for_status()
hit = r.json()["data"]["hits"][0]

out = f"data/raw/full_{pid}.json"
with open(out, "w", encoding="utf-8") as fh:
    json.dump(hit, fh, indent=2)
print("sauvegarde:", out, "\n")

for k, v in hit.items():
    if isinstance(v, list):
        print(f"{k:18s} liste de {len(v)}")
    elif isinstance(v, dict):
        print(f"{k:18s} dict, {len(v)} champs")
    else:
        print(f"{k:18s} = {v}")
