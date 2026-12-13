import re

from src.agents.ontology import lookup
from src.schema import PatientCase

EXCLUDE_FINDINGS = {"density", "opacity"}


def add_code(f):
    h = None if f["finding"].lower() in EXCLUDE_FINDINGS else lookup(f["finding"])
    f["onto_id"] = h["id"] if h else None
    return f


def diagnosis_code(raw, general):
    h = lookup(raw) if raw else None
    if h:
        return {"id": h["id"], "label": h["label"], "match": "exact"}
    if general == "Lung adenocarcinoma":
        g = lookup("Lung adenocarcinoma")
        if g:
            return {"id": g["id"], "label": g["label"], "match": "projet"}
    return None

MUT_RE = re.compile(r"^(\S+)\s+(.+?)\s+\((.+)\)$")


def norm_stage(stage):
    if not stage:
        return None, None
    m = re.search(r"Stage\s+([IV]+)([ABC]?)", stage)
    if not m:
        return None, stage
    return m.group(1), m.group(1) + m.group(2)


def norm_diagnosis(dx):
    if dx and "adenocarcinoma" in dx.lower():
        return "Lung adenocarcinoma"
    return dx or "Unknown"


def norm_smoking(s):
    if not s:
        return None
    low = s.lower()
    if "non-smoker" in low:
        return "never"
    if "reformed" in low:
        return "former"
    if "current" in low:
        return "current"
    return "unknown"


def parse_mutation(value):
    m = MUT_RE.match(value)
    if not m:
        return None
    gene, variant, consequence = m.groups()
    return {"gene": gene, "variant": variant, "consequence": consequence}


def parse_mesh(term):
    parts = [p.strip() for p in term.split("/") if p.strip()]
    if not parts:
        return None
    quals = [p.lower() for p in parts[1:]]
    side = "left" if "left" in quals else "right" if "right" in quals else None
    return {"finding": parts[0], "location": ", ".join(quals), "side": side}


def summarize_imaging(case):
    out = []
    for s in case.imaging:
        out.append({
            "study_uid": s.study_uid,
            "date": s.study_date,
            "modalities": sorted({x.modality for x in s.series if x.modality}),
            "n_series": len(s.series),
            "n_images": sum(x.image_count or 0 for x in s.series),
        })
    return out


def normalize(case: PatientCase) -> dict:
    c = case.clinical
    group, full = norm_stage(c.stage)
    mutations = []
    for b in case.biology:
        if b.name == "Somatic mutation":
            m = parse_mutation(b.value)
            if m:
                h = lookup(m["gene"], f"{m['gene']} Gene")
                m["onto_id"] = h["id"] if h else None
                mutations.append(m)
    reports = []
    for r in case.reports:
        text = "\n".join(x for x in [
            f"Indication: {r.indication}" if r.indication else "",
            f"Findings: {r.findings}" if r.findings else "",
            f"Impression: {r.impression}" if r.impression else "",
        ] if x)
        reports.append({
            "id": r.report_id, "exam": r.exam, "text": text,
            "findings": r.findings, "impression": r.impression,
            "mesh": [add_code(x) for x in (parse_mesh(t) for t in r.mesh_terms) if x],
        })
    return {
        "id": case.patient_id,
        "sex": c.gender, "age": c.age_at_diagnosis_years, "year": c.year_of_diagnosis,
        "diagnosis": norm_diagnosis(c.primary_diagnosis), "dx_detail": c.primary_diagnosis,
        "dx_onto": diagnosis_code(c.primary_diagnosis, norm_diagnosis(c.primary_diagnosis)),
        "icd10": c.icd10, "site": c.tumor_site, "laterality": c.laterality,
        "stage_group": group, "stage": full, "t": c.t_stage, "n": c.n_stage, "m": c.m_stage,
        "residual": c.residual_disease,
        "smoking": norm_smoking(c.smoking_status), "smoking_raw": c.smoking_status,
        "vital_status": c.vital_status, "days_to_death": c.days_to_death,
        "days_to_last_follow_up": c.days_to_last_follow_up, "disease_response": c.disease_response,
        "mutations": mutations,
        "studies": summarize_imaging(case),
        "reports": reports,
    }

