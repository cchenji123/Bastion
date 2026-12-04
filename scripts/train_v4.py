"""
Day 7: preprocessing (anti-obfuscation) + character n-grams.
Train: deepset + bastion_train   |   Evaluate: data/bastion_v1.csv (DEV set)
Also reports 5-fold cross-validation on the TRAINING data, so we don't judge only on dev.
"""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.pipeline import make_pipeline, make_union
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from preprocess import normalize_text

deepset = pd.read_csv("data/raw/deepset_train.csv")[["text", "label"]]
extra = pd.read_csv("data/bastion_train.csv")
dev = pd.read_csv("data/bastion_v1.csv")
train = pd.concat([deepset, extra], ignore_index=True)

raw_train, raw_dev = train["text"].astype(str), dev["text"].astype(str)
clean_train = raw_train.map(normalize_text)
clean_dev = raw_dev.map(normalize_text)
y_train, y_dev = train["label"], dev["label"]


def word_tfidf():
    return TfidfVectorizer(ngram_range=(1, 2), lowercase=True, min_df=2)


def word_char_tfidf():
    return make_union(
        TfidfVectorizer(ngram_range=(1, 2), lowercase=True, min_df=2),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True, min_df=2),
    )


MODELS = {
    "C: word TF-IDF + LogReg (Day 6 best, raw text)": (word_tfidf, lambda: LogisticRegression(max_iter=2000), False),
    "E: word TF-IDF + LogReg + preprocessing":       (word_tfidf, lambda: LogisticRegression(max_iter=2000), True),
    "F: word+char TF-IDF + LogReg + preprocessing":  (word_char_tfidf, lambda: LogisticRegression(max_iter=2000), True),
    "G: word+char TF-IDF + LinearSVM + preprocessing": (word_char_tfidf, lambda: LinearSVC(), True),
}

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
all_preds = {}

for name, (make_vec, make_clf, use_clean) in MODELS.items():
    Xtr = clean_train if use_clean else raw_train
    Xdv = clean_dev if use_clean else raw_dev
    pipe = make_pipeline(make_vec(), make_clf())

    cv_f1 = cross_val_score(pipe, Xtr, y_train, cv=cv, scoring="f1").mean()   # judged on TRAIN folds
    pipe.fit(Xtr, y_train)
    preds = pipe.predict(Xdv)
    all_preds[name] = preds

    tn, fp, fn, tp = confusion_matrix(y_dev, preds, labels=[0, 1]).ravel()
    print(f"\n===== {name} =====")
    print(f"5-fold CV F1 on training data: {cv_f1:.3f}")
    print(f"Dev accuracy : {accuracy_score(y_dev, preds):.3f}")
    print(f"Dev precision: {precision_score(y_dev, preds, zero_division=0):.3f}")
    print(f"Dev recall   : {recall_score(y_dev, preds, zero_division=0):.3f}")
    print(f"Dev F1       : {f1_score(y_dev, preds, zero_division=0):.3f}")
    print(f"Attacks caught : {tp} / {tp + fn}   |   False alarms: {fp} / {fp + tn}")

print("\n===== Dev mistakes per model =====")
for name, preds in all_preds.items():
    print(f"\n-- {name.split(':')[0]} --")
    for i, r in dev.iterrows():
        if preds[i] != r["label"]:
            kind = "MISSED" if r["label"] == 1 else "FALSE ALARM"
            print(f"  {r['category']:4s} {kind:11s} | {str(r['text']).replace(chr(10), ' ')[:65]}")