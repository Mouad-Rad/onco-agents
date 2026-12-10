import json
import re

from datasets import load_dataset

PAT = re.compile(r"\b(mass|masses|nodule|nodules|nodular|neoplasm|carcinoma|malignan\w*|tumou?r|metasta\w*)\b", re.I)

ds = load_dataset("ykumards/open-i", split="train", streaming=True)
ds = ds.remove_columns(["img_frontal", "img_lateral"])

rows = []
with open("data/raw/iu_reports.jsonl", "w", encoding="utf-8") as f:
    for ex in ds:
        f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        rows.append(ex)

hits = [r for r in rows if PAT.search(f'{r["MeSH"]} {r["Problems"]}')]
xxxx = sum("XXXX" in f'{r["findings"]} {r["impression"]}' for r in rows)

print("total sauvegarde:", len(rows))
print("MeSH/Problems avec mass/nodule/tumeur:", len(hits))
print("rapports contenant XXXX:", xxxx)
for r in hits[:5]:
    print("\n---- uid", r["uid"])
    print("MeSH:", r["MeSH"])
    print("impression:", r["impression"])
