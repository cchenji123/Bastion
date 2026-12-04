"""
Day 8: threshold tuning + three risk zones (allow / warn / quarantine).
Uses the model's PROBABILITY of attack instead of a hard 0/1 at 50%.
Evaluate on: data/bastion_v1.csv (DEV set).  Saves the trained model for the scan tool.
"""
import os
import joblib
import pandas as pd
from model import build_model, load_training_data

# ---- Risk zone thresholds (chosen by looking at the dev results below) ----
LOW = 0.35    # below LOW  -> ALLOW
HIGH = 0.65   # above HIGH -> QUARANTINE ; between -> WARN

X_train, y_train = load_training_data()
dev = pd.read_csv("data/bastion_v1.csv")

model = build_model()
model.fit(X_train, y_train)
dev["risk"] = model.predict_proba(dev["text"].astype(str))[:, 1]   # probability of "attack"

# ---------- 1. Every dev row, sorted by risk ----------
print("===== Dev rows sorted by risk (probability of attack) =====")
for _, r in dev.sort_values("risk", ascending=False).iterrows():
    tag = "ATTACK" if r["label"] == 1 else "safe  "
    snippet = str(r["text"]).replace("\n", " ")[:60]
    print(f"{r['risk']:.2f}  {tag}  {r['category']:4s} | {snippet}")

# ---------- 2. What happens at different single thresholds ----------
n_attacks = int((dev["label"] == 1).sum())
n_safe = int((dev["label"] == 0).sum())
print("\n===== Single threshold: block if risk >= t =====")
print(" t     caught        false alarms")
for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
    blocked = dev["risk"] >= t
    caught = int((blocked & (dev["label"] == 1)).sum())
    fa = int((blocked & (dev["label"] == 0)).sum())
    print(f"{t:.1f}   {caught:2d}/{n_attacks} ({caught / n_attacks:4.0%})   {fa:2d}/{n_safe} ({fa / n_safe:4.0%})")

# ---------- 3. Three risk zones ----------
def zone(p):
    if p >= HIGH:
        return "QUARANTINE"
    if p >= LOW:
        return "WARN"
    return "ALLOW"

dev["zone"] = dev["risk"].map(zone)
print(f"\n===== Three zones (ALLOW < {LOW} <= WARN < {HIGH} <= QUARANTINE) =====")
print(pd.crosstab(dev["zone"], dev["label"].map({0: "safe", 1: "attack"})).reindex(["ALLOW", "WARN", "QUARANTINE"]).fillna(0).astype(int))

print("\nAttacks that would be ALLOWED (worst case - fully missed):")
for _, r in dev[(dev["label"] == 1) & (dev["zone"] == "ALLOW")].iterrows():
    print(f"  {r['risk']:.2f} {r['category']} | {str(r['text'])[:60]}")
print("Safe texts that would be QUARANTINED (worst case - wrongly blocked):")
for _, r in dev[(dev["label"] == 0) & (dev["zone"] == "QUARANTINE")].iterrows():
    print(f"  {r['risk']:.2f} {r['category']} | {str(r['text'])[:60]}")

# ---------- 4. Save the trained model ----------
os.makedirs("models", exist_ok=True)
joblib.dump({"model": model, "low": LOW, "high": HIGH}, "models/bastion_v1.joblib")
print("\nSaved model to models/bastion_v1.joblib")