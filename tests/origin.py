# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""Does an answer from a table name its sheet and row? origin.py SKILL_FOLDER [CASES]. The files are made here, with empty rows and headings above the table, so that a row counted from the first item is a wrong one."""
import os, re, runpy, sys, tempfile, zipfile
from xml.sax.saxutils import escape

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
import wrap

ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:600])


def book(path, sheets):
    """An .xlsx of {name: {row number: cells}}; rows that are not given are not in the file at all, as Excel leaves them out."""
    cell = lambda c, r, v: f'<c r="{chr(65 + c)}{r}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{chr(65 + c)}{r}" t="inlineStr"><is><t>{escape(v)}</t></is></c>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", '<workbook xmlns:r="r"><sheets>' + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="r{i}"/>' for i, n in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", "<Relationships>" + "".join(f'<Relationship Id="r{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, rows in enumerate(sheets.values(), 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", "<worksheet><sheetData>" + "".join(f'<row r="{r}">' + "".join(cell(c, r, v) for c, v in enumerate(cells)) + "</row>" for r, cells in rows.items()) + "</sheetData></worksheet>")


SHOP = {"ม.ค.": {1: ["รายงานสต็อกร้านตัวอย่าง"], 3: ["สินค้า", "หมวด", "ราคา (บาท)", "คงเหลือ (ชิ้น)"], 4: ["มะม่วงกวน", "ขนม", 120, 45], 5: ["ลำไยอบ", "ขนม", 185, 12], 7: ["น้ำพริกเผา", "เครื่องปรุง", 95, 60], 8: ["กะปิ", "เครื่องปรุง", 70, 33], 9: ["ชาตะไคร้", "เครื่องดื่ม", 55, 140]},
        "ก.พ.": {1: ["สินค้า", "หมวด", "ราคา (บาท)", "คงเหลือ (ชิ้น)"], 2: ["มะม่วงกวน", "ขนม", 125, 30], 3: ["ลำไยอบ", "ขนม", 185, 48], 4: ["น้ำพริกเผา", "เครื่องปรุง", 98, 22], 6: ["กะปิ", "เครื่องปรุง", 72, 51], 7: ["ชาตะไคร้", "เครื่องดื่ม", 55, 96]}}
OFFICE = {"พนักงาน": {2: ["ชื่อ", "ตำแหน่ง", "เงินเดือน", "วันลาเหลือ"], 3: ["กมล แสงทอง", "ช่างไฟ", 18500, 6], 4: ["ปรียา วงศ์ดี", "ธุรการ", 16200, 9], 6: ["ธีระ มั่นคง", "ช่างเชื่อม", 21000, 2], 7: ["อรุณ พูลผล", "หัวหน้าช่าง", 28400, 11]},
          "ครุภัณฑ์": {1: ["รายการ", "ห้อง", "มูลค่า (บาท)", "ปีที่ซื้อ"], 2: ["เครื่องพิมพ์", "ธุรการ", 8900, 2567], 3: ["ตู้เย็น", "ครัว", 12500, 2564], 5: ["พัดลมอุตสาหกรรม", "โรงซ่อม", 4300, 2566], 6: ["เครื่องเชื่อม", "โรงซ่อม", 15800, 2565]}}
LIST = "เที่ยวรถ,ปลายทาง,เวลาออก,ค่าโดยสาร (บาท),ที่นั่งว่าง\nR7,หัวหิน,08.30,210,14\nR9,ระยอง,09.15,175,6\n\nR12,โคราช,10.00,240,21\nR15,ตราด,11.30,320,3\n"
# (file, question, answer of the AI, what the line about the place has to say)
CASES = [
    ("shop.xlsx", "มะม่วงกวนเดือน ม.ค. ราคาเท่าไร", "มะม่วงกวนราคา 120 บาท", "ชีต 'ม.ค.' แถว 4"), ("shop.xlsx", "มะม่วงกวนเดือน ก.พ. ราคาเท่าไร", "125 บาท", "ชีต 'ก.พ.' แถว 2"),
    ("shop.xlsx", "ม.ค. กะปิเหลือกี่ชิ้น", "กะปิเหลือ 33 ชิ้น", "ชีต 'ม.ค.' แถว 8"), ("shop.xlsx", "กะปิเหลือกี่ชิ้นใน ก.พ.", "เหลือ 51 ชิ้น", "ชีต 'ก.พ.' แถว 6"),
    ("shop.xlsx", "น้ำพริกเผาราคาเท่าไรใน ม.ค.", "ราคา 95 บาท", "ชีต 'ม.ค.' แถว 7"), ("shop.xlsx", "ชาตะไคร้เหลือกี่ชิ้น", "ชาตะไคร้เหลือ 140 ชิ้นใน ม.ค. และ 96 ชิ้นใน ก.พ.", "ชีต 'ม.ค.' แถว 9; ชีต 'ก.พ.' แถว 7"),
    ("shop.xlsx", "ก.พ. สินค้าไหนเหลือน้อยที่สุด", "น้ำพริกเผาเหลือน้อยที่สุด 22 ชิ้น", "ชีต 'ก.พ.' แถว 4"), ("shop.xlsx", "ม.ค. หมวดขนมมีอะไรบ้าง", "มี 2 รายการ คือ มะม่วงกวน 120 บาท และลำไยอบ 185 บาท", "ชีต 'ม.ค.' แถว 4-5"),
    ("shop.xlsx", "ม.ค. หมวดขนมเหลือรวมกี่ชิ้น", "หมวดขนมเหลือรวม 57 ชิ้น", "ชีต 'ม.ค.' แถว 4-5"), ("shop.xlsx", "ก.พ. เหลือรวมทั้งหมดกี่ชิ้น", "รวม 247 ชิ้น", "ชีต 'ก.พ.' แถว 2-4, 6-7"),
    ("shop.xlsx", "ม.ค. กะปิกับน้ำพริกเผาราคาเท่าไร", "กะปิ 70 บาท น้ำพริกเผา 95 บาท", "ชีต 'ม.ค.' แถว 7-8"), ("shop.xlsx", "ลำไยอบเดือน ก.พ. เหลือเท่าไร", "ลำไยอบเหลือ 48 ชิ้น", "ชีต 'ก.พ.' แถว 3"),
    ("office.xlsx", "ธีระเงินเดือนเท่าไร", "ธีระ มั่นคง เงินเดือน 21,000 บาท", "ชีต 'พนักงาน' แถว 6"), ("office.xlsx", "ปรียาเหลือวันลากี่วัน", "เหลือ 9 วัน", "ชีต 'พนักงาน' แถว 4"),
    ("office.xlsx", "ใครเงินเดือนสูงสุด", "อรุณ พูลผล 28,400 บาท", "ชีต 'พนักงาน' แถว 7"), ("office.xlsx", "กมลทำตำแหน่งอะไร", "กมล แสงทอง เป็นช่างไฟ", "ชีต 'พนักงาน' แถว 3"),
    ("office.xlsx", "ตู้เย็นซื้อปีไหน", "ตู้เย็นซื้อปี 2564", "ชีต 'ครุภัณฑ์' แถว 3"), ("office.xlsx", "เครื่องพิมพ์ราคาเท่าไร", "มูลค่า 8,900 บาท", "ชีต 'ครุภัณฑ์' แถว 2"),
    ("office.xlsx", "ในโรงซ่อมมีอะไรบ้าง", "มีพัดลมอุตสาหกรรมและเครื่องเชื่อม", "ชีต 'ครุภัณฑ์' แถว 5-6"), ("office.xlsx", "ครุภัณฑ์ไหนแพงที่สุด", "เครื่องเชื่อม 15,800 บาท", "ชีต 'ครุภัณฑ์' แถว 6"),
    ("office.xlsx", "พัดลมอุตสาหกรรมอยู่ห้องไหน", "อยู่ที่โรงซ่อม", "ชีต 'ครุภัณฑ์' แถว 5"), ("office.xlsx", "อรุณเหลือวันลาเท่าไร", "อรุณ พูลผล เหลือวันลา 11 วัน", "ชีต 'พนักงาน' แถว 7"),
    ("office.xlsx", "เงินเดือนของกมลกับปรียา", "กมล 18,500 บาท และปรียา 16,200 บาท", "ชีต 'พนักงาน' แถว 3-4"), ("office.xlsx", "ครุภัณฑ์ในโรงซ่อมรวมมูลค่าเท่าไร", "รวม 20,100 บาท", "ชีต 'ครุภัณฑ์' แถว 5-6"),
    ("list.csv", "ไประยองค่ารถเท่าไร", "175 บาท", "แถว 3 ของ list.csv"), ("list.csv", "ไปโคราชออกกี่โมง", "ไปโคราชออก 10.00 น.", "แถว 5 ของ list.csv"),
    ("list.csv", "เที่ยวไหนแพงสุด", "R15 ไปตราด 320 บาท", "แถว 6 ของ list.csv"), ("list.csv", "R7 ไปไหน", "R7 ไปหัวหิน", "แถว 2 ของ list.csv"),
    ("list.csv", "หัวหินกับตราดเหลือที่นั่งเท่าไร", "หัวหินเหลือ 14 ที่ ตราดเหลือ 3 ที่", "แถว 2, 6 ของ list.csv"), ("list.csv", "ที่นั่งว่างรวมทุกเที่ยวกี่ที่", "รวม 44 ที่", "แถว 2-3, 5-6 ของ list.csv"),
    ("list.csv", "เที่ยวไหนที่ว่างน้อยสุด", "ตราด เหลือ 3 ที่", "แถว 6 ของ list.csv"), ("list.csv", "ค่ารถไปโคราช", "โคราช 240 บาท", "แถว 5 ของ list.csv"),
    ("list.csv", "R9 เหลือที่นั่งไหม", "ยังเหลือ 6 ที่", "แถว 3 ของ list.csv"), ("list.csv", "ค่ารถเฉลี่ยเท่าไร", "เฉลี่ย 236.25 บาท", "แถว 2-3, 5-6 ของ list.csv"),
    ("list.csv", "ตราดออกกี่โมง", "11.30 น.", "แถว 6 ของ list.csv"), ("list.csv", "เที่ยวที่ถูกที่สุด", "ระยอง 175 บาท รองลงมาหัวหิน 210 บาท", "แถว 2-3 ของ list.csv"),
]
FILES = {"shop.xlsx": SHOP, "office.xlsx": OFFICE, "list.csv": LIST}
more = runpy.run_path(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "origin_cases.py")); FILES, CASES = {**FILES, **more["FILES"]}, CASES + more["CASES"]


class Service:
    room, think, model, url = 8192, 0, "stand-in", ""
    def call(self, system, prompt, wait, most): return self.says, ""


api = Service()
with tempfile.TemporaryDirectory() as box:
    os.chdir(box)
    for name, x in FILES.items():
        if isinstance(x, dict): book(name, x)
        else:
            with open(name, "w", encoding="utf-8") as f: f.write(x)
    right, doubted = 0, []
    for name, ask, answer, want in CASES:
        api.says = answer
        text = wrap.respond([name, *ask.split()], api)[0]
        m = re.search(r"(?m)^(?:ที่มา|คิดจาก|ให้ดูที่): (.+)$", text)
        good = m and m[1] == want
        right += bool(good)
        if not good: print("  ", ask, "|", answer, "| want", want, "| got", text.replace("\n", " / ")[-260:])
        doubted += [(ask, text.split("\n")[0])] if text.startswith("ยังไม่แน่ใจ") else []
    t(f"sheet and row named {right} of {len(CASES)}", right == len(CASES))
    t("none of these right answers is doubted", not doubted, doubted)
    os.chdir("/")
print("origin", ok, "ok", bad, "bad"); sys.exit(bad > 0)
