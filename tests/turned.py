# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""Answers that turn a true quote around, and right ones that must not be doubted: turned.py SKILL_FOLDER. The cases stand in turned_cases.py."""
import os, sys, time

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), H]; sys.dont_write_bytecode = True
import proof, turned, turned_cases

LINES = ["FILE x.docx", "The parts closest to the question. Say in the answer which page or heading, in [ ], it comes from; if they do not tell, say so."]
REST = ["[ข้อ 90] เจ้าหน้าที่ประจำจุดประชาสัมพันธ์ให้ข้อมูลเพิ่มเติมแก่ผู้มาติดต่อ", "[ข้อ 91] เอกสารฉบับนี้จัดทำขึ้นเพื่อใช้ภายในหน่วยงาน", "[ข้อ 92] ข้อเสนอแนะส่งได้ที่กล่องรับความคิดเห็น"]
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:600])


doubted = lambda answer, quote, ask, text="": proof.shown(answer + "\nQUOTE: " + quote, LINES + ["[ข้อ 7] " + (text or quote)] + REST, ask).startswith("ยังไม่แน่ใจ")
right = [(a, q, ask) for _, q, ask, some, _ in turned_cases.CASES for a in some]
wrong = [(k, a, q, ask) for k, q, ask, _, some in turned_cases.CASES for a in some]
said, passed = [x for x in right if doubted(*x)], [x for x in wrong if not doubted(*x[1:])]
print(f"right answers doubted {len(said)} of {len(right)}, turned ones caught {len(wrong) - len(passed)} of {len(wrong)}")
t("right answers are left alone", len(said) <= 0.02 * len(right), said)
t("turned answers are caught", len(passed) <= 8, passed)  # eight are known limits, left to the second request
for kind in {k for k, *_ in wrong}: t(f"some answer of the kind '{kind}' is caught", any(k == kind and (k, *x) not in passed for k, *x in wrong))
FULL = "ไม่คืนเงินมัดจำทุกกรณี"
t("a quote that leaves out the ไม่ before it", doubted("คืนเงินมัดจำทุกกรณี", "คืนเงินมัดจำทุกกรณี", "คืนมัดจำไหม", FULL)); t("the same quote with the ไม่ said in the answer", not doubted("ไม่คืนเงินมัดจำ", "คืนเงินมัดจำทุกกรณี", "คืนมัดจำไหม", FULL))
MONEY = "ค่าใช้จ่ายรวมลดลง 3.8 ล้านบาท เหลือ 12.4 ล้านบาท"
t("a figure with ล้าน written out", not doubted("ลดลง 3,800,000 บาท", MONEY, "ค่าใช้จ่ายลดลงเท่าไร")); t("a wrong one written out", doubted("ลดลง 380,000 บาท", MONEY, "ค่าใช้จ่ายลดลงเท่าไร"))
start = time.time()
for odd in ("ก" * 20000, "1" * 20000, "1,1" * 5000, "ราคา5บาท" * 2000, "ไม่ได้ต้อง" * 2000, "หลังวันที่1 " * 2000, "ผู้ซื้อผู้ขาย" * 1000, "ยกเว้น" * 2000, "ก่อน5วัน " * 1500): turned.turned(odd, [odd], odd)
t("odd text takes no time", time.time() - start < 90, time.time() - start); print(f"odd text {time.time() - start:.1f} s")
print("turned", ok, "ok", bad, "bad"); sys.exit(bad > 0)
