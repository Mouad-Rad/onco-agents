import json
import re
from collections import Counter

PAT = re.compile(r"\b(mass|masses|nodule|nodules|nodular|neoplasm|carcinoma|malignan\w*|tumou?r|metasta\w*)\b", re.I)
MASS = re.compile(r"\b(mass|masses|neoplasm|carcinoma|malignan\w*|tumou?r|metasta\w*)\b", re.I)

rows = [json.loads(line) for line in open("data/raw/iu_reports.jsonl", encoding="utf-8")]
hits = [r for r in rows if PAT.search(f'{r["MeSH"]} {r["Problems"]}')]


def side(r):
    m = r["MeSH"].lower()
    left, right = "left" in m, "right" in m
    return "both" if left and right else "left" if left else "right" if right else "none"


def n_xxxx(r):
    return f'{r["findings"]} {r["impression"]}'.count("XXXX")


print("candidats:", len(hits))
print("cote (left/right/both/none):", dict(Counter(side(r) for r in hits)))
masses = [r for r in hits if MASS.search(r["MeSH"])]
print("avec mass/neoplasm/tumeur:", len(masses), "| nodule seul:", len(hits) - len(masses))
clean = [r for r in hits if r["impression"] and n_xxxx(r) < 3]
print("lisibles (impression presente, moins de 3 XXXX):", len(clean))

best = [r for r in clean if MASS.search(r["MeSH"])]
print("lisibles ET mass/tumeur:", len(best))
for r in best[:3]:
    print("\n---- uid", r["uid"], "| cote:", side(r))
    print("MeSH:", r["MeSH"])
    print("impression:", r["impression"][:300])
