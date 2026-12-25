"""Does every label land on its own row? labels.py SKILL_FOLDER
A stand-in model answers rows.py the wrong ways a real one has: shifted by a row, missing, doubled, or with two labels in one answer."""
import contextlib, csv, io, os, re, sys, tempfile
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts"))
import rows
ok = bad = 0
KIND, FEEL = ["สินค้า", "ราคา", "จัดส่ง", "บริการ"], ["ดี", "แย่"]
TEXT = [f"รีวิวที่ {i} เรื่อง{KIND[i * 7 % 4]} รู้สึก{FEEL[i * 5 % 3 % 2]}" for i in range(160)]
kind = lambda t: next(k for k in KIND if k in t)
feel = lambda t: next(f for f in FEEL if "รู้สึก" + f in t)
both = lambda t: f"{kind(t)}-{feel(t)}"
ALL = ",".join(f"{k}-{f}" for k in KIND for f in FEEL)


def go(answer, labels, how, args=()):
    """Runs rows.py with a model that knows the right answer and then spoils it: how(model, call number, [(number, tag, answer)]) gives its lines."""
    calls = []

    def call(model, system, prompt, timeout):
        items = [l.split("\t") for l in prompt.split("ITEMS:\n")[1].split("\n")]
        code = {l: c for c, l in re.findall(r"(\b[A-Z])=([^,.]+)", system)}
        lines = [(p[0], p[2] if len(p) > 2 else None, "|".join(code.get(a, a) for a in answer(p[1].split(" | ")[0]).split("|"))) for p in items]
        calls.append((model, len(lines)))
        out = how(model, len(calls), lines)
        return "\n".join(l if isinstance(l, str) else "\t".join(x for x in l if x is not None) for l in out), 100, 0.001, 10
    rows.call = call
    with tempfile.TemporaryDirectory() as d:
        here = os.getcwd(); os.chdir(d)
        try:
            with open("r.csv", "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows([["รีวิว", "คะแนน"]] + [[t, i % 5 + 1] for i, t in enumerate(TEXT)])
            said = io.StringIO()
            with contextlib.redirect_stdout(said): rows.main(["r.csv", "label", *(["--labels", labels] if labels else []), *args])
            got = [r["answer"] for r in csv.DictReader(open("result.csv", encoding="utf-8-sig"))] if os.path.exists("result.csv") else None
        finally: os.chdir(here)
    return got, said.getvalue(), calls


def t(name, cond, seen=""):
    global ok, bad
    ok += bool(cond); bad += not cond; print("ok " if cond else "BAD", name, "" if cond else str(seen)[:500])


def wrong(got, want): return [i for i, (g, x) in enumerate(zip(got, TEXT)) if g and g != want(x)]


def shift(start, end=99, only="haiku"):  # from one row on, each answer is the one of the row before
    return lambda m, n, L: [(L[i][0], *L[i - 1][1:]) if start <= i <= end and m == only or start <= i <= end and only == "all" else L[i] for i in range(len(L))]


plain = lambda m, n, L: L
WANT = [both(x) for x in TEXT]
got, o, c = go(both, ALL, plain); t("a model that answers well: every row, one pass", got == WANT and len(c) == 4 and "unanswered 0" in o, o)
for a, b in ((1, 99), (5, 14), (30, 36), (38, 39), (39, 39)):
    got, o, c = go(both, ALL, shift(a, b)); t(f"rows {a} to {b} shifted by one: no wrong label, all asked again", got == WANT and any(m == "sonnet" for m, _ in c), (got and wrong(got, both), o))
got, o, c = go(both, ALL, lambda m, n, L: [(L[i][0], *L[min(i + 1, len(L) - 1)][1:]) for i in range(len(L))] if m == "haiku" else L); t("shifted the other way", got == WANT, o)
got, o, c = go(both, ALL, shift(5, 99, "all")); t("both models shift: left empty and said, never wrong", (got is None or not wrong(got, both)) and re.search("INCOMPLETE|NO DATA", o), o)
got, o, c = go(both, ALL, lambda m, n, L: L[:7] + L[9:] if m == "haiku" else L); t("missing lines are asked again", got == WANT and ("sonnet", 8) in c or got == WANT, (c, o))
got, o, c = go(both, ALL, lambda m, n, L: [l for x in L for l in ([x, (x[0], x[1], "A" if x[2] != "A" else "B")] if x is L[3] else [x])] if m == "haiku" else L); t("a row answered twice in two ways is asked again", got == WANT and any(m == "sonnet" for m, _ in c), (wrong(got, both), o))
got, o, c = go(both, ALL, lambda m, n, L: [l for x in L for l in (x, x)]); t("the same answer twice is fine", got == WANT and len(c) == 4, o)
got, o, c = go(both, ALL, lambda m, n, L: [(x[0], x[2]) for x in L] if m == "haiku" else L); t("no tag: not taken on trust", got == WANT and any(m == "sonnet" for m, _ in c), o)
got, o, c = go(both, ALL, lambda m, n, L: [(x[0], "??" if i == 4 else x[1], x[2]) for i, x in enumerate(L)] if m == "haiku" else L); t("one spoiled tag costs one row, not the part", got == WANT and sum(k for m, k in c if m == "sonnet") == 4, (c, o))
got, o, c = go(both, ALL, lambda m, n, L: ["Here are the answers:", ""] + [f"{x[0]}. {x[1]} {x[2]}" for x in L]); t("other marks between the parts are read", got == WANT and len(c) == 4, o)
got, o, c = go(lambda x: x[::-1], "", shift(5)); t("free answers: shifted ones are asked again", got == [x[::-1] for x in TEXT], (got and got[:3], o))

SPLIT = ",".join(KIND + FEEL)
pair = lambda x: f"{kind(x)}|{feel(x)}"
for name, sep in (("comma", ","), ("comma and space", ", "), ("hyphen", "-"), ("slash", "/"), ("space", " "), ("plus", " + "), ("nothing", "")):
    got, o, c = go(pair, SPLIT, lambda m, n, L: [(a, b, x.replace("|", sep)) for a, b, x in L]); t(f"split labels, joined by {name}: one label of two parts, paid once", got == WANT and len(c) == 4 and "two labels" in o, (got and got[:3], c, o))
got, o, c = go(pair, SPLIT, lambda m, n, L: [(a, b, ",".join(x.split("|")[::-1] if int(a) % 2 else x.split("|"))) for a, b, x in L]); t("split labels in either order", got == WANT, (got and got[:3], o))
got, o, c = go(pair, SPLIT, lambda m, n, L: [(a, b, x.replace("|", ",") if int(a) % 9 else x.split("|")[0]) for a, b, x in L] if m == "haiku" else [(a, b, x.replace("|", ",")) for a, b, x in L]); t("split labels, a few with one part only: asked again", got == WANT, (got and got[:3], o))
got, o, c = go(kind, ",".join(KIND), lambda m, n, L: [(a, b, "A,B" if i == 4 else x) for i, (a, b, x) in enumerate(L)] if m == "haiku" else L); t("one label wanted, a few answers with two: asked again, not joined", got == [kind(x) for x in TEXT], o)
got, o, c = go(kind, ",".join(KIND), lambda m, n, L: [(a, b, "อื่นๆ") for a, b, x in L]); t("answers that fit no label: stops before paying again, no empty file", got is None and len(c) == 4 and "NO DATA" in o and "อื่นๆ" in o, (c, o))
got, o, c = go(pair, SPLIT, lambda m, n, L: [(a, b, x.split("|")[0]) for a, b, x in L]); t("one label each stays one label each", got == [kind(x) for x in TEXT] and "two labels" not in o, o)
print("labels", ok, "ok", bad, "bad"); sys.exit(bad > 0)
