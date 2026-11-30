
from datasets import load_dataset
import pandas as pd
import os

# 1. Download the dataset from Hugging Face
ds = load_dataset("deepset/prompt-injections")
train = ds["train"].to_pandas()
test = ds["test"].to_pandas()

# 2. Basic info
print("Train size:", len(train))
print("Test size:", len(test))
print("\nColumns:", list(train.columns))

# 3. How many attacks (1) vs safe (0)?
print("\nLabel counts (train):")
print(train["label"].value_counts())

# 4. Average text length for each label
train["length"] = train["text"].str.len()
print("\nAverage length by label:")
print(train.groupby("label")["length"].mean())

# 5. Show 5 examples of each label
pd.set_option("display.max_colwidth", 200)
print("\n--- 5 SAFE examples (label 0) ---")
print(train[train["label"] == 0]["text"].head(5).to_string())
print("\n--- 5 INJECTION examples (label 1) ---")
print(train[train["label"] == 1]["text"].head(5).to_string())

# 6. Save a copy locally
os.makedirs("data/raw", exist_ok=True)
train.to_csv("data/raw/deepset_train.csv", index=False)
test.to_csv("data/raw/deepset_test.csv", index=False)
print("\nSaved to data/raw/")