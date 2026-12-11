import json
import re
import time
from pathlib import Path

import requests

from src.agents.mutations import fetch_mutations
from src.schema import Clinical, ImagingSeries, ImagingStudy, PatientCase, Report

GDC_CASES = "https://api.gdc.cancer.gov/cases"
EXPAND = "demographic,diagnoses,exposures,follow_ups"
TCIA = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
COLLECTION = "TCGA-LUAD"
IU_FILE = "data/raw/iu_reports.jsonl"
N_PATIENTS = 18
KEY = ["gender", "age_at_diagnosis_years", "primary_diagnosis", "tumor_site",
       "laterality", "stage", "t_stage", "n_stage", "m_stage",
       "smoking_status", "vital_status", "days_to_last_follow_up"]

PAT = re.compile(r"\b(mass|masses|nodule|nodules|nodular|neoplasm|carcinoma|malignan\w*|tumou?r|metasta\w*)\b", re.I)
MASS = re.compile(r"\b(mass|masses|neoplasm|carcinoma|malignan\w*|tumou?r|metasta\w*)\b", re.I)
NOD = re.compile(r"\b(nodule|nodules|mass|masses|lesion|neoplasm|malignan\w*)\b", re.I)


# ---------- TCGA (GDC) : clinique ----------
def first(lst):
    return (lst or [{}])[0]


def last_follow_up_days(hit, diag):
    days = [f["days_to_follow_up"] for f in (hit.get("follow_ups") or [])
            if f.get("days_to_follow_up") is not None]
    return max(days) if days else diag.get("days_to_last_follow_up")


def disease_response(hit):
    fus = hit.get("follow_ups") or []
    last = [f for f in fus if f.get("timepoint_category") == "Last Contact"]
    return ((last or fus or [{}])[-1]).get("disease_response")


def to_case(hit, project="TCGA-LUAD"):
    demo = hit.get("demographic") or {}
    d = first(hit.get("diagnoses"))
    exp = first(hit.get("exposures"))
    age_days = d.get("age_at_diagnosis")
    age = round(age_days / 365.25, 1) if age_days else demo.get("age_at_index")
    clinical = Clinical(
        gender=demo.get("sex_at_birth"),
        age_at_diagnosis_years=age,
        year_of_diagnosis=d.get("year_of_diagnosis"),
        primary_diagnosis=d.get("primary_diagnosis"),
        icd10=d.get("icd_10_code"),
        tumor_site=d.get("tissue_or_organ_of_origin"),
        laterality=d.get("laterality"),
        stage=d.get("ajcc_pathologic_stage"),
        t_stage=d.get("ajcc_pathologic_t"),
        n_stage=d.get("ajcc_pathologic_n"),
        m_stage=d.get("ajcc_pathologic_m"),
        residual_disease=d.get("residual_disease"),
        smoking_status=exp.get("tobacco_smoking_status"),
        smoking_quit_year=exp.get("tobacco_smoking_quit_year"),
        vital_status=demo.get("vital_status"),
        days_to_death=demo.get("days_to_death"),
        days_to_last_follow_up=last_follow_up_days(hit, d),
        disease_response=disease_response(hit),
    )
    return PatientCase(
        patient_id=hit["submitter_id"],
        cancer_type="Lung adenocarcinoma",
        clinical=clinical,
        provenance={"clinical": f"GDC API / {project}"},
    )


def fetch_gdc(ids):
    f = {"op": "in", "content": {"field": "submitter_id", "value": ids}}
    params = {"filters": json.dumps(f), "expand": EXPAND, "size": 100, "format": "JSON"}
    r = requests.get(GDC_CASES, params=params, timeout=120)
    r.raise_for_status()
    return r.json()["data"]["hits"]


def is_complete(case):
    cl = case.clinical.model_dump()
    return all(cl[k] is not None for k in KEY)


# ---------- TCIA : imagerie ----------
def tcia_patient_ids():
    r = requests.get(f"{TCIA}/getPatient", params={"Collection": COLLECTION}, timeout=60)
    r.raise_for_status()
    return [p["PatientId"] for p in r.json()]


def fetch_tcia_imaging(pid):
    r = requests.get(f"{TCIA}/getPatientStudy",
                     params={"Collection": COLLECTION, "PatientID": pid}, timeout=60)
    r.raise_for_status()
    studies = []
    for s in r.json():
        rs = requests.get(f"{TCIA}/getSeries",
                          params={"Collection": COLLECTION, "PatientID": pid,
                                  "StudyInstanceUID": s["StudyInstanceUID"]}, timeout=60)
        rs.raise_for_status()
        series = [ImagingSeries(
            modality=x.get("Modality"),
            description=x.get("SeriesDescription"),
            body_part=x.get("BodyPartExamined"),
            image_count=x.get("ImageCount"),
            manufacturer=x.get("Manufacturer"),
        ) for x in rs.json()]
        studies.append(ImagingStudy(
            study_uid=s["StudyInstanceUID"],
            study_date=s.get("StudyDate"),
            patient_age=s.get("PatientAge"),
            series=series,
        ))
        time.sleep(0.2)
    return studies


# ---------- IU X-Ray : rapports ----------
def side(mesh):
    m = (mesh or "").lower()
    left, right = "left" in m, "right" in m
    if left and not right:
        return "left"
    if right and not left:
        return "right"
    return None


def load_iu_pool():
    pool = []
    for line in open(IU_FILE, encoding="utf-8"):
        r = json.loads(line)
        if not PAT.search(f'{r.get("MeSH")} {r.get("Problems")}'):
            continue
        if not r.get("impression"):
            continue
        if f'{r.get("findings")} {r.get("impression")}'.count("XXXX") >= 3:
            continue
        tier = 0 if MASS.search(r["MeSH"] or "") else 1 if NOD.search(r["impression"]) else 2
        pool.append((tier, int(r["uid"]), r))
    return pool


def assign_reports(cases, pool):
    used, result = set(), {}
    for c in sorted(cases, key=lambda c: c.patient_id):
        want = (c.clinical.laterality or "").lower() or None
        ranked = sorted(
            (x for x in pool if x[1] not in used),
            key=lambda x: (x[0], 0 if want and side(x[2]["MeSH"]) == want else 1, x[1]),
        )
        tier, uid, r = ranked[0]
        used.add(uid)
        result[c.patient_id] = (tier, uid, r)
    return result


def to_report(uid, r):
    return Report(
        source="IU X-Ray (Open-i, NLM)",
        report_id=f"IU-{uid}",
        exam=r.get("image"),
        indication=r.get("indication"),
        findings=r.get("findings"),
        impression=r.get("impression"),
        mesh_terms=[t.strip() for t in (r.get("MeSH") or "").split(";") if t.strip()],
    )


# ---------- orchestration ----------
def run():
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/cases").mkdir(parents=True, exist_ok=True)

    ids = tcia_patient_ids()
    print("patients avec images (TCIA):", len(ids))
    cases = [to_case(h) for h in fetch_gdc(ids)]
    full = sorted([c for c in cases if is_complete(c)], key=lambda c: c.patient_id)[:N_PATIENTS]
    print("patients cliniquement complets:", len(full))

    muts = fetch_mutations([c.patient_id for c in full])
    print("patients avec mutations:", len(muts), "/", len(full))
    pool = load_iu_pool()
    print("rapports IU candidats:", len(pool))
    assigned = assign_reports(full, pool)

    for old in Path("data/cases").glob("TCGA-*.json"):
        old.unlink()

    for c in full:
        c.imaging = fetch_tcia_imaging(c.patient_id)
        c.biology = muts.get(c.patient_id, [])
        tier, uid, r = assigned[c.patient_id]
        c.reports = [to_report(uid, r)]
        c.provenance["imaging"] = f"TCIA NBIA API / {COLLECTION} (CC BY 3.0)"
        c.provenance["biology"] = "GDC ssm_occurrences; 13 lung driver genes; non-silent mutations, canonical transcript only"
        c.provenance["reports"] = "IU X-Ray (Open-i, NLM) - composite: report from a different patient"
        c.provenance["report_match"] = {"tier": tier, "report_side": side(r["MeSH"]),
                                        "patient_laterality": c.clinical.laterality}
        Path(f"data/cases/{c.patient_id}.json").write_text(c.model_dump_json(indent=2), encoding="utf-8")
        print("ecrit", c.patient_id, "| series:", sum(len(s.series) for s in c.imaging),
              "| rapport IU-" + str(uid), "tier", tier)


if __name__ == "__main__":
    run()

