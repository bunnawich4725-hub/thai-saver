# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""A table whose unit column holds several units: a total for each unit and none across them. units.py SKILL_FOLDER

Every table is asked as csv, tsv and xlsx, with its rows turned around, its columns in another order and a report's lines on top."""
import csv, io, os, random, re, subprocess, sys, tempfile, zipfile
from xml.sax.saxutils import escape

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(S, "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask

good = bad = 0


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[-600:].replace("\n", " / "))


def write(name, rows):
    if name.endswith(".xlsx"):
        cell = lambda i, r, c: "" if c == "" else f'<c r="{chr(65 + i)}{r}"><v>{c}</v></c>' if isinstance(c, (int, float)) else f'<c r="{chr(65 + i)}{r}" t="inlineStr"><is><t>{escape(c)}</t></is></c>'
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        with zipfile.ZipFile(name, "w") as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            z.writestr("xl/workbook.xml", f'<workbook {ns}><sheets><sheet name="ของ" sheetId="1" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="x/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>" + "".join(f'<row r="{r}">' + "".join(cell(i, r, c) for i, c in enumerate(row)) + "</row>" for r, row in enumerate(rows, 1)) + "</sheetData></worksheet>")
    else:
        out = io.StringIO(); csv.writer(out, delimiter="\t" if name.endswith("tsv") else ",", lineterminator="\n").writerows(rows)
        with open(name, "w", encoding="utf-8") as f: f.write(out.getvalue())


def shapes(rows):
    """The same table, written in other ways."""
    head, body = rows[0], rows[1:]
    turn = [0] + list(range(len(head) - 1, 0, -1))
    pad = [""] * (len(head) - 1)
    yield "", rows
    yield "rows turned around", [head] + body[::-1]
    yield "columns in another order", [[r[i] for i in turn] for r in rows]
    yield "a report on top", [["รายงานสินค้าของร้าน"] + pad, ["ณ วันที่ 31 ธันวาคม 2569"] + pad] + rows


show = lambda x: f"{round(x, 2):,.15g}"
lines = lambda out: [l for l in out.split("\n") if not re.match(r"[^|]*\|[^|]*\|", l) or l.startswith("(all)")]


def total(out, unit, x):
    """Is the figure given for the unit, in a line of totals?"""
    return bool(re.search(rf"\({re.escape(unit)}\): count [\d,]+, total {re.escape(show(x))}(?![\d.,]\d)", out))


def given(out, x):
    """Does the figure go out as a total?"""
    return bool(re.search(rf"(?:total |\|){re.escape(show(x))}(?![\d.,]*\d)(?=,? |\||$|\n)", "\n".join(lines(out))))


A = [["สินค้า", "คงเหลือ", "หน่วย"], ["ผ้าเบรก", 12, "ชิ้น"], ["น้ำมันเครื่อง", 5, "ลิตร"]]
B = [["รายการ", "จำนวน", "หน่วย", "ราคาต่อหน่วย"], ["แป้ง", 10, "กก.", 40], ["น้ำมัน", 3, "ลิตร", 55], ["ไข่", 30, "ฟอง", 4]]
C = [["วัตถุดิบ", "ใช้ไป", "unit"], ["แป้ง", 500, "g"], ["นม", 2, "L"], ["เนย", 250, "g"]]
D = [["รหัส", "รับเข้า", "เบิกออก", "UOM", "ต้นทุนรวม"], ["ก1", 7, 2, "BOX", 700], ["ข2", 40, 11, "PCS", 90], ["ค3", 9, 4, "BOX", 310], ["ง4", 25, 6, "PCS", 45]]
random.seed(7)
KIND = ["น็อต", "สายไฟ", "สีทาบ้าน", "ปูน", "กาว", "ท่อ"]
UNIT = {"น็อต": "ตัว", "สายไฟ": "เมตร", "สีทาบ้าน": "ถัง", "ปูน": "ถุง", "กาว": "หลอด", "ท่อ": "เส้น"}
E = [["ชื่อของ", "สาขา", "คงเหลือ", "หน่วยนับ", "ราคา", "หมายเหตุ"]] + [[f"{k} {i}", random.choice(["ตรัง", "เลย", "น่าน"]), random.randint(3, 400), UNIT[k], random.randint(5, 900), "เก็บในที่แห้ง " * 3 + str(i)] for i in range(180) for k in [random.choice(KIND)]]


def sums(rows, col, unit, keep=lambda r: True):
    i, j, out = rows[0].index(col), rows[0].index(unit), {}
    for r in rows[1:]:
        if keep(r): out[r[j]] = out.get(r[j], 0) + r[i]
    return out


old = os.getcwd()
with tempfile.TemporaryDirectory() as box:
    os.chdir(box)
    try:
        for which, table, col, unit in (("stock", A, "คงเหลือ", "หน่วย"), ("list", B, "จำนวน", "หน่วย"), ("used", C, "ใช้ไป", "unit"), ("in", D, "รับเข้า", "UOM"), ("out", D, "เบิกออก", "UOM"), ("large", E, "คงเหลือ", "หน่วยนับ")):
            each = sums(table, col, unit)
            every = sum(each.values())
            for how, rows in shapes(table):
                for end in ("csv", "tsv", "xlsx"):
                    name = f"ของ.{end}"; write(name, rows)
                    at = f"{which}, {end}, {how}"
                    for q in (f"{col}รวมเท่าไร", f"{col}รวมเท่าไร // ขอ={col}", f"ผลรวมของ{col}ทั้งหมด", f"{col}เฉลี่ยเท่าไร"):
                        out = ask.answer([name, q])
                        t(f"a total for every unit: {at}: {q}", all(total(out, u, x) for u, x in each.items()), out)
                        t(f"no total across units: {at}: {q}", not given(out, every), out)
                        t(f"the units are told: {at}: {q}", "can't be added together" in out, out)
                    for u, x in each.items():  # one unit left: one figure, as ever
                        out = ask.answer([name, f"{col}รวมเท่าไร // ขอ={col} เฉพาะ={u}"])
                        t(f"rows of one unit give one figure: {at}: {u}", re.search(rf"^{col}: count [\d,]+, total {re.escape(show(x))},", out, re.M) and "can't be added" not in out, out)
        # money adds up
        for how, rows in shapes(B):
            for end in ("csv", "tsv", "xlsx"):
                name = f"เงิน.{end}"; write(name, rows)
                for q in ("มูลค่ารวมเท่าไร", "มูลค่ารวมเท่าไร // ขอ=มูลค่า"):
                    out = ask.answer([name, q]); t(f"money across units is one total: {end}, {how}: {q}", re.search(r"ราคาต่อหน่วย \* จำนวน: count 3, total 685,", out) and "can't be added" not in out, out)
        for how, rows in shapes(D):
            write("ทุน.csv", rows)
            for q in ("ต้นทุนรวมเท่าไร", "ต้นทุนรวม // ขอ=ต้นทุนรวม"):
                out = ask.answer(["ทุน.csv", q]); t(f"a column of money is one total: {how}: {q}", "total 1,145" in out and "can't be added" not in out, out)
        F = [["สินค้า", "จำนวน", "หน่วย", "รวม", "ส่วนลด", "ยอดขาย"], ["ดินสอ", 4, "แท่ง", 20, 1, 19], ["กระดาษ", 2, "รีม", 240, 10, 230], ["กาว", 5, "ขวด", 75, 0, 75]]
        write("บิล.csv", F)
        for col, x in (("ส่วนลด", 11), ("ยอดขาย", 324), ("รวม", 335)):
            out = ask.answer(["บิล.csv", f"{col}รวมเท่าไร // ขอ={col}"]); t(f"money without a price beside it: {col}", f"{col}: count 3, total {x}," in out, out)
        # measured by something else than the unit column
        G = [["สินค้า", "จำนวน", "หน่วย", "น้ำหนัก (กก.)", "จำนวนวัน", "คะแนน"], ["ก", 4, "ลัง", 20, 3, 7], ["ข", 2, "ถุง", 24, 5, 9]]
        write("วัด.csv", G)
        for col, x in (("น้ำหนัก (กก.)", 44), ("จำนวนวัน", 8), ("คะแนน", 16)):
            out = ask.answer(["วัด.csv", f"{col}รวมเท่าไร // ขอ={col}"]); t(f"a column with a measure of its own: {col}", re.search(rf"total {x},", out) and "can't be added" not in out, out)
        # one item, and a branch of one unit, in a file of many units
        for end in ("csv", "tsv", "xlsx"):
            write(f"ใหญ่.{end}", E)
            r = E[5]
            out = ask.answer([f"ใหญ่.{end}", f"{r[0]} คงเหลือเท่าไร"]); t(f"one item in a mixed file, {end}", "can't be added" not in out and str(r[2]) in out, out)
            for b in ("ตรัง", "เลย", "น่าน"):
                each = sums(E, "คงเหลือ", "หน่วยนับ", lambda r: r[1] == b)
                for q in (f"คงเหลือสาขา{b}รวมเท่าไร", f"คงเหลือรวม // ขอ=คงเหลือ เฉพาะ={b}"):
                    out = ask.answer([f"ใหญ่.{end}", q]); t(f"each unit of one branch, {end}: {q}", all(total(out, u, x) for u, x in each.items()) and not given(out, sum(each.values())), out)
        # groups
        by = {b: sums(E, "คงเหลือ", "หน่วยนับ", lambda r: r[1] == b) for b in ("ตรัง", "เลย", "น่าน")}
        whole = sums(E, "คงเหลือ", "หน่วยนับ")
        for how, rows in shapes(E):
            for end in ("csv", "tsv", "xlsx"):
                name = f"กลุ่ม.{end}"; write(name, rows)
                for q in ("คงเหลือรวมแยกตามสาขา", "คงเหลือแยกตามสาขา // ขอ=คงเหลือ แยก=สาขา", "สาขาไหนคงเหลือมากที่สุด // ขอ=คงเหลือมากสุด แยก=สาขา"):
                    out = ask.answer([name, q])
                    row = lambda k: next((l for l in out.split("\n") if l.startswith(f"{k}|") and re.match(r"[^|]*\|\d+\|", l)), "")
                    t(f"units inside every group: {end}, {how}: {q}", all(re.search(rf"(?<![\d,.]){re.escape(show(x))} {u}", row(b)) for b in by for u, x in by[b].items()), out)
                    t(f"no sum across units in a group: {end}, {how}: {q}", not any(re.search(rf"(?<![\d,.]){re.escape(show(sum(by[b].values())))}(?![\d,.]*\d)", out) for b in by) and not re.search(rf"(?<![\d,.]){re.escape(show(sum(whole.values())))}(?![\d,.]*\d)", out), out)
                out = ask.answer([name, "คงเหลือแยกตามหน่วยนับ // ขอ=คงเหลือ แยก=หน่วยนับ"])
                t(f"groups by the unit itself: {end}, {how}", all(re.search(rf"^{u}\|\d+\|{re.escape(show(x))}$", out, re.M) for u, x in whole.items()) and show(sum(whole.values())) not in out, out)
        write("ใหญ่.csv", E)
        out = ask.answer(["ใหญ่.csv", "สาขาไหนคงเหลือมากที่สุด // ขอ=คงเหลือมากสุด แยก=สาขา"])
        t("the most is told for each unit", all(re.search(rf"highest \({u}\): {best}, {re.escape(show(by[best].get(u)))}", out) for u in whole for best in [max(by, key=lambda b: by[b].get(u, 0))]), out)
        out = ask.answer(["ใหญ่.csv", "เทียบตรังกับเลย // ขอ=คงเหลือ เทียบ=ตรัง,เลย"])
        t("two sides are compared unit by unit", all(total(out, u, x) for b in ("ตรัง", "เลย") for u, x in by[b].items()) and not any(re.search(rf"(?<![\d,.]){re.escape(show(x))}(?![\d,.]*\d)", out) for x in (sum(by["ตรัง"].values()), sum(by["เลย"].values()), abs(sum(by["ตรัง"].values()) - sum(by["เลย"].values())))), out)
        out = ask.answer(["ใหญ่.csv", "คงเหลือของเลยเป็นกี่เปอร์เซ็นต์ของทั้งหมด // ขอ=สัดส่วนคงเหลือ เฉพาะ=เลย"])
        t("a share is told for each unit", all(f"{show(by['เลย'][u])} of {show(whole[u])} = {by['เลย'][u] * 100 / whole[u]:.1f}%" in out for u in by["เลย"]) and show(sum(whole.values())) not in out, out)
        for end in (["sum", "คงเหลือ"], ["sum", "คงเหลือ", "--by", "สาขา"]):
            out = ask.answer(["ใหญ่.csv", *end]); t(f"the command {' '.join(end)}", show(sum(whole.values())) not in out and all(f"{show(x)}" in out for x in (whole if len(end) == 2 else by["ตรัง"]).values()), out)
        out = ask.answer(["ใหญ่.csv", "ของไหนคงเหลือมากที่สุด // ขอ=คงเหลือมากสุด"]); top = max(E[1:], key=lambda r: r[2])
        t("the most of single rows tells the unit", re.search(rf"{top[0]} \({top[3]}\)[^\n]*, {top[2]}\b", out) and not given(out, sum(whole.values())), out)
        # two ways to write one unit are one unit; a blank beside one unit changes nothing
        write("เขียน.csv", [["ของ", "จำนวน", "หน่วย"], ["แป้ง", 5, "กก."], ["น้ำตาล", 7, "กิโลกรัม"], ["เกลือ", 2, "KG"]])
        out = ask.answer(["เขียน.csv", "จำนวนรวม // ขอ=จำนวน"]); t("กก. and กิโลกรัม are one unit", "จำนวน: count 3, total 14," in out and "can't be added" not in out, out)
        write("ว่าง.csv", [["ของ", "จำนวน", "หน่วย"], ["ก", 5, "ชิ้น"], ["ข", 7, ""], ["ค", 2, "ชิ้น"]])
        out = ask.answer(["ว่าง.csv", "จำนวนรวม // ขอ=จำนวน"]); t("blanks beside one unit", "จำนวน: count 3, total 14," in out, out)
        write("ว่าง.csv", [["ของ", "จำนวน", "หน่วย"], ["ก", 5, "ชิ้น"], ["ข", 7, ""], ["ค", 2, "ลิตร"]])
        out = ask.answer(["ว่าง.csv", "จำนวนรวม // ขอ=จำนวน"]); t("blanks beside two units are told apart", total(out, "ชิ้น", 5) and total(out, "ลิตร", 2) and total(out, "no unit", 7), out)
        # a column called หน่วย that holds parts of an organisation is no unit of measure
        write("งาน.csv", [["ลำดับ", "หน่วย", "จำนวนเครื่อง"], ["1", "บัญชี", 5], ["2", "บุคคล", 7], ["3", "ช่างกล", 2]])
        out = ask.answer(["งาน.csv", "จำนวนเครื่องรวม // ขอ=จำนวนเครื่อง"]); t("departments are no units", "จำนวนเครื่อง: count 3, total 14," in out, out)
        # the same column under a longer heading, and a column that only says what a price or a pack is
        for head in ("หน่วยขาย", "หน่วย/Unit", "หน่วยนับสินค้า", "Sales Unit"):
            for how, rows in shapes([["สินค้า", "คงเหลือ", head]] + A[1:]):
                for end in ("csv", "tsv", "xlsx"):
                    write(f"หัว.{end}", rows)
                    for q in ("คงเหลือรวมเท่าไร", "คงเหลือรวม // ขอ=คงเหลือ"):
                        out = ask.answer([f"หัว.{end}", q]); t(f"a longer heading: {head}, {end}, {how}: {q}", total(out, "ชิ้น", 12) and total(out, "ลิตร", 5) and not given(out, 17), out)
        write("สอง.csv", [["สินค้า", "คงเหลือ", "หน่วยนับ", "ราคา", "หน่วย"], ["ก", 12, "ชิ้น", 4, "บาท"], ["ข", 5, "ลิตร", 6, "บาท"]])
        out = ask.answer(["สอง.csv", "คงเหลือรวม // ขอ=คงเหลือ"]); t("the unit of a price beside the unit of a quantity", total(out, "ชิ้น", 12) and total(out, "ลิตร", 5) and not given(out, 17), out)
        for name, rows in (("a pack size", [["สินค้า", "คงเหลือ", "ขนาดบรรจุ", "หน่วยบรรจุ"], ["ก", 12, 500, "ml"], ["ข", 5, 1, "กก."]]), ("departments", [["รหัส", "หน่วยงาน", "คงเหลือ"], ["a", "บัญชี", 12], ["b", "ช่าง", 5]])):
            write("ไม่ใช่.csv", rows)
            out = ask.answer(["ไม่ใช่.csv", "คงเหลือรวม // ขอ=คงเหลือ"]); t(f"no unit of the quantity: {name}", "คงเหลือ: count 2, total 17," in out, out)
        # months side by side, and their sum
        write("เดือน.csv", [["ของ", "ม.ค.", "ก.พ.", "รวม", "หน่วย"], ["ก", 5, 6, 11, "ลัง"], ["ข", 7, 1, 8, "ถุง"]])
        for col, x, y in (("ม.ค.", 5, 7), ("รวม", 11, 8)):
            out = ask.answer(["เดือน.csv", f"{col} // ขอ={col}"]); t(f"a count under another heading: {col}", total(out, "ลัง", x) and total(out, "ถุง", y), out)
        # a stock card: the unit in the first column, the file's own total row, times, two sides
        H = [["วันที่", "สินค้า", "รับ", "จ่าย", "ยอดคงเหลือ", "หน่วย"], ["2026-11-01", "แป้ง", 10, 3, 7, "ถุง"], ["2026-11-05", "นม", 20, 5, 15, "ลิตร"], ["2026-12-01", "แป้ง", 8, 2, 13, "ถุง"], ["2026-12-09", "นม", 6, 1, 20, "ลิตร"]]
        write("บัตร.csv", H)
        for col, x, y, z in (("รับ", 18, 26, 44), ("จ่าย", 5, 6, 11), ("ยอดคงเหลือ", 20, 35, 55)):
            out = ask.answer(["บัตร.csv", f"{col}รวม // ขอ={col}"]); t(f"a stock card: {col}", total(out, "ถุง", x) and total(out, "ลิตร", y) and not given(out, z), out)
        out = ask.answer(["บัตร.csv", "รับรวมเดือนธันวาคม 2569 เท่าไร"]); t("one month of a stock card", total(out, "ถุง", 8) and total(out, "ลิตร", 6) and not given(out, 14), out)
        out = ask.answer(["บัตร.csv", "เทียบแป้งกับนม // ขอ=รับ เทียบ=แป้ง,นม"]); t("sides of different units are not taken from each other", total(out, "ถุง", 18) and total(out, "ลิตร", 26) and "more by" not in out, out)
        out = ask.answer(["บัตร.csv", "แป้งรับรวมเท่าไร"]); t("one item of a stock card", "รับ: count 2, total 18," in out and "can't be added" not in out, out)
        out = ask.answer(["บัตร.csv", "รับเฉลี่ยต่อเดือนเท่าไร"]); t("an average for each month stays within a unit", not given(out, 44) and "= 22" not in out and "= 9" in out and "= 13" in out, out)
        write("หน้า.csv", [["หน่วย", "สินค้า", "คงเหลือ"], ["ชิ้น", "ผ้าเบรก", 12], ["ลิตร", "น้ำมัน", 5], ["ชิ้น", "หัวเทียน", 8], ["", "รวม", 25]])
        out = ask.answer(["หน้า.csv", "คงเหลือรวมเท่าไร // ขอ=คงเหลือ"]); t("the unit stands in the first column", total(out, "ชิ้น", 20) and total(out, "ลิตร", 5) or "รวม" in out, out)
        # a table in a document too long to send whole
        para = lambda x: f"<w:p><w:r><w:t>{x}</w:t></w:r></w:p>"
        table = [["วัสดุ", "จำนวน", "หน่วย", "ราคา"], ["ปูน", 20, "ถุง", 100], ["เหล็ก", 7, "เส้น", 50], ["ตะปู", 9, "ถุง", 10], ["ลวด", 4, "เส้น", 5], ["กาว", 6, "ถุง", 2]]
        body = "".join(para(f"ข้อ {i} การดูแลอาคารและระเบียบของสำนักงานข้อที่ {i} " * 4) for i in range(1, 30)) + para("รายการวัสดุคงคลัง") + "<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{para(c)}</w:tc>" for c in r) + "</w:tr>" for r in table) + "</w:tbl>"
        with zipfile.ZipFile("เล่ม.docx", "w") as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            z.writestr("word/document.xml", f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')
        for q in ("จำนวนวัสดุคงคลังรวมเท่าไร", "วัสดุคงคลังมีทั้งหมดเท่าไร"):
            out = ask.answer(["เล่ม.docx", q])
            t(f"a table in a document: {q}", not re.search(r"(?<![\d,.])46(?![\d,.])", out) and re.search("35 ถุง|\\(ถุง\\): count 3, total 35", out) and re.search("11 เส้น|\\(เส้น\\): count 2, total 11", out), out[-900:])
        # as a person runs it
        write("ของ.csv", A)
        r = subprocess.run([sys.executable, os.path.join(S, "scripts", "ask.py"), "ของ.csv", "คงเหลือรวมเท่าไร"], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
        t("run as a command", r.returncode == 0 and total(r.stdout, "ชิ้น", 12) and total(r.stdout, "ลิตร", 5) and not given(r.stdout, 17), r.stdout + r.stderr)
    finally:
        os.chdir(old)
print(f"{good} of {good + bad} passed")
sys.exit(bad > 0)
