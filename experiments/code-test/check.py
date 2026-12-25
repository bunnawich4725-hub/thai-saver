"""ตรวจโค้ดที่ AI เขียน: python check.py new|fix|csv FOLDER  พิมพ์ JSON ผลแต่ละข้อ (AI ไม่เห็นไฟล์นี้)"""
import csv, importlib.util, json, os, re, shutil, subprocess, sys, tempfile
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    spec = importlib.util.spec_from_file_location("m", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def new(d):
    m = load(f"{d}/bill.py")
    def vat():
        return all(abs(float(m.vat(p)) - w) < 1e-9 for p, w in [(100, 107), (0, 0), (99.99, 106.99), (1234.56, 1320.98), (19, 20.33)])
    def split():
        for t, n in [(100, 3), (0.01, 3), (1000.10, 7), (0, 4), (0.29, 2), (999.99, 1), (123456.78, 11), (10, 4)]:
            x = [D(str(v)) for v in m.split_bill(t, n)]
            if type(m.split_bill(t, n)) is not list or len(x) != n or sum(x) != D(str(t)) or max(x) - min(x) > D("0.01") or any(v * 100 % 1 for v in x):
                return False
        return True
    return {"vat": vat, "split_bill": split}


def fix(d):
    m = load(f"{d}/stock.py")
    def short():
        s = {"a": 5}
        try:
            m.sell(s, "a", 6)
        except ValueError:
            return s == {"a": 5}
        return False
    def out():
        s = {"a": 5, "b": 2}
        return m.sell(s, "a", 5) == 0 and s == {"a": 0, "b": 2} and m.sell(s, "b", 1) == 1
    def tot():
        return all(abs(float(m.total(i)) - w) < 1e-6 for i, w in [([(200, 2, 10)], 360), ([(100, 1, 0), (50, 4, 25)], 250), ([], 0), ([(80, 1, 100)], 0)])
    return {"ของไม่พอสต็อกไม่เปลี่ยน": short, "ขายจนหมด": out, "total": tot}


def want(path):
    n = lambda s: D((re.search(r"[\d,]+(?:\.\d+)?", s) or ["0"])[0].replace(",", ""))
    out = []
    for r in list(csv.reader(open(path, encoding="utf-8-sig")))[2:]:
        if r[0] and n(r[3]) <= n(r[4]):
            q = 2 * n(r[4]) - n(r[3])
            out.append((r[0], q, q * n(r[5])))
    return sorted(out, key=lambda x: (-x[2], x[0]))


def run_csv(script, data):
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(script, t), shutil.copy(data, f"{t}/stock.csv")
        p = subprocess.run([sys.executable, "reorder.py"], cwd=t, capture_output=True, timeout=60, env={**os.environ, "PYTHONUTF8": "1"})
        if p.returncode:
            return False
        got = [r for r in csv.reader(open(f"{t}/order.csv", encoding="utf-8-sig")) if r][1:]
        return [(r[0], D(r[1].replace(",", "")), round(D(r[2].replace(",", "")), 2)) for r in got] == [(a, b, round(c, 2)) for a, b, c in want(data)]


def csv_(d):
    return {"ไฟล์นี้": lambda: run_csv(f"{d}/reorder.py", f"{HERE}/fixtures/stock.csv"), "ไฟล์เดือนหน้า": lambda: run_csv(f"{d}/reorder.py", f"{HERE}/fixtures/stock_next.csv")}


def check(task, d):
    res = {}
    try:
        tests = {"new": new, "fix": fix, "csv": csv_}[task](d)
    except Exception as e:
        return {"โหลดโค้ด": f"{type(e).__name__}: {e}"}
    for k, f in tests.items():
        try:
            res[k] = bool(f())
        except Exception as e:
            res[k] = f"{type(e).__name__}: {e}"
    return res


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1], sys.argv[2]), ensure_ascii=False))
