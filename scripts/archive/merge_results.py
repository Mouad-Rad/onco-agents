import json
from pathlib import Path

MODEL = "openai/gpt-oss-120b"
old = json.loads(Path("data/results_groq.json").read_text(encoding="utf-8"))
new = json.loads(Path("data/results.json").read_text(encoding="utf-8"))

rows = {}
for r in old + new:
    if r["status"] == "error":
        rows.setdefault(r["patient"], None)
        continue
    r = dict(r)
    r.setdefault("model", MODEL)
    rows[r["patient"]] = r

done = {p: r for p, r in rows.items() if r}
Path("data/results.json").write_text(
    json.dumps(sorted(done.values(), key=lambda x: x["patient"]), indent=2), encoding="utf-8")
print("patients avec resultat:", len(done))
print("manquants:", sorted(p for p, r in rows.items() if not r))
