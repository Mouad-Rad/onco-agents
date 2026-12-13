import json
import time

import numpy as np
import psutil
from fastembed import TextEmbedding

rows = [json.loads(l) for l in open("data/raw/iu_reports.jsonl", encoding="utf-8")]
sample = [r for r in rows if r.get("impression")][:200]
texts = [f'{r.get("findings") or ""} {r["impression"]}' for r in sample]

t0 = time.time()
model = TextEmbedding("BAAI/bge-small-en-v1.5")
print("chargement du modele: %.1fs" % (time.time() - t0))

t0 = time.time()
vecs = np.array(list(model.embed(texts)))
print("embeddings:", vecs.shape, "en %.1fs" % (time.time() - t0))
print("RAM disponible apres (Go):", round(psutil.virtual_memory().available / 1e9, 1))

q = np.array(list(model.embed(["mass in the left lung"])))[0]
sims = (vecs / np.linalg.norm(vecs, axis=1, keepdims=True)) @ (q / np.linalg.norm(q))
for i in sims.argsort()[::-1][:3]:
    print("\nscore %.3f | uid %s | MeSH: %s" % (sims[i], sample[i]["uid"], sample[i]["MeSH"]))
    print("  ", sample[i]["impression"][:200])
