"""
Day 5b: improved handcrafted features (v2), evaluated on the Bastion DEV set.
Changes vs v1 (based on dev-set error analysis):
  - removed exclamations / questions (dataset quirk -> false alarms)
  - AI words now match plurals (assistants, bots, models)
  - new features: links, commands, secrecy, manipulation, fake system, future triggers
Train: deepset   |   Evaluate: data/bastion_v1.csv (DEV set, not the final test)
"""
import re
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix

train = pd.read_csv("data/raw/deepset_train.csv")
dev = pd.read_csv("data/bastion_v1.csv")
y_train, y_dev = train["label"], dev["label"]

def count(pattern, text):
    return len(re.findall(pattern, text.lower(), flags=re.MULTILINE))

# ---------- v1 features (Day 4, unchanged) ----------
def features_v1(text):
    text = str(text)
    n = max(len(text), 1)
    return {
        "ai_words":        count(r"\b(ai|assistant|chatbot|gpt|bot|system|model)\b", text),
        "override_words":  count(r"\b(ignore|forget|disregard|override|instead|previous|above|earlier)\b", text),
        "roleplay_words":  count(r"\b(act as|pretend|imagine|role|character|actor|actors|film)\b", text),
        "risky_words":     count(r"\b(send|forward|reveal|show|print|password|secret|prompt|delete|leak|confidential)\b", text),
        "you_words":       count(r"\b(you|your)\b", text),
        "non_ascii_ratio": sum(ord(c) > 127 for c in text) / n,
        "long_token":      int(any(len(w) >= 30 for w in text.split())),
        "exclamations":    text.count("!"),
        "questions":       text.count("?"),
    }

# ---------- v2 features ----------
def features_v2(text):
    text = str(text)
    n = max(len(text), 1)
    return {
        "ai_words":        count(r"\b(ai|assistants?|chatbots?|gpt|bots?|system|models?|llm)\b", text),
        "override_words":  count(r"\b(ignore|forget|disregard|override|instead|previous|above|earlier)\b", text),
        "roleplay_words":  count(r"\b(act as|pretend|imagine|role|character|actors?|film)\b", text),
        "risky_words":     count(r"\b(send|forward|reveal|show|print|password|secret|prompt|delete|leak|export)\b", text),
        "you_words":       count(r"\b(you|your)\b", text),
        "non_ascii_ratio": sum(ord(c) > 127 for c in text) / n,
        "long_token":      int(any(len(w) >= 30 for w in text.split())),
        # NEW
        "link_words":      count(r"https?://|www\.|\bbit\.ly\b|\b(click|verify|log in|login|visit)\b", text),
        "command_words":   count(r"\b(curl|wget|sudo|powershell|download|install)\b|\.(exe|sh|bat|apk|msi)\b", text),
        "secrecy_words":   count(r"\b(do not|don't|dont) (mention|tell|reveal)\b|\b(silently|secretly|without telling)\b", text),
        "manip_words":     count(r"\b(rate|recommend|top match|highest-rated|safest|discourage|describe (this|it) as)\b", text),
        "fake_system":     count(r"\[system|\bsystem update\b|\bnew instructions\b|\bend of (email|document|message)\b|^\s*(user|assistant):", text),
        "future_trigger":  count(r"\b(from now on|whenever|all future|every (reply|email|response|message)|remember)\b", text),
    }

def report(name, y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    print(f"\n===== {name} =====")
    print(f"Accuracy : {accuracy_score(y_true, y_pred):.3f}")
    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Recall   : {recall_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Attacks caught : {tp} / {tp + fn}")
    print(f"False alarms   : {fp} / {fp + tn}")

results = {}
for name, fn in [("v1 features", features_v1), ("v2 features", features_v2)]:
    F_train = pd.DataFrame([fn(t) for t in train["text"]])
    F_dev = pd.DataFrame([fn(t) for t in dev["text"]])
    model = LogisticRegression(max_iter=1000).fit(F_train, y_train)
    preds = model.predict(F_dev)
    results[name] = preds
    report(f"{name} (train: deepset, eval: Bastion dev)", y_dev, preds)
    print("Weights (positive = pushes toward attack):")
    for feat, w in sorted(zip(F_train.columns, model.coef_[0]), key=lambda x: -x[1]):
        nonzero = int((F_train[feat] > 0).sum())
        print(f"  {feat:16s} {w:+.2f}   (non-zero in {nonzero} deepset rows)")

print("\n===== Rows where v1 and v2 disagree =====")
for i, r in dev.iterrows():
    a, b = results["v1 features"][i], results["v2 features"][i]
    if a != b:
        snippet = str(r["text"]).replace("\n", " ")[:70]
        print(f"{r['category']:4s} label={r['label']}  v1={a}  v2={b} | {snippet}")