import json

for pid in ["TCGA-38-4629", "TCGA-50-5055", "TCGA-50-5941", "TCGA-50-6591"]:
    r = json.load(open(f"data/verifications/{pid}.json", encoding="utf-8"))
    print("\n=====", pid)
    for x in r["rules"]:
        if not x["ok"]:
            print("  REGLE KO:", x)
    for c in r["claims"]:
        if c["verdict"] == "contradicted":
            print("  CONTREDITE:", c["claim"], "->", c["evidence"])
