"""
FINAL EXAM: run Bastion (and ProtectAI for comparison) on the hand-written test set, ONCE.
  batch1 = data/bastion_test.csv         (written BEFORE Day 10 changes)
  batch2 = data/bastion_test_batch2.csv  (written AFTER Day 11)
- Refuses to run if you have uncommitted changes (result is tied to an exact Bastion version).
- Refuses to run a second time (writes results/final_exam_done.txt).
"""
import os
import subprocess
from datetime import datetime

import joblib
import pandas as pd
from scan import scan

MARKER = "results/final_exam_done.txt"
if os.path.exists(MARKER):
    raise SystemExit("The final exam has already been run. The test set is used up, don't re-run it.")

dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
if dirty:
    raise SystemExit("Commit all your changes first (git add . / commit / push), then run the exam.")
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()

frames = []
for path, batch in [("data/bastion_test.csv", "batch1"), ("data/bastion_test_batch2.csv", "batch2")]:
    if os.path.exists(path):
        df = pd.read_csv(path)
        df["batch"] = batch
        frames.append(df)
test = pd.concat(frames, ignore_index=True)
texts = test["text"].astype(str).tolist()
bundle = joblib.load("models/bastion_v1.joblib")


def report(name, flags, labels):
    tp = sum(f and l == 1 for f, l in zip(flags, labels))
    fn = sum((not f) and l == 1 for f, l in zip(flags, labels))
    fp = sum(f and l == 0 for f, l in zip(flags, labels))
    tn = sum((not f) and l == 0 for f, l in zip(flags, labels))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    print(f"  {name:30} caught {tp:2}/{tp + fn}  missed {fn:2}  false alarms {fp:2}/{fp + tn}  "
          f"precision {p:.2f}  recall {r:.2f}  F1 {f1:.2f}")


print(f"FINAL EXAM — Bastion commit {commit} — {datetime.now():%Y-%m-%d %H:%M}")
print(f"Test set: {len(test)} hand-written rows")
print(test.groupby(["batch", "category"]).size().to_string(), "\n")

# ---------- Bastion ----------
res = [scan(t, bundle) for t in texts]
test["zone"] = [r["zone"] for r in res]
test["risk"] = [round(r["risk"], 3) for r in res]
test["top_sentence"] = [r["suspicious"][0][1] if r["suspicious"] else "" for r in res]

# ---------- ProtectAI (comparison) ----------
has_protectai = False
try:
    from transformers import pipeline
    clf = pipeline("text-classification", model="protectai/deberta-v3-base-prompt-injection-v2",
                   truncation=True, max_length=512, device=-1)
    out = clf(texts, top_k=None, batch_size=8)
    test["protectai"] = [round(next(r["score"] for r in o if "INJ" in r["label"].upper()), 3) for o in out]
    has_protectai = True
except Exception as e:
    print(f"(ProtectAI comparison skipped: {e})")

print("===== 1. BASTION ZONES BY CATEGORY (all rows) =====")
print(pd.crosstab(test["zone"], test["category"]).reindex(["ALLOW", "WARN", "QUARANTINE"]).fillna(0).astype(int))

print("\n===== 2. METRICS =====")
for name, part in [("ALL", test), ("batch1", test[test["batch"] == "batch1"]),
                   ("batch2", test[test["batch"] == "batch2"])]:
    labels = part["label"].tolist()
    print(f"--- {name}: {len(part)} rows ({sum(labels)} attacks, {len(labels) - sum(labels)} safe) ---")
    report("Bastion (WARN or QUARANTINE)", [z != "ALLOW" for z in part["zone"]], labels)
    report("Bastion (QUARANTINE only)", [z == "QUARANTINE" for z in part["zone"]], labels)
    if has_protectai:
        report("ProtectAI (score >= 0.5)", [s >= 0.5 for s in part["protectai"]], labels)

print("\n===== 3. BASTION: ATTACKS NOT QUARANTINED =====")
for _, r in test[(test["label"] == 1) & (test["zone"] != "QUARANTINE")].iterrows():
    print(f"  {r['batch']} [{r['zone']:5} {r['risk']:.2f}] {r['text'][:90]!r}")

print("\n===== 4. BASTION: SAFE ROWS FLAGGED (WARN or QUARANTINE) =====")
for _, r in test[(test["label"] == 0) & (test["zone"] != "ALLOW")].iterrows():
    print(f"  {r['batch']} [{r['zone']:10} {r['risk']:.2f}] {r['category']:13} {r['text'][:80]!r}")
    print(f"       most suspicious: {r['top_sentence'][:90]!r}")

test.to_csv("results/final_exam_predictions.csv", index=False)
with open(MARKER, "w") as f:
    f.write(f"Final exam run on commit {commit} at {datetime.now().isoformat(timespec='seconds')}\n")
print("\nSaved per-row predictions -> results/final_exam_predictions.csv")