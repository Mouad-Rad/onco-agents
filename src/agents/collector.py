import json
from pathlib import Path

import requests

from src.schema import Clinical, PatientCase

GDC_CASES = "https://api.gdc.cancer.gov/cases"
FIELDS = [
    "submitter_id",
    "demographic.gender",
    "demographic.vital_status",
    "demographic.days_to_death",
    "diagnoses.primary_diagnosis",
    "diagnoses.ajcc_pathologic_stage",
    "diagnoses.age_at_diagnosis",
    "diagnoses.days_to_last_follow_up",
]


def fetch_tcga(project="TCGA-LUAD", n=20):
    filters = {"op": "in", "content": {"field": "project.project_id", "value": [project]}}
    params = {
        "filters": json.dumps(filters),
        "fields": ",".join(FIELDS),
        "size": n,
        "format": "JSON",
    }
    r = requests.get(GDC_CASES, params=params, timeout=60)
    r.raise_for_status()
    return r.json()["data"]["hits"]


def to_case(hit, project="TCGA-LUAD"):
    demo = hit.get("demographic") or {}
    diags = hit.get("diagnoses") or [{}]
    d = diags[0]
    age_days = d.get("age_at_diagnosis")
    clinical = Clinical(
        gender=demo.get("gender"),
        age_at_diagnosis_years=round(age_days / 365.25, 1) if age_days else None,
        primary_diagnosis=d.get("primary_diagnosis"),
        stage=d.get("ajcc_pathologic_stage"),
        vital_status=demo.get("vital_status"),
        days_to_death=demo.get("days_to_death"),
        days_to_last_follow_up=d.get("days_to_last_follow_up"),
    )
    return PatientCase(
        patient_id=hit["submitter_id"],
        cancer_type="Lung adenocarcinoma",
        clinical=clinical,
        provenance={"clinical": f"GDC API / {project}"},
    )


def run(n=20):
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/cases").mkdir(parents=True, exist_ok=True)
    hits = fetch_tcga(n=n)
    Path("data/raw/tcga_luad_clinical.json").write_text(json.dumps(hits, indent=2), encoding="utf-8")
    for h in hits:
        case = to_case(h)
        Path(f"data/cases/{case.patient_id}.json").write_text(case.model_dump_json(indent=2), encoding="utf-8")
    print(f"{len(hits)} patients TCGA sauvegardes dans data/cases")


if __name__ == "__main__":
    run()
