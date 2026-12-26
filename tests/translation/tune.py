# -*- coding: utf-8 -*-
"""python3 tests/translation/tune.py thai-saver [--aside]: how the checks do on pairs.py. Without --aside only two thirds are used; with it the third held aside is counted, and never shown one by one. tests/translated.py counts them all."""
import os, sys
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
import pairs, translated
aside = "--aside" in sys.argv
pick = lambda v: [x for i, x in enumerate(v) if (i % 3 == 2) == aside]
right, wrong = pick(pairs.RIGHT), pick(pairs.WRONG)
flagged = [(p, f) for p in right for f in [translated.check(*p)] if f]
missed = [p for p in wrong if not translated.check(p[1], p[2])]
sure = sum(any(f[1] == "wrong" for f in translated.check(p[1], p[2])) for p in wrong)
print("held aside" if aside else "for tuning", "| right translations flagged", len(flagged), "of", len(right), "| faults caught or unsure", len(wrong) - len(missed), "of", len(wrong), f"({sure} sure)")
if not aside:
    for p, f in flagged: print("FLAGGED", p, [x[:3] for x in f])
    for p in missed: print("MISSED", p)
