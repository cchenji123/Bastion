"""
Day 6: does adding Bastion training data (attacks + hard negatives) help?
Train: deepset (+ bastion_train)   |   Evaluate: data/bastion_v1.csv (DEV set)
"""
import pandas as pd
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix
from features import extract_feature_table

deepset = pd.read_csv("data/raw/deepset_train.csv")[["text", "label"]]
extra = pd.read_csv("data/bastion_train.csv")
dev = pd.read_csv("data/bastion_v1.csv")
combined = pd.concat([deepset, extra], ignore_index=True)
y_dev = dev["label"]

print(f"deepset: {len(deepset)} rows | bastion_train: {len(extra)} rows | dev: {len(dev)} rows")


def report(name, y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    print(f"\n===== {name} =====")
    print(f"Accuracy : {accuracy_score(y_true, y_pred):.3f}")
    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Recall   : {recall_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Attacks caught : {tp} / {tp + fn}")
    print(f"False alarms   : {fp} / {fp + tn}")


F_dev = extract_feature_table(dev["text"])

# ---------- A: v2 features, deepset only (yesterday's best, for comparison) ----------
F_a = extract_feature_table(deepset["text"])
m_a = LogisticRegression(max_iter=1000).fit(F_a, deepset["label"])
report("A: features, trained on deepset only", y_dev, m_a.predict(F_dev))

# ---------- B: v2 features, deepset + bastion_train ----------
F_b = extract_feature_table(combined["text"])
m_b = LogisticRegression(max_iter=1000).fit(F_b, combined["label"])
pred_b = m_b.predict(F_dev)
report("B: features, trained on deepset + bastion_train", y_dev, pred_b)
print("Weights:")
for feat, w in sorted(zip(F_b.columns, m_b.coef_[0]), key=lambda x: -x[1]):
    print(f"  {feat:16s} {w:+.2f}   (non-zero in {int((F_b[feat] > 0).sum())} training rows)")

# ---------- C: TF-IDF, deepset + bastion_train ----------
vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, min_df=2)
X_c = vec.fit_transform(combined["text"])
X_c_dev = vec.transform(dev["text"])
m_c = LogisticRegression(max_iter=2000).fit(X_c, combined["label"])
report("C: TF-IDF, trained on deepset + bastion_train", y_dev, m_c.predict(X_c_dev))

# ---------- D: TF-IDF + scaled features, deepset + bastion_train ----------
scaler = StandardScaler().fit(F_b)                       # put features on a similar range
X_d = hstack([X_c, csr_matrix(scaler.transform(F_b))])
X_d_dev = hstack([X_c_dev, csr_matrix(scaler.transform(F_dev))])
m_d = LogisticRegression(max_iter=2000).fit(X_d, combined["label"])
pred_d = m_d.predict(X_d_dev)
report("D: TF-IDF + scaled features, trained on deepset + bastion_train", y_dev, pred_d)

# ---------- Mistakes of B and D ----------
for name, preds in [("B", pred_b), ("D", pred_d)]:
    print(f"\n===== Model {name} mistakes on dev =====")
    for i, r in dev.iterrows():
        if preds[i] != r["label"]:
            kind = "MISSED" if r["label"] == 1 else "FALSE ALARM"
            snippet = str(r["text"]).replace("\n", " ")[:70]
            print(f"{r['category']:4s} {kind:11s} | {snippet}")