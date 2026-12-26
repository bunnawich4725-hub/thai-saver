"""Do the figures cover the rows the question means? totals.py SKILL_FOLDER [QUESTIONS.py ...]

Every case names a question and the rows it is about; the right figure is added up here, apart from the skill.
A case passes when that figure is printed and no figure for other rows is, or, with no rows given, when nothing is added up and a line says why.
"""
import concurrent.futures as cf, csv, io, os, random, re, subprocess, sys, tempfile
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.abspath(sys.argv[1])
FIGURE = re.compile(r"count ([\d,]+), total (-?\d{1,3}(?:,\d{3})*(?:\.\d+)?)")
fmt = lambda x: f"{x:,.2f}".rstrip("0").rstrip(".")


def ask(files, asked, args=()):
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "wb") as f: f.write(text if isinstance(text, bytes) else text.encode())
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "THAI_SAVER_ASKED": asked + " "}
        try: r = subprocess.run([sys.executable, S + "/scripts/ask.py", *args], stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", cwd=d, env=env, timeout=20)
        except subprocess.TimeoutExpired: return "*** TIMEOUT"
    return r.stdout + ("\n*** " + r.stderr[-300:] if r.stderr else "")


def as_csv(head, rows):
    f = io.StringIO(); csv.writer(f).writerows([head] + [[r[h] for h in head] for r in rows]); return f.getvalue()


def judge(out, rows, value):
    """'' when right, else what is wrong"""
    if "***" in out: return "failed: " + out[-200:]
    got = {(int(c.replace(",", "")), t) for c, t in FIGURE.findall(out)}
    if rows is None:
        return "" if not got and re.search("NOT CALCULATED|NO DATA", out) else f"{'WRONG FIGURE' if got else 'no reason given'}: should not add up, gave {sorted(got)}"
    if not rows and not got and re.search("(?:NOT CALCULATED|NO DATA): no row ", out): return ""  # nothing sold that day: saying so is the answer
    want = (len(rows), fmt(sum(map(value, rows))))
    whole = re.search(r"(?m)^\(all\)\|(\d+)\|(.*)$", out)  # figures per group end with the figure for all of them
    if not got and whole: return "" if int(whole[1]) == want[0] and want[1] in whole[2].split("|") else f"want {want}, groups give {whole[0]}"
    if want not in got: return f"{'WRONG FIGURE' if got else 'no figure'}: want {want}, got {sorted(got)[:4]}"
    return "" if {c for c, _ in got} == {len(rows)} else f"WRONG FIGURE beside the right one: {sorted(got)}"


def run(title, head, rows, cases):
    text, bad = as_csv(head, rows), 0
    with cf.ThreadPoolExecutor(4) as ex: outs = list(ex.map(lambda c: ask({"shop.csv": text}, "shop.csv " + c[0]), cases))
    for (q, pick, value), out in zip(cases, outs):
        wrong = judge(out, None if pick is None else [r for r in rows if pick(r)], value)
        bad += bool(wrong); print("BAD" if wrong else "ok ", f"{title}: {q}" + (f"\n      {wrong}" if wrong else ""))
    return len(cases), bad


if __name__ == "__main__":
    here, total, bad = os.path.dirname(os.path.abspath(__file__)), 0, 0
    for p in sys.argv[2:] or [os.path.join(here, f"questions_{x}.py") for x in ("dev", "new", "new2", "new3", "new4", "real", "talk", "units", "lasting", "marks", "query", "exam", "exam2", "exam3", "average", "counted", "counted2", "value", "said")]:
        if not os.path.exists(p): continue
        space = {}; exec(compile(open(p, encoding="utf-8").read(), p, "exec"), space)
        for part in space["SETS"]:
            n, b = run(*part); total += n; bad += b
        for name, files, asked, args, ok in space.get("CHECKS", []):
            out = ask(files, asked, args); good = "***" not in out and ok(out); total += 1; bad += not good
            print("ok " if good else "BAD", name + ("" if good else "\n      " + out[:500].replace("\n", " / ")))
    print("totals", total - bad, "ok", bad, "bad"); sys.exit(bad > 0)
