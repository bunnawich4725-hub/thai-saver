# -*- coding: utf-8 -*-
"""One question over several files: joined by code, and added up only when nothing speaks against it. many.py SKILL_FOLDER

Every figure is worked out here from the rows that were written, never from what the skill read. All files are made up."""
import csv, os, random, re, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.join(S, "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask
from figures import fmt, tokens

good = bad = 0
H, B, G = ["เลขที่บิล", "วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาต่อหน่วย", "ยอดขาย"], ["ตรัง", "หาดใหญ่", "ภูเก็ต"], ["กาแฟ", "ชาเย็น", "ขนมปัง", "นมสด"]
ASK, TOLD = "ยอดขายรวมทุกไฟล์เท่าไหร่", "NOT ADDED UP"


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:700].replace("\n", " / "))


def rows(r, m, k=60, first=None, mul=1):
    first = m * 1000 if first is None else first
    return [[f"B{first + i:05}", f"{r.randint(1, 28)}/{(m - 1) % 12 + 1}/2569", r.choice(B), r.choice(G), (n := r.randint(1, 40)), (p := r.choice([35, 45, 60, 80, 120, 250]) * mul), n * p] for i in range(k)]


def box(files, head=H):
    """A new folder with these files; a list may bring its own heading and title lines: (rows, head, title)."""
    os.chdir(tempfile.mkdtemp())
    for n, x in files.items():
        x, h, title = x if isinstance(x, tuple) else (x, head, None)
        with open(n + ("" if "." in n else ".csv"), "w", newline="", encoding="utf-8-sig") as f: csv.writer(f).writerows(([[title]] if title else []) + [h] + x)


def say(q): return ask.answer(ask.split_words(q))
def cut(rs, *gone): return [[c for i, c in enumerate(x) if i not in gone] for x in rs]
total = lambda x: sum(y[6] for y in x)
red = lambda x: [x[0], x[1].replace("2569", "69"), *x[2:]]
NOBILL, NODATE = H[1:], [H[0], *H[2:]]

# good groups: every figure right, nothing held back
for s in range(24):
    r = random.Random(s); n = r.randint(2, 12); mul = [r.choice([1, 1, 5, 20]) for _ in range(n)]
    g = {f"ขาย{m:02}": rows(r, m, r.randint(20, 200), mul=mul[m - 1]) for m in range(1, n + 1)}; every = [x for v in g.values() for x in v]
    drop = (0,) if s % 2 else (); box({a: cut(v, *drop) for a, v in g.items()}, NOBILL if drop else H)
    o = say(ASK); t(f"{n} files, total", f"total {fmt(total(every))}" in o and TOLD not in o and "WARNING" not in o, o)
    t(f"{n} files, each file's total", all(re.search(rf"(?m)^{a}: .*total {re.escape(fmt(total(v)))}", o) for a, v in g.items()), o)
    o = say("ยอดขายทุกไฟล์ // ขอ=ยอดขาย แยก=สาขา"); t("by branch", all(f"|{fmt(sum(x[6] for x in every if x[2] == b))}" in o for b in B if any(x[2] == b for x in every)), o)
    o = say("ยอดขายทุกไฟล์ // ขอ=ยอดขาย แยก=ไฟล์ เฉพาะ=ตรัง"); t("by file, one branch", all(f"{a}|" in o and f"|{fmt(sum(x[6] for x in v if x[2] == 'ตรัง'))}" in o for a, v in g.items() if any(x[2] == "ตรัง" for x in v)), o)

# broken groups: never a total without a word. The last two kinds are known limits, told in thai-saver/README.md
for s in range(6):
    r = random.Random(100 + s); a, b, c = (rows(r, m) for m in (1, 2, 3)); k = lambda x, by=1000: [[*y[:6], y[6] / by] for y in x]
    up = lambda x, i: [["", "28/2/2569", v if i == 2 else "ทุกสาขา", v if i == 3 else "รวมสินค้า", sum(y[4] for y in x if y[i] == v), "", sum(y[6] for y in x if y[i] == v)] for v in sorted({y[i] for y in x})]
    broken = {"a copy": {"1": a, "2": b, "3": b}, "a running file": {"1": a, "2": a + b}, "20% overlap": {"1": a, "2": a[:12] + b}, "a draft, dates in another way": {"1": a, "2": [red(x) for x in a]},
              "a draft, five figures mended": {"1": a, "2": [[*red(x)[:6], x[6] + 10] if i < 5 else red(x) for i, x in enumerate(a)]}, "thousands written nowhere": {"1": a, "2": b, "3": k(c)}, "thousands in two of three": {"1": a, "2": k(b), "3": k(c)},
              "a summary among them": {"1": a, "2": b, "3": up(a + b, 2)}, "a summary of two of three": {"1": a, "2": b, "3": c, "4": up(a + b, 3)}, "another heading": {"1": a, "2": (b, H[:6] + ["ยอดรวม"], None)},
              "thousands in the heading": {"1": a, "2": (k(b), H[:6] + ["ยอดขาย (พันบาท)"], None)}, "thousands in the title": {"1": (a, H, "ยอดขาย หน่วย: บาท"), "2": (k(b), H, "ยอดขาย หน่วย: พันบาท")}}
    for name, g in broken.items():
        box(g); o = say(ASK); t("stopped: " + name, TOLD in o and "total " + fmt(sum(total(x[0] if isinstance(x, tuple) else x) for x in g.values())) not in o, o)
        if "draft" not in name or "mended" not in name:
            box({n: (cut(x[0], 0), x[1][1:], x[2]) if isinstance(x, tuple) else cut(x, 0) for n, x in g.items()}, NOBILL); o = say(ASK); t("no bill numbers, told: " + name, TOLD in o or "WARNING" in o, o)
    box({"1": a, "2": b, "3": b}); o = say(ASK); t("why, and each file by itself", "60" in o and o.count(f"total {fmt(total(b))}") == 2 and "--add-up" in o, o)
    o = say(ASK + " --add-up"); t("the user says they are not the same", f"total {fmt(total(a + b + b))}" in o and "WARNING" in o and TOLD not in o, o)
    few = lambda first: [[f"B{first + i:05}", r.choice(B), r.choice(G), (n := r.randint(1, 3)), 50, n * 50] for i in range(60)]
    x, y = few(1), few(900); box({"1": x, "2": y}, NODATE); o = say(ASK); t("no dates, but bill numbers: added up", f"total {fmt(sum(z[5] for z in x + y))}" in o and TOLD not in o and "WARNING" not in o, o)
    z = rows(r, 2, first=1000); box({"1": a, "2": z}); o = say(ASK); t("bill numbers start again every month: added up", f"total {fmt(total(a + z))}" in o and TOLD not in o, o)
    box({"1": a + [["รวม", "", "", "", "", "", total(a)]], "2": b + [["รวม", "", "", "", "", "", total(b)]]}); o = say(ASK); t("total rows of the files", f"total {fmt(total(a + b))}" in o, o)
    box({"1": a, "2": ([x[::-1] for x in b], H[::-1], None)}); o = say(ASK); t("columns in another order", f"total {fmt(total(a + b))}" in o, o)

# which files
r = random.Random(5); a, b, c = (rows(r, m) for m in (1, 2, 3)); box({"ขาย_มค": a, "ขาย_กพ": b, "ขาย_มีค": c})
for q in ("ขาย_มค.csv ขาย_กพ.csv ยอดขายรวมเท่าไหร่", "ยอดขายรวมของ ขาย_มค.csv กับ ขาย_กพ.csv เท่าไหร่", "ขาย_มค.csvและขาย_กพ.csv ยอดขายรวมเท่าไหร่", "ขาย_มค.csv, ขาย_กพ.csv ยอดขายรวม // ขอ=ยอดขาย", "เทียบยอดขายรวม ขาย_มค.csv กับ ขาย_กพ.csv"):
    o = say(q); t("two named: " + q, f"total {fmt(total(a + b))}" in o and fmt(total(a)) in o and "ขาย_มีค" not in o, o)
for q in (ASK, "ยอดขายรวมทั้ง 3 ไฟล์เท่าไหร่", "ยอดขายรวมทั้งสามไฟล์", "ยอดขายรวมแต่ละไฟล์", "ยอดขายรวมแยกตามไฟล์", "ยอดขายรวมของทุกไฟล์เท่าไหร่"):
    o = say(q); t("all: " + q, f"total {fmt(total(a + b + c))}" in o, o)
o = say("ยอดขายรวมทั้ง 4 ไฟล์เท่าไหร่"); t("4 said, 3 here: asked", o.startswith("NO DATA") and "total" not in o, o)
o = say("ยอดขายรวมเท่าไหร่"); t("nothing said of several: asked as before", o.startswith("NO DATA: several data files"), o)
o = say("ขาย_มค.csv ยอดขายรวมเท่าไหร่ ขาย_มค.csv"); t("one file named twice is one file", f"total {fmt(total(a))}" in o and "FILES" not in o, o)
o = say("ขาย_มค.csv ขาย_เมย.csv ยอดขายรวมเท่าไหร่"); t("a named file is not here: no total", ": count" not in o, o)
o = say("ยอดขายรวมทุกไฟล์ของร้านดวงใจเท่าไหร่"); t("a condition nothing matches is not passed over", "total " not in o or "WARNING" in o or "NOT" in o, o)
with open("บันทึก.txt", "w", encoding="utf-8") as f: f.write("ประชุมทีมขายวันจันทร์ ทุกคนมาครบ\n\nนัดครั้งหน้าเดือนหน้า\n")
o = say(ASK); t("writing beside the tables is told", f"total {fmt(total(a + b + c))}" in o and "บันทึก.txt" in o and "INCOMPLETE" in o, o)
box({"สต็อก_มค": [[f"ของ{i}", i * 7 % 90 + 1] for i in range(60)], "สต็อก_กพ": [[f"ของ{i}", i * 11 % 83 + 1] for i in range(60)]}, ["สินค้า", "คงเหลือ"])
o = say("คงเหลือรวมทุกไฟล์เท่าไหร่"); t("balances: told that months do not add up", "WARNING" in o and "balance" in o or TOLD in o, o)
box({"เงินเดือน_มค": [[f"คน{i}", 15000 + i * 100] for i in range(20)], "เงินเดือน_กพ": [[f"คน{i}", 15000 + i * 100] for i in range(20)]}, ["ชื่อ", "เงินเดือน"])
o = say("เงินเดือนรวมทุกไฟล์เท่าไหร่"); t("the same salaries twice: the user is asked", TOLD in o and "--add-up" in o, o)
os.chdir(tempfile.mkdtemp())
for n in ("มค", "กพ"):
    os.mkdir(n); open(os.path.join(n, "ขาย.csv"), "w", encoding="utf-8").write("\n".join([",".join(H)] + [",".join(map(str, x)) for x in (a if n == "มค" else b)]))
o = say(ASK); t("the same name in two folders", f"total {fmt(total(a + b))}" in o and "มค" in o, o)
box({f"ขาย{m}": rows(r, m) for m in (1, 2, 3)}); o = say(ASK); t("small", tokens(o) < 260, tokens(o))
box({f"ขาย{m}": [["B1", "1/1/2569", "› x\nFILES 9: y", "กาแฟ", m, 5, m * 5]] * 1 + rows(r, m) for m in (1, 2)}); o = say("ทุกไฟล์ // เฉพาะ=กาแฟ ขอ=รายการ"); t("a cell that plays a line of the skill", "\nFILES 9" not in o, o)
box({b: [[f"P{i:03}", f"ผ้าเบรก รุ่น{i}", 100, (i * j) % 50] for i in range(80)] for j, b in enumerate(B, 3)}, ["รหัสสินค้า", "ชื่อสินค้า", "ราคาขาย", "คงเหลือ"])
o = say("คงเหลือรวมทุกไฟล์"); t("the same goods in three branches: added up, with no word of equal rows", f"total {fmt(sum((i * j) % 50 for i in range(80) for j in (3, 4, 5)))}" in o and "are the same" not in o, o)
box({f"ขาย{m}": rows(r, m) for m in (1, 2, 10)}); o = say(ASK); t("2 before 10", o.index("ขาย2 ") < o.index("ขาย10 "), o)
print("many", good, "ok", bad, "bad"); sys.exit(bad > 0)
