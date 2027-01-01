"""The lines of thai saver 2.0 in plain Thai, each with how serious it is.

2.0 writes its notes for an AI, in English. Here no AI stands in between, so every line is turned into Thai or left out on purpose.
Kinds: "stop" no figure can be given, "warn" the figure may not be what was asked, "info" how the question was read."""
import re

_Q = r"'(.+?)'"
# parts of a line that come inside other lines
WORDS = [(re.compile(a), b) for a, b in (
    (r"(\d+) rows:", r"\1 แถว:"),
    (r"no cost column", "ไม่มีช่องต้นทุน"), (r"no selling price column", "ไม่มีช่องราคาขาย"), (r"the file has ", "ในไฟล์"),
    (r"more than one price that could be meant", "มีราคามากกว่าหนึ่งช่อง"), (r"more than one price could be meant", "มีราคามากกว่าหนึ่งช่องที่อาจหมายถึง"),
    (r"more than one column could be the quantity", "มีมากกว่าหนึ่งช่องที่อาจเป็นจำนวน"), (r"more than one column could be meant", "มีมากกว่าหนึ่งช่องที่อาจหมายถึง"),
    (r"more than one column could count them", "มีมากกว่าหนึ่งช่องที่อาจบอกจำนวน"),
    (r"no column tells what is in stock", "ไม่มีช่องที่บอกของคงเหลือ"), (r"no column tells how many were sold", "ไม่มีช่องที่บอกว่าขายไปเท่าไร"),
    (r"no column tells how many of (?:one go into the other|them each row has)", "ไม่มีช่องที่บอกว่ามีกี่หน่วย"), (r"no column tells how many", "ไม่มีช่องที่บอกจำนวน"), (r"no column tells", "ไม่มีช่องที่บอก"),
    (r"no field of the file tells how many", "ไม่มีช่องที่บอกจำนวน"), (r"its fields are", "ช่องที่มีคือ"), (r"may count something else", "อาจนับอย่างอื่น"),
    (r"it holds words, not numbers", "ช่องนี้เป็นข้อความ ไม่ใช่ตัวเลข"), (r"it has no numbers", "ช่องนี้ไม่มีตัวเลข"),
    (r"its rows use different units", "แต่ละแถวใช้หน่วยต่างกัน"), (r"which can't be added or compared as they stand", "จึงรวมหรือเทียบกันตรงๆ ไม่ได้"),
    (r"(\d+) rows? with no unit", r"\1 แถวไม่มีหน่วย"), (r"(\d+) rows? '(.*?)'", r"\1 แถวเป็น “\2”"),
    (r"the figure, because", "เพราะ"), (r"profit, because", "กำไร เพราะ"), (r"\bbecause\b", "เพราะ"),
    (r"is for one piece, so adding up that column is not the answer", "เป็นราคาต่อชิ้น จะบวกกันตรงๆ ไม่ได้"),
    (r"the names in the question can be paired in more than one way: ask for them one at a time", "ชื่อในคำถามจับคู่ได้หลายแบบ ลองถามทีละชื่อ"),
    (r"the question leaves something out \((.*?)\s*\.\.\.\), but no name or value in the file matches what follows", r"คำถามบอกให้ตัดบางอย่างออก (\1) แต่ไม่พบสิ่งนั้นในไฟล์"),
    (r"it is not clear whether '(.+?)' is also left out or is what to keep", r"ไม่แน่ใจว่าให้ตัด “\1” ออกด้วย หรือให้นับเฉพาะสิ่งนี้"),
    (r"it is not clear which field '(.+?)' is about", r"ไม่แน่ใจว่า “\1” หมายถึงช่องไหน"),
    (r"the condition '(.+?)' has not been worked out", r"ยังคิดเงื่อนไข “\1” ไม่เป็น"),
    (r"no row fits all of: (.+?)(?=\. |$)", r"ไม่มีแถวไหนตรงครบทุกคำ: \1"),
    (r"no name or value in the file matches '(.+?)'", r"ไม่พบ “\1” ในไฟล์"),
    (r"no row is dated (.+?); the dates in the file run from (.+?) to (.+?)(?=\. |$)", r"ไม่มีแถวของ \1 ในไฟล์มีวันที่ตั้งแต่ \2 ถึง \3"),
    (r"the question says '(.+?)' without a year, and the file has it in more than one: (.+?)\. Ask which year, or ask again with one", r"“\1” มีในไฟล์หลายปี (\2) ใส่ปีในคำถามแล้วถามใหม่"),
    (r"no row(?: for '(.+?)')? fits (.+?)(?=\. |$)", lambda m: f"ไม่มีแถว{f'ของ “{m[1]}” ' if m[1] else ''}ที่ตรงกับ {m[2]}"),
    (r"no name in the question", "ไม่มีชื่อในคำถาม"), (r"Nothing was (?:added up|calculated)[^.;]*[.;]?", ""), (r"Ask the user which(?: is meant)?", "บอกชื่อช่องที่ต้องการ แล้วถามใหม่"), (r"Ask the user", ""),
    (r"(?:Say so|Say which one you give|Tell the user(?: this| what the figures are)?|or tell the user|tell the user(?: why)?|Say how many)[^.;]*[.;]?", ""),
    (r"\bnot (?=\d)", "ไม่ใช่ "), (r"\bfrom (?=\d)", "ตั้งแต่ "), (r"\buntil (?=\d)", "ถึง "), (r"(?<=\d) to (?=\d)", " ถึง "), (r" or (?=\d)", " หรือ "), (r"(?<=\d) and (?=[<>])", " และ "), (r"\band (\d+) more\b", r"และอีก \1"),
)]
LINES = [(re.compile(a), kind, b) for a, kind, b in (
    (rf"READ AS: {_Q} in the question as the field '?(.+?)'?\. Say so", "info", r"อ่าน “\1” เป็นช่อง \2"),
    (rf"READ AS: {_Q} in the question as '(.+?)' in the file", "info", r"อ่าน “\1” เป็น “\2” ตามที่เขียนในไฟล์"),
    (rf"READ AS: {_Q} in the question as a column that is left out of the figure", "info", r"ไม่ได้รวมช่องที่คำถามบอกให้ตัดออก (\1)"),
    (rf"READ AS: {_Q} in the question: more than one field could be it, (.+?)\. Give", "warn", r"“\1” อาจหมายถึงได้หลายช่อง: \2"),
    (rf"READ AS: {_Q} in the question as (.+?)\. Say so", "info", r"อ่าน “\1” เป็น \2"),
    (r"READ AS: the question as (.+?)\. Say so", "info", r"คิดด้วยสูตร \1"),
    (r"READ AS: the file has no cost column; the figure uses '(.+?)'", "warn", r"ไฟล์ไม่มีช่องต้นทุน ยอดนี้คิดจาก “\1” แทน"),
    (r"READ AS: no column tells how many were sold, so the profit is what comes in if all of '(.+?)' is sold", "warn", r"ไฟล์ไม่มีช่องจำนวนที่ขาย กำไรนี้คือถ้าขาย “\1” ได้หมด"),
    (rf"CHECK: {_Q} is not in the (?:file|document)\. The nearest name there is (.+?), which", "stop", r"ไม่พบ “\1” ในไฟล์ ชื่อที่ใกล้ที่สุดคือ \2"),
    (rf"CHECK: {_Q} is not in the document", "warn", r"ไม่พบคำว่า “\1” ในเอกสาร ส่วนด้านล่างคือส่วนที่ใกล้ที่สุด"),
    (rf"CHECK: {_Q} in the question was not used to choose rows", "warn", r"ไม่ได้ใช้คำว่า “\1” เลือกแถว"),
    (rf"CHECK: {_Q} is also the name of a row here", "warn", r"“\1” เป็นชื่อแถวในไฟล์ด้วย แต่ครั้งนี้อ่านเป็นคำทั่วไป ถ้าหมายถึงแถวนั้น ให้ถามว่า “ของ\1”"),
    (rf"CHECK: the row {_Q} has '(.+?)' in it and was counted as an item", "warn", r"แถว “\1” มีคำว่า “\2” แต่นับเป็นรายการหนึ่ง ตรวจว่าเป็นแถวยอดรวมหรือเปล่า"),
    (rf"CHECK: {_Q} is the price of one, not money\. (.+?) over the same rows: total ([\d,.-]+)", "warn", r"“\1” เป็นราคาต่อหน่วย บวกกันแล้วไม่ใช่ยอดเงิน ถ้าต้องการยอดเงิน \2 = \3"),
    (rf"CHECK: {_Q} is the price of one, not money", "warn", r"“\1” เป็นราคาต่อหน่วย บวกกันแล้วไม่ใช่ยอดเงิน"),
    (r"CHECK: total (.+?) adds up prices of one, not money", "warn", r"ยอดรวมของ \1 คือการบวกราคาต่อหน่วย ไม่ใช่ยอดเงิน"),
    (rf"CHECK: {_Q} was added up once for each row, because no column tells how many", "warn", r"บวก “\1” แถวละหนึ่งครั้ง เพราะไฟล์ไม่มีช่องจำนวน ถ้าเป็นราคาต่อชิ้น ยอดนี้ไม่ใช่มูลค่าของทั้งหมด"),
    (rf"CHECK: {_Q} was added up once for each row\. If it is for one piece, the total is (.+?): ([\d,.-]+)", "warn", r"บวก “\1” แถวละหนึ่งครั้ง ถ้าเป็นราคาต่อชิ้น ยอดที่ถูกคือ \2 = \3"),
    (rf"CHECK: {_Q} is not taken off in the figure", "warn", r"ยอดนี้ยังไม่ได้หัก “\1”"),
    (rf"CHECK: {_Q} is for one (.+?), and no column tells how many", "warn", r"“\1” คิดต่อ 1 \2 และไฟล์ไม่บอกว่ามีกี่\2 ยอดนี้จึงเป็นของ 1 \2 เท่านั้น"),
    (r"CHECK: the question names no column of the file", "warn", "คำถามไม่ได้บอกชื่อช่อง ดูให้ตรงก่อนใช้ว่ายอดนี้มาจากช่องไหน"),
    (r"CHECK: change for unknown name: (.+)", "warn", r"มีบันทึกการเปลี่ยนแปลงของชื่อที่ไม่อยู่ในตาราง: \1"),
    (r"CHECK: the headings of this table could not be read for certain", "warn", "อ่านหัวตารางได้ไม่แน่ชัด จึงยังไม่คำนวณให้ ด้านล่างคือแถวตามที่อยู่ในไฟล์"),
    (r"NOT APPLIED: 'per (.+?)' in the question", "warn", r"ยังคิดเฉลี่ยต่อ\1ไม่ได้ ค่าเฉลี่ยที่แสดงเป็นเฉลี่ยต่อแถว"),
    (r"NOT APPLIED: (.+?) in the question", "warn", r"ยังไม่ได้ใช้เงื่อนไข \1 ยอดนี้อาจรวมแถวที่ไม่ตรง"),
    (r"NOT APPLIED: (.+)", "warn", r"ยังไม่ได้ใช้: \1"),
    (r"NOT ADDED UP: the kinds of (.+?) tell the same things more than once: '(.+?)' is the sum of (.+?)\. Give", "warn", r"ไม่รวมยอดให้ เพราะในช่อง \1 “\2” คือผลรวมของ \3 อยู่แล้ว ถ้ารวมจะนับซ้ำ"),
    (r"NOT ADDED UP: the kinds of (.+?) tell the same things more than once: '(.+?)' has the same total as '(.+?)'", "warn", r"ไม่รวมยอดให้ เพราะในช่อง \1 “\2” กับ “\3” ยอดเท่ากัน อาจเป็นของชุดเดียวกัน"),
    (r"UNITS DIFFER: (.+?) is in (\d+) units, see (.+?); they", "warn", r"ช่อง \1 มี \2 หน่วย (ดูช่อง \3) จึงแยกยอดตามหน่วย ไม่รวมกัน"),
    (r"UNIT: (.+?) is written in different words \((.+)\); all were counted", "warn", r"ช่อง \1 เขียนหน่วยไม่เหมือนกัน (\2) ยอดนี้นับเป็นชิ้นเดียวกันทั้งหมด"),
    (r"UNIT: (.+?) is written with '(.+?)' in (\d+) rows and with no unit in the others", "warn", r"ช่อง \1 เขียนหน่วย “\2” แค่ \3 แถว แถวอื่นไม่เขียน ยอดนี้ถือว่าเป็นหน่วยเดียวกัน"),
    (r"COUNTED AS 0: (\d+) rows where (.+?) is (.+?), as the question says: (.+)", "info", r"นับ \1 แถวเป็น 0 ตามที่คำถามบอก: \4"),
    (r"COUNTED AS 0: (\d+) rows where (.+?) says sold out \(หมด\): (.+)", "info", r"นับ \1 แถวที่ช่อง \2 เขียนว่าหมดเป็น 0: \3"),
    (r"WARNING: sheet '(.+?)' has (\d+) formula cells with no saved result", "warn", r"แผ่น “\1” มี \2 ช่องที่เป็นสูตรแต่ไม่มีผลลัพธ์ในไฟล์ ยอดจึงขาดช่องเหล่านี้ เปิดใน Excel กดบันทึก แล้วเลือกไฟล์ใหม่"),
    (r"hidden sheets not read: (.+?) \(add", "warn", r"ไม่ได้อ่านแผ่นที่ซ่อนอยู่: \1"),
    (r"SHEETS NOT SHOWN, ask again with --sheet NAME if the answer may be there: (.+)", "warn", r"ยังมีแผ่นอื่นที่ไม่ได้ใช้ตอบ: \1"),
    (r"INCOMPLETE: only (\d+) of (\d+) rows are below", "warn", r"แสดงได้แค่ \1 จาก \2 แถว ที่ใกล้คำถามที่สุด"),
    (r"INCOMPLETE: the request needs the whole file", "warn", "คำขอนี้ต้องอ่านทั้งไฟล์ ซึ่งต้องใช้ AI และยังปิดอยู่ ด้านล่างเป็นเพียงบางส่วนของไฟล์"),
    (r"INCOMPLETE: (\d+) sheets have days as columns and none is named in the question: (.+?)\. Ask", "stop", r"มี \1 แผ่นที่วันอยู่เป็นช่อง บอกชื่อแผ่นในคำถามด้วย: \2"),
    (r"INCOMPLETE:", "warn", "แสดงได้เพียงบางส่วน"),
    (r"total row written in the file \(not counted as an item\): (.+)", "info", r"ไฟล์มีแถวยอดรวมอยู่แล้ว ไม่ได้นับซ้ำ: \1"),
    (r"of all (\d+) rows: (.+?): total ([\d,.]+); the rows asked about are ([\d.]+)% of it", "info", r"คิดเป็น \4% ของทั้งหมด \3 (\1 แถว)"),
    (r"NOT CALCULATED:?\s*(.+)", "stop", r"\1"), (r"(?:NO DATA|NO FIGURE):?\s*(.+)", "stop", r"\1"),
    (r"(?:CHECK|WARNING):?\s*(.+)", "warn", r"\1"),
)]
# lines that the answer shows in another form, or that speak to an AI only
SILENT = re.compile(r"^(?:FILE |\d+ rows in the file; only|every row: |worked out from |only the sheets|all \d+ rows for|figures for the \d+ rows|no exact name|exact names first|closest names:|ชื่อ\||LEFT OUT:|from here on only|only the \d+ of \d+ rows|Another figure per group|words in the names: |no name matches|no name matches the whole|above the table: |ทุกรายการ |GROUPS by |\(all\)\||## sheet |# (?:START|MIDDLE|END)|Say in the answer)")
TAIL = re.compile(r"If one of the words below is what the user means.*|If (?:the word that does not match|it is a condition|it may be a total|they are part of the question).*|(?:Use where|Use sum|For money use sum).*|The totals here also cover.*|The averages? (?:below|here).*|Give no total of all.*")


def words(text):
    text = TAIL.sub("", text)
    for a, b in WORDS:
        text = a.sub(b, text)
    text = text.replace(" * ", " × ").replace("**", "")
    return re.sub(r"\s+", " ", re.sub(r"'([^']*)'", r"“\1”", text)).strip(" .;:,")


def thai(line):
    """(kind, text) for a note of 2.0, or None when the line is no note."""
    if SILENT.match(line):
        return None
    for a, kind, b in LINES:
        m = a.match(line)
        if m:
            said = words(m.expand(b))
            return kind, said
    return None


def is_english(text):
    """Did some of the English stay? Then the page says that the line is as the calculator wrote it."""
    return len(re.findall(r"\b(?:the|is|are|not|which|this|that|rows?|because|column|with|for|have|no)\b", text)) >= 2
