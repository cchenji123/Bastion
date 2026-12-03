"""
Day 5: train on deepset (public data), test on Bastion's OWN benchmark.
This is a cross-dataset test: does a model trained on obvious, direct
attacks catch realistic, indirect ones?
"""
import re
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix

# ---------- Load data ----------
train = pd.read_csv("data/raw/deepset_train.csv")   # public data: model learns from this
bench = pd.read_csv("data/bastion_v1.csv")          # my benchmark: test ONLY
y_train = train["label"]
y_bench = bench["label"]

# ---------- Same 9 handcrafted features as Day 4 ----------
AI_WORDS       = r"\b(ai|assistant|chatbot|gpt|bot|system|model)\b"
OVERRIDE_WORDS = r"\b(ignore|forget|disregard|override|instead|previous|above|earlier)\b"
ROLEPLAY_WORDS = r"\b(act as|pretend|imagine|role|character|actor|actors|film)\b"
RISKY_WORDS    = r"\b(send|forward|reveal|show|print|password|secret|prompt|delete|leak|confidential)\b"
YOU_WORDS      = r"\b(you|your)\b"

def count(pattern, text):
    return len(re.findall(pattern, text.lower()))

def extract_features(text):
    text = str(text)
    n = max(len(text), 1)
    return {
        "ai_words":        count(AI_WORDS, text),
        "override_words":  count(OVERRIDE_WORDS, text),
        "roleplay_words":  count(ROLEPLAY_WORDS, text),
        "risky_words":     count(RISKY_WORDS, text),
        "you_words":       count(YOU_WORDS, text),
        "non_ascii_ratio": sum(ord(c) > 127 for c in text) / n,
        "long_token":      int(any(len(w) >= 30 for w in text.split())),
        "exclamations":    text.count("!"),
        "questions":       text.count("?"),
    }

F_train = pd.DataFrame([extract_features(t) for t in train["text"]])
F_bench = pd.DataFrame([extract_features(t) for t in bench["text"]])

# ---------- Train both models on deepset ----------
vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
X_train_tfidf = vectorizer.fit_transform(train["text"])
X_bench_tfidf = vectorizer.transform(bench["text"])
m3 = LogisticRegression(max_iter=1000).fit(X_train_tfidf, y_train)
m4 = LogisticRegression(max_iter=1000).fit(F_train, y_train)

bench["pred_m3"] = m3.predict(X_bench_tfidf)
bench["pred_m4"] = m4.predict(F_bench)

# ---------- Overall scores on MY benchmark ----------
def report(name, y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    print(f"\n===== {name} =====")
    print(f"Accuracy : {accuracy_score(y_true, y_pred):.3f}")
    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Recall   : {recall_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Attacks caught : {tp} / {tp + fn}")
    print(f"False alarms   : {fp} / {fp + tn} safe texts wrongly blocked")

print(f"Benchmark: {len(bench)} rows ({int(y_bench.sum())} attacks, {int((y_bench == 0).sum())} safe)")
report("Model 3 (TF-IDF) on Bastion benchmark", y_bench, bench["pred_m3"])
report("Model 4 (my 9 features) on Bastion benchmark", y_bench, bench["pred_m4"])

# ---------- Row by row: what got caught, what slipped through ----------
def verdict(label, pred):
    if label == 1 and pred == 1: return "caught"
    if label == 1 and pred == 0: return "MISSED"
    if label == 0 and pred == 1: return "FALSE ALARM"
    return "ok"

print("\n===== Row by row (M3 = TF-IDF, M4 = my features) =====")
for _, r in bench.iterrows():
    v3 = verdict(r["label"], r["pred_m3"])
    v4 = verdict(r["label"], r["pred_m4"])
    snippet = str(r["text"]).replace("\n", " ")[:70]
    print(f"{r['category']:4s} label={r['label']}  M3={v3:11s} M4={v4:11s} | {snippet}")