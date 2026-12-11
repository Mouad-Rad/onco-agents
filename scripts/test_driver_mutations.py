import glob
import json
from collections import defaultdict

import requests

DRIVERS = ["EGFR", "KRAS", "TP53", "STK11", "KEAP1", "BRAF", "NF1", "RB1",
           "SMARCA4", "RBM10", "MET", "ERBB2", "PIK3CA"]
KEEP = ("missense", "stop_gained", "frameshift", "splice", "inframe", "start_lost", "stop_lost")

ids = sorted(p.split("\\")[-1].replace(".json", "") for p in glob.glob("data/cases/TCGA-*.json"))
print("patients:", len(ids))

f = {"op": "and", "content": [
    {"op": "in", "content": {"field": "case.submitter_id", "value": ids}},
    {"op": "in", "content": {"field": "ssm.consequence.transcript.gene.symbol", "value": DRIVERS}},
]}
params = {
    "filters": json.dumps(f),
    "expand": "ssm,ssm.consequence,ssm.consequence.transcript,ssm.consequence.transcript.gene,case",
    "size": 1000,
    "format": "JSON",
}
r = requests.get("https://api.gdc.cancer.gov/ssm_occurrences", params=params, timeout=180)
print("HTTP", r.status_code)
r.raise_for_status()
data = r.json()["data"]
print("occurrences recues:", len(data["hits"]), "| total:", data["pagination"]["total"])

found = defaultdict(set)
for h in data["hits"]:
    pid = (h.get("case") or {}).get("submitter_id")
    for c in h["ssm"].get("consequence", []):
        t = c.get("transcript", {})
        gene = (t.get("gene") or {}).get("symbol")
        ctype = t.get("consequence_type", "")
        if t.get("is_canonical") and gene in DRIVERS and any(k in ctype for k in KEEP):
            found[pid].add((gene, t.get("aa_change"), ctype))

for pid in ids:
    muts = sorted(found.get(pid, []), key=lambda x: (x[0], str(x[1])))
    print("\n" + pid, "->", len(muts), "mutation(s)")
    for g, aa, ct in muts:
        print("   ", g, aa, f"({ct})")
