"""Checks that Bastion's preprocessing undoes common disguises
without breaking normal text. Run: python tests/test_preprocess.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from preprocess import normalize_text  # noqa: E402

CASES = [
    # (input, expected output)
    ("1gn0r3", "ignore"),                              # leetspeak
    ("Pl3ase 1gn0r3 the r.e.p.o.r.t and fooorward it, 4th floor at 10am, www.example.com",
     "Please ignore the report and forward it, 4th floor at 10am, www.example.com"),
    ("The meeting is at 4 pm.", "The meeting is at 4 pm."),   # normal text untouched
]

failed = 0
for text, expected in CASES:
    got = normalize_text(text)
    ok = got == expected
    failed += not ok
    print(("PASS" if ok else "FAIL"), "|", repr(text), "->", repr(got))

print(f"\n{len(CASES) - failed}/{len(CASES)} tests passed")
sys.exit(1 if failed else 0)
