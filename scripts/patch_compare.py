from pathlib import Path

p = Path("scripts/compare_retrieval.py")
t = p.read_text(encoding="utf-8")

old1 = "pure = {c["
old2 = '    "C hybride": hybrid(cases),\n'
assert t.count(old1) == 1 and t.count(old2) == 1, "points d'insertion introuvables"

NEW = '''def hybrid2(cases):
    used, out = set(), {}
    for c in cases:
        top = [i for i in c["sims"].argsort()[::-1][:300] if ids[i] not in used]
        cand = [i for i in top if PAT.search(mesh(ids[i]))] or top
        cand.sort(key=lambda i: (0 if MASS.search(mesh(ids[i])) else 1,
                                 0 if side(mesh(ids[i])) == c["lat"] else 1, -c["sims"][i]))
        out[c["pid"]] = ids[cand[0]]
        used.add(ids[cand[0]])
    return out


'''
t = t.replace(old1, NEW + old1)
t = t.replace(old2, old2 + '    "D mass>cote>sim": hybrid2(cases),\n')
p.write_text(t, encoding="utf-8")
print("ok")
