import json

import requests

BASE = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
PID = "TCGA-17-Z062"

r = requests.get(f"{BASE}/getPatientStudy",
                 params={"Collection": "TCGA-LUAD", "PatientID": PID}, timeout=60)
print("studies HTTP", r.status_code)
studies = r.json()
print("nb studies:", len(studies))
print(json.dumps(studies[:2], indent=2))

if studies:
    uid = studies[0].get("StudyInstanceUID")
    r2 = requests.get(f"{BASE}/getSeries",
                      params={"Collection": "TCGA-LUAD", "PatientID": PID,
                              "StudyInstanceUID": uid}, timeout=60)
    print("\nseries HTTP", r2.status_code)
    series = r2.json()
    print("nb series:", len(series))
    print(json.dumps(series[:2], indent=2))
