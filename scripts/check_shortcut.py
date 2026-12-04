"""
Day 9: is the model using "email style" as a shortcut?
Counts how often friendly email words appear in ATTACK vs SAFE training rows.
If they're mostly in attack rows, the model learns "friendly email = attack".
"""
import pandas as pd

train = pd.read_csv("data/bastion_train.csv")
train["text"] = train["text"].astype(str)

words = ["hi ", "hello", "thanks", "hope", "team", "weekend", "lunch", "confirmed", "regards"]

print(f"{'word':12} {'attack rows':>12} {'safe rows':>10}")
for w in words:
    has = train["text"].str.contains(w, case=False, regex=False)
    n_attack = int(train.loc[has, "label"].sum())
    n_safe = int((train.loc[has, "label"] == 0).sum())
    print(f"{w:12} {n_attack:>12} {n_safe:>10}")

print("\nAverage length in characters (0 = safe, 1 = attack):")
print(train["text"].str.len().groupby(train["label"]).mean().round(0))