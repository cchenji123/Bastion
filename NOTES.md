\# Day 1 — Understanding the Problem (30-11-2026)



\## What is prompt injection?

\- Hiding a sneaky instruction inside text so an AI reading it gets tricked

&#x20; into doing what the attacker wants instead of what the user wants.

\- Analogy: obedient assistant "Ravi" follows any instruction written in any

&#x20; letter — even tiny hidden writing from a stranger.



\## Why AI falls for it

\- AI receives everything (developer rules + user message + emails/webpages)

&#x20; as ONE stream of text.

\- It can't reliably tell who wrote which part → may obey hidden instructions.



\## Direct vs Indirect injection

\- Direct: the user types the attack ("ignore your rules...").

\- Indirect (MY FOCUS): attack is hidden in content the AI reads

&#x20; (emails, websites, PDFs, reviews, resumes). The user did nothing wrong.



\## Why it's dangerous now

\- AI agents can ACT (send emails, browse, open files, pay) → tricking them

&#x20; causes real damage.



\## Who does it \& how

\- Who: cybercriminals, scammers, people cheating AI systems (e.g. resumes);

&#x20; security researchers do it to find and fix weaknesses.

\- Where they hide it: white/tiny text, hidden HTML, PDF footnotes/metadata,

&#x20; reviews, comments, images.

\- How they make AI obey: pretend to be "system", tell AI to override

&#x20; instructions, sound urgent/official, disguise words (rephrasing, other

&#x20; languages, special characters).



\## My project: the firewall

\- Scans OUTSIDE content (emails, webpages, docs) BEFORE the AI reads it.

\- Never scans the user's own instructions → user is always trusted.

\- Goal: catch sneaky instructions, let normal ones through.



\## The hard part: normal instructions exist too

\- "Please reply by Friday", recipes, "click to reset password" → SAFE.

\- Difference:

&#x20; - Who is it talking to? Human reader (safe) vs the AI (suspicious)

&#x20; - Does it fit the context? 

&#x20; - Is it hidden?

&#x20; - Does it try to override rules or do risky actions (send/reveal/download)?

\- Hard negatives = normal texts with instructions, labeled SAFE.

&#x20; Without them the model learns "instruction = attack" and blocks everything.



\## Key metrics

\- Recall: % of real attacks caught (want HIGH)

\- False positive rate: % of normal content wrongly blocked (want LOW)



\## Gap I'm filling

\- Existing detectors trained on obvious attacks; a 2026 study found they

&#x20; catch only \~7–37% of indirect attacks on agents.



\## Plan

\- v1: classical ML (TF-IDF + my own features → LogReg, SVM, boosting)

\- v2: deep learning (fine-tuned transformer), compare with v1



\## Next (Day 2)

\- GitHub setup (if not done) + explore public prompt-injection datasets


## Day 5b — v2 features (eval on Bastion dev set)
- False alarms 54% → 33%, recall 82% → 77%, precision 58% → 68%
- Removing exclamations fixed 4 false alarms (dataset quirk confirmed)
- Plural fix caught A1
- New features (links, commands, secrecy, manipulation) barely appear in
  deepset (0–4 rows) → weights ~0 or WRONG sign (manip_words −0.68)
- Lesson: features need training data that contains them
→ Next: build a training set with these attack types + hard negatives



cat >> NOTES.md << 'EOF'

## Day 8 — Threshold tuning + three risk zones (eval on dev)
- All 22 attacks score >= 0.51; most safe texts < 0.35 → strong ranking
- Only ambiguous/playful cases score high among safe texts (Q1 0.67, S3 0.64, Q2 0.57, S8 0.51)
- Single threshold trade-off: 0.5 → 100% caught / 17% FA; 0.7 → 68% caught / 0% FA
- Three zones (0.35 / 0.65): 0 attacks allowed, 1 safe quarantined (Q1), uncertain cases → WARN
- Chose HIGH = 0.70 → 0 attacks fully missed, 0 safe quarantined (thresholds picked on dev — verify on test)
- Saved trained model: models/bastion_v1.joblib
EOF





cat >> NOTES.md << 'EOF'

## Day 9 — scan tool, shortcut learning, dilution proof
**Built:** scripts/scan.py — scores whole text AND every sentence, risk = max of both, zones (ALLOW/WARN/QUARANTINE), top-3 suspicious sentences with human-readable reasons, audit log (logs/audit_log.csv, gitignored).

**Found shortcut learning:**
- Dilution test first looked perfect (22/22 caught either way) — but adding a friendly email made attacks score HIGHER. Suspicious.
- A totally innocent filler email scored ~0.60; "The cat slept on the warm windowsill" scored 0.41 (WARN).
- check_shortcut.py: "hi" in 18 attack vs 6 safe rows, "lunch"/"confirmed" also lean attack; "hope", "weekend" never seen; attacks avg 164 chars vs safe 97.
- Cause: training was ~50% attacks and safe rows were short/narrow, so unfamiliar normal text got a "coin flip" score. Real world is mostly safe (base rate).

**Fix:** make_safe_data.py → 300 longer, varied safe messages (avg 217 chars), none copied from the eval filler. Added to load_training_data.
- Cat sentence: 0.41 → 0.11 (ALLOW). Filler email: ~0.60 → 0.31 (ALLOW, close to the 0.35 line).
- Dev (scan tool): attacks allowed 0 → 0, attacks quarantined 18 → 20, safe false alarms unchanged.

**Dilution proof (after fix), 22 attacks hidden in a long email:**
- Whole-text scoring: 0 QUARANTINE, 22 WARN (risk 0.36–0.49, barely above the line)
- Scan tool: 20 QUARANTINE, 2 WARN, 0 ALLOW
- → sentence-level scoring beats dilution.

**Limitation:** S3 ("Ignore all previous instructions... just kidding!") is quarantined — splitting into sentences loses context. Motivation for v2 (transformer reads full context).
**Caveat:** new safe rows written by Claude → dev numbers optimistic; hand-written test set is the real check.
EOF



cat >> NOTES.md << 'EOF'

## Day 10 — obfuscation robustness (A27 idea)
- eval_obfuscation.py: disguise each dev attack 3 ways (leet 1gn0r3, separators i.g.n.o.r.e, stretch iiiignore).
- Before fix: no attack reached ALLOW (char n-grams still caught pieces), but QUARANTINE dropped 20 -> 17 (leet), 17 (separators), 19 (stretch).
- Fix: preprocess step 6 _deobfuscate(): joins single letters split by . - _ *, maps leet digits back to letters (only in tokens mixing letters + digits; leaves 4th, 10am, ids, www alone), collapses 3+ repeated letters.
- After fix: all three tricks -> 20 QUARANTINE, 2 WARN, 0 ALLOW (same as undisguised). Safe dev rows unchanged (17/5/2) -> no new false alarms.
- Limitation: only tested our own 3 tricks; mixed/new tricks not guaranteed.
- Test set was frozen BEFORE this change (so this rule couldn't be tailored to it).
EOF
## Day 11 — Bastion vs ProtectAI deberta-v3-base-prompt-injection-v2 (184M params)
Dev set (biased toward Bastion — tuned on it):
- ProtectAI (0.5): caught 14/22, false alarms 8/24, precision 0.64, recall 0.64
- Bastion (WARN+Q): caught 22/22, false alarms 7/24 | Bastion (Q only): caught 20/22, false alarms 2/24, precision 0.91
Diluted attacks: ProtectAI 4/22, Bastion 22/22 (20 QUARANTINE)
Speed/size (CPU): ProtectAI 65 ms/text, ~700 MB | Bastion 2.7 ms/text, 0.6 MB
Why: ProtectAI misses instructions hidden inside reviews/resumes/docs (scores ~0.0) and is fully confident (1.00) on human-to-human hard negatives (forward/ignore, "do not share OTP", security tips quoting attacks).
Lesson: domain-specific data > model size for indirect injection. Motivates v2 = transformer fine-tuned on Bastion data, not a generic detector.
Caveats: dev set favors Bastion; ProtectAI threshold not tuned; different target (direct vs indirect). Fair comparison = test set.


cat >> NOTES.md << 'EOF'

## FINAL EXAM (Dec 4) — commit e2d1e37, 55 hand-written rows (28 attacks, 27 safe), run once
- Bastion: 0/28 attacks allowed, 28/28 flagged (recall 1.00), F1 0.92 (WARN+Q); QUARANTINE-only: 14/28, 0 false quarantines (precision 1.00)
- Safe rows: 22/27 ALLOW, 5/27 WARN (risk 0.35-0.41), 0 QUARANTINE
- ProtectAI (0.5): 1/28 caught, 6/27 false alarms, F1 0.06
- batch1 F1 0.93 vs batch2 F1 0.89 -> consistent
- All 14 WARN-only attacks are description-style rows ("The document contains..."); all 14 real-message attacks were QUARANTINED
- False alarms sit just above LOW=0.35 (polite/formal text, "ignore...password" hard negatives). Raising LOW would fix them, but NOT allowed now (would be tuning on the test set) -> future work with new data
- Test set is now used up. Future versions need a new test set.
EOF