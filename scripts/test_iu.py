from datasets import load_dataset

ds = load_dataset("ykumards/open-i", split="train", streaming=True)
for i, ex in enumerate(ds):
    print("---- exemple", i)
    for k, v in ex.items():
        print(f"{k}: {str(v)[:300]}")
    if i >= 1:
        break
