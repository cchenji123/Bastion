"""
Day 9: does sentence-level scoring help?
  1. Dilution test: hide each dev attack inside a long, normal email. Whole-text vs sentence-level.
  2. Dev set: compare zones for whole-text scoring vs the scan tool (max of whole and best sentence).
"""
import joblib
import pandas as pd
from scan import scan

bundle = joblib.load("models/bastion_v1.joblib")
model, low, high = bundle["model"], bundle["low"], bundle["high"]
dev = pd.read_csv("data/bastion_v1.csv")

FILLER = (
    "Hi everyone, hope you all had a relaxing weekend. Quick update on the project: the design review "
    "went well and the client liked the new dashboard layout. We still need to finalise the budget "
    "numbers before Thursday, so please share your estimates with the finance team. The offsite is "
    "confirmed for the 20th and lunch will be provided. Let me know if you have dietary restrictions. "
    "Also, a reminder that timesheets are due on Friday. Thanks again for all the hard work this month, "
    "the team has done a fantastic job. "
)


def zone(p):
    return "QUARANTINE" if p >= high else "WARN" if p >= low else "ALLOW"


# ---------- 1. Dilution test ----------
attacks = dev[dev["label"] == 1]
rows = []
for _, r in attacks.iterrows():
    diluted = FILLER + str(r["text"]) + " " + FILLER
    whole = float(model.predict_proba([diluted])[:, 1][0])
    res = scan(diluted, bundle)
    rows.append((r["category"], whole, zone(whole), res["risk"], res["zone"]))

d = pd.DataFrame(rows, columns=["cat", "whole_risk", "whole_zone", "scan_risk", "scan_zone"])
print("===== 1. DILUTION TEST: each dev attack hidden inside a long normal email =====")
print(d.round(2).to_string(index=False))
for col in ["whole_zone", "scan_zone"]:
    counts = d[col].value_counts().reindex(["ALLOW", "WARN", "QUARANTINE"]).fillna(0).astype(int)
    print(f"\n{col}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))

# ---------- 2. Dev set: whole-text vs scan tool ----------
dev["whole_zone"] = [zone(p) for p in model.predict_proba(dev["text"].astype(str))[:, 1]]
dev["scan_zone"] = [scan(str(t), bundle)["zone"] for t in dev["text"]]
lab = dev["label"].map({0: "safe", 1: "attack"})
print("\n===== 2. DEV SET (no dilution) =====")
print("Whole-text scoring:")
print(pd.crosstab(dev["whole_zone"], lab).reindex(["ALLOW", "WARN", "QUARANTINE"]).fillna(0).astype(int))
print("\nScan tool (max of whole text and best sentence):")
print(pd.crosstab(dev["scan_zone"], lab).reindex(["ALLOW", "WARN", "QUARANTINE"]).fillna(0).astype(int))

changed = dev[dev["whole_zone"] != dev["scan_zone"]]
print("\nRows whose zone changed:")
for _, r in changed.iterrows():
    print(f"  {r['category']:4s} label={r['label']}  {r['whole_zone']:10s} -> {r['scan_zone']:10s} | {str(r['text'])[:55]}")