#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The figures of the web page (web/bridge.py) against figures worked out here from the rows before they were written to a file. web.py SKILL_FOLDER [--make FOLDER]

What is expected never comes from the code of the skill. Files are made as people make them: figures as text with commas or Thai digits, empty cells, หมด, a row of
totals, two units, two currencies, a copied sheet, days of the Buddhist calendar. A figure that is not the expected one fails, and so does a missing warning."""
import base64, csv, datetime, glob, io, json, math, os, random, re, statistics, sys, tempfile, zipfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(os.path.abspath(sys.argv[1]), "scripts")
sys.path[:0] = [os.path.join(ROOT, "web"), SCRIPTS]
os.environ.setdefault("ASK_TODAY", "2027-01-02")
import bridge


def xlsx(path, sheets):
    """A plain workbook; figures as numbers, all else as text."""
    def cell(r, c, v):
        at = chr(65 + c) + str(r)
        return "" if v is None or v == "" else f'<c r="{at}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{at}" t="inlineStr"><is><t>{escape(v)}</t></is></c>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="r{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="r{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, (_, rows) in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "".join(f'<row r="{r}">' + "".join(cell(r, c, v) for c, v in enumerate(row)) + "</row>" for r, row in enumerate(rows, 1)) + "</sheetData></worksheet>")


def write(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


HEAD = ["วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาต่อชิ้น", "สถานะ"]


def sales(r, n, blank=0.0):
    """Rows as they are meant: (day, branch, goods, quantity or None, price, state)."""
    return [(datetime.date(r.choice((2025, 2026)), r.randint(1, 12), r.randint(1, 28)), r.choice(("ตรัง", "กระบี่", "ภูเก็ต", "สงขลา")), r.choice(("หมูปิ้ง", "ข้าวเหนียว", "น้ำเปล่า", "ไก่ทอด", "ส้มตำ")),
             None if r.random() < blank else r.randint(1, 400), round(r.choice((5, 10, 12.5, 35, 1250.75)) * r.randint(1, 4), 2), r.choice(("ส่งแล้ว", "รอส่ง", "ยกเลิก"))) for _ in range(n)]


def written(rows, style):
    """The same rows as somebody typed them."""
    thai = lambda s: s.translate(str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙"))
    day = {"slash": lambda d: f"{d.day}/{d.month}/{d.year + 543}", "words": lambda d: f"{d.day} {bridge.MONTHS[d.month - 1]} {d.year + 543}", "iso": lambda d: d.isoformat()}[style["day"]]
    fig = {"plain": str, "comma": lambda x: f"{x:,}", "thai": lambda x: thai(f"{x:,}"), "raw": lambda x: x}[style["fig"]]
    return [HEAD] + [[day(d), b, g, style["none"] if q is None else fig(q), fig(p), s] for d, b, g, q, p, s in rows]


def expected(rows, c):
    """What the question is worth, from the rows as they were meant: {group or None: figure}."""
    at = {h: i for i, h in enumerate(HEAD)}
    for w in c["where"]:
        i = at[w["col"]]
        if w["how"] == "range":
            a, b = ((datetime.date.fromisoformat(w[k]) if w[k] else None) if i == 0 else (float(w[k]) if w[k] else None) for k in ("from", "to"))
            rows = [r for r in rows if r[i] is not None and (a is None or r[i] >= a) and (b is None or r[i] <= b)]
        else:
            rows = [r for r in rows if (r[i] in w["values"]) == (w["how"] == "in")]
    def one(rows):
        if c["op"] == "count":
            return len(rows)
        i = at[c["col"]]
        v = [r[i] if not c["times"] else None if r[i] is None or r[at[c["times"]]] is None else r[i] * r[at[c["times"]]] for r in rows]
        v = [x for x in v if x is not None]
        if c["op"] == "distinct":
            return len(set(v))
        return {"sum": sum, "mean": lambda v: sum(v) / len(v), "median": statistics.median, "max": max, "min": min}[c["op"]](v) if v else None
    if not rows:
        return {}
    out = {None: one(rows)}
    if c["by"]:
        i, part = at[c["by"]["col"]], c["by"]["part"]
        name = {"": lambda x: x, "month": lambda d: f"{bridge.MONTHS[d.month - 1]} {d.year + 543}", "year": lambda d: str(d.year + 543)}[part]
        by = {}
        for r in rows:
            by.setdefault(name(r[i]), []).append(r)
        out.update({k: one(r) for k, r in by.items()})
    return out


def question(r):
    op = r.choice(list(bridge.OPS))
    col = None if op == "count" else r.choice(("สาขา", "สินค้า", "สถานะ")) if op == "distinct" else r.choice(("จำนวน", "ราคาต่อชิ้น"))
    times = "จำนวน" if col == "ราคาต่อชิ้น" and r.random() < 0.6 else None
    where = []
    for w in r.sample(("สาขา", "สถานะ", "วันที่", "จำนวน"), r.choice((0, 1, 1, 2, 3))):
        if w == "วันที่":
            a = datetime.date(2025, 1, 1) + datetime.timedelta(r.randint(0, 500))
            where.append({"col": w, "how": "range", "from": a.isoformat(), "to": r.choice(("", (a + datetime.timedelta(r.randint(20, 200))).isoformat()))})
        elif w == "จำนวน":
            a = r.randint(1, 200)
            where.append({"col": w, "how": "range", "from": r.choice(("", str(a))), "to": str(a + r.randint(0, 150))})
        else:
            some = ("ตรัง", "กระบี่", "ภูเก็ต", "สงขลา") if w == "สาขา" else ("ส่งแล้ว", "รอส่ง", "ยกเลิก")
            where.append({"col": w, "how": r.choice(("in", "out")), "values": r.sample(some, r.choice((1, 1, 2)))})
    return {"table": 0, "op": op, "col": col, "times": times, "where": where, "by": r.choice((None, None, {"col": "สาขา", "part": ""}, {"col": "สินค้า", "part": ""}, {"col": "วันที่", "part": "month"}, {"col": "วันที่", "part": "year"}))}


def call(what, *given):
    return json.loads(bridge.call(what, json.dumps(given, ensure_ascii=False)))


STYLES = [{"day": "slash", "fig": "plain", "none": "", "ext": "csv"}, {"day": "words", "fig": "comma", "none": "-", "ext": "csv"}, {"day": "iso", "fig": "thai", "none": "", "ext": "csv"}, {"day": "slash", "fig": "raw", "none": "", "ext": "xlsx"},
          {"day": "iso", "fig": "raw", "none": "ไม่ทราบ", "ext": "xlsx"}, {"day": "words", "fig": "comma", "none": "", "ext": "xlsx"}]


def at_random(folder, seeds, each):
    """[(file, question, {group: figure}, how many rows with no quantity it must tell of)]"""
    out = []
    for s in seeds:
        r = random.Random(s)
        style, rows = STYLES[s % len(STYLES)], sales(r, r.choice((12, 60, 300)), r.choice((0, 0.1)))
        path = os.path.join(folder, f"ขาย{s}.{style['ext']}")
        some = written(rows, style)
        xlsx(path, [("ขาย", some)]) if style["ext"] == "xlsx" else write(path, some)
        for _ in range(each):
            c = question(r)
            out.append((path, c, expected(rows, c), any(v not in {r[HEAD.index(w["col"])] for r in rows} for w in c["where"] for v in w.get("values", ()))))
    return out


def plain(s):
    return None if s is None else float(s.replace(",", ""))


def same(a, b):
    return a is b or a is not None and b is not None and abs(a - b) <= max(0.0051, abs(b) * 1e-9)


def check(got, want, gone=False):
    """What is wrong with an answer, or ""."""
    if "no" in got:
        return "" if "ไม่มีค่า" in got["no"] and gone else "refused: " + got["no"]  # a value that the file does not hold is refused, not taken as no rows
    got = got["ok"]
    if not want:
        return "" if got.get("none") and not got["parts"] else "a figure where no row is left"
    if got.get("none"):
        return "no figure"
    if len(got["parts"]) != 1 or not same(plain(got["parts"][0]["value"]), want[None]):
        return f"{[p['value'] for p in got['parts']]} and not {want[None]}"
    for g in got["groups"]:
        if g["name"] not in want or not same(plain(g["parts"][0]["value"]), want[g["name"]]):
            return f"group {g['name']}: {g['parts'][0]['value']} and not {want.get(g['name'], 'there')}"
    return "" if len(got["groups"]) == len(want) - 1 else "groups are missing"


def shown(got, op):
    """The rows that the page lights up have to give the same figure again."""
    if "no" in got or got["ok"].get("none"):
        return ""
    a = call("near", 10 ** 9)["ok"]
    on = [r for r in a["rows"] if r.get("on")]
    v = [float(r["value"].replace(",", "")) for r in on if r["value"] is not None]
    if op == "distinct":
        y = len({" ".join(r["cells"][a["head"].index(got["of_col"])].split()).lower() for r in on} - {""})
    else:
        y = len(on) if op == "count" else {"sum": math.fsum, "mean": statistics.fmean, "median": statistics.median, "max": max, "min": min}[op](v) if v else None
    want = plain(got["ok"]["parts"][0]["value"])
    # every value is shown with two decimals
    if not (y is want or y is not None and want is not None and abs(y - want) <= 0.0051 * max(1, len(v)) and a["shown"] == a["all"] == len(on)):
        return f"the rows shown give {y} and not {want}"
    return taken(got["ok"], op, want) if on else ""


def taken(got, op, want):
    """The workbook to take along: the same figure, out of its own rows, and every warning."""
    a = call("workbook", "=ถาม", "a.csv", ["ได้ยินว่า"])
    if "no" in a:
        return "workbook: " + a["no"]
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(a["ok"]["file"]))) as z:
        top, rows = (ElementTree.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")) for i in (1, 2))
    x = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    said = "\n".join(k.text or "" for k in top.iter(x + "t"))
    v = [float(k.find(x + "v").text) for k in rows.iter(x + "c") if re.fullmatch(r"A\d+", k.get("r")) and k.find(x + "v") is not None]
    f = [k for k in top.iter(x + "c") if k.find(x + "f") is not None]
    if op == "distinct":
        return "" if not f and bridge.show(want) in said else "workbook: the figure is not there"
    y = len(v) if op == "count" else {"sum": math.fsum, "mean": statistics.fmean, "median": statistics.median, "max": max, "min": min}[op](v)
    missing = [k for k in [*got["notes"], *got["says"], "ได้ยินว่า", "=ถาม"] if k not in said]
    return "" if len(f) == 1 and same(y, want) and same(float(f[0].find(x + "v").text), want) and f"A2:A{len(v) + 1})" in f[0].find(x + "f").text and not missing else f"workbook: {y} and not {want}, missing {missing}"


def by_hand(folder):
    """[(name, file, calls, test of the last answer)]: what a wrong total would come from."""
    f = lambda name: os.path.join(folder, name)
    ask = lambda **c: ("ask", {"table": 0, "op": "sum", "col": "จำนวน", "times": None, "where": [], "by": None, **c})
    write(f("หน่วย.csv"), [["สินค้า", "จำนวน", "หน่วย"], ["น้ำมัน", 5, "ลิตร"], ["น็อต", 12, "ชิ้น"], ["จาระบี", 3, "ลิตร"], ["แหวน", 40, "ชิ้น"]])
    write(f("สกุล.csv"), [["ลูกค้า", "ยอดเงิน", "สกุลเงิน"], ["ก", 100, "THB"], ["ข", 20, "USD"], ["ค", 300, "THB"], ["ง", 5, "USD"]])
    write(f("รวม.csv"), [["สินค้า", "จำนวน", "ราคา"], ["ก", 10, 5], ["ข", 20, 7], ["ค", 30, 9], ["รวม", 60, 21]])
    write(f("หมด.csv"), [["สินค้า", "คงเหลือ"], ["ก", "10"], ["ข", "หมด"], ["ค", "7"], ["ง", "3"]])
    write(f("รหัส.csv"), [["รหัสสาขา", "ชื่อสินค้า", "จำนวน"], ["101", "ก", 1], ["102", "ข", 2], ["103", "ค", 4]])
    write(f("ไม่มีชื่อ.csv"), [["", "", "จำนวน"], ["ก", "ข", 1], ["ค", "ง", 2], ["จ", "ฉ", 3]])
    write(f("ใหญ่เล็ก.csv"), [["Name", "qty", "QTY"], ["a", 1, 100], ["b", 2, 200], ["c", 3, 300]])
    write(f("ช่องว่าง.csv"), [["สาขา", "จำนวน"], ["ตรัง", 1], ["ตรัง ", 2], [" ตรัง", 4], ["กระบี่", 8], ["", 16]])
    write(f("ลบ.csv"), [["รายการ", "ยอดเงิน"], ["ขาย", "1,000.50"], ["คืน", "-200.25"], ["ขาย", "(100.25)"], ["ขาย", "50"]])
    write(f("เล็ก.csv"), [["สาร", "ปริมาณ"], ["ก", "0.001"], ["ข", "0.0025"], ["ค", "0.0005"]])
    with open(f("เก่า.csv"), "wb") as w:
        w.write("สาขา,จำนวน\r\nตรัง,3\r\nกระบี่,4\r\nตรัง,5\r\n".encode("cp874"))
    month = [["วันที่", "สินค้า", "จำนวน"]] + [[f"{d}/1/2569", g, q] for d, g, q in ((3, "ก", 10), (4, "ข", 20), (15, "ค", 30), (20, "ก", 40))]
    xlsx(f("สำเนา.xlsx"), [("ม.ค.", month), ("ม.ค. (2)", month)])
    xlsx(f("สองเดือน.xlsx"), [("ม.ค.", month), ("ก.พ.", [month[0]] + [[x[0].replace("/1/", "/2/"), x[1], x[2] + 1] for x in month[1:]])])
    with open(f("เสีย.xlsx"), "wb") as w:
        w.write(b"PK\x03\x04 broken")
    value = lambda want, *notes: lambda a: same(plain(a["ok"]["parts"][0]["value"]), want) and len(a["ok"]["parts"]) == 1 and all(any(n in x for x in a["ok"]["notes"]) for n in notes)
    parts = lambda want: lambda a: {p["unit"]: plain(p["value"]) for p in a["ok"]["parts"]} == want and bool(a["ok"]["notes"])
    return [
        ("two units are never one total", "หน่วย.csv", ask(), parts({"ลิตร": 8, "ชิ้น": 52})),
        ("one unit is a total", "หน่วย.csv", ask(where=[{"col": "หน่วย", "how": "in", "values": ["ลิตร"]}]), value(8)),
        ("the highest for each unit", "หน่วย.csv", ask(op="max"), parts({"ลิตร": 5, "ชิ้น": 40})),
        ("two currencies are never one total", "สกุล.csv", ask(col="ยอดเงิน"), parts({"บาท": 400, "USD": 25})),
        ("two currencies by group", "สกุล.csv", ask(col="ยอดเงิน", by={"col": "ลูกค้า", "part": ""}), lambda a: {g["name"]: [(p["unit"], p["value"]) for p in g["parts"]] for g in a["ok"]["groups"]} == {"ก": [("บาท", "100")], "ข": [("USD", "20")], "ค": [("บาท", "300")], "ง": [("USD", "5")]}),
        ("a row of totals is no item", "รวม.csv", ask(), value(60)),
        ("a row of totals is told", "รวม.csv", None, lambda a: any("แถวรวม" in w for w in a["ok"]["tables"][0]["warn"]) and a["ok"]["tables"][0]["rows"] == 3),
        ("prices of one are no money", "รวม.csv", ask(col="ราคา"), lambda a: value(21, "ไม่ใช่ยอดเงิน")(a) and a["ok"]["times"] == "จำนวน"),
        ("price times quantity", "รวม.csv", ask(col="ราคา", times="จำนวน"), value(460)),
        ("หมด is 0 and told", "หมด.csv", ask(col="คงเหลือ"), value(20, "หมด")),
        ("a sum of codes is told", "รหัส.csv", ask(col="รหัสสาขา"), lambda a: "no" in a or value(306, "รหัส")(a)),
        ("columns with no name are refused", "ไม่มีชื่อ.csv", None, lambda a: "no" in a and "ชื่อ" in a["no"]),
        ("headings that differ in capitals only", "ใหญ่เล็ก.csv", ask(col="qty"), lambda a: "no" in a or value(6)(a)),
        ("the other of them", "ใหญ่เล็ก.csv", ask(col="QTY"), lambda a: "no" in a or value(600)(a)),
        ("spaces make no other branch", "ช่องว่าง.csv", ask(where=[{"col": "สาขา", "how": "in", "values": ["ตรัง"]}]), value(7)),
        ("the empty cell can be picked", "ช่องว่าง.csv", ask(where=[{"col": "สาขา", "how": "in", "values": [""]}]), value(16)),
        ("a value the file does not have", "ช่องว่าง.csv", ask(where=[{"col": "สาขา", "how": "in", "values": ["ตาก"]}]), lambda a: "no" in a),
        ("minus and brackets", "ลบ.csv", ask(col="ยอดเงิน"), lambda a: value(750)(a) or value(850.25, "ไม่มีตัวเลข")(a)),
        ("small figures are not 0", "เล็ก.csv", ask(col="ปริมาณ"), lambda a: a["ok"]["parts"][0]["value"] == "0.004"),
        ("an old Thai file", "เก่า.csv", ask(where=[{"col": "สาขา", "how": "in", "values": ["ตรัง"]}]), value(8)),
        ("a copied sheet counts once", "สำเนา.xlsx", ask(), value(100)),
        ("a copied sheet is told", "สำเนา.xlsx", None, lambda a: any("ครั้งเดียว" in w for w in a["ok"]["tables"][0]["warn"])),
        ("two months are two months", "สองเดือน.xlsx", ask(), value(204)),
        ("days told as read", "สองเดือน.xlsx", ask(by={"col": "วันที่", "part": "month"}), lambda a: [(g["name"], g["parts"][0]["value"]) for g in a["ok"]["groups"]] == [("ม.ค. 2569", "100"), ("ก.พ. 2569", "104")] and any("3 ม.ค. 2569" in n for n in a["ok"]["notes"])),
        ("a broken file", "เสีย.xlsx", None, lambda a: "no" in a),
        ("words are not added up", "รวม.csv", ask(col="สินค้า"), lambda a: "no" in a),
        ("a limit that is no number", "รวม.csv", ask(where=[{"col": "จำนวน", "how": "range", "from": "สิบ", "to": ""}]), lambda a: "no" in a),
        ("a limit turned round", "รวม.csv", ask(where=[{"col": "จำนวน", "how": "range", "from": "9", "to": "2"}]), lambda a: "no" in a),
    ]


def untold():
    """Lines for the AI about a file or a figure that have no Thai words."""
    out = []
    for name in ("copies", "units", "coins", "again", "table", "reader"):
        with open(os.path.join(SCRIPTS, name + ".py"), encoding="utf-8") as f:
            text = f.read()
        for s in re.findall(r'f?"((?:READ AS|COUNTED AS 0|UNIT|LEFT OUT|UNITS DIFFER|CURRENCIES DIFFER|NOT ADDED UP|SAME SHEET|CHECK|hidden sheets)[^\n]*?)"(?=[\])\n:, ]|\s+if|\s*$)', text, re.M):
            k = s
            while re.search(r"\{[^{}]*\}", k):
                k = re.sub(r"\{[^{}]*\}", "7", k)
            if k.startswith(("NOT ADDED UP: the kinds", "LEFT OUT: 7 of 7 rows have")):
                k = {"N": "NOT ADDED UP: the kinds of a tell the same things more than once: 'b' is the sum of 'c'. Give no total of all; give", "L": "LEFT OUT: 7 of 7 rows have no number in a (b: 7). They are not in the figures and were not taken as 0. Tell the user this and which: c"}[k[0]]  # written in several pieces there
            k += "a (add --sheet NAME to read one)" if k.startswith("hidden") else ""
            if re.search("as the question says|change for unknown|adds up prices|was added up once|records and is not shown", k):
                continue  # never come from the page: no question, no .json, no pack
            if bridge.thai(k).startswith("หมายเหตุจากโปรแกรม"):
                out.append(f"no Thai words for ({name}): {k[:110]}")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    folder = sys.argv[sys.argv.index("--make") + 1] if "--make" in sys.argv else tempfile.mkdtemp()
    os.makedirs(folder, exist_ok=True)
    some = at_random(folder, range(1000, 1048), 25)
    bad, last = untold(), None
    for path, c, want, gone in some:
        if path != last:
            last, opened = path, call("open", path)
            if "no" in opened:
                bad.append(f"{os.path.basename(path)} does not open: {opened['no']}")
        got = call("ask", c)
        why = check(got, want, gone) or shown({**got, "of_col": c.get("col")}, c["op"])
        bad += [f"{os.path.basename(path)} {json.dumps(c, ensure_ascii=False)}: {why}"] if why else []
    hand = by_hand(folder)
    for name, file, c, good in hand:
        a = call("open", os.path.join(folder, file))
        a = call(*c) if c else a
        try:
            fine = good(a)
        except (KeyError, IndexError, TypeError):
            fine = False
        bad += [] if fine else [f"{name}: {json.dumps(a, ensure_ascii=False)[:400]}"]
    if "--make" in sys.argv:
        with open(os.path.join(folder, "questions.json"), "w", encoding="utf-8") as f:
            json.dump([[os.path.basename(p), c, [[k, v] for k, v in want.items()]] for p, c, want, _ in some] + [[file, c and c[1], None] for _, file, c, _ in hand], f, ensure_ascii=False)
    print("\n".join(bad[:25]))
    print(f"web {len(some) + len(hand)} questions, {len(bad)} wrong")
    sys.exit(bool(bad))
