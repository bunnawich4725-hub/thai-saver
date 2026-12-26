"""Does the code still send exactly the same? same.py OLD_SKILL_FOLDER NEW_SKILL_FOLDER [--answers FOLDER] [--docs FOLDER]...
same.py --base NEW_SKILL_FOLDER compares with the commit named in tests/same_base.txt, and does nothing when that file is not there.

For tidying: code is moved or joined, and not one byte of what goes to an AI, or comes back to the user, may change.
Both folders are asked every question of the tests (tables, documents, commands), the lines for another AI (wrap.prepare) and the check of
made-up answers (proof.shown). --answers: also recorded answers of real rounds. --docs: also a folder of documents with one question a line in questions.tsv (file, tab, question).
Prints how many differ, the first few, and the time each took."""
import csv, difflib, json, os, random, subprocess, sys, tarfile, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))


def work(root, box, answers, docs):
    """All outputs of one version: {what was asked: what came out}."""
    sys.path[:0] = [os.path.join(root, "scripts")]
    sys.dont_write_bytecode = True
    import ask, proof, wrap
    from api import Api
    os.environ["THAI_SAVER_CACHE"] = "0"
    out, spent, where = {}, {}, ""

    def put(kind, key, make):
        t = time.perf_counter()
        try: v = make()
        except Exception as e: v = f"RAISED {type(e).__name__}: {e}"
        spent[kind] = spent.get(kind, 0) + time.perf_counter() - t
        out[f"{kind} | {key}" + (f" | {where}" if where else "")] = v
    api = Api("https://x.example", "m", 32000, "k", None)
    keep = [(m, n, getattr(m, n)) for m in list(sys.modules.values()) if str(getattr(m, "__file__", "")).startswith(root) for n in ("WHOLE", "LEFT", "ROOM", "LONG") if isinstance(getattr(m, n, None), (int, bool))]  # what a service changes for its own room

    def both(kind, words):
        put(kind, " ".join(words), lambda: ask.answer(list(words)))

    def for_ai(kind, words):
        put(kind, " ".join(words), lambda: json.dumps(wrap.prepare(list(words), api), ensure_ascii=False))
        for m, n, v in keep: setattr(m, n, v)
    for name, folder, asked in json.load(open(os.path.join(box, "asked.json"), encoding="utf-8")):
        os.chdir(os.path.join(box, folder)); where = "" if name.startswith("documents") else folder[-12:]
        for q in asked:
            both(name, q if isinstance(q, list) else ask.split_words(q))
            if name.startswith("documents") or name == "commands":
                for_ai(name + ", for another AI", q if isinstance(q, list) else ask.split_words(q))
    where = ""
    # what the check says of an answer: right words, a wrong figure, no quote, a refusal
    for k, v in list(out.items()):
        if k.startswith("documents |") and "\n[" in v:
            lines, q = v.split("\n"), k.split(" ", 3)[3]
            parts = proof.passages(lines)
            for p in parts[:3]:
                s = p[1].split("\n")[0][:140]
                n = "".join(str((int(c) + 3) % 10) if c.isdigit() else c for c in s)
                for i, a in enumerate((f"{s}\nQUOTE: {s}", f"{n}\nQUOTE: {s}", s, f"ไม่พบข้อมูลนี้ในเอกสาร\nQUOTE: {s}")):
                    put("the check", f"{k} | {p[0]} | {i}", lambda: proof.shown(a, lines, q))
    if answers:
        for f in sorted(os.listdir(answers)):
            if f.endswith(".json"):
                for x in json.load(open(os.path.join(answers, f), encoding="utf-8")):
                    if isinstance(x, dict) and x.get("sent") and x.get("answer"):
                        lines = x["sent"] if isinstance(x["sent"], list) else x["sent"].split("\n")
                        quote = next((l.split("“")[1].split("”")[0] for l in x["answer"].split("\n") if l.startswith("ข้อความในเอกสาร") and "“" in l), "")
                        put("recorded answers", f"{f} {x['id']}", lambda: proof.shown(x["answer"].split("\n\nข้อความในเอกสาร")[0] + (f"\nQUOTE: {quote}" if quote else ""), lines, x["question"]))
    for d in docs:
        os.chdir(d)
        for l in open("questions.tsv", encoding="utf-8"):
            f, q = l.rstrip("\n").split("\t")
            both("documents of " + os.path.basename(d), [f, q]); for_ai("documents of " + os.path.basename(d) + ", for another AI", [f, q])
    return out, spent


def questions(box):
    """Every question of the tests, with its file written out: [(kind, folder, [words])]."""
    sys.path[:0] = [HERE, os.path.join(HERE, "typhoon")]
    save, sys.argv = sys.argv, ["x", sys.argv[2]]
    import grid, totals
    sys.argv, asked, n = save, [], 0

    def folder(files):
        nonlocal n
        n += 1
        os.makedirs(os.path.join(box, str(n)))
        for name, text in files.items():
            with open(os.path.join(box, str(n), name), "wb") as f: f.write(text if isinstance(text, bytes) else text.encode())
        return str(n)
    for p in sorted(os.listdir(HERE)):
        if p.startswith("questions_") and p.endswith(".py"):
            space = {}; exec(compile(open(os.path.join(HERE, p), encoding="utf-8").read(), p, "exec"), space)
            for title, head, rows, cases in space["SETS"]:
                asked.append(("tables", folder({"shop.csv": totals.as_csv(head, rows)}), ["shop.csv " + c[0] for c in cases]))
            for name, files, q, args, ok in space.get("CHECKS", []):
                asked.append(("tables", folder(files), [list(args) if args else q]))
    for more in ("", "--more"):
        sys.argv = ["x", save[2], more]; by = {}
        for k, name, text, q, true in grid.pairs(): by.setdefault(text, []).append(["f.csv", q])
        asked += [("totals", folder({"f.csv": t}), qs) for t, qs in by.items()]
    sys.argv = save
    for i in ("", "2", "3", "4"):
        key = __import__("documents_key" + i)
        asked.append(("documents", os.path.join(HERE, "typhoon", "files" + i), [[f, q] for _, f, q, *_ in key.ASK]))
    fx = os.path.join(box, "fx")
    if subprocess.run([sys.executable, os.path.join(HERE, "mk.py"), fx], env={**os.environ, "PYTHONUTF8": "1"}, capture_output=True).returncode == 0:
        c = [l for l in open(os.path.join(HERE, "q.txt"), encoding="utf-8").read().splitlines() if l]
        c += ["parts.csv table", "parts.csv top ราคาขาย -n 3", "parts.csv sum คงเหลือ --by ผู้ขาย", 'parts.csv where "คงเหลือ < 5"', "parts.csv sum ต้นทุน*คงเหลือ", "doc.txt ข้อ 3 ว่าอย่างไร", "long79.txt แจ้งล่วงหน้ากี่วัน", "no-such.csv ราคา", "chat.jsonl สรุป", "list.json ราคารวม", ""]
        asked.append(("commands", fx, c))
    json.dump(asked, open(os.path.join(box, "asked.json"), "w", encoding="utf-8"), ensure_ascii=False)


def main(old_code):
    if sys.argv[1] == "--base":
        named = os.path.join(HERE, "same_base.txt")
        if not os.path.exists(named):
            print("no base to compare with"); return 0
        base, repo = open(named).read().split()[0], os.path.dirname(HERE)
        if subprocess.run(["git", "cat-file", "-e", base + "^{commit}"], cwd=repo, capture_output=True).returncode:
            subprocess.run(["git", "fetch", "--depth", "1", "origin", base], cwd=repo, check=True)
        with open(os.path.join(old_code, "old.tar"), "wb") as f: subprocess.run(["git", "-c", "core.autocrlf=false", "archive", base, "thai-saver"], cwd=repo, stdout=f, check=True)
        with tarfile.open(os.path.join(old_code, "old.tar")) as f: f.extractall(old_code)
        sys.argv[1] = os.path.join(old_code, "thai-saver")
    rest, answers, docs = sys.argv[3:], "", []
    while rest:
        a, b, *rest = rest
        if a == "--answers": answers = os.path.abspath(b)
        elif a == "--docs": docs.append(os.path.abspath(b))
    old, new = (os.path.abspath(p) for p in sys.argv[1:3])
    with tempfile.TemporaryDirectory() as box:
        questions(box)
        run = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--work", r, box, os.path.join(box, n), answers, *docs], env={**os.environ, "PYTHONUTF8": "1", "PYTHONHASHSEED": "0"}) for r, n in ((old, "a.json"), (new, "b.json"))]
        if any([p.wait() for p in run]): return "one of the two versions could not be run"
        (a, ta), (b, tb) = (json.load(open(os.path.join(box, n), encoding="utf-8")) for n in ("a.json", "b.json"))
    kinds, bad = {}, [k for k in a if a[k] != b.get(k)]
    for k in a:
        n = kinds.setdefault(k.split(" | ")[0], [0, 0]); n[0] += 1; n[1] += k in bad
    for k, (n, d) in kinds.items(): print(f"{k}: {n} asked, {d} differ, {ta[k]:.1f} s then {tb[k]:.1f} s")
    for k in bad[:int(os.environ.get("SHOW", 12))]:
        print("DIFFERS", k[:200]); print("\n".join("   " + l[:220] for l in list(difflib.unified_diff(a[k].split("\n"), b[k].split("\n"), lineterm="", n=0))[2:8]))
    print("same" if not bad else "NOT the same", len(a) - len(bad), "of", len(a)); return int(bool(bad))


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
    if sys.argv[1] == "--work":
        json.dump(work(sys.argv[2], sys.argv[3], sys.argv[5], sys.argv[6:]), open(sys.argv[4], "w", encoding="utf-8"), ensure_ascii=False); sys.exit()
    with tempfile.TemporaryDirectory() as old_code:
        sys.exit(main(old_code))
