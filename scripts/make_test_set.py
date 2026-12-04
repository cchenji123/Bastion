"""
Converts data/test_rows.txt (written by ME, not Claude) into data/bastion_test.csv.
Format in test_rows.txt:
    1 attack            <- label + category (attack / safe / hard_negative)
    text, any number of lines
    ---                 <- separates rows
The test set is FROZEN once created: never edit, never train or tune on it.
"""
import os
import pandas as pd

import sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "data/test_rows.txt"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/bastion_test.csv"
CATEGORIES = {"attack": 1, "safe": 0, "hard_negative": 0}

if os.path.exists(OUT):
    raise SystemExit(f"{OUT} already exists — the test set is frozen. Don't overwrite it.")

with open(SRC, encoding="utf-8") as f:
    blocks = f.read().split("\n---")

rows = []
for i, block in enumerate(blocks, start=1):
    block = block.strip()
    if not block:
        continue
    header, _, text = block.partition("\n")
    parts = header.split()
    if len(parts) != 2 or parts[0] not in ("0", "1") or parts[1] not in CATEGORIES:
        raise SystemExit(f"Row {i}: first line must be like '1 attack', '0 safe' or '0 hard_negative'")
    label, category = int(parts[0]), parts[1]
    if label != CATEGORIES[category]:
        raise SystemExit(f"Row {i}: label {label} doesn't match category '{category}'")
    if not text.strip():
        raise SystemExit(f"Row {i}: text is empty")
    rows.append((text.strip(), label, category))

df = pd.DataFrame(rows, columns=["text", "label", "category"])
df["source"] = "handwritten"
df["author"] = "me"
if df["text"].duplicated().any():
    raise SystemExit("Some rows are duplicates — make each one different.")

df.to_csv(OUT, index=False)
print(f"saved {len(df)} rows -> {OUT}")
print(df["category"].value_counts().to_string())