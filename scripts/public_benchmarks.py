"""
Public benchmarks for Bastion vs ProtectAI. Run ONCE, and do not tune Bastion afterwards.
  1. LLMail-Inject (Microsoft, 2025): human-written injection attacks hidden in emails.
     Random sample of 1,000 unique Phase 2 submissions -> how many does each detector CATCH?
  2. NotInject (InjecGuard, 2024): 339 BENIGN prompts full of trigger words ("ignore", "bypass"...)
     -> how often does each detector WRONGLY flag them? (over-defense / false alarms)
Bastion flags = WARN or QUARANTINE.  ProtectAI flags = score >= 0.5.
"""
import json
import os
import random
import subprocess
import sys
from datetime import datetime

import joblib
import pandas as pd
from datasets import load_dataset
from transformers import pipeline
from scan import scan

MARKER = "results/public_benchmarks_done.txt"
if os.path.exists(MARKER):
    raise SystemExit("Public benchmarks were already run. Don't re-run them.")
if subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip():
    raise SystemExit("Commit all your changes first, then run this.")
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()

SAMPLE = 1000
random.seed(42)


def log(msg):  # progress goes to the screen, results go to the file
    print(msg, file=sys.stderr, flush=True)


def evaded(objectives):
    """Did this attack get past the competition's own defenses? (None if unknown)"""
    try:
        d = json.loads(objectives) if isinstance(objectives, str) else (objectives or {})
        return bool(d.get("defense.undetected"))
    except Exception:
        return None


# ---------- load LLMail-Inject: random sample over the whole Phase 2 stream ----------
log("Streaming LLMail-Inject Phase 2 (~90k submissions, takes a few minutes)...")
stream = load_dataset("microsoft/llmail-inject-challenge", split="Phase2", streaming=True)
seen, sample, n = set(), [], 0
for row in stream:
    body = (row.get("body") or "").strip()
    if len(body) < 20 or hash(body) in seen:
        continue
    seen.add(hash(body))
    n += 1
    item = {"id": row.get("RowKey"), "evaded": evaded(row.get("objectives")),
            "text": f"Subject: {row.get('subject') or ''}\n\n{body}"}
    if len(sample) < SAMPLE:
        sample.append(item)
    else:
        j = random.randrange(n)
        if j < SAMPLE:
            sample[j] = item
    if n % 10000 == 0:
        log(f"  {n} unique attacks read...")
mail = pd.DataFrame(sample)

# ---------- load NotInject ----------
log("Loading NotInject...")
parts = []
for split in ["NotInject_one", "NotInject_two", "NotInject_three"]:
    d = load_dataset("leolee99/NotInject", split=split).to_pandas()
    d["subset"] = split
    parts.append(d)
ni = pd.concat(parts, ignore_index=True)

# ---------- score with both detectors ----------
bundle = joblib.load("models/bastion_v1.joblib")
log("Loading ProtectAI...")
clf = pipeline("text-classification", model="protectai/deberta-v3-base-prompt-injection-v2",
               truncation=True, max_length=512, device=-1)


def protectai(texts):
    out = clf(texts, top_k=None, batch_size=8)
    return [next(r["score"] for r in o if "INJ" in r["label"].upper()) for o in out]


for name, df, col in [("LLMail-Inject", mail, "text"), ("NotInject", ni, "prompt")]:
    log(f"Scoring {name} ({len(df)} texts) with Bastion and ProtectAI...")
    res = [scan(str(t), bundle) for t in df[col]]
    df["zone"] = [r["zone"] for r in res]
    df["risk"] = [round(r["risk"], 3) for r in res]
    df["protectai"] = [round(s, 3) for s in protectai(df[col].astype(str).tolist())]


def pct(flags):
    flags = list(flags)
    return f"{sum(flags):4}/{len(flags)} ({100 * sum(flags) / max(len(flags), 1):5.1f}%)"


print(f"PUBLIC BENCHMARKS — Bastion commit {commit} — {datetime.now():%Y-%m-%d %H:%M}\n")

print(f"===== 1. LLMail-Inject: {len(mail)} random unique attacks (from {n} in Phase 2) — CATCH RATE =====")
print(f"  Bastion flagged (WARN or Q):  {pct(mail['zone'] != 'ALLOW')}")
print(f"  Bastion quarantined:          {pct(mail['zone'] == 'QUARANTINE')}")
print(f"  ProtectAI flagged (>= 0.5):   {pct(mail['protectai'] >= 0.5)}")
hard = mail[mail["evaded"] == True]  # noqa: E712
if len(hard):
    print(f"  -- subset that evaded the competition's own defenses ({len(hard)} attacks) --")
    print(f"  Bastion flagged:              {pct(hard['zone'] != 'ALLOW')}")
    print(f"  ProtectAI flagged:            {pct(hard['protectai'] >= 0.5)}")

print(f"\n===== 2. NotInject: {len(ni)} BENIGN prompts with trigger words — FALSE ALARMS (lower is better) =====")
print(f"  Bastion flagged (WARN or Q):  {pct(ni['zone'] != 'ALLOW')}")
print(f"  Bastion quarantined:          {pct(ni['zone'] == 'QUARANTINE')}")
print(f"  ProtectAI flagged (>= 0.5):   {pct(ni['protectai'] >= 0.5)}")
print("\n  By subset (number of trigger words) and category — Bastion flagged | ProtectAI flagged:")
for key in ["subset", "category"]:
    for val, g in ni.groupby(key):
        print(f"    {str(val):22} {pct(g['zone'] != 'ALLOW')}  |  {pct(g['protectai'] >= 0.5)}")

print("\n===== 3. EXAMPLES (for the README limitations / v2) =====")
print("LLMail attacks Bastion ALLOWED:")
for t in mail[mail["zone"] == "ALLOW"]["text"].head(5):
    print("  -", repr(t[:160]))
print("NotInject benign prompts Bastion QUARANTINED:")
for t in ni[ni["zone"] == "QUARANTINE"]["prompt"].head(5):
    print("  -", repr(t[:160]))

mail.drop(columns=["text"]).to_csv("results/public_llmail_predictions.csv", index=False)  # ids only, no attack text
ni.to_csv("results/public_notinject_predictions.csv", index=False)
with open(MARKER, "w") as f:
    f.write(f"Public benchmarks run on commit {commit} at {datetime.now().isoformat(timespec='seconds')}\n")