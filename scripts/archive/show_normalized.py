import json

from src.agents.normalizer import normalize
from src.schema import PatientCase

case = PatientCase(**json.load(open("data/cases/TCGA-50-5051.json", encoding="utf-8")))
print(json.dumps(normalize(case), indent=2, ensure_ascii=False))
