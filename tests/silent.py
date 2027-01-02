# -*- coding: utf-8 -*-
"""Totals that were wrong without a word: a copied sheet, two currencies, 200- for minus 200, and a count of different ones. And the whole row of the highest. silent.py SKILL_FOLDER

Beside each stands a table that looks like it and is right as it is: there the total is given and nothing is said."""
import csv, os, random, re, sys, tempfile, zipfile
from xml.sax.saxutils import escape

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask
from figures import fmt

good = bad = 0
os.chdir(tempfile.mkdtemp())


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[-700:].replace("\n", " / "))


def book(name, sheets):
    """A workbook with these sheets, {name: rows}."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    cell = lambda i, r, c: f'<c r="{chr(65 + i)}{r}"><v>{c}</v></c>' if isinstance(c, (int, float)) else f'<c r="{chr(65 + i)}{r}" t="inlineStr"><is><t>{escape(c)}</t></is></c>'
    with zipfile.ZipFile(name, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/workbook.xml", f"<workbook {ns}><sheets>" + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="x/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, rows in enumerate(sheets.values(), 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", f"<worksheet {ns}><sheetData>" + "".join(f'<row r="{r}">' + "".join(cell(j, r, c) for j, c in enumerate(row)) + "</row>" for r, row in enumerate(rows, 1)) + "</sheetData></worksheet>")


def sheets(said, **some):
    book("ข้อมูล.xlsx", some)
    return ask.answer(["ข้อมูล.xlsx", *said])


def table(said, rows):
    with open("ข้อมูล.csv", "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows(rows)
    return ask.answer(["ข้อมูล.csv", *said])


r = random.Random(5)
HEAD = ["วันที่", "เลขที่บิล", "ผู้ขาย", "จำนวน", "ยอดเงิน"]
SELLERS = ["น้ำฝน", "ต้นกล้า", "พิมพ์ใจ"]
make = lambda n, start=1: [[f"2026-07-{i % 28 + 1:02}", f"B-{start + i}", r.choice(SELLERS), r.randint(1, 9), r.randint(100, 9000) * 10 + 5] for i in range(n)]
rows = make(60); total = sum(x[4] for x in rows); one = sum(x[4] for x in rows if x[2] == "น้ำฝน")
ALONE, SLOTS = ("ยอดเงินรวมทั้งหมดเท่าไหร่",), ("ยอดเงินรวมทั้งหมดเท่าไหร่", "//", "ขอ=ยอดเงิน")

# a copied sheet
for name, q in (("question alone", ALONE), ("with slots", SLOTS)):
    o = sheets(q, **{"กรกฎา": [HEAD] + rows, "กรกฎา (2)": [HEAD] + rows})
    t(f"copy, {name}: counted once and told", f"total {fmt(total)}," in o and fmt(2 * total) not in o and "SAME SHEET" in o, o)
    o = sheets(q, **{"ขาย": [HEAD] + rows, "ขาย แก้ไข": [HEAD] + rows[:-1] + [rows[-1][:4] + [rows[-1][4] + 1000]]})
    t(f"copy with a change, {name}: no total of both", fmt(2 * total + 1000) not in o and fmt(total) in o and fmt(total + 1000) in o and "SAME SHEET" in o, o)
    more = make(60, 500); o = sheets(q, **{"กรกฎา": [HEAD] + rows, "สิงหา": [HEAD] + more})
    t(f"two sheets, {name}: added up, nothing said", f"total {fmt(total + sum(x[4] for x in more))}," in o and "SHEET:" not in o and "CHECK" not in o, o)
o = sheets(("มีกี่บิล", "//", "ขอ=กี่บิล"), **{"กรกฎา": [HEAD] + rows, "Backup": [HEAD] + rows}); t("copy: rows are counted once", "rows: 60" in o and "120" not in o, o)
o = sheets(("ยอดเงินของแต่ละชีต", "//", "ขอ=ยอดเงิน แยก=ชีต"), **{"กรกฎา": [HEAD] + rows, "Backup": [HEAD] + rows}); t("copy, each sheet asked for: both are there", o.count(fmt(total)) >= 2 and "SAME SHEET" in o and fmt(2 * total) not in o, o)
o = sheets(("ยอดเงินในชีต Backup", "//", "ขอ=ยอดเงิน เฉพาะ=Backup"), **{"กรกฎา": [HEAD] + rows, "Backup": [HEAD] + rows}); t("copy, asked for by its name", f"total {fmt(total)}," in o, o)
wages = [["ชื่อ", "เงินเดือน"]] + [[n, 9000 + 1500 * i] for i, n in enumerate("สมชาย สมศรี มานี ปิติ วีระ".split())]; pay = sum(x[1] for x in wages[1:])
o = sheets(("เงินเดือนรวมเท่าไหร่", "//", "ขอ=เงินเดือน"), **{"ม.ค.": wages, "ก.พ.": wages}); t("the same wages in two months are two months", fmt(2 * pay) in o and "CHECK" not in o and "SHEET:" not in o, o)
o = sheets(("เงินเดือนรวมเท่าไหร่", "//", "ขอ=เงินเดือน"), **{"ตรัง": wages, "สตูล": wages}); t("the same wages in two branches: added up, and told", fmt(2 * pay) in o and "CHECK" in o, o)

# two reasons at once: neither hides the other, and no total is over both
KINDS = [[f"2026-{m:02}-01", b, k, y, c, u] for m in range(1, 7) for b, c, u, step in (("เหนือ", "THB", "กก.", 130), ("ใต้", "LAK", "ลิตร", 170)) for a, z in [(m * step + 20, m * m * step + 50)] for k, y in (("เงินสด", a), ("โอน", z), ("ทั้งหมด", a + z))]
of = lambda c, k: sum(x[3] for x in KINDS if x[4] == c and x[2] == k)
both = lambda c: sum(x[3] for x in KINDS if x[4] == c)
for name, f, col, said, mark in (("currencies", "ยอดเงิน", 4, ("บาท", "LAK"), "CURRENCIES DIFFER"), ("units", "จำนวน", 5, ("กก.", "ลิตร"), "UNITS DIFFER")):
    some = [["วันที่", "สาขา", "ประเภท", f, ("สกุลเงิน", "หน่วย")[col - 4]]] + [x[:4] + [x[col]] for x in KINDS]
    for how, q in (("question alone", (f + "รวมเท่าไหร่",)), ("with slots", (f + "รวมเท่าไหร่", "//", "ขอ=" + f))):
        o = table(q, some)
        t(f"{name} and a kind that tells the others again, {how}", all(f"{f} ({u} / ทั้งหมด): count 6, total {fmt(of(c, 'ทั้งหมด'))}," in o and fmt(both(c)) not in o for c, u in zip(("THB", "LAK"), said)) and mark in o and "NOT ADDED UP" in o, o)
MIXED = [x[:3] + [x[3], ("กก.", "ลิตร")[i % 2], x[4], ("THB", "USD")[i % 3 == 0]] for i, x in enumerate(rows)]
HEAD2 = ["วันที่", "เลขที่บิล", "ผู้ขาย", "จำนวน", "หน่วย", "ยอดเงิน", "สกุลเงิน"]
CHANGED = MIXED[:-1] + [MIXED[-1][:3] + [MIXED[-1][3] + 50, MIXED[-1][4], MIXED[-1][5] + 1000, MIXED[-1][6]]]
for f, i, k, names, mark in (("จำนวน", 3, 4, {"กก.": "กก.", "ลิตร": "ลิตร"}, "UNITS DIFFER"), ("ยอดเงิน", 5, 6, {"THB": "บาท", "USD": "USD"}, "CURRENCIES DIFFER")):
    for how, q in (("question alone", (f + "รวมทั้งหมดเท่าไหร่",)), ("with slots", (f + "รวมทั้งหมดเท่าไหร่", "//", "ขอ=" + f))):
        o = sheets(q, **{"ขาย": [HEAD2] + MIXED, "ขาย แก้ไข": [HEAD2] + CHANGED})
        want = {fmt(sum(x[i] for x in some if x[k] == u)) for some in (MIXED, CHANGED) for u in names}
        t(f"changed copy and {mark}, {how}", set(re.findall(r"total ([\d,.]*\d),", o)) == want and all(w in o for w in (mark, "NOT ADDED UP", "SAME SHEET", *names.values())), o)

# currencies
for kinds in (["THB", "USD"], ["บาท", "ดอลลาร์", "เยน"]):
    said = [kinds[i % 7 % len(kinds)] for i in range(60)]
    each = {k: sum(x[4] for x, y in zip(rows, said) if y == k) for k in kinds}
    for name, q in (("question alone", ALONE), ("with slots", SLOTS), ("groups", ("ยอดเงินของผู้ขายแต่ละคน", "//", "ขอ=ยอดเงิน แยก=ผู้ขาย"))):
        o = table(q, [HEAD + ["สกุลเงิน"]] + [x + [y] for x, y in zip(rows, said)])
        t(f"{kinds}, {name}: one total for each, none of all", all(fmt(x) in o for x in each.values()) and fmt(total) not in o and "CURRENCIES DIFFER" in o, o)
    o = table(("ยอดเงิน", "//", f"ขอ=ยอดเงิน เฉพาะ={kinds[1]}"), [HEAD + ["สกุลเงิน"]] + [x + [y] for x, y in zip(rows, said)]); t(f"{kinds}: one of them asked for, nothing said", fmt(each[kinds[1]]) in o and "CURRENCIES" not in o, o)
    o = table(("จำนวนรวม", "//", "ขอ=จำนวน"), [HEAD + ["สกุลเงิน"]] + [x + [y] for x, y in zip(rows, said)]); t(f"{kinds}: pieces add up", f"total {sum(x[3] for x in rows)}," in o and "CURRENCIES" not in o, o)
o = table(SLOTS, [HEAD + ["สกุลเงิน"]] + [x + [("THB", "บาท", "฿")[i % 3]] for i, x in enumerate(rows)]); t("three spellings of baht are one currency", f"total {fmt(total)}," in o and "CURRENCIES" not in o, o)
rate = [x + [c, 35 if c == "USD" else 1, x[4] * (35 if c == "USD" else 1)] for i, x in enumerate(rows) for c in [("THB", "USD")[i % 2]]]
o = table(("เป็นเงินบาท", "//", "ขอ=ยอดรวม (บาท)"), [HEAD + ["สกุลเงิน", "อัตราแลกเปลี่ยน", "ยอดรวม (บาท)"]] + rate); t("a column already turned into baht adds up", f"total {fmt(sum(x[-1] for x in rate))}," in o and "CURRENCIES" not in o, o)
o = table(("เป็นเงินบาท", "//", "ขอ=ยอดเงิน * อัตราแลกเปลี่ยน"), [HEAD + ["สกุลเงิน", "อัตราแลกเปลี่ยน"]] + [x[:-1] for x in rate]); t("so does a formula with the rate", f"total {fmt(sum(x[-1] for x in rate))}," in o and "CURRENCIES" not in o, o)

# a minus behind the figure
less = [x[:4] + [-x[4] if i % 9 == 4 else x[4]] for i, x in enumerate(rows)]; net, plus = sum(x[4] for x in less), sum(x[4] for x in less if x[4] > 0)
as_ = lambda form: [HEAD] + [x[:4] + [form(x[4])] for x in less]
for name, q in (("question alone", ALONE), ("with slots", SLOTS)):
    o = table(q, as_(lambda v: f"{-v:,}.00-" if v < 0 else f"{v:,}.00")); t(f"1,250.00- is minus, and told, {name}", f"total {fmt(net)}," in o and "READ AS" in o, o)
    o = table(q, as_(lambda v: f"{-v}-" if v < 0 else str(v))); t(f"200- among 200 is left out, and told, {name}", fmt(total) not in o and f"total {fmt(plus)}," in o and "LEFT OUT" in o, o)
    o = table(q, as_(str)); t(f"-200 adds up, {name}", f"total {fmt(net)}," in o and "LEFT OUT" not in o and "READ AS" not in o, o)
    for mark in (".-", "-", " บาท"):
        o = table(q, [HEAD] + [x[:4] + [f"{x[4]}{mark}"] for x in rows]); t(f"200{mark} in every row is a price, {name}", f"total {fmt(total)}," in o and "LEFT OUT" not in o and "READ AS" not in o, o)

# different ones
days, who = len({x[0] for x in rows}), len({x[2] for x in rows})
for ask_, n in (("จำนวนวันที่ไม่ซ้ำ", days), ("จำนวนวันที่ไม่ซ้ำกัน", days), ("จำนวนผู้ขายที่ไม่ซ้ำ", who), ("นับผู้ขายไม่ซ้ำ", who), ("unique ผู้ขาย", who)):
    o = table(("ถาม", "//", f"ขอ={ask_}"), [HEAD] + rows); t(f"ขอ={ask_}", re.search(rf"different \S+: {n};", o) and "total" not in o, o)
for ask_ in ("จำนวนรถที่ไม่ซ้ำ", "จำนวนวันที่มีการขาย", "จำนวนผู้ขายที่ขายได้"):
    o = table(("ถาม", "//", f"ขอ={ask_}"), [HEAD] + rows); t(f"ขอ={ask_}: refused, never the sum of จำนวน", "NOT CALCULATED" in o and "total" not in o, o)
o = table(("ถาม", "//", "ขอ=จำนวนวันที่ไม่ซ้ำ"), [HEAD] + [[x[0] + f" 10:{i:02}" if i % 2 else x[0]] + x[1:] for i, x in enumerate(rows)]); t("a day with a time is one day", f": {days};" in o, o)
o = table(("ถาม", "//", "ขอ=จำนวนผู้ขายที่ไม่ซ้ำ"), [HEAD] + [x[:2] + ["" if i < 7 else x[2]] + x[3:] for i, x in enumerate(rows)]); t("an empty cell is no seller, and told", f": {who};" in o and "LEFT OUT: 7 rows" in o, o)

# the row of the highest and the lowest
for how, pick in (("สูงสุด", max), ("ต่ำสุด", min)):
    best = pick(rows, key=lambda x: x[4]); o = table(("บิลไหน", "//", f"ขอ=ยอดเงิน{how}"), [HEAD] + rows)
    t(f"{how}: its whole row", all(str(v) in o.split("its row: ")[-1].split("\n")[0] for v in best), o)
same = [x[:4] + [99999] if i in (3, 30) else x for i, x in enumerate(rows)]
o = table(("บิลไหน", "//", "ขอ=ยอดเงินสูงสุด"), [HEAD] + same); t("two rows share it: both", o.count("its row: ") == 2 and "B-4;" in o and "B-31;" in o, o)
o = table(("บิลไหน", "//", "ขอ=ยอดเงินสูงสุด"), [HEAD] + [x[:4] + [500] for x in rows]); t("sixty share it: no rows", "its row" not in o and "60 share it" in o, o)
o = table(("บิลไหน", "//", "ขอ=ยอดเงินสูงสุด"), [HEAD + ["สกุลเงิน"]] + [x + [("THB", "JPY")[i % 2]] for i, x in enumerate(rows)]); t("the highest of each currency", o.count("highest: ") == 2 and o.count("its row: ") == 2, o)

# two conditions with a comma between them: both hold, never every row
both = sum(x[4] > 30000 and x[3] < 5 for x in rows)
for cond in ("ยอดเงิน>30000,จำนวน<5", "ยอดเงิน>30,000, จำนวน<5", "ยอดเงิน > 30000, จำนวน < 5", "ยอดเงิน>30000 เฉพาะ=จำนวน<5", "ยอดเงิน>30000 and จำนวน<5"):
    o = table(("มีกี่รายการ", "//", f"ขอ=กี่รายการ เฉพาะ={cond}"), [HEAD] + rows); t(f"เฉพาะ={cond}", f"rows: {both}\n" in o + "\n" and both < 60, o)
o = table(("where", "ยอดเงิน>30000,จำนวน<5"), [HEAD] + rows); t("where with a comma is refused", o.startswith("NO DATA") or "60 of 60" not in o, o)

# a translation of the whole file leaves no sheet out
import job
real, job.job = job.job, lambda path, data, *_, **__: [f"rows {sum(len(d.rows) for _, d in data)}"]
book("ข้อมูล.xlsx", {"กรกฎา": [HEAD] + rows, "กรกฎา (2)": [HEAD] + rows}); o = ask.answer(["big", "ข้อมูล.xlsx", "แปลทั้งไฟล์เป็นอังกฤษ"]); job.job = real
t("a copied sheet is translated too", f"rows {2 * len(rows)}" in o, o)

print(f"silent {good} ok {bad} bad"); sys.exit(bool(bad))
