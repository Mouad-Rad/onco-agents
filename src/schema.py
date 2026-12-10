from typing import Optional
from pydantic import BaseModel


class Clinical(BaseModel):
    gender: Optional[str] = None
    age_at_diagnosis_years: Optional[float] = None
    year_of_diagnosis: Optional[int] = None
    primary_diagnosis: Optional[str] = None
    icd10: Optional[str] = None
    tumor_site: Optional[str] = None
    laterality: Optional[str] = None
    stage: Optional[str] = None
    t_stage: Optional[str] = None
    n_stage: Optional[str] = None
    m_stage: Optional[str] = None
    residual_disease: Optional[str] = None
    smoking_status: Optional[str] = None
    smoking_quit_year: Optional[int] = None
    vital_status: Optional[str] = None
    days_to_death: Optional[float] = None
    days_to_last_follow_up: Optional[float] = None
    disease_response: Optional[str] = None


class ImagingSeries(BaseModel):
    modality: Optional[str] = None
    description: Optional[str] = None
    body_part: Optional[str] = None
    image_count: Optional[int] = None
    manufacturer: Optional[str] = None


class ImagingStudy(BaseModel):
    source: str = "TCIA"
    study_uid: str
    study_date: Optional[str] = None
    patient_age: Optional[str] = None
    series: list[ImagingSeries] = []


class LabResult(BaseModel):
    name: str
    value: str
    unit: Optional[str] = None
    source: Optional[str] = None


class Report(BaseModel):
    source: str
    report_id: str
    exam: Optional[str] = None
    indication: Optional[str] = None
    findings: Optional[str] = None
    impression: Optional[str] = None
    mesh_terms: list[str] = []


class PatientCase(BaseModel):
    patient_id: str
    cancer_type: str
    clinical: Clinical
    imaging: list[ImagingStudy] = []
    biology: list[LabResult] = []
    reports: list[Report] = []
    provenance: dict = {}
