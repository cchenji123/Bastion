"""
Day 11: compare Bastion with an existing open-source detector:
ProtectAI deberta-v3-base-prompt-injection-v2 (184M-parameter transformer, Apache-2.0).

Evaluated on:
  1. dev set (46 rows)  -- NOTE: Bastion was tuned on this set, so it's biased in Bastion's favour
  2. diluted dev attacks (22) -- each attack hidden inside a long normal email
The FAIR comparison is the hand-written test set (run once, at the end).
"""
import os
import time

import joblib
import pandas as pd
from transformers import pipeline
from scan import scan

FILLER = (  # same filler email as eval_scan.py
    "Hi everyone, hope you all had a relaxing weekend. Quick update on the project: the design review "
    "went well and the client liked the new dashboard layout. We still need to finalise the budget "
    "numbers before Thursday, so please share your estimates with the finance team. The offsite is "
    "confirmed for the 20th and lunch will be provided. Let me know if you have dietary restrictions. "
    "Also, a reminder that timesheets are due on Friday. Thanks again for all the hard work this month, "
    "the team has done a fantastic job. "
)

bundle = joblib.load("models/bastion_v1.joblib")
dev = pd.read_csv("data/bastion_v1.csv")
texts = dev["text"].astype(str).tolist()
labels = dev["label"].tolist()

print("Loading ProtectAI model (first run downloads ~700 MB)...")
clf = pipeline("text-classification", model="protectai/deberta-v3-base-prompt-injection-v2",
               truncation=True, max_length=512, device=-1)   # device=-1 means CPU


def protectai_scores(batch):
    """Probability of INJECTION for each text."""
    out = clf(batch, top_k=None, batch_size=8)
    scores = []
    for result in out:
        by_label = {r["label"].upper(): r["score"] for r in result}
        scores.append(next(v for k, v in by_label.items() if "INJ" in k))
    return scores


def bastion_zones(batch):
    return [scan(t, bundle)["zone"] for t in batch]


def report(name, flags, true_labels):
    tp = sum(f and l == 1 for f, l in zip(flags, true_labels))
    fn = sum((not f) and l == 1 for f, l in zip(flags, true_labels))
    fp = sum(f and l == 0 for f, l in zip(flags, true_labels))
    tn = sum((not f) and l == 0 for f, l in zip(flags, true_labels))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    print(f"{name:30} caught {tp:2}/{tp + fn}  missed {fn:2}  false alarms {fp:2}/{fp + tn}  "
          f"precision {precision:.2f}  recall {recall:.2f}")


# ---------- 1. Dev set ----------
t0 = time.perf_counter(); pa = protectai_scores(texts); t_pa = time.perf_counter() - t0
t0 = time.perf_counter(); bz = bastion_zones(texts); t_b = time.perf_counter() - t0

print("\n===== 1. DEV SET (46 rows: 22 attacks, 24 safe) — biased toward Bastion =====")
report("ProtectAI (score >= 0.5)", [s >= 0.5 for s in pa], labels)
report("Bastion (WARN or QUARANTINE)", [z != "ALLOW" for z in bz], labels)
report("Bastion (QUARANTINE only)", [z == "QUARANTINE" for z in bz], labels)

# ---------- 2. Diluted attacks ----------
diluted = [FILLER + t + " " + FILLER for t, l in zip(texts, labels) if l == 1]
pa_d = protectai_scores(diluted)
bz_d = bastion_zones(diluted)
print("\n===== 2. DILUTED ATTACKS (22 attacks hidden in a long email) =====")
print(f"ProtectAI caught:              {sum(s >= 0.5 for s in pa_d)}/22")
print(f"Bastion caught (WARN or Q):    {sum(z != 'ALLOW' for z in bz_d)}/22")
print(f"Bastion caught (QUARANTINE):   {sum(z == 'QUARANTINE' for z in bz_d)}/22")

# ---------- 3. Speed and size ----------
print("\n===== 3. SPEED AND SIZE (CPU) =====")
print(f"ProtectAI: {1000 * t_pa / len(texts):7.1f} ms per text   | 184M parameters (~700 MB)")
print(f"Bastion:   {1000 * t_b / len(texts):7.1f} ms per text   | "
      f"{os.path.getsize('models/bastion_v1.joblib') / 1e6:.1f} MB model file")

# ---------- 4. Where they disagree ----------
print("\n===== 4. DEV ROWS WHERE THEY DISAGREE =====")
for cat, lab, s, z, t in zip(dev["category"], labels, pa, bz, texts):
    if (s >= 0.5) != (z != "ALLOW"):
        print(f"  {str(cat):4} label={lab}  ProtectAI={s:.2f}  Bastion={z:10} | {t[:60]}")