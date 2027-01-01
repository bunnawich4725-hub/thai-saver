# -*- coding: utf-8 -*-
"""A condition never goes unheard: an everyday word that is also a value of the file (เสร็จ, ครบ, ปกติ) chooses rows when the question says it as a condition, and is told when it is not clear;
a condition the file has no word for is told too. Words that are only talk stay unremarked. unused.py SKILL_FOLDER"""
import os, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
import ask

WHO, KIND, STATE = ["กิตติ", "ดวงใจ", "สุเทพ"], ["แอร์", "ประปา"], ["เสร็จ", "รอ", "ยกเลิก", "เสร็จ", "ด่วน"]
ROWS = [(f"JB{i:03d}", WHO[i % 3], KIND[i % 2], 100 + i, STATE[i * 7 % 5]) for i in range(1, 241)]
TEXT = "เลขงาน,ช่าง,ประเภทงาน,ค่าแรง,สถานะ\n" + "".join(",".join(map(str, r)) + "\n" for r in ROWS)
total = lambda f: (lambda v: f"count {len(v)}, total {sum(v):,}")([r[3] for r in ROWS if f(r)])
every, done, wait = total(lambda r: 1), total(lambda r: r[4] == "เสร็จ"), total(lambda r: r[4] == "รอ")
CASES = [  # question, what has to be there, what must not
    ("ค่าแรงรวมของงานที่เสร็จเท่าไร", done, "CHECK"),
    ("เฉพาะงานที่เสร็จแล้ว ค่าแรงรวมเท่าไร", done, "CHECK"),
    ("ค่าแรงรวมของช่างกิตติ เฉพาะงานแอร์ที่เสร็จแล้ว เป็นเท่าไร", total(lambda r: r[1] == "กิตติ" and r[2] == "แอร์" and r[4] == "เสร็จ"), "CHECK"),
    ("ค่าแรงรวมของงานที่รอเป็นเท่าไร", wait, "CHECK"),
    ("สถานะเป็นเสร็จ ค่าแรงรวมเท่าไร", done, "CHECK"),
    ("ค่าแรงรวม ไม่นับที่เสร็จ", total(lambda r: r[4] != "เสร็จ"), every),
    # a value of the file, and not clear whether it is a condition: the figure goes out, and the word is told
    ("ค่าแรงรวมเท่าไร ขอด่วนเลยนะ", "CHECK: 'ด่วน'", "NOT CALCULATED"), ("ช่วยรวมค่าแรงให้เสร็จก่อนเที่ยง", "CHECK: 'เสร็จ'", done),
    # a condition the file has no word for
    ("ค่าแรงรวมของงานที่จบเป็นเท่าไร", "CHECK: 'จบ'", "NOT CALCULATED"), ("เฉพาะงานที่จบแล้ว ค่าแรงรวมเท่าไร", "CHECK: 'จบ'", "NOT CALCULATED"), ("ค่าแรงรวมของงานที่โอนแล้ว", "CHECK: 'โอน'", "NOT CALCULATED"),
    # only talk: nothing to tell
    ("ค่าแรงรวมทั้งหมดเท่าไร ขอบคุณครับ", every, "CHECK"), ("สรุปแล้วค่าแรงรวมเท่าไร", every, "CHECK"), ("ค่าแรงทั้งหมดที่มีรวมเท่าไร", every, "CHECK"), ("ค่าแรงที่ต้องจ่ายรวมเท่าไร", every, "CHECK"),
    ("ค่าแรงรวมของกิตติเท่าไร จบแล้วจะปิดบัญชี", total(lambda r: r[1] == "กิตติ"), "CHECK"),
    # the same with slots: the question narrows them, and a word that neither used is told
    ("ค่าแรงรวมของกิตติ เฉพาะงานที่เสร็จแล้ว // ขอ=ค่าแรง เฉพาะ=กิตติ", total(lambda r: r[1] == "กิตติ" and r[4] == "เสร็จ"), "CHECK"), ("ค่าแรงรวมของงานที่จบ // ขอ=ค่าแรง", "CHECK: 'จบ'", "NOT CALCULATED"),
    ("ค่าแรงรวมของงานที่จบ // ขอ=ค่าแรง เฉพาะ=เสร็จ", "READ AS: 'จบ'", "CHECK"), ("ค่าแรงรวมของกิตติ จบแล้วจะปิดบัญชี // ขอ=ค่าแรง เฉพาะ=กิตติ", total(lambda r: r[1] == "กิตติ"), "CHECK")]
bad = 0
with tempfile.TemporaryDirectory() as d:
    os.environ["THAI_SAVER_CACHE"] = "0"
    path = os.path.join(d, "งาน.csv")
    with open(path, "w", encoding="utf-8") as f: f.write(TEXT)
    for q, right, wrong in CASES:
        out = ask.answer(ask.split_words('"' + path + '" ' + q)); good = right in out and wrong not in out; bad += not good
        print("ok " if good else "BAD", q + ("" if good else "\n      " + " / ".join(l[:160] for l in out.split("\n") if "count" in l or l[:5].isupper())))
print("unused words", len(CASES) - bad, "ok", bad, "bad"); sys.exit(bad > 0)
