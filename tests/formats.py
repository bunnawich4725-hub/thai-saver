"""Files of other programs, and what a file says beside its cells: .ods, the old .xls, .pptx, units in number formats, hidden rows, a text box in a Word table, long .txt. formats.py SKILL_FOLDER"""
import os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), HERE]; sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask, reader, sheets
good = bad = 0
os.chdir(tempfile.mkdtemp())


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:900].replace("\n", " / "))


def say(name, data, *q):
    with open(name, "wb") as f: f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
    return ask.answer([name, *q])


HEAD = ["สินค้า", "สาขา", "จำนวน", "ราคา"]
ROWS = [[f"สินค้า {i}", ["ตรัง", "สตูล"][i % 2], i * 3 + 1, i * 7.25 + 2] for i in range(30)]
ALL = sum(r[2] for r in ROWS)
for end, make in (("ods", sheets.ods), ("xls", sheets.xls)):
    f = "ร้าน." + end
    t(f"{end}: a total", f"total {ALL:,}" in say(f, make([("S", [HEAD] + ROWS)]), "รวมจำนวนทั้งหมดเท่าไร"), open(f, "rb").read(20))
    t(f"{end}: one branch", f"total {sum(r[2] for r in ROWS if r[1] == 'ตรัง'):,}" in ask.answer([f, "รวมจำนวนของตรังเท่าไร"]))
    t(f"{end}: found by its name", "ร้าน." + end in ask.answer(["ร้าน", "รวมจำนวนทั้งหมดเท่าไร"])); os.remove(f)
    out = say(f, make([("ม.ค.", [HEAD] + ROWS), ("ลับ", [HEAD, ["ก", "ข", 9, 9]])], unseen=["ลับ"]), "รวมจำนวนทั้งหมดเท่าไร")
    t(f"{end}: a hidden sheet is told and not counted", f"total {ALL:,}" in out and "hidden sheets not read: ลับ" in out, out)
    out = say(f, make([("S", [HEAD] + ROWS)], hidden=[3, 4]), "รวมจำนวนทั้งหมดเท่าไร")
    t(f"{end}: hidden rows are counted and told", f"total {ALL:,}" in out and "2 rows of sheet 'S' are hidden" in out and "rows 4, 5" in out, out)
    mixed = [[r[0], r[1], (r[2], '0 "กล่อง"' if i % 2 else '0 "ชิ้น"'), r[3]] for i, r in enumerate(ROWS)]
    out = say(f, make([("S", [HEAD] + mixed)]), "รวมจำนวนทั้งหมดเท่าไร")
    t(f"{end}: boxes and pieces are not added up", f"total {ALL:,}" not in out and "กล่อง" in out and "different units" in out, out)
    cash = [[r[0], r[1], r[2], (r[3], '"$"0' if i % 2 else '0 "บาท"')] for i, r in enumerate(ROWS)]
    out = say(f, make([("S", [HEAD] + cash)]), "ราคารวมทั้งหมด")
    t(f"{end}: dollars and baht are not added up", f"total {sum(r[3] for r in ROWS):,.2f}" not in out and "$" in out, out)
    same = [[r[0], r[1], (r[2], '0 "ชิ้น"'), r[3]] for r in ROWS]
    t(f"{end}: one unit all along adds up", f"total {ALL:,}" in say(f, make([("S", [HEAD] + same)]), "รวมจำนวนทั้งหมดเท่าไร"))
long = [[f"ชื่อ{i} " + "ยาว" * 400, "ตรัง", i, i] for i in range(40)]
say("ยาว.xls", sheets.xls([("S", [HEAD] + long)])); t("xls: texts that run over the end of a record", [r[0] for r in reader.workbook("ยาว.xls")[0][2][1:]] == [r[0] for r in long])
t("xls: locked", "locked with a password" in say("ล็อก.xls", sheets.xls([("S", [HEAD] + ROWS)], locked=True), "รวมจำนวน"))
t("xls: damaged", say("เสีย.xls", sheets.xls([("S", [HEAD] + ROWS)])[:900], "รวมจำนวน").startswith("NO DATA: เสีย.xls is not a readable"))
t("ods: damaged", say("เสีย.ods", b"PK\x03\x04junk", "รวมจำนวน").startswith("NO DATA: เสีย.ods is not a readable"))
t("xls: columns with tabs", f"total {ALL:,}" in say("แท็บ.xls", "\n".join("\t".join(map(str, r)) for r in [HEAD] + ROWS).encode("cp874"), "รวมจำนวนทั้งหมดเท่าไร"))
xml = '<?xml version="1.0"?><Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet"><Worksheet ss:Name="S"><Table>' + "".join("<Row>" + "".join(f'<Cell><Data ss:Type="{"String" if isinstance(c, str) else "Number"}">{c}</Data></Cell>' for c in r) + "</Row>" for r in [HEAD] + ROWS) + "</Table></Worksheet></Workbook>"
t("xls: XML of Excel 2003", f"total {ALL:,}" in say("เก่า.xls", xml, "รวมจำนวนทั้งหมดเท่าไร"))
page = "<table><tr><th rowspan=2>สินค้า</th><th colspan=2>จำนวน</th></tr><tr><th>ตรัง</th><th>สตูล</th></tr>" + "".join(f"<tr><td>ของ{i}<td>{i + 1}<td>{i * 2 + 1}</tr>" for i in range(12)) + "</table>"
out = say("เว็บ.xls", page, "รวม จำนวน ตรัง เท่าไร // ขอ=จำนวน · ตรัง"); t("xls: a web page with merged headings", "total 78" in out, out)

deck = sheets.pptx([("รายงานไตรมาส 3", ["ร้านสมหมาย สาขาตรัง"], ""), ("นโยบายคืนสินค้า", ["ลูกค้าคืนสินค้าได้ภายใน 14 วัน นับจากวันรับของ", "ต้องมีใบเสร็จตัวจริง"], "ย้ำเรื่องค่าส่งคืน 60 บาท"),
                    ("ยอดขายตามสาขา", [[["สาขา", "ยอดขาย"], ["ตรัง", "12,500"], ["สตูล", "8,300"], ["พังงา", "9,100"]]], "")] + [(f"แผนงาน {i}", [f"ขั้นตอนที่ {i} เตรียมเอกสารและประชุมทีมงานส่วนกลาง " * 12], "") for i in range(12)])
out = say("สไลด์งาน.pptx", deck, "คืนสินค้าได้ภายในกี่วัน"); t("pptx: a passage with its slide", "14 วัน" in out and "หน้า 2" in out, out)
out = ask.answer(["สไลด์งาน.pptx", "ค่าส่งคืนเท่าไร"]); t("pptx: the notes of the speaker", "60 บาท" in out, out)
out = ask.answer(["สไลด์งาน.pptx", "สไลด์ที่ 2 ว่าอย่างไร"]); t("pptx: a slide by its number", "14 วัน" in out and "ขั้นตอนที่" not in out, out)
out = ask.answer(["สไลด์งาน.pptx", "sum", "ยอดขาย"]); t("pptx: a table adds up", "29,900" in out, out)
t("pptx: damaged", say("เสีย.pptx", b"PK\x03\x04junk", "อะไร").startswith("NO DATA: เสีย.pptx is not a readable PowerPoint"))

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
p = lambda s: f"<w:p><w:r><w:t>{s}</w:t></w:r></w:p>"
box = f"<w:p><w:r><w:t>ค่ามัดจำ</w:t></w:r><w:r><w:pict><w:txbxContent>{p('4,500 บาท')}</w:txbxContent></w:pict></w:r></w:p>"
cells = [["รายการ", "รายละเอียด"], ["ค่าเช่า", "เดือนละ 9,000 บาท"], ["มัดจำ", None]]
doc = f"<w:document {W}><w:body>{p('สัญญาเช่า')}<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{box if c is None else p(c)}</w:tc>" for c in r) + "</w:tr>" for r in cells) + "</w:tbl></w:body></w:document>"
out = say("สัญญา.docx", sheets.pack({"word/document.xml": doc}), "มัดจำเท่าไร"); t("docx: a text box in a cell", "4,500" in out, out)

# a figure that can't be read for certain is no figure, and no other column answers for it
rows = lambda f: "\n".join(["สินค้า;จำนวน;ยอดขาย"] + [f"ของ{i};{i + 1};{f(i)}" for i in range(20)])
for name, f in (("12,50", lambda i: f"{i + 10},50"), ("12 500", lambda i: f"{i + 10} 500"), ("half of them words", lambda i: f"{i + 10}" if i % 2 else "รอสรุป")):
    out = say("เลข.csv", rows(f), "ยอดขายรวมเท่าไร"); t(f"{name}: refused, and not with another column", "total" not in out.replace("total row", "") and "NOT CALCULATED" in out and "ยอดขาย" in out, out)
out = say("เลข.csv", rows(lambda i: f"{i + 1},250.50"), "ยอดขายรวมเท่าไร"); t("1,250.50 is read", "total 215,010" in out, out)
out = say("เลข.csv", rows(lambda i: f"{i + 1},25,000"), "ยอดขายรวมเท่าไร"); t("1,25,000 is read", "total" in out, out)
out = say("เลข.csv", rows(lambda i: "12,50" if i == 3 else str(i)), "ยอดขายรวมเท่าไร"); t("one odd figure among good ones is left out and told", "total 187" in out and "LEFT OUT" in out and "12,50" in out, out)
# rows that add up those above
out = say("ย่อย.csv", "สาขา,จำนวน\nก,5\nข,8\nค,9\nก รวม,22\nง,4\nจ,6", "จำนวนรวมเท่าไร"); t("one column of figures: counted, and told", "ก รวม equals the sum" in out, out)
out = say("คงที่.csv", "วันที่,จำนวน,ยอด\n" + "\n".join(f"{i} ม.ค.,{i},{i * 100}" for i in range(1, 9)), "ยอดรวมเท่าไร"); t("1, 2, 3 at one price is no total", "total 3,600" in out, out)

# a long .txt goes the way of Word
talk = [f"{i // 60:02d}:{i % 60:02d} {['สมชาย', 'มานี'][i % 2]}: {['ส่งของแล้วค่ะ', 'รอลูกค้าโอน', 'ขอเลื่อนนัดช่าง', 'สต็อกใกล้หมด'][i % 4]} {i}" for i in range(1400)]
talk[700] = "11:40 มานี: กุญแจสำรองของโกดังฝากไว้ที่ร้านกาแฟตรงข้าม"
out = say("แชท.txt", "\n".join(talk), "กุญแจสำรองของโกดังอยู่ที่ไหน"); t("txt: one line in a long chat", "ร้านกาแฟตรงข้าม" in out and "ต้นเอกสาร" not in out and "ในไฟล์" in out, out)
rules = "\n\n".join(f"# หมวด {i} {n}\n\n" + "\n\n".join(f"{n}ข้อย่อย {k} ให้แจ้งล่วงหน้า {i + k} วัน ก่อนดำเนินการทุกครั้ง" for k in range(1, 25)) for i, n in enumerate(["การลา", "การเบิก", "การยืม", "การเดินทาง"], 1))
out = say("ระเบียบ.txt", rules, "หมวด 3 ว่าอย่างไร"); t("txt: a part by its number", "การยืมข้อย่อย 1 " in out and "การลาข้อย่อย" not in out, out)
print(f"formats {good} ok {bad} bad")
sys.exit(bool(bad))
