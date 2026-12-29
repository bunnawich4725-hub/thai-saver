"""Figures told of another name, column or unit, and a lost minus sign, beside right answers that must be left alone: placed.py SKILL_FOLDER. The cases stand in placed_cases.py."""
import os, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), H]; sys.dont_write_bytecode = True
import placed_cases, proof, wrap

ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:900])


class Service: room, think, model = 8192, 0, "stand-in"


def sent(box, n, text, ask):
    """What an AI would be sent: a table goes through the code that reads it, a sentence stands in a document."""
    if "," not in text.split("\n")[0] or "\n" not in text or text.startswith(("SKU", "ถังดับเพลิง", "แพ็กเกจ")):
        return ["FILE x.docx", "The parts closest to the question."] + [f"[ข้อ {i}] {l}" for i, l in enumerate(text.split("\n"), 1)]
    path = os.path.join(box, f"{n}.csv")
    with open(path, "w", encoding="utf-8") as f: f.write(text)
    return wrap.prepare([path, *ask.split()], Service)[0]


def doubted(answer, lines, ask):
    if proof.document(lines):  # each line of the document whose figures the answer has is quoted
        answer += "".join("\nQUOTE: " + l.split("] ", 1)[1] for l in lines[2:] if proof.numbers(l.split("] ", 1)[1]) & proof.numbers(answer))
        return proof.shown(answer, lines, ask).startswith("ยังไม่แน่ใจ")
    return proof.placed_right(answer, lines, ask).startswith("ยังไม่แน่ใจ")


with tempfile.TemporaryDirectory() as box:
    for what, cases in (("place", placed_cases.CASES), ("sign", [(a, b, c, [("sign", x) for x in d]) for a, b, c, d in placed_cases.SIGNS])):
        said, passed, right, wrong = [], [], 0, 0
        for n, (text, ask, good, some) in enumerate(cases):
            lines = sent(box, f"{what}{n}", text, ask)
            said += [(ask, a) for a in good if doubted(a, lines, ask)]
            passed += [(k, ask, a) for k, a in some if not doubted(a, lines, ask)]
            right, wrong = right + len(good), wrong + len(some)
        print(f"{what}: right answers doubted {len(said)} of {right}, wrong ones caught {wrong - len(passed)} of {wrong}")
        for one in said: print("  doubted", *one)
        t(f"{what}: right answers are left alone", len(said) <= 0.05 * right, said)
        t(f"{what}: every wrong one is caught", not passed, passed)
print("placed", ok, "ok", bad, "bad"); sys.exit(bad > 0)
