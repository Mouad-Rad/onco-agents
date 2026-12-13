import glob
import json
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

from src.agents.collector import MASS, PAT, side

vecs = np.load("data/iu_embeddings.npy")
ids = [str(x) for x in json.load(open("data/iu_ids.json"))]
rows = {}
for line in open("data/raw/iu_reports.jsonl", encoding="utf-8"):
    r = json.loads(line)
    rows[str(r["uid"])] = r
model = TextEmbedding("BAAI/bge-small-en-v1.5")


def readable(uid):
    r = rows[uid]
    return f'{r.get("findings") or ""} {r.get("impression") or ""}'.count("XXXX") < 3


OK = np.array([readable(i) for i in ids])
print("rapports lisibles:", int(OK.sum()), "/", len(ids))

cases = []
for p in sorted(glob.glob("data/cases/TCGA-*.json")):
    c = json.load(open(p, encoding="utf-8"))
    cl = c["clinical"]
    lat = (cl.get("laterality") or "").lower()
    site = (cl.get("tumor_site") or "").replace(", lung", "").lower()
    q = f"{lat} {site} lung mass, lung adenocarcinoma".strip()
    qv = np.array(list(model.embed([q])))[0]
    qv = qv / np.linalg.norm(qv)
    cases.append({"pid": c["patient_id"], "lat": lat, "q": q, "sims": np.where(OK, vecs @ qv, -1.0),
                  "cur": c["reports"][0]["report_id"].replace("IU-", "")})


def mesh(uid):
    return rows[uid].get("MeSH") or ""


def hybrid(cases):
    used, out = set(), {}
    for c in cases:
        top = [i for i in c["sims"].argsort()[::-1][:100] if ids[i] not in used]
        cand = [i for i in top if PAT.search(mesh(ids[i]))] or top
        cand.sort(key=lambda i: (0 if side(mesh(ids[i])) == c["lat"] else 1, -c["sims"][i]))
        out[c["pid"]] = ids[cand[0]]
        used.add(ids[cand[0]])
    return out


def hybrid2(cases):
    used, out = set(), {}
    for c in cases:
        top = [i for i in c["sims"].argsort()[::-1][:300] if ids[i] not in used]
        cand = [i for i in top if PAT.search(mesh(ids[i]))] or top
        cand.sort(key=lambda i: (0 if MASS.search(mesh(ids[i])) else 1,
                                 0 if side(mesh(ids[i])) == c["lat"] else 1, -c["sims"][i]))
        out[c["pid"]] = ids[cand[0]]
        used.add(ids[cand[0]])
    return out


pure = {c["pid"]: ids[int(c["sims"].argmax())] for c in cases}
strategies = {
    "A regle actuelle": {c["pid"]: c["cur"] for c in cases},
    "B embeddings seuls": pure,
    "C hybride": hybrid(cases),
    "D mass>cote>sim": hybrid2(cases),
}

print(f'{"strategie":20s} {"meme cote":>10s} {"mass":>6s} {"lesion":>7s} {"sim moy":>8s} {"distincts":>10s}')
n = len(cases)
for name, assign in strategies.items():
    side_ok = mass = les = 0
    sims = []
    for c in cases:
        uid = assign[c["pid"]]
        m = mesh(uid)
        side_ok += side(m) == c["lat"]
        mass += bool(MASS.search(m))
        les += bool(PAT.search(m))
        sims.append(float(c["sims"][ids.index(uid)]))
    print(f"{name:20s} {side_ok:>6d}/{n} {mass:>4d}/{n} {les:>5d}/{n} {np.mean(sims):8.3f} {len(set(assign.values())):>10d}")

print("\nExemple de requete:", cases[0]["q"])
c0 = cases[0]
for name, assign in strategies.items():
    uid = assign[c0["pid"]]
    print(f'\n[{name}] {c0["pid"]} -> uid {uid} | MeSH: {mesh(uid)[:110]}')
    print("   ", (rows[uid].get("impression") or "")[:170])

print("\nrapports lisibles (moins de 3 XXXX) par strategie:")
for name, assign in strategies.items():
    print(f"  {name:20s} {sum(readable(u) for u in assign.values())}/{len(assign)}")
