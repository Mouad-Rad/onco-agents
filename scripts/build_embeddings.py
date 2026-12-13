import json
import time

import numpy as np
from fastembed import TextEmbedding

rows = [json.loads(l) for l in open("data/raw/iu_reports.jsonl", encoding="utf-8")]
rows = [r for r in rows if r.get("impression")]
texts = [f'{r.get("findings") or ""} {r["impression"]}'.strip() for r in rows]
print("rapports a indexer:", len(texts))

model = TextEmbedding("BAAI/bge-small-en-v1.5")
out, t0 = [], time.time()
for i in range(0, len(texts), 256):
    out.extend(model.embed(texts[i:i + 256]))
    if (i // 256) % 2 == 1:
        print(f"  {min(i + 256, len(texts))}/{len(texts)} | {time.time() - t0:.0f}s", flush=True)

vecs = np.array(out, dtype="float32")
vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
np.save("data/iu_embeddings.npy", vecs)
json.dump([r["uid"] for r in rows], open("data/iu_ids.json", "w"))
print("sauvegarde:", vecs.shape, "en %.0fs" % (time.time() - t0))
