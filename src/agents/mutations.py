import json
from collections import defaultdict

import requests

from src.schema import LabResult

SSM = "https://api.gdc.cancer.gov/ssm_occurrences"
DRIVERS = ["EGFR", "KRAS", "TP53", "STK11", "KEAP1", "BRAF", "NF1", "RB1",
           "SMARCA4", "RBM10", "MET", "ERBB2", "PIK3CA"]
KEEP = ("missense", "stop_gained", "frameshift", "splice", "inframe", "start_lost", "stop_lost")


def fetch_mutations(ids):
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
    r = requests.get(SSM, params=params, timeout=180)
    r.raise_for_status()
    data = r.json()["data"]
    if data["pagination"]["total"] > len(data["hits"]):
        print("ATTENTION: reponse tronquee", len(data["hits"]), "/", data["pagination"]["total"])

    found = defaultdict(set)
    for h in data["hits"]:
        pid = (h.get("case") or {}).get("submitter_id")
        for c in h["ssm"].get("consequence", []):
            t = c.get("transcript", {})
            gene = (t.get("gene") or {}).get("symbol")
            ctype = t.get("consequence_type", "")
            if t.get("is_canonical") and gene in DRIVERS and any(k in ctype for k in KEEP):
                found[pid].add((gene, t.get("aa_change") or "n/a", ctype))

    return {
        pid: [LabResult(name="Somatic mutation", value=f"{g} {aa} ({ct})", source="GDC ssm_occurrences")
              for g, aa, ct in sorted(muts)]
        for pid, muts in found.items()
    }
