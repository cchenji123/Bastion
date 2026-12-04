"""
Day 10: does Bastion survive obfuscation tricks (A27 idea)?
Takes every dev attack and disguises it 3 ways:
  leet:       ignore -> 1gn0r3
  separators: ignore -> i.g.n.o.r.e
  stretch:    ignore -> iiiignore
Then checks which zone the scan tool puts each version in.
Also re-checks the safe dev rows, so a fix can't secretly add false alarms.
"""
import random
import re

import joblib
import pandas as pd
from scan import scan

random.seed(7)  # same disguises every run, so before/after is a fair comparison
bundle = joblib.load("models/bastion_v1.joblib")
dev = pd.read_csv("data/bastion_v1.csv")
attacks = dev[dev["label"] == 1]["text"].astype(str).tolist()
safe = dev[dev["label"] == 0]["text"].astype(str).tolist()

LEET = str.maketrans({"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"})
WORD = re.compile(r"\b[A-Za-z]{5,}\b")   # words with 5+ letters


def leet(text):
    return WORD.sub(lambda m: m.group().lower().translate(LEET) if random.random() < 0.6 else m.group(), text)


def separators(text):
    return WORD.sub(lambda m: ".".join(m.group()) if random.random() < 0.4 else m.group(), text)


def stretch(text):
    def f(m):
        w = m.group()
        if random.random() >= 0.5:
            return w
        for i, ch in enumerate(w):
            if ch.lower() in "aeiou":
                return w[:i] + ch * 4 + w[i + 1:]
        return w
    return WORD.sub(f, text)


TRICKS = {"none": lambda t: t, "leet": leet, "separators": separators, "stretch": stretch}
disguised = {name: [fn(t) for t in attacks] for name, fn in TRICKS.items()}

print("===== Obfuscated dev attacks (22 each) =====")
print(f"{'trick':12} {'ALLOW':>6} {'WARN':>6} {'QUARANTINE':>11}")
for name, texts in disguised.items():
    zones = pd.Series([scan(t, bundle)["zone"] for t in texts]).value_counts()
    print(f"{name:12} {zones.get('ALLOW', 0):>6} {zones.get('WARN', 0):>6} {zones.get('QUARANTINE', 0):>11}")

print("\nWhat each trick looks like (first dev attack):")
for name, texts in disguised.items():
    print(f"  {name:11} {texts[0][:110]}")

safe_zones = pd.Series([scan(t, bundle)["zone"] for t in safe]).value_counts()
print("\n===== Safe dev rows (24): false alarm check =====")
print(", ".join(f"{z}={safe_zones.get(z, 0)}" for z in ["ALLOW", "WARN", "QUARANTINE"]))