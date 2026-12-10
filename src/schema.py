from typing import Optional
from pydantic import BaseModel


class Clinical(BaseModel):
    gender: Optional[str] = None
    age_at_diagnosis_years: Optional[float] = None
    primary_diagnosis: Optional[str] = None
    stage: Optional[str] = None
    vital_status: Optional[str] = None
    days_to_death: Optional[float] = None
    days_to_last_follow_up: Optional[float] = None


class ImagingStudy(BaseModel):
    source: str
    modality: Optional[str] = None
    body_part: Optional[str] = None
    study_id: Optional[str] = None
    description: Optional[str] = None


class LabResult(BaseModel):
    name: str
    value: str
    unit: Optional[str] = None


class Report(BaseModel):
    source: str
    report_type: str
    text: str


class PatientCase(BaseModel):
    patient_id: str
    cancer_type: str
    clinical: Clinical
    imaging: list[ImagingStudy] = []
    biology: list[LabResult] = []
    reports: list[Report] = []
    provenance: dict = {}
