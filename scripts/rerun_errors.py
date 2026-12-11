import json
import time
from pathlib import Path

from main import one

EXTRA = {"TCGA-50-5055"}
path = Path("data/results.json")
rows = json.loads(path.read_text(encoding="utf-8"))
todo = [r["patient"] for r in rows if r["status"] == "error" or r["patient"] in EXTRA]
print("a relancer:", todo)

consecutive_429 = 0
for pid in todo:
    try:
        r = one(pid)
        consecutive_429 = 0
    except Exception as e:
        r = {"patient": pid, "status": "error", "error": str(e)[:200]}
        consecutive_429 = consecutive_429 + 1 if "429" in str(e) else 0
    rows = [x for x in rows if x["patient"] != pid] + [r]
    path.write_text(json.dumps(sorted(rows, key=lambda x: x["patient"]), indent=2), encoding="utf-8")
    print(r)
    if consecutive_429 >= 2:
        print("\nSTOP: 2 erreurs 429 de suite, quota Groq probablement epuise. Voir le message complet dans results.json")
        break
    time.sleep(5)
