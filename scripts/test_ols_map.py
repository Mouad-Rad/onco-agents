import glob
import json
import time

import requests

from src.agents.normalizer import normalize
from src.schema import PatientCase

BASE = "https://www.ebi.ac.uk/ols4/api/search"
HEADERS = {"User-Agent": "onco-agents-student-project/0.1"}


def lookup(term, ontology="ncit", rows=15):
    r = requests.get(BASE, params={"q": term, "ontology": ontology, "rows": rows},
                     headers=HEADERS, timeout=60)
    r.raise_for_status()
    docs = (r.json().get("response") or {}).get("docs", [])
    for d in docs:
        if (d.get("label") or "").strip().lower() == term.strip().lower():
            return d.get("obo_id"), d.get("label")
    return None


diagnoses, genes, findings = set(), set(), set()
for path in sorted(glob.glob("data/cases/TCGA-*.json")):
    n = normalize(PatientCase(**json.load(open(path, encoding="utf-8"))))
    diagnoses.add(n["dx_detail"])
    genes.update(m["gene"] for m in n["mutations"])
    for rep in n["reports"]:
        findings.update(f["finding"] for f in rep["mesh"])

groups = {
    "DIAGNOSTICS": [(d, d) for d in sorted(diagnoses)],
    "GENES": [(g, f"{g} Gene") for g in sorted(genes)],
    "TROUVAILLES": [(f, f) for f in sorted(findings)],
}
for name, items in groups.items():
    print(f"\n== {name} ==")
    ok = 0
    for original, query in items:
        hit = lookup(query)
        ok += bool(hit)
        print(f"  {original:38s} -> {hit if hit else 'pas de correspondance exacte'}")
        time.sleep(0.3)
    print(f"  => {ok}/{len(items)} associes")
