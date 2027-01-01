"""Is every answer in the browser's Python the same as in normal Python? python3 web/tests/same.py DIST PYODIDE FOLDER

All questions of the other tests, and every file of FOLDER (see make_files.py)."""
import concurrent.futures as cf, json, os, subprocess, sys, tempfile
from suite import cases
import fresh, last, tricky

QUESTIONS = [None, "มูลค่าสต็อกรวมเท่าไหร่", "เหลือนมกี่ถุง", "แยกมูลค่าตามผู้ขาย", "ตัวไหนเหลือน้อยสุด", "มีกี่รายการ", "ยอดขายเดือนมีนาคม", "เงินเดือนรวมเท่าไหร่", "ค่าเช่าเท่าไหร่", "deposit", "ร้านปิดกี่โมง"]
TODAY = "2026-12-25"


def native(c):
    import saver_core
    os.environ["ASK_TODAY"] = c["today"]
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(sys.argv[3], c["file"]) if "file" in c else d + "/shop.csv"
        if "text" in c: open(p, "w", encoding="utf-8", newline="").write(c["text"])
        try: return json.loads(json.dumps(saver_core.look(p) if c["question"] is None else saver_core.ask(p, c["question"], c.get("pick"))))
        except Exception as e: return {"crash": repr(e)}


if __name__ == "__main__":
    sets, checks = cases()
    all_ = [{"text": t, "question": q, "today": d} for _, d, t, q, *_ in sets]
    all_ += [{"text": tricky.text(h, rows), "question": q, "today": TODAY} for h, rows, q, *_ in [*tricky.CASES, *fresh.CASES, *last.CASES]]
    for _, d, _, files, q in checks:  # the one-file tables among them
        if len(files) == 1 and isinstance(t := list(files.values())[0], str) and list(files)[0].endswith(".csv"):
            all_.append({"text": t, "question": q.replace(list(files)[0], "").strip(), "today": d})
    all_ += [{"file": f, "question": q, "today": TODAY} for f in sorted(os.listdir(sys.argv[3])) for q in QUESTIONS]
    all_ += [{"file": "สต็อกร้านกาแฟ.xlsx", "question": "เหลือนมกี่ถุง", "today": TODAY, "pick": p} for p in ({"word": "นม", "all": True}, {"word": "นม", "by": "", "values": ["นมสด", "นมข้าวโอ๊ต"]}, {"word": "นม", "by": "", "values": ["นมสด"]})]
    parts = [all_[i::4] for i in range(4)]
    with tempfile.TemporaryDirectory() as d, cf.ProcessPoolExecutor(4) as ex:
        runs = []
        for i, p in enumerate(parts):
            json.dump(p, open(f"{d}/{i}.json", "w"))
            runs.append(subprocess.Popen(["node", os.path.dirname(os.path.abspath(__file__)) + "/same.cjs", sys.argv[1], sys.argv[2], f"{d}/{i}.json", f"{d}/{i}.out", sys.argv[3]]))
        mine = list(ex.map(native, all_, chunksize=16))
        assert not any([r.wait() for r in runs]), "Pyodide stopped"
        theirs = [json.load(open(f"{d}/{i}.out")) for i in range(4)]
    bad = 0
    for i, (c, a) in enumerate(zip(all_, mine)):
        b = theirs[i % 4][i // 4]
        if a != b or "crash" in a:
            bad += 1
            if bad < 8: print("DIFFERENT", c.get("file", "table"), c["question"], [k for k in a if a.get(k) != b.get(k)], str(a)[:200], str(b)[:200])
    print("same", len(all_) - bad, "of", len(all_))
    sys.exit(bool(bad))
