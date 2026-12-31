# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""Tables with several rows of headings, days side by side, several tables in one sheet, and headings nobody can read. headings.py SKILL_FOLDER [HOW MANY RANDOM TABLES]"""
import csv, io, os, random, re, sys, tempfile, zipfile
from xml.sax.saxutils import escape

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
import ask
from reader import tables

good = bad = 0


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[-700:].replace("\n", " / "))


def write(name, rows, sep=",", merges=()):
    if name.endswith(".xlsx"):
        letter = lambda i: (chr(64 + i // 26) if i > 25 else "") + chr(65 + i % 26)
        cell = lambda i, r, c: "" if c == "" else f'<c r="{letter(i)}{r}"><v>{c}</v></c>' if isinstance(c, (int, float)) else f'<c r="{letter(i)}{r}" t="inlineStr"><is><t>{escape(c)}</t></is></c>'
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        with zipfile.ZipFile(name, "w") as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            z.writestr("xl/workbook.xml", f'<workbook {ns}><sheets><sheet name="งาน" sheetId="1" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="x/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>" + "".join(f'<row r="{r}">' + "".join(cell(i, r, c) for i, c in enumerate(row)) + "</row>" for r, row in enumerate(rows, 1) if any(c != "" for c in row)) + "</sheetData>"
                       + (f"<mergeCells>{''.join(f'<mergeCell ref={chr(34)}{m}{chr(34)}/>' for m in merges)}</mergeCells>" if merges else "") + "</worksheet>")
    elif isinstance(rows, str):
        open(name, "w", encoding="utf-8").write(rows)
    else:
        out = io.StringIO(); csv.writer(out, delimiter=sep, lineterminator="\n").writerows(rows); open(name, "w", encoding="utf-8").write(out.getvalue())


def look(name, *a, **k):
    write(name, *a, **k)
    found = tables(name)
    for x in found or []: x.unread, x.across = getattr(x, 'unread', ''), getattr(x, 'across', False)  # older code has neither
    return found or []


Q = [["สาขา", "ไตรมาส 1", "", "ไตรมาส 2", ""], ["", "เป้า", "จริง", "เป้า", "จริง"], ["ระยอง", 100, 90, 120, 130], ["ตรัง", 200, 210, 220, 180]]
NAMES = ["สาขา", "ไตรมาส 1 · เป้า", "ไตรมาส 1 · จริง", "ไตรมาส 2 · เป้า", "ไตรมาส 2 · จริง"]
DAYS = ["2026-10-%02d" % d for d in range(1, 15)]
WEEK = ["พฤ", "ศ", "ส", "อา", "จ", "อ", "พ"] * 2
ROTA = [["ตารางงานเดือนตุลาคม 2569"], ["", "WEEK 1"] + [""] * 6 + ["WEEK 2"] + [""] * 6 + ["", ""], ["ชื่อ"] + DAYS + ["TOTAL OT", "VL"], [""] + WEEK + ["", ""],
        ["ก้อย"] + ["9-18", "OFF"] * 7 + [4.5, 1], ["บอย"] + ["10-19", "9-18"] * 7 + [12, ""], ["มะลิ"] + ["OFF", "12-21"] * 7 + [3, 2]]
old = os.getcwd()
with tempfile.TemporaryDirectory() as box:
    os.chdir(box)
    try:
        for name, sep in (("ก.csv", ","), ("ข.csv", ";"), ("ค.tsv", "\t"), ("ง.xlsx", None), ("จ.csv", "|")):
            s = look(name, Q, sep)
            t(f"two rows of headings, {name}", s and s[0].head == NAMES and len(s[0].rows) == 2, s and (s[0].head, s[0].rows, s[0].unread))
        s = look("รวม.xlsx", Q, merges=["B1:C1", "D1:E1", "A1:A2"]); t("merged cells across and down", s[0].head == NAMES, s[0].head)
        s = look("สาม.csv", [["", "ปี 2568", "", "", ""], *Q]); t("a title of one cell over two rows of headings", s[0].head[1:] in ([n for n in NAMES[1:]], ["ปี 2568 · " + n for n in NAMES[1:]]), s[0].head)
        out = ask.answer(["รวม.xlsx", "ไตรมาส 2 จริง รวมทุกสาขาเท่าไร"]); t("the total of one named column", "total 310" in out and "ไตรมาส 2 · จริง" in out, out)
        TXT = "หัวตารางแถว 1: [ไตรมาส 1 | ไตรมาส 2]\nหัวตารางแถว 2: [เป้า | จริง | เป้า | จริง]\nระยอง: [100 | 90 | 120 | 130]\n"
        write("ร่าง.txt", TXT); out = ask.answer(["ร่าง.txt", "ระยองไตรมาส 2 จริงเท่าไร"])
        t("lists in brackets are text, sent as they stand", "(2)" not in out and all(l in out for l in TXT.splitlines()), out)
        s = look("ซ้ำ.csv", [["ชื่อ", "ยอด", "", "ชื่อ", "ยอด"], ["นก", 5, "", "ปู", 7], ["มด", 6, "", "แดง", 9]])
        out = ask.answer(["ซ้ำ.csv", "ปูยอดเท่าไร"]); t("two tables side by side: the rows as they stand, no name made up", "(2)" not in out and "could not be read" in out and "ปู|7" in out and "NO DATA" not in out, out)
        write("ไม่มีหัว.csv", [["ทอง", 100, 3], ["เงิน", 200, 4], ["นาก", 300, 5]]); out = ask.answer(["ไม่มีหัว.csv", "ทองเท่าไร"])
        t("no headings at all: the first row is not lost", "could not be read" in out and "ทอง|100|3" in out, out)
        for name in ("ตารางงาน.xlsx", "ตารางงาน.csv"):
            s = look(name, ROTA, merges=["B2:H2", "I2:O2"]); h = s[0].head if s else []
            t(f"days side by side, {name}", len(h) == 17 and h[0] == "ชื่อ" and "2026-10-05" in h[5] and "TOTAL OT" in h and len(s[0].rows) == 3 and s[0].across, (h, s and s[0].unread))
            out = ask.answer([name, "บอยเข้างานกี่โมงวันที่ 5 ตุลาคม 2569"]); t(f"a day among the headings is not told as missing, {name}", "no row is dated" not in out and "NOT CALCULATED" not in out and "บอย" in out and "2026-10-05" in out, out)
            out = ask.answer([name, "TOTAL OT รวมทุกคนเท่าไร"]); t(f"a figure column beside the days, {name}", "19.5" in out, out)
        many = [ROTA[2]] + [[f"คนที่ {i}"] + [f"{8 + i % 5}-{17 + i % 5} กะ{d}" for d in range(14)] + [i, 1] for i in range(1, 160)]
        write("ใหญ่.csv", many); out = ask.answer(["ใหญ่.csv", "คนที่ 77 เข้ากี่โมงวันที่ 5 ตุลาคม 2569"])
        t("a long one: only the day asked for, for every row", "คนที่ 77|10-19 กะ4" in out and "2026-10-06" not in out, out)
        two = [["สินค้า", "จำนวน", "ราคา"], ["ปากกา", 5, 10], ["ดินสอ", 7, 5], [], ["พนักงาน", "ชั่วโมง"], ["นก", 8], ["ปู", 6], ["มด", 4]]
        for name in ("สองตาราง.xlsx", "สองตาราง.csv"):
            s = look(name, two); t(f"two tables one below the other, {name}", [x.head[:2] for x in s] == [["สินค้า", "จำนวน"], ["พนักงาน", "ชั่วโมง"]] and [len(x.rows) for x in s] == [2, 3], [(x.head, x.rows) for x in s])
            out = ask.answer([name, "จำนวนรวมทั้งหมดกี่ชิ้น"]); t(f"the total of the first is not mixed with the second, {name}", "ชั่วโมง 18" not in out and ("total 12" in out or "ปากกา|5" in out), out)
        T = [["วันที่", "สินค้า", "จำนวน", "ยอดเงิน"]] + [[f"{i} ม.ค.", f"ของ{i}ก", i, i * 10] for i in range(1, 61)]
        for name in ("หัว.xlsx", "หัว.csv"):
            for top, n in (([["ร้านสมหมาย สาขาระยอง"], ["รายงานขายเดือนมกราคม"], []], 2), ([["ร้านสมหมาย สาขาระยอง"], [], ["รายงานขายเดือนมกราคม"], ["ผู้จัดทำ แดง"], []], 3), ([["ร้านสมหมาย สาขาระยอง"], ["รายงานขาย"], ["เดือนมกราคม"], ["ผู้จัดทำ แดง"], [], []], 4), ([["ร้านสมหมาย สาขาระยอง"], ["รายงานขายเดือนมกราคม"]], 2), ([["ร้านสมหมาย สาขาระยอง"], []], 1)):
                write(name, top + T); out = ask.answer([name, "ยอดเงินรวมเท่าไร"]); t(f"{n} title lines and the table, {name}", all(r[0] in out for r in top if r) and "total 18,300" in out, out)
            for top in ([["สาขา", "ระยอง"], ["ผู้จัดทำ", "แดง"], []], [["สาขา", "ระยอง"], ["จำนวนคน", 5], []], [["สินค้า", "จำนวน"], ["ก", 5], ["ข", 6], []]):  # two filled columns: not a title, and never added to the table below
                s = look(name, top + T); t(f"a small table above the table stays apart, {name}", len(s) == 2 and len(s[1].rows) == 60, [(x.head, len(x.rows)) for x in s])
        gap = [["สินค้า", "จำนวน"], ["ปากกา", 5], [], ["ดินสอ", 7], ["สมุด", 9]]
        for name in ("ว่าง.xlsx", "ว่าง.csv"):
            s = look(name, gap); t(f"an empty row inside one table cuts nothing, {name}", len(s) == 1 and len(s[0].rows) == 3, [(x.head, x.rows) for x in s])
        for rows in ([["สินค้า", "ราคา", "หมายเหตุ"], ["ทอง", "ไม่ระบุ", "รอราคา"], ["เงิน", 200, ""], ["นาก", 300, ""]], [["ชื่อ", "เบอร์", "ที่อยู่"], ["นก", "ไม่มี", "ตรัง"], ["ปู", "ไม่ให้", "ระยอง"]], [["สาขา", 2567, 2568], ["ตรัง", 5, 6], ["ระยอง", 7, 8]],
                     [["งาน", "เริ่ม", "ส่ง", "ตรวจ"], ["ก", "1/10/2569", "3/10/2569", "5/10/2569"], ["ข", "2/10/2569", "4/10/2569", "6/10/2569"]]):
            s = look("เดี่ยว.csv", rows); t("one row of headings stays one", len(s) == 1 and not s[0].unread and s[0].head == list(map(str, rows[0])) and len(s[0].rows) == len(rows) - 1, (s[0].head, s[0].unread, s[0].rows))
        month = lambda k: [["ชื่อ"] + [str(d) for d in range(1, 32)] + ["OT"]] + [[n] + [["9-18", "OFF", "12-21"][(i + d + k) % 3] for d in range(31)] + [k + i] for i, n in enumerate("ก้อย บอย มะลิ ต้น แนน โอ๋ นิด หน่อย".split())]
        both = [(f"{m}26", month(k)) for k, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())]
        book = {}
        for n, rows in both:
            write("หนึ่ง.xlsx", rows); book[n] = zipfile.ZipFile("หนึ่ง.xlsx").read("xl/worksheets/sheet1.xml")
        with zipfile.ZipFile("ปี.xlsx", "w") as z:
            ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
            z.writestr("xl/workbook.xml", f"<workbook {ns}><sheets>" + "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(book, 1)) + "</sheets></workbook>")
            z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="x">' + "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, 13)) + "</Relationships>")
            for i, n in enumerate(book, 1): z.writestr(f"xl/worksheets/sheet{i}.xml", book[n])
        out = ask.answer(["ปี.xlsx", "OT รวมเดือนตุลาคม"]); t("a month chooses its sheet and code adds it up", "sheet Oct26" in out and "total 100" in out and "## sheet Sep26" not in out, out)
        out = ask.answer(["ปี.xlsx", "วันที่ 5 ตุลาคม บอยเข้างานกี่โมง"]); t("a day in a month chooses its sheet", "sheet Oct26" in out and "บอย|" in out and "no row is dated" not in out and "## sheet Sep26" not in out, out)
        def year(names, f="ชื่อเดือน.xlsx"):  # the same rotas under other names
            with zipfile.ZipFile(f, "w") as z:
                z.writestr("xl/workbook.xml", f"<workbook {ns}><sheets>" + "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1)) + "</sheets></workbook>")
                z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="x">' + "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(names) + 1)) + "</Relationships>")
                for i, x in enumerate(list(book.values())[:len(names)], 1): z.writestr(f"xl/worksheets/sheet{i}.xml", x)
            return f
        given = lambda out: re.findall(r"(?m)^## (?:sheet )?(.+)$", out)
        for names in ("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split(), [f"เดือน {i}" for i in range(1, 13)]):  # no year in the name
            f = year(names)
            for q, k in {"เดือนพฤศจิกายน บอยเข้างานวันที่ 7 กี่โมง": 10, "OT รวมเดือนมีนาคม": 2, "กรกฎาคม 2568 บอย OT เท่าไร": 6}.items():
                out = ask.answer([f, q]); t(f"sheets {names[0]}..., {q}", given(out) == [names[k]], (given(out), out[:300]))
            out = ask.answer([f, "OT รวมเดือนมีนาคม"]); t(f"sheets {names[0]}..., the total of the month", "total 44" in out, out)
            out = ask.answer([f, "OT ของบอย"]); t(f"sheets {names[0]}..., no month told: none is chosen for it", given(out) != [names[0]], given(out))
        two = ["Nov25", "Dec25", "Jan26", "Feb26", "Mar26", "Apr26", "May26", "Jun26", "Nov26", "Dec26"]; out = ask.answer([year(two), "OT รวมเดือนพฤศจิกายน"])
        t("the same month of two years: both are sent", given(out) == ["Nov25", "Nov26"], given(out)); out = ask.answer(["ชื่อเดือน.xlsx", "OT รวมเดือนพฤศจิกายน 2568"]); t("and one when the year is told", given(out) == ["Nov25"], given(out))
        import lookup
        for names in (["Marketing", "Decor", "Sales", "Mayor"], ["มีนา ฝ่ายขาย", "ตุลา ฝ่ายผลิต", "เมษา บัญชี"], ["สรุป", "ข้อมูล", "Nov"]):  # names that only begin like a month
            d = [(n, None) for n in names]; t(f"no months: {names}", lookup.in_time(d, "ยอดเดือนพฤศจิกายน") == (d, "ยอดเดือนพฤศจิกายน"), lookup.in_time(d, "ยอดเดือนพฤศจิกายน"))
        d = [(n, None) for n in ("Jan", "Feb", "Mar")]; t("a month left out chooses nothing", lookup.in_time(d, "ยอดยกเว้นเดือนกุมภาพันธ์")[0] == d); t("a month no sheet has chooses nothing", lookup.in_time(d, "ยอดเดือนธันวาคม")[0] == d); t("two months, two sheets", [n for n, _ in lookup.in_time(d, "ยอดเดือนมกราคมถึงกุมภาพันธ์")[0]] == ["Jan", "Feb"])
        # a name the calling AI wrote behind // stands in a table that goes raw, beside one that can be read
        T = lambda n: [["ชื่อ", "ยอด", "", "ชื่อ", "ยอด"]] + [[f"บอย{i or ''}", i + 3, "", f"แนน{i or ''}", i + 7] for i in range(n)] + [[], ["รหัส", "ชั่วโมง"], ["OFF", 1], ["VL", 8], ["DD", 9]]
        for n in (4, 700):
            write("สองแบบ.xlsx", T(n)); find = lambda q: ask.answer(["สองแบบ.xlsx", q])
            for q in ("บอยยอดเท่าไร // เฉพาะ=บอย", "แนนยอดเท่าไร // ขอ=ยอด เฉพาะ=แนน", "ยอดของแนน // เฉพาะ=ชื่อ=แนน"):
                out = find(q); t(f"{n} rows, {q}: its row is sent, and nothing says that the name is not there", "บอย|3|แนน|7" in out and "is not in the file" not in out and "could not be read" in out, (len(out), out[:500]))
            out = find("สมศรียอดเท่าไร // เฉพาะ=สมศรี"); t(f"{n} rows: a name that stands nowhere is still told", "'สมศรี' is not in the file" in out and "บอย|3" not in out, out[:400])
            out = find("OFF กี่ชั่วโมง // ขอ=ชั่วโมง เฉพาะ=OFF"); t(f"{n} rows: the readable table still answers by itself", "could not be read" not in out and "NOT CALCULATED" not in out and "บอย|3" not in out, out[:400])
            out = find("ชั่วโมงรวมไม่นับ VL // ขอ=ชั่วโมง ไม่นับ=VL"); t(f"{n} rows: a value left out too", "10" in out and "NOT CALCULATED" not in out and "บอย|3" not in out, out[:400])
            out = find("บอย VL กี่ชั่วโมง // ขอ=ชั่วโมง เฉพาะ=บอย"); t(f"{n} rows: a heading of the one and a name of the other", "บอย|3|แนน|7" in out, out[:400])
        keep = dict(book)
        for k, n in enumerate(book):  # every month raw, each with a small readable table below it
            write("หนึ่ง.xlsx", [["ชื่อ", "ยอด", "", "ชื่อ", "ยอด"]] + [[f"บอย{i or ''}", k * 100 + i, "", f"แนน{i or ''}", k * 100 + i + 7] for i in range(60)] + [[], ["รหัส", "ชั่วโมง"], ["OFF", 1], ["VL", 8], ["DD", 9]]); book[n] = zipfile.ZipFile("หนึ่ง.xlsx").read("xl/worksheets/sheet1.xml")
        f = year("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()); book = keep
        out = ask.answer([f, "เดือนพฤศจิกายน ยอดของบอยเท่าไร // เฉพาะ=บอย"]); t("twelve raw sheets, a name and a month: the row of that month", "บอย|1000|แนน|1007" in out and "บอย|0|" not in out and "is not in the file" not in out, (given(out), out[:500]))
        out = ask.answer([f, "ยอดของบอยเท่าไร // เฉพาะ=บอย"]); t("without a month: some are sent and the rest are named", "is not in the file" not in out and ("SHEETS NOT SHOWN" in out or "INCOMPLETE" in out) and "บอย|" in out, (given(out), out[:500]))
        # tables at random: one or two rows of headings, other separators, rows in any order, a title, a total row
        rnd = random.Random(7); wrong = 0; many = int(sys.argv[2]) if len(sys.argv) > 2 else 400
        for n in range(many):
            deep = rnd.random() < 0.6; subs = rnd.choice([["เป้า", "จริง"], ["ขาย", "คืน", "สุทธิ"], ["ชาย", "หญิง"]]); tops = rnd.choice([["ม.ค.", "ก.พ.", "มี.ค."], ["ไตรมาส 1", "ไตรมาส 2"], ["2567", "2568"], ["ภาคเหนือ", "ภาคใต้", "ภาคกลาง", "กรุงเทพ"]])
            first = rnd.choice(["สาขา", "สินค้า", "ชื่อ"]); tail = rnd.choice([[], ["รวมทั้งปี"], ["หมายเหตุ"]])
            if deep:
                rep = rnd.random() < 0.3; a, b = [first], [rnd.choice(["", first]) if rep else ""]
                for x in tops: a += [x] + [x if rep else ""] * (len(subs) - 1); b += subs
                want = [first] + [f"{x} · {y}" for x in tops for y in subs]
                if tail: a += tail; b += [""]; want += tail
                heads_ = [a, b]
            else: want = [first] + [f"{x} {y}" for x in tops for y in subs] + tail; heads_ = [want]
            names = rnd.sample("ระยอง ตรัง เลย ตาก น่าน แพร่ ชลบุรี สตูล ยะลา พังงา กระบี่ ลำปาง".split(), rnd.randint(2, 12))
            body = [[x] + [rnd.choice([rnd.randint(1, 9999), rnd.randint(1, 99) / 4, rnd.randint(1000, 99999)]) if rnd.random() > 0.05 else rnd.choice(["", "-"]) for _ in range(len(tops) * len(subs))] + ([rnd.randint(1, 9)] if tail == ["รวมทั้งปี"] else [rnd.choice(["", "ดี", "รอ"])] if tail else []) for x in names]
            if tail == ["หมายเหตุ"]: body[0][-1] = "ดี"
            for r in body[:1]: r[1:] = [r[i] if r[i] not in ("", "-") or i == len(r) - 1 and tail else 5 for i in range(1, len(r))]
            rnd.shuffle(body); title = [["รายงานประจำปี"]] if rnd.random() < 0.3 else []
            name = rnd.choice(["x.csv", "x.tsv", "x.xlsx", "x.txt"]); sep = {"x.csv": rnd.choice(",;|"), "x.tsv": "\t"}.get(name, "|")
            if name == "x.txt": title = []
            merges = []
            if deep and name == "x.xlsx" and not rep and rnd.random() < 0.7:
                at = len(title) + 1; L = lambda i: chr(65 + i); merges = [f"{L(1 + i * len(subs))}{at}:{L((i + 1) * len(subs))}{at}" for i in range(len(tops))] + [f"A{at}:A{at + 1}"]
            s = look(name, title + heads_ + body, sep, merges=merges)
            right = len(s) == 1 and not s[0].unread and s[0].head == want and [r[0] for r in s[0].rows] == [r[0] for r in body] and all(str(c) == g or isinstance(c, float) and float(g) == c for r, h in zip(body, s[0].rows) for c, g in zip(r, h))
            safe = right or len(s) == 1 and s[0].unread
            if not safe:
                wrong += 1
                if wrong < 6: print("  random", n, name, repr(sep), merges, (title + heads_ + body)[:5], "->", [(x.head, len(x.rows), x.unread) for x in s])
            good += right
            bad += not right and not safe
            if not right and safe: print("  sent as it stands", n, name, s[0].unread, (title + heads_ + body)[:5], merges)
    finally: os.chdir(old)
print("headings", good, "ok", bad, "bad"); sys.exit(bool(bad))
