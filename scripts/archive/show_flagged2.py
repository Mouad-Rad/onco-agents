import json

for r in json.load(open("data/results.json", encoding="utf-8")):
    if r["status"] != "flagged":
        continue
    v = json.load(open(f"data/verifications/{r['patient']}.json", encoding="utf-8"))
    print("\n=====", r["patient"])
    for x in v["rules"]:
        if not x["ok"]:
            print("  REGLE KO:", x)
    for c in v["claims"]:
        if c["verdict"] == "contradicted":
            print("  CONTREDITE:", c["claim"], "->", c["evidence"])
