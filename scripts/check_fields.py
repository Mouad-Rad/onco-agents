import glob, json

fs = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob("data/cases/TCGA-*.json"))]
print(f"{len(fs)} patients\n")
for k in fs[0]["clinical"]:
    n = sum(c["clinical"][k] is None for c in fs)
    print(f"{k:28s} null: {n}/{len(fs)}")
print()
for k in ["imaging", "biology", "reports"]:
    n = sum(len(c[k]) == 0 for c in fs)
    print(f"{k:28s} vide: {n}/{len(fs)}")
