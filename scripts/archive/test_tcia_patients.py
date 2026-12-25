import requests

BASE = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
r = requests.get(f"{BASE}/getPatient", params={"Collection": "TCGA-LUAD"}, timeout=60)
print("HTTP", r.status_code)
try:
    data = r.json()
    print("nb patients TCIA:", len(data))
    for p in data[:3]:
        print(p)
except Exception:
    print("Reponse non JSON:")
    print(r.text[:800])
