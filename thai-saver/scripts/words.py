# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Thai words that mean the same thing in more than one file, each list once, to be put into a pattern with | around it.

A list belongs here only when two files mean the same by it. A pattern that merely shares a few words with another stays where it is used.
The order inside a list is part of it: a pattern takes the first word that fits."""

# time and money
SPANS = "วัน|คืน|สัปดาห์|อาทิตย์|เดือน|ปี"  # how long something lasts: paper, proof, refs
WEEKDAYS = "จันทร์|อังคาร|พุธ|พฤหัส|ศุกร์|เสาร์|อาทิตย์"  # proof, translated
MONTHS = "มกรา|กุมภา|มีนา|เมษา|พฤษภา|มิถุนา|กรกฎา|สิงหา|กันยา|ตุลา|พฤศจิกา|ธันวา"  # months as people say them: dates, lookup, paper, proof
# counting
SMALL_NUMBERS = "หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ"  # a number written in words: paper, proof
HUNDREDS = "ร้อย|พัน|หมื่น|แสน|ล้าน"  # what a number is multiplied by: figures, lookup, proof
MILLIONS = "ล้าน|แสน|หมื่น|พัน|ร้อย"  # the same from the largest, as a unit behind a number: paper, refs
COUNTED_THINGS = "คน|ราย|ท่าน|ครั้ง|รอบ|ชิ้น|อัน|ตัว|ใบ|เล่ม|แผ่น"  # what a number behind it counts: paper, refs
PACKED = "ชุด|กล่อง|ขวด|ถุง|ห้อง|หลัง|คัน|เครื่อง|ที่นั่ง"  # the same, larger: paper, refs
# headings of a table
IN_STOCK = r"เหลือ|สต็?๊?[อ็]?[กค]|stock|on.?hand"  # a column of what is left: query, worth
GROUPS = "ยี่ห้อ|แบรนด์|รุ่น|สี|สาขา|หมวด|ประเภท|ชนิด|กลุ่ม"  # what rows are grouped by, said before a name: thai
# how rows are chosen
OVER_UNDER = "ต่ำกว่า|น้อยกว่า|มากกว่า|สูงกว่า"  # guard, lookup, thai
REORDER = "ใกล้หมด|ต้องสั่ง|ต้องเติม|ควรสั่ง|ควรเติม"  # what has to be bought: lookup
_order = r"(?<!ค่า)(?<!คน)(?<!ผู้)(?<!งาน)แปล(?:ให้|ทั้ง|ทุก|ไฟล์|เอกสาร|ทีละ|หน่อย|แต่ละ|เป็น|\s*$)|(?:ช่วย|รบกวน|อยากให้|ขอ|จง|เอา)\S{0,12}แปล|เป็น(?:ภาษา|ไทย|อังกฤษ|จีน|ญี่ปุ่น)|(?:หน่อย|ให้ที)|\btranslate\b(?! d)"
_asks = r"อะไร|ไหน|ใคร|กี่|เมื่อไ|เท่าไ|ใด|ทำไม|ผู้แปล|นักแปล|คนแปล|\bwho\b|\bwhich\b|\bwhen\b"
TRANSLATE = rf"^(?=.*(?:{_order}))(?:.|\n)*(?:แปล(?!ว่า|ก|ง)|translate)|^(?!(?:.|\n)*(?:{_asks}))(?:.|\n)*(?:แปล(?!ว่า|ก|ง)|translate)"  # an order to translate, not a question in which somebody translated something: ask, job, wrap
EARNED = "เป็นเงิน|เงิน|มูลค่า|ยอดขาย|รายได้"  # a question for money: heard, slots
JOINS = "และ|กับ|หรือ|รวมถึง|รวมทั้ง"  # between two names or two dates: dates, thai
BUT = "ยกเว้น|เว้นแต่|นอกจาก|เฉพาะ"  # words that turn a rule around: proof

# what goods are counted in
COUNTED_BY = "คน|วัน|ครั้ง|บิล|ปี|เดือน"  # a column of so many of these is neither money nor pieces
PIECES = "แก้ว ถ้วย ขวด กล่อง ถุง ซอง ห่อ แพ็ค แพ็ก แพค ลัง โหล กระป๋อง หลอด ม้วน แผ่น เล่ม ใบ คู่ ชุด ลูก ก้อน เส้น ผืน คัน เครื่อง จาน ชาม ต้น ดอก ฟอง แผง เม็ด กระสอบ ถัง แกลลอน ไม้ หัว ด้าม แท่ง ขีด กิโลกรัม กิโล กก. กก กรัม ลิตร เมตร หน่วย ที่นั่ง ชิ้น อัน ตัว อย่าง".split()
