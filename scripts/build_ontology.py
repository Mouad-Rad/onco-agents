import glob
import json

from src.agents.normalizer import normalize
from src.agents.ontology import lookup
from src.schema import PatientCase

diagnoses, genes, findings = set(), set(), set()
for path in sorted(glob.glob("data/cases/TCGA-*.json")):
    n = normalize(PatientCase(**json.load(open(path, encoding="utf-8"))))
    diagnoses.add(n["dx_detail"])
    genes.update(m["gene"] for m in n["mutations"])
    for rep in n["reports"]:
        findings.update(f["finding"] for f in rep["mesh"])


def show(title, items):
    print(f"\n== {title} ==")
    for original, query in items:
        h = lookup(original, query)
        if h:
            print(f"  {original} -> {h['id']} | {h['label']}")
            print(f"      def: {str(h['definition'])[:170]}")
        else:
            print(f"  {original} -> (aucun)")


show("DIAGNOSTICS", [(d, d) for d in sorted(diagnoses)] + [("Lung adenocarcinoma", "Lung adenocarcinoma")])
show("GENES", [(g, f"{g} Gene") for g in sorted(genes)])
show("TROUVAILLES", [(f, f) for f in sorted(findings)])
