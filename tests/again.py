# -*- coding: utf-8 -*-
"""A table whose kinds of rows tell the same things again: no total over them, and never a word about a table that is right. again.py SKILL_FOLDER"""
import csv, os, random, re, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import again, ask
from figures import fmt
from table import Table

good = bad = 0
os.chdir(tempfile.mkdtemp())


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[-700:].replace("\n", " / "))


def say(head, rows, *q):
    with open("ข้อมูล.csv", "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows([head] + rows)
    return ask.answer(["ข้อมูล.csv", *q])


r = random.Random(7); MONTHS = [f"2568-{m:02}" for m in range(1, 13)]; TOWNS = ["ตรัง", "พัทลุง", "สตูล"]
# all visitors, and the Thai and the foreign ones of them
head, rows, thai, foreign = ["เดือน", "จังหวัด", "ตัวแปร", "ค่า"], [], 0, 0
for m in MONTHS:
    for p in TOWNS:
        a, b = r.randint(1000, 90000), r.randint(100, 9000); thai += a; foreign += b
        rows += [[m, p, "ทุกคน", a + b], [m, p, "คนไทย", a], [m, p, "ต่างชาติ", b]]
every, twice = thai + foreign, 2 * (thai + foreign)
for name, q in (("question alone", ("ค่ารวมทั้งหมดเท่าไหร่",)), ("with slots", ("ค่ารวมทั้งหมดเท่าไหร่", "//", "ขอ=ค่า"))):
    o = say(head, rows, *q)
    t(f"{name}: no total counted twice", fmt(twice) not in o, o)
    t(f"{name}: told, with each kind", "NOT ADDED UP" in o and all(fmt(x) in o for x in (every, thai, foreign)), o)
o = say(head, rows, "ค่ารวมของทุกจังหวัด แยกตามจังหวัด"); t("groups: told, no total of all", "NOT ADDED UP" in o and fmt(twice) not in o, o)
o = say(head, rows, "ค่ารวม แยกตามตัวแปร"); t("groups by the kinds: each has its own figure and there is none over them", fmt(every) in o and fmt(twice) not in o and "counted twice" in o, o)
o = say(head, rows, "ค่ารวมของคนไทย"); t("one kind: as ever", fmt(thai) in o and "NOT ADDED UP" not in o, o)
o = say(head, rows, "ค่ารวม", "//", "ขอ=ค่า เฉพาะ=คนไทย,ต่างชาติ"); t("the parts without the whole: added up", fmt(every) in o and "NOT ADDED UP" not in o, o)
o = say(head, rows, "ค่ารวมของตรัง"); t("one town: told as well", "NOT ADDED UP" in o, o)
# the same cars by make, and again by make and fuel
head, rows, total = ["เดือน", "แบบ", "รหัส", "คัน"], [], 0
for m in MONTHS:
    for k in range(4):
        a, b = r.randint(5, 500), r.randint(5, 500); total += a + b
        rows += [[m, "ยี่ห้อ", f"ย{k}", a + b], [m, "ยี่ห้อและเชื้อเพลิง", f"ย{k}-ดีเซล", a], [m, "ยี่ห้อและเชื้อเพลิง", f"ย{k}-ไฟฟ้า", b]]
o = say(head, rows, "คันรวมทั้งหมดเท่าไหร่"); t("one total cut up in two ways", "NOT ADDED UP" in o and fmt(2 * total) not in o and fmt(total) in o, o)

# tables that are right: nothing may be said of them
for k in range(1600):
    towns, n, goods = TOWNS[:r.randint(2, 3)] + ["หาดใหญ่"] * (k % 2), r.randint(4, 12), ["ผ้าเบรก", "น้ำมันเครื่อง", "ยาง"][:1 + k % 3]
    aim, kind, rows = [r.randint(5, 50) * 1000 for _ in range(n)], k % 5, []
    for m in range(n):
        for p in towns:
            for g in goods:
                v = (r.randint(0, 20), r.randint(1000, 90000), aim[m], r.choice([0, 500, 1000]), 1)[kind]  # pieces, money, one target for all, round fees, one each
                rows.append((f"บิล{len(rows)}", {"เดือน": f"เดือน {m + 1}", "สาขา": p, "หมวด": g, "ยอด": str(v)}))
    b = Table(["เดือน", "สาขา", "หมวด", "ยอด"], rows, [], []); b.first = "เลขที่"
    t(f"a table that is right, {('pieces', 'money', 'targets', 'fees', 'ones')[kind]}", not again.kinds(b, "ยอด", list(b.rows)), b.again)
print("again", good, "ok", bad, "bad")
sys.exit(bool(bad))
