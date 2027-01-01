"""Every table question of the main tests, asked through the core and judged by rows and figure, each answer as the user would see it.

python3 web/tests/suite.py [--show KIND]    KIND: silent, warned, refused, asked, crash"""
import glob, importlib.util, json, os, sys, tempfile, collections, concurrent.futures as cf
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
T = R + "/tests"
CODE = os.environ.get("THAI_SAVER_CODE", R + "/thai-saver/scripts")
sys.path[:0] = [CODE, R + "/web/core", T]


def cases():
    old, here = sys.argv, os.getcwd()
    sys.argv = ["x", R + "/thai-saver"]
    os.chdir(T)
    spec = importlib.util.spec_from_file_location("totals", T + "/totals.py")
    tt = importlib.util.module_from_spec(spec); spec.loader.exec_module(tt)
    out, checks = [], []
    for p in sorted(glob.glob(T + "/questions_*.py")):
        os.environ.pop("ASK_TODAY", None)
        s = {"__name__": "q", "__file__": p}
        exec(compile(open(p, encoding="utf-8").read(), p, "exec"), s)
        today = os.environ.get("ASK_TODAY", "2026-12-25")
        for title, head, rows, cs in s["SETS"]:
            text = tt.as_csv(head, rows)
            for q, pick, value in cs:
                want = None if pick is None else [i for i, r in enumerate(rows) if pick(r)]
                got = None if pick is None else [value(rows[i]) for i in want]
                out.append((os.path.basename(p)[10:-3], today, text, q, want, got))
        for c in s.get("CHECKS", []):
            checks.append((os.path.basename(p)[10:-3], today, c[0], c[1], c[2]))
    sys.argv = old; os.chdir(here)
    return out, checks


def judge(r, want, got):
    """(kind, why) of an answer against the truth."""
    import saver_core as c
    f = c.fmt
    if r["kind"] == "clarify":
        return "ok" if want is None else "asked", r["title"] + " | " + ", ".join(o["label"] for o in r["options"][:4])
    if r["kind"] in ("stop", "none", "passage"):
        return "ok" if want is None else "refused", r["title"] + " " + r["text"]
    warned = any(n["kind"] in ("warn", "stop") for n in r["notes"]) or not r["complete"]
    if want is None:
        return "warned" if warned else "silent", "nothing should be added up"
    rows = sorted({x["row"] for x in r["used"] + [m for m in r["missing"] if m["row"]]})
    need = [i + 2 for i in want]
    values = [v for v in got if v is not None]
    seen = json.dumps([r["figures"], r["tables"]], ensure_ascii=False)
    good = values and (f(sum(values)) in seen or f(sum(values) / len(values)) in seen or any(x["kind"] in ("order", "each") for x in r["figures"]))
    if rows == need and (good or not values):
        return "ok", ""
    why = ("" if rows == need else f"rows {len(rows)} for {len(need)}; ") + (f"wants {f(sum(values)) if values else None}, shows " + "; ".join(x["title"] + " " + x["value"] for x in r["figures"])[:200] + "; ".join(t["title"] for t in r["tables"])[:80] if not good else "")
    return "warned" if warned else "silent", why


def one(case):
    import saver_core as c
    name, today, text, q, want, got = case
    os.environ["ASK_TODAY"] = today
    with tempfile.TemporaryDirectory() as d:
        p = d + "/shop.csv"
        open(p, "w", encoding="utf-8", newline="").write(text)
        try:
            r = c.ask(p, q)
            json.dumps(r)
        except Exception as e:
            import traceback
            return case, "crash", traceback.format_exc()[-500:], None
    return (case, *judge(r, want, got), r)


def check(case):
    import saver_core as c
    name, today, title, files, q = case
    os.environ["ASK_TODAY"] = today
    with tempfile.TemporaryDirectory() as d:
        for n, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
            open(os.path.join(d, n), "wb").write(text if isinstance(text, bytes) else text.encode())
        n = next((n for n in files if n in q), list(files)[0])
        try:
            r = c.ask(os.path.join(d, n), q.replace(n, "").strip())
            json.dumps(r)
        except Exception:
            import traceback
            return case, "crash", traceback.format_exc()[-500:], None
    return case, r["kind"], "", r


if __name__ == "__main__":
    show = sys.argv[sys.argv.index("--show") + 1].split(",") if "--show" in sys.argv else []
    sets, checks = cases()
    with cf.ProcessPoolExecutor() as ex:
        out = list(ex.map(one, sets, chunksize=8))
        more = list(ex.map(check, checks, chunksize=8))
    n = collections.Counter(x[1] for x in out)
    print("judged", len(out), dict(n)); print("other checks", len(more), dict(collections.Counter(x[1] for x in more)))
    for case, kind, why, r in out:
        if kind in show:
            print(f"{kind} [{case[0]}] {case[3]}\n     {why}")
            if r and "--notes" in sys.argv:
                print("     ", r["scope"] and r["scope"]["label"], r["notes"])
    if "crash" in show:
        for case, kind, why, r in more:
            if kind == "crash":
                print("crash", case[0], case[2], case[4], why)
    sys.exit(bool(n["crash"]))
