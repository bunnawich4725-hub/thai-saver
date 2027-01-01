# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""Who works a figure out, and whether an answer took it from the row and the column that were asked for. cells.py SKILL_FOLDER"""
import os, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
import ask, lookup, wrap

lookup.FEW = 0  # as wrap.prepare does for an AI service: these cases are about what such a service is sent

good = bad = 0
DEEP = "สาขา,ไตรมาส 1,,ไตรมาส 2,\n,เป้า,จริง,เป้า,จริง\nระยอง,100,40,120,60\nตรัง,200,210,220,180\nเลย,50,70,65,75\n"
ONE = "สาขา,เป้า,จริง,หมายเหตุ\nระยอง,40,60,ผ่าน\nตรัง,220,180,\nเลย,65,75,ผ่าน\n"
RAW = "ชื่อ,ยอด,,ชื่อ,ยอด\nนก,5,,ปู,7\nมด,6,,แดง,9\n"
TEXT = "ค่าเช่าห้องประชุมชั่วโมงละ 300 บาท\nค่ากาแฟคนละ 45 บาท\nใช้ห้อง 4 ชั่วโมง มีคน 10 คน\n"
q1, q2, q3 = "ระยอง ไตรมาส 2 จริงเท่าไร", "ระยองจริงเท่าไร", "จัดประชุมรวมเท่าไร"
CASES = [  # file, question, answer, doubted
    (DEEP, q1, "ระยอง ไตรมาส 2 จริง 60", 0), (DEEP, q1, "60", 0), (DEEP, q1, "จริง 60 จากเป้า 120", 0), (DEEP, q1, "ระยอง ไตรมาส 2 จริง 120", 1), (DEEP, q1, "ระยอง ไตรมาส 2 จริง 40", 1), (DEEP, q1, "40", 1), (DEEP, q1, "180", 1), (DEEP, "ไตรมาส 2 ระยองเป้าเท่าไร", "120", 0), (DEEP, "ไตรมาส 2 ระยองเป้าเท่าไร", "60", 1),
    (DEEP, "ไตรมาส 2 ระยองจริงห่างจากเป้าเท่าไร", "ห่าง 60 (120 - 60 = 60)", 0), (DEEP, "ระยองรวมสองไตรมาสจริงเท่าไร", "รวม 100 (40 + 60 = 100)", 0),
    (ONE, q2, "60", 0), (ONE, q2, "40", 1), (ONE, q2, "ระยองจริง 60 จากเป้า 40", 0), (ONE, "ระยองเกินเป้าเท่าไร", "เกิน 20 (60 - 40 = 20)", 0), (ONE, "ระยองเกินเป้าเท่าไร", "เกิน 40 (220 - 180 = 40)", 1), (ONE, "ระยองกับเลยจริงเท่าไร", "ระยอง 60 เลย 75", 0), (ONE, "สาขาไหนจริงมากสุด", "ตรัง 180", 0),
    (TEXT, q3, "รวม 300 x 4 + 45 x 10 = 1,650 บาท", 0), (TEXT, q3, "รวม 300 x 4 + 45 x 10 = 1,560 บาท", 1), (TEXT, q3, "1,560 บาท", 1), (TEXT, "ค่าเช่าชั่วโมงละเท่าไร", "300 บาท", 0),
    (RAW, "ยอดของปูกับแดงรวมเท่าไร", "7 + 9 = 16", 0), (RAW, "ยอดของปูกับแดงรวมเท่าไร", "7 + 9 = 17", 1)]


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:400].replace("\n", " / "))


old = os.getcwd()
with tempfile.TemporaryDirectory() as box:
    os.chdir(box)
    try:
        for text, q, answer, doubt in CASES:
            name = "x.txt" if text == TEXT else "x.csv"
            with open(name, "w", encoding="utf-8") as f: f.write(text)
            lines = ask.answer([name, q]).split("\n")
            out = wrap.looked_over(answer, lines, [name, q], None)
            t(f"{q}: {answer} " + ("is doubted" if doubt else "passes"), bool(doubt) == (out != answer), out)
            t(f"{q}: may the AI work it out", ("Never add up" in wrap.rules(lines)) == (text in (DEEP, ONE)) and ("write the working too" in wrap.rules(lines)) == (text in (TEXT, RAW)), lines[:4])
    finally: os.chdir(old)
print("cells", good, "ok", bad, "bad"); sys.exit(bool(bad))
