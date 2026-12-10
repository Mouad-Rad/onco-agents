import json

import requests

from src.agents.collector import EXPAND, GDC_CASES

f = {"op": "in", "content": {"field": "submitter_id", "value": ["TCGA-17-Z062"]}}
r = requests.get(GDC_CASES, params={"filters": json.dumps(f), "expand": EXPAND, "format": "JSON"}, timeout=60)
hit = r.json()["data"]["hits"][0]
print("sections presentes:", list(hit.keys()))
print("diagnoses:", json.dumps(hit.get("diagnoses"), indent=2))
print("demographic:", json.dumps(hit.get("demographic"), indent=2))
