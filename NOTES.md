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