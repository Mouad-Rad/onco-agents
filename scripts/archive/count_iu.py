from datasets import load_dataset

WORDS = ["mass", "nodule", "neoplasm", "carcinoma", "malignan", "lung", "opacity", "lesion"]

ds = load_dataset("ykumards/open-i", split="train", streaming=True)
ds = ds.remove_columns(["img_frontal", "img_lateral"])

total, hits = 0, []
for ex in ds:
    total += 1
    tags = f'{ex["MeSH"]} {ex["Problems"]}'.lower()
    if any(w in tags for w in WORDS):
        hits.append(ex)

print("total rapports:", total)
print("rapports avec un mot-cle:", len(hits))
for ex in hits[:5]:
    print("\n---- uid", ex["uid"])
    print("MeSH:", ex["MeSH"])
    print("findings:", ex["findings"])
    print("impression:", ex["impression"])
