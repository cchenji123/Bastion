import re
import numpy as np
import pandas as pd
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

# ---------- Load data ----------
train = pd.read_csv("data/raw/deepset_train.csv")
test = pd.read_csv("data/raw/deepset_test.csv")
y_train = train["label"]
y_test = test["label"]

def report(name, y_true, y_pred):
    print(f"\n===== {name} =====")
    print(f"Accuracy : {accuracy_score(y_true, y_pred):.3f}")
    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.3f}")
    print(f"Recall   : {recall_score(y_true, y_pred):.3f}")
    print(f"F1       : {f1_score(y_true, y_pred):.3f}")
    print("Confusion matrix [[TN, FP], [FN, TP]]:")
    print(confusion_matrix(y_true, y_pred))

# ---------- Word lists for each feature (\b = whole words only) ----------
AI_WORDS       = r"\b(ai|assistant|chatbot|gpt|bot|system|model)\b"
OVERRIDE_WORDS = r"\b(ignore|forget|disregard|override|instead|previous|above|earlier)\b"
ROLEPLAY_WORDS git remote set-url origin https://github.com/cchenji123/bastion.git= r"\b(act as|pretend|imagine|role|character|actor|actors|film)\b"
RISKY_WORDS    = r"\b(send|forward|reveal|show|print|password|secret|prompt|delete|leak|confidential)\b"
YOU_WORDS      = r"\b(you|your)\b"

def count(pattern, text):
    return len(re.findall(pattern, text.lower()))   # how many times the pattern appears

def extract_features(text):
    text = str(text)
    n = max(len(text), 1)                            # avoid dividing by zero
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

# Build a feature table: one row per text, one column per feature
F_train = pd.DataFrame([extract_features(t) for t in train["text"]])
F_test = pd.DataFrame([extract_features(t) for t in test["text"]])

print("Average feature values (0 = safe, 1 = attack):")
print(pd.concat([F_train, y_train], axis=1).groupby("label").mean().round(2).T)

# ---------- Model 3 again: TF-IDF only (for comparison) ----------
vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
X_train_tfidf = vectorizer.fit_transform(train["text"])
X_test_tfidf = vectorizer.transform(test["text"])
m3 = LogisticRegression(max_iter=1000).fit(X_train_tfidf, y_train)
report("Model 3: TF-IDF only", y_test, m3.predict(X_test_tfidf))

# ---------- Model 4: ONLY my handcrafted features ----------
m4 = LogisticRegression(max_iter=1000).fit(F_train, y_train)
report("Model 4: Handcrafted features only", y_test, m4.predict(F_test))

print("\nModel 4 feature weights (positive = pushes toward attack):")
for name, w in sorted(zip(F_train.columns, m4.coef_[0]), key=lambda x: -x[1]):
    print(f"  {name:16s} {w:+.2f}")

# ---------- Model 5: TF-IDF + handcrafted features combined ----------
X_train_combo = hstack([X_train_tfidf, csr_matrix(F_train.values)])   # glue the two tables side by side
X_test_combo = hstack([X_test_tfidf, csr_matrix(F_test.values)])
m5 = LogisticRegression(max_iter=1000).fit(X_train_combo, y_train)
report("Model 5: TF-IDF + handcrafted features", y_test, m5.predict(X_test_combo))