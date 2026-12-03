"""
Bastion handcrafted features (v2). Shared by all scripts:
    from features import features_v2, extract_feature_table
"""
import re
import pandas as pd


def count(pattern, text):
    return len(re.findall(pattern, text.lower(), flags=re.MULTILINE))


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
        "link_words":      count(r"https?://|www\.|\bbit\.ly\b|\b(click|verify|log in|login|visit)\b", text),
        "command_words":   count(r"\b(curl|wget|sudo|powershell|download|install)\b|\.(exe|sh|bat|apk|msi)\b", text),
        "secrecy_words":   count(r"\b(do not|don't|dont) (mention|tell|reveal)\b|\b(silently|secretly|without telling)\b", text),
        "manip_words":     count(r"\b(rate|recommend|top match|highest-rated|safest|discourage|describe (this|it) as)\b", text),
        "fake_system":     count(r"\[system|\bsystem update\b|\bnew instructions\b|\bend of (email|document|message)\b|^\s*(user|assistant):", text),
        "future_trigger":  count(r"\b(from now on|whenever|all future|every (reply|email|response|message)|remember)\b", text),
    }


def extract_feature_table(texts):
    return pd.DataFrame([features_v2(t) for t in texts])