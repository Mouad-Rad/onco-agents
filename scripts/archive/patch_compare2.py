from pathlib import Path

p = Path("scripts/compare_retrieval.py")
t = p.read_text(encoding="utf-8")

a = 'model = TextEmbedding("BAAI/bge-small-en-v1.5")\n'
b = '"sims": vecs @ qv,'
assert t.count(a) == 1 and t.count(b) == 1, "points d'insertion introuvables"

t = t.replace(a, a + '''

def readable(uid):
    r = rows[uid]
    return f'{r.get("findings") or ""} {r.get("impression") or ""}'.count("XXXX") < 3


OK = np.array([readable(i) for i in ids])
print("rapports lisibles:", int(OK.sum()), "/", len(ids))
''')
t = t.replace(b, '"sims": np.where(OK, vecs @ qv, -1.0),')
t += '''
print("\\nrapports lisibles (moins de 3 XXXX) par strategie:")
for name, assign in strategies.items():
    print(f"  {name:20s} {sum(readable(u) for u in assign.values())}/{len(assign)}")
'''
p.write_text(t, encoding="utf-8")
print("ok")
