"""The checks on a translation, by code alone: translated.py SKILL_FOLDER

What they could break, each with a test below:
- a right translation called wrong too often: nobody reads the warnings any more (at most 5 in 100 of tests/translation/pairs.py)
- a fault passed over: numbers, units, names, a no that came or went, a limit turned round (at least 95 in 100 caught or called unsure)
- a job that does not translate, or one with the checks switched off, says something else than before
- a file that makes the checks fail or run for minutes: the finished translation has to come out all the same
- a long list of doubts that costs more tokens than it saves"""
import os, random, sys, tempfile, time

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path[:0] = [S, os.path.join(H, "translation")]; sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"; os.environ.pop("THAI_SAVER_CHECK_TRANSLATION", None)
import ask, job, pairs, rephrased, translated
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:600])


flagged = [p for p in pairs.RIGHT if translated.check(*p)]
missed = [p for p in pairs.WRONG if not translated.check(p[1], p[2])]
print(f"right translations flagged {len(flagged)} of {len(pairs.RIGHT)}, faults caught or unsure {len(pairs.WRONG) - len(missed)} of {len(pairs.WRONG)}")
t("right translations left alone", len(flagged) <= 0.05 * len(pairs.RIGHT), len(flagged))
t("faults caught", len(missed) <= 0.05 * len(pairs.WRONG), len(missed))
for kind in {k for k, *_ in pairs.WRONG}: t(f"some fault of the kind {kind} is caught", any(k == kind and (k, a, b) not in missed for k, a, b in pairs.WRONG))
for f in rephrased.RIGHT:
    said = [p for p in rephrased.RIGHT[f] if translated.check(*p)]; t(f"said another way, {f}: left alone", not said, said)
    said = [p for p in rephrased.WRONG[f] if not translated.check(*p)]; t(f"said another way, {f}: faults still caught", not said, said)
# the job
os.chdir(tempfile.mkdtemp()); real = job.call, job.claude, job.PIECE; job.claude = lambda *a: "claude"; sent = []
some = [p for p in pairs.RIGHT if p not in flagged and not translated.is_thai(p[0])]; faults = [(a, b) for _, a, b in pairs.WRONG if not translated.is_thai(a) and (_, a, b) not in missed and a not in {x for x, _ in some}]
turn = dict([(a, b) for a, b in some] + faults)


def stand_in(model, system, prompt, timeout):
    sent.append(prompt)
    if prompt.startswith(("LINES\n", "NAMES\n")):  # line by line, see book.py
        return "\n".join(n + "|" + turn.get(l, l) for n, l in (x.split("|", 1) for x in prompt.split("LINES\n", 1)[1].split("\n") if "|" in x)), 10, 0.0, None
    body = prompt.split(":\n", 2)[-1] if "FILE " in prompt else prompt
    body = prompt[prompt.index("FILE "):].split("\n", 1)[1]
    return "\n".join(turn.get(l.strip(), l) for l in body.split("\n")), 10, 0.0, None


job.call = stand_in
def run(name, lines, request="แปลทั้งไฟล์เป็นไทย"):
    with open(name, "w", encoding="utf-8") as f: f.write("\n\n".join(lines) + "\n")
    out = ask.answer([name, request]); [os.remove(x) for x in os.listdir(".") if x != name]; return out


good, wrong = [a for a, _ in some] * 2, [a for a, _ in some] * 2 + [a for a, _ in faults[:3]]  # long enough not to be answered from the text itself
off = [run("a.txt", good), run("b.txt", wrong), run("b.txt", wrong, "สรุปทั้งไฟล์")]
t("the stand-in was used", "JOB DONE" in off[0] and turn[good[0]] in off[0], off[0])
t("switched off: not a word about it", not any("TRANSLATION" in x for x in off))
os.environ["THAI_SAVER_CHECK_TRANSLATION"] = "1"
on = [run("a.txt", good), run("b.txt", wrong), run("b.txt", wrong, "สรุปทั้งไฟล์")]
t("a right one: one line that says so", on[0].count("TRANSLATION") == 1 and "no fault found" in on[0], on[0])
t("faults are told, with the line of the source", "TRANSLATION" in on[1] and wrong[-1][:30] in on[1].split("TRANSLATION", 1)[1], on[1])
t("a summary is not checked", on[2] == off[2])
t("nothing else changed", [l for l in on[1].split("\n") if l in off[1]] == off[1].split("\n"), on[1])
job.PIECE = {True: 400, False: 40000}; out = run("c.txt", wrong); t("pieces are checked one against one", "TRANSLATION" in out and wrong[-1][:30] in out, out[:500]); job.PIECE = real[2]
long = translated.report([("\n".join(wrong), "x")] * 40); t("a long list stays short", ask.tokens("\n".join(long)) < 500, ask.tokens("\n".join(long)))
keep, translated.check = translated.check, lambda *a: 1 / 0; out = run("b.txt", wrong); translated.check = keep
t("a check that fails: the translation comes out, and that is told", "JOB DONE" in out and "could not be checked" in out, out)
R = random.Random(3); big = "\n".join(R.choice(some)[0] for _ in range(4000)); s = time.time(); translated.report([(big, "\n".join(turn[l] for l in big.split("\n")))]); t("4,000 lines within 40 seconds", time.time() - s < 40, time.time() - s)
for a, b in (("", ""), ("abc", ""), ("1" * 30000, "๑" * 30000), ("ก" * 30000, "a " * 9000), ("|a|b|\n" * 500, "|ก|ข|\n" * 500)):
    s = time.time(); translated.check(a, b); t(f"odd text of {len(a)} letters", time.time() - s < 20, time.time() - s)
print("translated", ok, "ok", bad, "bad"); sys.exit(bad > 0)
