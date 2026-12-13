import json
import time
from pathlib import Path

import requests

BASE = "https://www.ebi.ac.uk/ols4/api/search"
HEADERS = {"User-Agent": "onco-agents-student-project/0.1"}
CACHE = Path("data/ontology_cache.json")
_cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}


def lookup(term, query=None, ontology="ncit"):
    q = query or term
    key = f"{ontology}|{q}"
    if key in _cache:
        return _cache[key]
    r = requests.get(BASE, params={"q": q, "ontology": ontology, "rows": 15},
                     headers=HEADERS, timeout=60)
    r.raise_for_status()
    hit = None
    for d in (r.json().get("response") or {}).get("docs", []):
        if (d.get("label") or "").strip().lower() == q.strip().lower():
            desc = d.get("description")
            if isinstance(desc, list):
                desc = " ".join(desc)
            hit = {"id": d.get("obo_id"), "label": d.get("label"),
                   "ontology": ontology, "definition": desc}
            break
    _cache[key] = hit
    CACHE.write_text(json.dumps(_cache, indent=2, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.3)
    return hit
