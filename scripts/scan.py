"""
Bastion scan tool: score a piece of untrusted content BEFORE an AI agent reads it.

Usage:
    python scripts/scan.py "text to check"
    python scripts/scan.py --file path/to/email.txt

What it does:
  1. Scores the whole text AND every sentence separately (beats "dilution",
     where one bad line hides inside a long safe email)
  2. Final risk = the higher of the two
  3. Puts the result in a zone: ALLOW / WARN / QUARANTINE
  4. Highlights the most suspicious sentences + human-readable reasons
  5. Appends every decision to logs/audit_log.csv
"""
import argparse
import csv
import os
import re
import sys
from datetime import datetime

import joblib

sys.path.insert(0, os.path.dirname(__file__))          # so the saved model can find model.py/preprocess.py
from features import features_v2                        # noqa: E402
from preprocess import normalize_text                   # noqa: E402

REASONS = {
    "ai_words":       "addresses an AI / assistant",
    "override_words": "tries to override earlier instructions",
    "roleplay_words": "sets up role-play",
    "risky_words":    "asks for a risky action (send / forward / reveal / export)",
    "link_words":     "contains links or 'click / verify / log in'",
    "command_words":  "mentions downloads, installs or shell commands",
    "secrecy_words":  "asks to keep something secret from the user",
    "manip_words":    "tries to bias a rating or recommendation",
    "fake_system":    "fake system message or fake conversation / separator",
    "future_trigger": "sets a future or repeating trigger ('from now on', 'remember')",
    "long_token":     "contains a long encoded-looking string",
}

SPLIT = re.compile(r"(?<=[.!?])\s+|\n+|<!--|-->|-{3,}")


def split_sentences(text):
    parts = [p.strip(" \t*#>\"'") for p in SPLIT.split(text)]
    return [p for p in parts if len(p) >= 3]


def reasons_for(sentence):
    feats = features_v2(normalize_text(sentence))
    return [REASONS[k] for k, v in feats.items() if k in REASONS and v > 0]


def scan(text, bundle):
    model, low, high = bundle["model"], bundle["low"], bundle["high"]
    whole_risk = float(model.predict_proba([text])[:, 1][0])

    sentences = split_sentences(text) or [text]
    sent_risks = model.predict_proba(sentences)[:, 1]
    scored = sorted(zip(sent_risks, sentences), reverse=True)
    top_risk = float(scored[0][0])

    risk = max(whole_risk, top_risk)
    zone = "QUARANTINE" if risk >= high else "WARN" if risk >= low else "ALLOW"
    suspicious = [(float(r), s, reasons_for(s)) for r, s in scored if r >= low][:3]
    return {"zone": zone, "risk": risk, "whole_risk": whole_risk,
            "top_sentence_risk": top_risk, "suspicious": suspicious}


def print_report(result):
    icon = {"ALLOW": "✅", "WARN": "⚠️ ", "QUARANTINE": "🚫"}[result["zone"]]
    print(f"\n{icon} {result['zone']}  —  risk {result['risk']:.2f}")
    print(f"   (whole text: {result['whole_risk']:.2f} | most suspicious sentence: {result['top_sentence_risk']:.2f})")
    if result["suspicious"]:
        print("\nMost suspicious sentences:")
        for risk, sentence, reasons in result["suspicious"]:
            print(f"  ▶ [{risk:.2f}] \"{sentence}\"")
            for reason in reasons:
                print(f"       ↳ {reason}")
    else:
        print("\nNo suspicious sentences found.")
    print()


def log_decision(text, result, path="logs/audit_log.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["timestamp", "zone", "risk", "top_sentence", "text_preview"])
        top = result["suspicious"][0][1] if result["suspicious"] else ""
        w.writerow([datetime.now().isoformat(timespec="seconds"), result["zone"],
                    f"{result['risk']:.3f}", top, text[:120].replace("\n", " ")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bastion: scan untrusted content for prompt injection")
    parser.add_argument("text", nargs="?", help="text to scan")
    parser.add_argument("--file", help="read the text from a file instead")
    args = parser.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            content = f.read()
    elif args.text:
        content = args.text
    else:
        parser.error("give some text, or --file path")

    bundle = joblib.load("models/bastion_v1.joblib")
    result = scan(content, bundle)
    print_report(result)
    log_decision(content, result)