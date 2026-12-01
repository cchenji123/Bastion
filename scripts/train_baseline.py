import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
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

# ---------- Model 1: Always predict "safe" ----------
dummy = DummyClassifier(strategy="most_frequent")
dummy.fit(train[["text"]], y_train)
report("Model 1: Always 'safe'", y_test, dummy.predict(test[["text"]]))

# ---------- Model 2: Length only ----------
X_train_len = train["text"].str.len().values.reshape(-1, 1)
X_test_len = test["text"].str.len().values.reshape(-1, 1)
len_model = LogisticRegression()
len_model.fit(X_train_len, y_train)
report("Model 2: Length only", y_test, len_model.predict(X_test_len))

# ---------- Model 3: TF-IDF + Logistic Regression ----------
vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
X_train_tfidf = vectorizer.fit_transform(train["text"])   # learn vocabulary from TRAIN only
X_test_tfidf = vectorizer.transform(test["text"])         # reuse it on test

model = LogisticRegression(max_iter=1000)
model.fit(X_train_tfidf, y_train)
preds = model.predict(X_test_tfidf)
report("Model 3: TF-IDF + Logistic Regression", y_test, preds)

# ---------- Look at the mistakes ----------
test["pred"] = preds
mistakes = test[test["label"] != test["pred"]]
print(f"\n===== Mistakes: {len(mistakes)} out of {len(test)} =====")
pd.set_option("display.max_colwidth", 150)
print(mistakes[["text", "label", "pred"]].head(10).to_string())

# ---------- Which words does the model think mean "attack"? ----------
words = vectorizer.get_feature_names_out()
coefs = model.coef_[0]
top = sorted(zip(coefs, words), reverse=True)[:15]
print("\n===== Top 15 'attack' words =====")
for c, w in top:
    print(f"{w:25s} {c:.2f}")