import requests

BASE = "https://www.ebi.ac.uk/ols4/api/search"
HEADERS = {"User-Agent": "onco-agents-student-project/0.1"}

def search(q, ontology, rows=4):
    r = requests.get(BASE, params={"q": q, "ontology": ontology, "rows": rows},
                     headers=HEADERS, timeout=60)
    print(f"\n### {q!r} dans {ontology} -> HTTP {r.status_code}")
    j = r.json()
    docs = (j.get("response") or {}).get("docs")
    if docs is None:
        print("structure inattendue, cles:", list(j.keys()))
        return
    for d in docs:
        print(" ", d.get("obo_id"), "|", d.get("label"), "|", d.get("ontology_name"),
              "| defini ici:", d.get("is_defining_ontology"))

search("lung adenocarcinoma", "ncit")
search("lung adenocarcinoma", "mondo")
search("acinar cell carcinoma", "ncit")
search("KRAS", "ncit")
