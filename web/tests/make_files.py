"""Made-up files for the tests: no name, price or person here is real. python3 web/tests/make_files.py FOLDER"""
import csv, io, json, os, re, sys, zipfile
from xml.sax.saxutils import escape

CAFE = [["สินค้า", "ผู้ขาย", "หน่วย", "คงเหลือ", "ต้นทุน"], ["เมล็ดกาแฟคั่วกลาง", "ไร่ดอยหมอก", "ถุง", 18, 320], ["เมล็ดกาแฟคั่วเข้ม", "ไร่ดอยหมอก", "ถุง", 12, 310], ["นมสด", "ฟาร์มทุ่งดาว", "ถุง", 40, 46],
        ["นมข้าวโอ๊ต", "ฟาร์มทุ่งดาว", "ถุง", "รอนับ", 89], ["ผงโกโก้", "ร้านลุงชัย", "ถุง", 9, 185], ["ผงชาไทย", "ร้านลุงชัย", "ถุง", 14, 120], ["น้ำตาลทราย", "ร้านลุงชัย", "ถุง", 25, 24], ["ไซรัปวานิลลา", "ร้านลุงชัย", "ถุง", 6, 210]]
SALES = [["วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาขาย", "ยอดขาย"], ["1/3/2569", "บางนา", "ชาไทย", 10, 45, 450], ["1/3/2569", "ลาดพร้าว", "ชาเขียว", 8, 50, 400], ["2/3/2569", "บางนา", "กาแฟ", 12, 60, 720], ["2/3/2569", "ลาดพร้าว", "ชาไทย", 5, 45, 225],
         ["3/3/2569", "บางนา", "ขนมปัง", 7, 35, 245], ["ไม่ทราบ", "บางนา", "กาแฟ", 3, 60, 180], ["4/4/2569", "ลาดพร้าว", "กาแฟ", 9, 60, "ค้างจ่าย"], ["5/4/2569", "บางนา", "ชาเขียว", 4, 50, 200], ["รวม", "", "", 58, "", 2420]]
STAFF = [["ชื่อ", "แผนก", "เงินเดือน", "วันลา"], ["สมชาย ทดสอบ", "ครัว", 15000, 2], ["สมหญิง ทดสอบ", "ครัว", 16000, 0], ["สมศรี ตัวอย่าง", "หน้าร้าน", 14000, 5], ["วิชัย ตัวอย่าง", "หน้าร้าน", 14500, 1], ["มานี สมมติ", "บัญชี", 18000, 3]]
MIXED = [["สินค้า", "หน่วย", "คงเหลือ", "ต้นทุนต่อหน่วย"], ["ข้าวสาร", "กก.", 50, 32], ["น้ำปลา", "ขวด", 24, 28], ["ไข่ไก่", "ฟอง", 300, 4], ["น้ำมันพืช", "ขวด", 12, 55], ["น้ำตาล", "กก.", 20, 25], ["เกลือ", "กก.", "", 12]]


def text(rows, sep=","):
    f = io.StringIO(); csv.writer(f, delimiter=sep).writerows(rows); return f.getvalue()


def xlsx(path, sheets, merges=()):
    col = lambda i: chr(65 + i)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        kinds = "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(sheets) + 1))
        z.writestr("[Content_Types].xml", f'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>{kinds}</Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, (name, rows) in enumerate(sheets.items(), 1):
            body = ""
            for r, row in enumerate(rows, 1):
                cells = "".join(f'<c r="{col(c)}{r}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{col(c)}{r}" t="inlineStr"><is><t>{escape(v)}</t></is></c>' for c, v in enumerate(row) if v != "")
                body += f'<row r="{r}">{cells}</row>'
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{body}</sheetData></worksheet>')


def docx(path, parts):
    body = "".join(f'<w:p>{"<w:pPr><w:pStyle w:val=%s/></w:pPr>" % chr(34) + "" if False else ""}{"<w:pPr><w:pStyle w:val=" + chr(34) + "Heading1" + chr(34) + "/></w:pPr>" if head else ""}<w:r><w:t>{escape(t)}</w:t></w:r></w:p>' for head, t in parts)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')


def pdf(path, lines):
    """One page; with no lines, a page that only draws a box, as a scan has no text."""
    s = "BT /F1 12 Tf 50 750 Td 16 TL " + " ".join(f"({x}) Tj T*" for x in lines) + " ET" if lines else "0 0 200 200 re f"
    objs = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>", "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>", f"<</Length {len(s)}>>stream\n{s}\nendstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"]
    out, at = "%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(out)); out += f"{i} 0 obj{o}endobj\n"
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{a:010} 00000 n \n" for a in at) + f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{x}\n%%EOF"
    open(path, "w", encoding="latin-1", newline="").write(out)


def make(d):
    os.makedirs(d, exist_ok=True)
    put = lambda n, t, enc="utf-8": open(os.path.join(d, n), "wb").write(t if isinstance(t, bytes) else t.encode(enc))
    xlsx(d + "/สต็อกร้านกาแฟ.xlsx", {"สต็อก": CAFE})
    xlsx(d + "/สต็อกร้านกาแฟ.xlsm", {"สต็อก": CAFE})
    put("สต็อกร้านกาแฟ.csv", text(CAFE)); put("สต็อก_cp874.csv", text(CAFE), "cp874"); put("สต็อก.tsv", text(CAFE, "\t"))
    put("สต็อก.json", json.dumps([dict(zip(CAFE[0], r)) for r in CAFE[1:]], ensure_ascii=False))
    put("ยอดขาย.csv", text(SALES)); xlsx(d + "/สองแผ่น.xlsx", {"สต็อก": CAFE, "พนักงาน": STAFF})
    xlsx(d + "/มีหัวเรื่อง.xlsx", {"Sheet1": [["ร้านกาแฟตัวอย่าง"], ["ข้อมูล ณ มีนาคม 2569"], [], *CAFE]})
    put("พนักงาน.csv", text(STAFF)); put("หน่วยต่างกัน.csv", text(MIXED))
    xlsx(d + "/สองสาขา.xlsx", {"มกราคม": [["สินค้า", "จำนวน"], ["ชาไทย", 10], ["กาแฟ", 20]], "กุมภาพันธ์": [["สินค้า", "จำนวน"], ["ชาไทย", 30], ["กาแฟ", "รอนับ"]]})
    docx(d + "/สัญญาเช่า.docx", [(1, "ข้อ 1 ค่าเช่า"), (0, "ค่าเช่าเดือนละ 8,500 บาท ชำระภายในวันที่ 5 ของทุกเดือน"), (1, "ข้อ 2 เงินประกัน"), (0, "ผู้เช่าวางเงินประกัน 17,000 บาท คืนภายใน 30 วันหลังย้ายออก"), (1, "ข้อ 3 สัตว์เลี้ยง"), (0, "ไม่อนุญาตให้เลี้ยงสัตว์ในห้องเช่า")])
    put("คู่มือ.md", "# เปิดเครื่อง\nกดปุ่มสีแดงค้าง 3 วินาที\n\n# ล้างเครื่อง\nล้างด้วยน้ำอุ่นทุกวันหลังปิดร้าน\n"); put("โน้ต.txt", "ร้านเปิด 7 โมงเช้า ปิด 5 โมงเย็น\nหยุดทุกวันจันทร์\n")
    pdf(d + "/rules.pdf", ["Rental rules", "The deposit is 5,000 baht.", "No pets are allowed."]); pdf(d + "/สแกน.pdf", [])
    put("เก่า.xls", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600); put("รูป.jpg", b"\xff\xd8\xff\xe0" + b"\0" * 50); put("เสีย.xlsx", b"PK\x03\x04not a zip"); put("ว่าง.csv", "")
    put("ลึก.json", "[" * 100000 + "]" * 100000)
    import random
    random.seed(7)
    big = [["รหัส", "สินค้า", "หมวด", "คงเหลือ", "ต้นทุน"]] + [[f"P{i:05}", f"สินค้าทดสอบ {i}", random.choice(["เครื่องดื่ม", "ขนม", "ของใช้"]), "รอนับ" if i % 997 == 0 else random.randint(0, 99), random.randint(5, 500)] for i in range(1, 20001)]
    put("ใหญ่.csv", text(big))


if __name__ == "__main__":
    make(sys.argv[1])
