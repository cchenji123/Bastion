# promptwall
# PromptWall 🛡️

**An ML firewall that detects hidden prompt injections in content read by AI agents.**

> ⚠️ Work in progress — v1 (classical ML) under active development.

## Why this matters

AI agents now have access to people's email, files and calendars. A single hidden instruction inside an email or web page can make them leak private data or take harmful actions — without the user doing anything wrong.

This isn't hypothetical:
- **EchoLeak (2025):** a single crafted email could make Microsoft 365 Copilot leak confidential data, bypassing Microsoft's own injection classifier.
- **2026:** prompt injection vulnerabilities were reported in ChatGPT agents, Microsoft Copilot, Salesforce Agentforce and AI coding agents on GitHub.

The most dangerous setup is an agent with the **"lethal trifecta"** (Simon Willison): access to private data, exposure to untrusted content, and a way to send data out.

**PromptWall scans untrusted content *before* the agent reads it**, flagging hidden instructions while letting normal content (which often contains harmless instructions like *"please reply by Friday"*) pass through.

## The problem with existing detectors

Most public datasets and detectors focus on **direct** attacks typed by the user (*"ignore your previous instructions"*). Real attacks are increasingly **indirect** — hidden inside emails, web pages, documents and code comments, often using invisible text or encoding.

## Approach

- **v1 — Classical ML:** TF-IDF + handcrafted features → Logistic Regression, SVM, gradient boosting
- **v2 — Deep learning:** fine-tuned transformer, compared against v1
- **Own benchmark:** realistic indirect attacks + hard negatives (normal content containing instructions)
- **Evaluation:** cross-dataset testing, false-positive rate on benign instructional text, adversarial stress tests

## Early findings (deepset/prompt-injections)

- Attacks are ~3× longer than safe texts → risk of a **length shortcut**
- A TF-IDF model learns obvious keywords (*forget, ignore, instructions*) — and even **German words**, a dataset artifact
- The dataset contains **no indirect attacks** and few hard negatives

## Project structure

```
data/        datasets (raw data not committed)
notebooks/   exploration
scripts/     data and training scripts
src/         firewall library
tests/       tests
```

## Status

- [x] Problem research and project setup
- [x] Dataset exploration
- [x] First baseline models
- [ ] Handcrafted features
- [ ] Own indirect-attack benchmark
- [ ] v1 evaluation and CLI tool
- [ ] v2 (deep learning)

## Data credits

- [deepset/prompt-injections](https://huggingface.co/datasets/deepset/prompt-injections) (Apache 2.0)
