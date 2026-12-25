import json
from pathlib import Path

import src.agents.verifier as v

pid = "TCGA-50-5051"
orig = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
bad = orig.replace("IIIA", "IV").replace("KRAS", "EGFR").replace("one XXXX margin", "one well-defined margin")

print("modifications appliquees:",
      "IIIA->IV" if "IV" in bad else "stade non trouve,",
      "| KRAS->EGFR" if "EGFR" in bad else "| KRAS non trouve",
      "| XXXX->well-defined" if "well-defined" in bad else "| XXXX non trouve")

Path("data/summaries").mkdir(exist_ok=True)
Path(f"data/summaries/{pid}.md").write_text(bad, encoding="utf-8")
try:
    r = v.verify(pid)
finally:
    Path(f"data/summaries/{pid}.md").write_text(orig, encoding="utf-8")

print("\nREGLES:")
for x in r["rules"]:
    print("  ", "OK " if x["ok"] else "KO ", x)
print(f'\nAFFIRMATIONS: {r["n_claims"]} | supported {r["supported"]} | contradicted {r["contradicted"]} | unverifiable {r["unverifiable"]}')
for c in r["claims"]:
    if c["verdict"] != "supported":
        print("\n  [", c["verdict"], "]", c["claim"], "\n     ->", c["evidence"])
