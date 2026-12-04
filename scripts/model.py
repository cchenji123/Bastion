"""
Bastion v1 model definition (Model F from Day 7), shared by all scripts.
    from model import build_model, load_training_data

The pipeline includes preprocessing, so it can be given RAW text directly.
"""
import pandas as pd
from sklearn.pipeline import make_pipeline, make_union
from sklearn.preprocessing import FunctionTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from preprocess import normalize_text


def normalize_batch(texts):
    return [normalize_text(t) for t in texts]


def build_model():
    return make_pipeline(
        FunctionTransformer(normalize_batch),                       # 1. undo obfuscation
        make_union(                                                 # 2. text -> numbers
            TfidfVectorizer(ngram_range=(1, 2), lowercase=True, min_df=2),
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True, min_df=2),
        ),
        LogisticRegression(max_iter=2000),                          # 3. classifier
    )


def load_training_data():
    deepset = pd.read_csv("data/raw/deepset_train.csv")[["text", "label"]]
    extra = pd.read_csv("data/bastion_train.csv")[["text", "label"]]
    safe_extra = pd.read_csv("data/bastion_safe_extra.csv")[["text", "label"]]   # NEW: 300 normal safe messages
    train = pd.concat([deepset, extra, safe_extra], ignore_index=True)
    return train["text"].astype(str), train["label"]