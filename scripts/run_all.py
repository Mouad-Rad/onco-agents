import glob
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from main import one

load_dotenv()
model = os.getenv("GEMINI_MODEL") if os.getenv("LLM_PROVIDER") == "gemini" else os.getenv("GROQ_MODEL")
path = Path("data/results.json")
ids = sorted(Path(p).stem for p in glob.glob("data/cases/TCGA-*.json"))

rows = {}
if "--resume" in sys.argv and path.exists():
    rows = {r["patient"]: r for r in json.loads(path.read_text(encoding="utf-8"))
            if r.get("model") == model and r["status"] != "error"}
print("modele:", model, "| deja faits:", len(rows), "| total:", len(ids))

consecutive_429 = 0
for pid in ids:
    if pid in rows:
        continue
    try:
        r = one(pid)
        consecutive_429 = 0
    except Exception as e:
        r = {"patient": pid, "status": "error", "error": str(e)[:200]}
        consecutive_429 = consecutive_429 + 1 if "429" in str(e) else 0
    r["model"] = model
    rows[pid] = r
    path.write_text(json.dumps(sorted(rows.values(), key=lambda x: x["patient"]), indent=2), encoding="utf-8")
    print(r)
    if consecutive_429 >= 2:
        print("\nSTOP: 2 erreurs 429 de suite, quota probablement epuise.")
        break
    time.sleep(3)

done = [r for r in rows.values() if r["status"] != "error"]
print("\ntermines:", len(done), "/", len(ids))
