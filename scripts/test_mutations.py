import json

import requests

f = {"op": "in", "content": {"field": "case.submitter_id", "value": ["TCGA-38-4625"]}}
params = {
    "filters": json.dumps(f),
    "expand": "ssm,ssm.consequence,ssm.consequence.transcript,ssm.consequence.transcript.gene",
    "size": 2,
    "format": "JSON",
}
r = requests.get("https://api.gdc.cancer.gov/ssm_occurrences", params=params, timeout=120)
print("HTTP", r.status_code)
j = r.json()
print("total mutations:", j.get("data", {}).get("pagination", {}).get("total"))
print(json.dumps(j.get("data", {}).get("hits", [])[:2], indent=2)[:3500])
