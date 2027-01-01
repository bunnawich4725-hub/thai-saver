# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""Rows with short names (ก, ยอด, เดือน): a name inside another word of the question is not that row, and a question that does name it still gets it. short_names.py SKILL_FOLDER"""
import os, re, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
import ask

PLOT = "แปลง,ผลผลิต (กก.)\n" + "".join(f"{n},{v}\n" for n, v in [("ก", 100), ("ข", 103), ("ค", 106), ("ง", 109)] + [(f"นอก {i}", 109 + 3 * i) for i in range(1, 200)])
SMALL = "แปลง,ผลผลิต (กก.)\nก,100\nข,200\nค,300\n"
NICK = "พนักงาน,แผนก,ยอดขาย\nยอด,หน้าร้าน,100\nต้น,หลังร้าน,200\nใหม่,หน้าร้าน,300\nเดือน,หลังร้าน,400\nฝน,หน้าร้าน,500\n"
CODE = "กลุ่ม,จำนวน,ราคาต่อหน่วย\nA,10,5\nB,20,6\nAB,30,7\n"
SIZE = "ขนาด,ขายได้ (ชิ้น)\nเล็ก,12\nกลาง,20\nใหญ่,31\nพิเศษ,4\n"
SEAT = "โซน,ที่นั่ง,ว่าง\nบน,40,3\nล่าง,60,9\nใน,20,1\nนอก,30,6\n"
# rows called by a number, and the same numbers as quantities: 12 rows have หมายเลข 1 to 12
COUNT = [5, 5, 5, 8, 12, 20, 5, 12, 8, 20, 5, 12]
RANKS = {h: f"{h},สินค้า,จำนวน,ราคา (บาท)\n" + "".join(f"{i},สินค้า{chr(64 + i)},{n},{10 * i}\n" for i, n in enumerate(COUNT, 1)) for h in ("อันดับ", "เลขที่", "เลขบิล", "ห้อง", "Rank", "ลำดับ")}
all_ = lambda text: sum(int(l.split(",")[1]) for l in text.split("\n")[1:] if l)
CASES = [  # table, question, the figure that has to be there, a figure that must not
    # inside another word: the total of all rows
    (PLOT, "ผลผลิตรวมกี่กก.", all_(PLOT), "total 100,"), (PLOT, "ผลผลิตรวมทั้งหมดเท่าไร", all_(PLOT), "total 109,"), (PLOT, "รวมผลผลิตทุกแปลงได้เท่าไหร่", all_(PLOT), "total 100,"),
    (SMALL, "ผลผลิตรวมกี่กก.", 600, "total 100,"), (SMALL, "ผลผลิตเฉลี่ยกี่กก.", 200, "average 100"), (SMALL, "ขอผลผลิตรวมของทุกแปลง", 600, "total 200,"),
    (NICK, "ยอดขายรวมเท่าไร", 1500, "total 100,"), (NICK, "ยอดขายรวมทุกเดือนเท่าไร", 1500, "total 400,"), (NICK, "ยอดรวมทั้งหมดกี่บาท", 1500, "total 100,"), (NICK, "พนักงานทุกคนขายรวมกันเท่าไร", 1500, "total 100,"), (NICK, "ยอดขายเฉลี่ยต่อคน", 300, "average 100"),
    (NICK, "ยอดขายเดือนนี้รวมเท่าไร", 1500, "total 400,"), (SEAT, "ที่นั่งในร้านรวมกี่ที่", 150, "total 20,"), (SIZE, "ขายได้รวมกี่ชิ้น", 67, None),
    # the row itself is meant
    (PLOT, "แปลง ก ผลผลิตเท่าไร", 100, None), (PLOT, "แปลงกได้ผลผลิตกี่กก.", 100, None), (PLOT, "ผลผลิตของแปลง ง", 109, None), (PLOT, "ก กับ ข รวมกันได้ผลผลิตเท่าไร", 203, None), (PLOT, "แปลง ก ข ค รวมผลผลิตเท่าไร", 309, None), (PLOT, "ผลผลิตของ ค", 106, None), (SMALL, "แปลงขผลผลิตเท่าไร", 200, None),
    (NICK, "ฝนขายได้เท่าไร", 500, None), (NICK, "ยอดขายของฝน", 500, None), (NICK, "ยอดขายของยอดเท่าไร", 100, "total 1,500"), (NICK, "ต้นกับฝนขายรวมเท่าไร", 700, None), (NICK, "น้องใหม่ขายได้กี่บาท", 300, None), (NICK, "ใหม่ขายได้เท่าไร", 300, None), (NICK, "พี่เดือนขายได้เท่าไร", 400, None), (NICK, "คุณต้นยอดขายเท่าไร", 200, None), (NICK, "ยอดขาย ฝน", 500, None),
    (CODE, "กลุ่ม A จำนวนเท่าไร", 10, None), (CODE, "กลุ่ม AB จำนวนเท่าไร", 30, None), (SIZE, "ขนาดเล็กขายได้กี่ชิ้น", 12, None), (SEAT, "โซนบนมีที่นั่งเท่าไร", 40, None)]
NUMBERED = [  # question and slots, the figure, for every heading in RANKS: the number of a limit is no name of a row
    ("จำนวนมากกว่า 10 มีกี่รายการ", "จำนวน > 10: 5 rows"), ("จำนวนไม่เกิน 8 มีกี่รายการ", "จำนวน <= 8: 7 rows"), ("ราคาเกิน 11 มีกี่รายการ", "ราคา (บาท) > 11: 11 rows"),
    ("จำนวนเป็น 12 มีกี่รายการ // ขอ=จำนวนแถว เฉพาะ=จำนวน=12", "rows: 3"), ("จำนวน 12 มีกี่รายการ // ขอ=จำนวนแถว เฉพาะ=จำนวน=12", "rows: 3"), ("จำนวนเท่ากับ 5 มีกี่รายการ // ขอ=จำนวนแถว เฉพาะ=จำนวน=5", "rows: 5"), ("ราคาเป็น 10 มีกี่รายการ // ขอ=จำนวนแถว เฉพาะ=ราคา (บาท)=10", "rows: 1"),
    ("จำนวนมากกว่า 10 มีกี่รายการ // ขอ=จำนวนแถว เฉพาะ=จำนวน>10", "rows: 5"),
    # and where the row is meant it is still found
    ("ราคาของ{h} 12 รวมเท่าไหร่", "count 1, total 120"), ("{h} 12 ราคาเท่าไหร่ // ขอ=ราคา", "count 1, total 120"), ("{h} 5 ราคาเท่าไหร่ // ขอ=ราคา เฉพาะ={h}=5", "count 1, total 50"), ("{h} 12 ที่จำนวนมากกว่า 5 ราคารวมเท่าไหร่ // ขอ=ราคา", "count 1, total 120"),
    ("จำนวนของ{h} 12 // ขอ=จำนวน เฉพาะ=จำนวน=12", "count 1, total 12")]
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:500].replace("\n", " / "))


def rows_or_figure(out, want):
    """The figure stands in what code worked out, or is a cell of a row that was sent."""
    return re.search(rf"(?<![\d,.]){want:,}(?!,?\d|\.\d)", out) or re.search(rf"\|{want}(?![\d.])", out)


with tempfile.TemporaryDirectory() as box:
    old = os.getcwd(); os.chdir(box)
    try:
        for text, q, want, never in CASES:
            with open("ตาราง.csv", "w", encoding="utf-8") as f: f.write(text)
            out = ask.answer(["ตาราง.csv", q])
            t(q, rows_or_figure(out, want) and "NOT CALCULATED" not in out and not (never and never in out), out)
        for h, text in RANKS.items():
            with open("ตาราง.csv", "w", encoding="utf-8") as f: f.write(text)
            for q, want in NUMBERED:
                if h == "ลำดับ" and "{h}" in q:  # a running number is a column here, and the rows are called by their goods
                    continue
                q = q.replace("{h}", h)
                out = ask.answer(["ตาราง.csv", q])
                t(f"{h}: {q}", re.search(re.escape(want) + r"(?![\d,.]*\d)", out) and "NOT CALCULATED" not in out, out)
        for q, want in (("จำนวนรวมเท่าไหร่", "total 60"), ("จำนวนรวมของตรังเท่าไหร่", "total 35"), ("จำนวนเท่าไหร่ // ขอ=จำนวน เฉพาะ=ตรัง", "total 35")):
            with open("ตาราง.csv", "w", encoding="utf-8") as f: f.write("สินค้า,สาขา,จำนวน\n*,-,20\n?,ตรัง,30\n-,ตรัง,5\nง,?,5\n")
            out = ask.answer(["ตาราง.csv", q])
            t(f"rows called by a sign alone: {q}", want in out and "NO DATA" not in out, out)
        with open("ตาราง.csv", "w", encoding="utf-8") as f: f.write(NICK)
        out = ask.answer(["ตาราง.csv", "เดือนยอดขายรวมเท่าไร"])
        t("a row that has the name of a common word is told", "'เดือน'" in out and "1,500" in out, out)
        os.remove("ตาราง.csv")
        with open("พนักงาน.csv", "w", encoding="utf-8") as f: f.write(NICK)
        with open("จ่าย.csv", "w", encoding="utf-8") as f: f.write("รายการ,บาท\nค่าน้ำ,90\nค่าไฟ,300\n")
        out = ask.answer(["เงินเดือนรวมเท่าไร"])
        t("a file is not chosen by a name inside a word", "FILE พนักงาน.csv" not in out, out)
        out = ask.answer(["ค่าน้ำกี่บาท"])
        t("a file is chosen by the item it alone has", "FILE จ่าย.csv" in out, out)
    finally: os.chdir(old)
print("short names", ok, "ok", bad, "bad"); sys.exit(bool(bad))
