import glob
import json
import sys
import time
from pathlib import Path

from src.graph.pipeline import run_patient


def one(pid):
    out = run_patient(pid)
    v = out["verification"]
    return {
        "patient": pid, "status": out["status"], "writes": out["attempts"],
        "claims": v["n_claims"], "supported": v["supported"],
        "contradicted": v["contradicted"], "unverifiable": v["unverifiable"],
        "rules_ok": v["rules_ok"],
    }


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "TCGA-50-5051"
    ids = sorted(Path(p).stem for p in glob.glob("data/cases/TCGA-*.json")) if arg == "--all" else [arg]
    rows = []
    for pid in ids:
        try:
            r = one(pid)
        except Exception as e:
            r = {"patient": pid, "status": "error", "error": str(e)[:150]}
        rows.append(r)
        print(r)
        time.sleep(2)
    if arg == "--all":
        Path("data/results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print("\nsauvegarde: data/results.json")
