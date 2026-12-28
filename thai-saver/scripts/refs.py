# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A number behind หน้า, ข้อ, ตาราง, บท, หมวด: a place in the document (ตามข้อ 4, หน้า 12-13), or a figure (ล่วงหน้า 60 วัน, หัวข้อละ 500 บาท).

Thai puts no space between words, so หน้า also stands at the end of ล่วงหน้า and ข้างหน้า. As in cutting Thai into words, the longest word wins: letters in front that are no word that leads to a place make another word of it.
A unit behind the number makes it a figure too. When neither tells, the number is taken for a figure, because a figure that nobody checked is worse than a doubt too many."""
import re
from words import COUNTED_THINGS, MILLIONS, PACKED, SPANS

N = r"[\d๐-๙]+"
WORDS = "หัวข้อ(?:ที่)?|หน้า|ข้อ|ตาราง(?:ที่)?|บท(?:ที่)?|หมวด(?:ที่)?|ส่วนที่|มาตรา"
LEAD = re.compile("(?:ตาม|ใน|ที่|ดู|จาก|และ|หรือ|กับ|ถึง|ของ|คือ|อ่าน|เห็น|พบ|เปิด|อ้างอิง|อ้าง|ระบุ|ไว้|เลข|ผิด|ขัด|เว้น|นอกจาก|แห่ง|ระเบียบ|สัญญา|ประกาศ|คู่มือ|เอกสาร|ข้อบังคับ|เงื่อนไข|ภาคผนวก|กฎ|กฎหมาย|ฉบับ|เนื้อหา|เรื่อง|กำหนด|บอก|เขียน|อยู่|ได้แก่|เช่น|ว่า|ขอ|สรุป|ย่อ|แปล|เอา|อธิบาย|ช่วย|เฉพาะ|ทำ|หา|ไฟล์|นี้|คัด|ถาม|บน|ท้าย|กลาง|รายละเอียด|ข้อมูล|เพิ่มเติม|เริ่ม|จบ)$")
UNIT = ("วินาที|นาที|ชั่วโมง|ชม\\.?|" + SPANS + "|บาท|สตางค์|" + COUNTED_THINGS + "|" + PACKED + "|ที่|เส้น|ชั้น|กม\\.?|กิโลเมตร|กิโลกรัม|กิโล|เมตร|ซม\\.?|มม\\.?|ไร่|งาน|วา|กก\\.?|กรัม|ลิตร|มล\\.?|ตัน|องศา|"
        "เปอร์เซ็นต์|เท่า|" + MILLIONS + "|คะแนน|รายการ|แห่ง|สาขา|ห่อ|แพ็[คก]|โหล|จุด|แถว|คำ|ฉบับ|หน่วย|บรรทัด|days?|hours?|baht|people")
BEHIND = "ขึ้นไป|ก่อน|ครับ|ค่ะ|คะ|นะ|นับ|หลัง|ต่อ|แรก|ทำการ|ละ|เต็ม|ติดต่อ|เท่านั้น|และ|หรือ|ถ้วน|ถึง|ตาม|โดย|จาก|ใน|เป็น|ถ้า|หาก|เมื่อ|บาท"
FIGURE = re.compile(rf"\s*(?:%|(?:{UNIT})(?=$|\s*[^\s\d๐-๙ก-๙]|\s+(?![\d๐-๙])|{BEHIND})|(?:หน้า|ข้อ)(?!\s*[\d๐-๙]))|,\s?[\d๐-๙]{{3}}", re.I)
REF = re.compile(rf"(?P<w>{WORDS})\s*{N}(?:[./]{N})*(?:\s*[-–]\s*{N}(?:[./]{N})*)?")


def is_place(text, start, end):
    """Whether the word and number at start:end name a place in a document."""
    before = text[:start]
    return not (re.search("[ก-๙]$", before) and not LEAD.search(before) or FIGURE.match(text, end))


def unplaced(text):
    """The text without its references to places, so that only figures are left to check."""
    return REF.sub(lambda m: " " if is_place(text, *m.span()) else m[0], text)


def first_place(pattern, text, flags=0):
    """The first match of the pattern that names a place, or None."""
    return next((m for m in re.finditer(pattern, text, flags) if is_place(text, *m.span())), None)
