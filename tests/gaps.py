# -*- coding: utf-8 -*-
"""What tables could not do: a first column of years or ranks, the median, and a figure that needs two tables. gaps.py SKILL_FOLDER

Every figure is worked out here a second time, the long way. Beside what now works stands what must still be refused."""
import csv, os, random, re, statistics, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask
from figures import fmt

good = bad = 0
os.chdir(tempfile.mkdtemp())


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[-900:].replace("\n", " / "))


def put(name, rows):
    with open(name, "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows(rows)
    return name


def says(o, *some): return all(x in o for x in some)


def slots(files, hint, q="ขอดูหน่อย"): return ask.answer([*files, q, "//", hint])


R = random.Random(7)

# a first column of years or ranks: compared, with a highest and lowest, never added up
years = [[2550 + i, f"เรื่อง{i}", R.randint(50, 900)] for i in range(14)]
f = [put("ปี.csv", [["ปี", "ผลงาน", "ผู้ชม"]] + years)]
o = slots(f, "ขอ=ผู้ชม เฉพาะ=ปี>2558"); t("years above", f"{fmt(sum(r[2] for r in years if r[0] > 2558))}" in o, o)
o = slots(f, "ขอ=ปีมากที่สุด"); t("the latest year", "2563" in o and "total" not in o, o)
o = slots(f, "ขอ=รวมปี"); t("years are not added up", "NOT CALCULATED" in o and fmt(sum(r[0] for r in years)) not in o, o)
places = [[f"{i}{'st' if i == 1 else 'nd' if i == 2 else 'rd' if i == 3 else 'th'}", f"คน{i}", 100 - i] for i in range(1, 12)]
f = [put("วิ่ง.csv", [["อันดับ", "ชื่อ", "คะแนน"]] + places)]
o = slots(f, "ขอ=กี่รายการ เฉพาะ=อันดับ<=3"); t("places up to 3rd", "3 of 11 rows" in o, o)

# the median
sales = [[f"2026-{m:02}-{d:02}", b, R.randint(5, 900)] for m in (1, 2, 3) for d in (3, 9, 21) for b in ("ตรัง", "พังงา", "ระนอง", "สตูล")]
HEAD = ["วันที่", "สาขา", "ยอดขาย"]
of = lambda keep: fmt(statistics.median([r[2] for r in sales if keep(r)]))
f = [put("ขาย.csv", [HEAD] + sales)]
o = slots(f, "ขอ=มัธยฐานยอดขาย"); t("median of all", f"median {of(lambda r: 1)}\n" in o + "\n", o)
o = slots(f, "ขอ=median ยอดขาย เฉพาะ=ตรัง"); t("median of one branch", f"median {of(lambda r: r[1] == 'ตรัง')}\n" in o + "\n", o)
o = slots(f, "ขอ=ค่ามัธยฐานยอดขาย แยก=สาขา"); t("median of each", all(f"\n{b}|{of(lambda r: r[1] == b)}|9" in o for b in ("ตรัง", "พังงา", "ระนอง", "สตูล")), o)
o = slots(f, "ขอ=มัธยฐานยอดขาย แยก=เดือน"); t("median of each month", all(f"|{of(lambda r: r[0][5:7] == m)}|12" in o for m in ("01", "02", "03")), o)
for a, b in (("ค่ามัธยฐานของยอดขายเท่าไร", "มัธยฐาน ยอดขาย"), ("median ยอดขายเท่าไร", "มัธยฐานยอดขาย"), ("มัธยฐานยอดขาย", "median ยอดขาย")):
    o = slots(f, f"ขอ={b}", a); t(f"said in two ways: {a} // {b}", f"median {of(lambda r: 1)}\n" in o + "\n", o)
o = slots(f, "ขอ=ยอดขาย", "ค่ามัธยฐานของยอดขายเท่าไร"); t("the question asks for the median and the slot does not", "NOT CALCULATED" in o or "NOT APPLIED" in o, o)
o = ask.answer([*f, "ค่ามัธยฐานของยอดขายเท่าไร"]); t("the median without slots: no total in its place", "total" not in o, o)
o = slots([put("ขาด.csv", [HEAD] + sales + [["2026-03-30", "ตรัง", "ไม่ทราบ"]])], "ขอ=มัธยฐานยอดขาย"); t("a row without a number is told", says(o, f"median {of(lambda r: 1)}", "LEFT OUT"), o)
o = slots(f, "ขอ=มัธยฐานและผลรวมยอดขายเฉลี่ย"); t("two figures at once are refused", "NOT CALCULATED" in o, o)
o = slots([put("รายได้.csv", [["County", "Median income"], ["Adams", 51], ["Brown", 74], ["Clay", 60]])], "ขอ=Median income สูงสุด"); t("a heading with the word median is a name", "74" in o and "NOT CALCULATED" not in o, o)

# a figure that needs two tables
goods = [[f"A{i}", n, k, p, c] for i, (n, k, p, c) in enumerate((("ปากกา", "เขียน", 12, 7), ("ดินสอ", "เขียน", 6, 3), ("แฟ้ม", "เก็บ", 35, 20), ("กล่อง", "เก็บ", 80, 55)), 1)]
price, cost, kind = ({g[0]: g[i] for g in goods} for i in (3, 4, 2))
sold = [[f"2026-10-{d:02}", f"S{d}", R.choice(("เอก", "โท")), R.choice(list(price)), R.randint(1, 30)] for d in range(1, 29)]
GOODS, SOLD = ["SKU", "ชื่อสินค้า", "กลุ่ม", "ราคาขาย", "ต้นทุน"], ["วันที่", "เลขที่", "ลูกค้า", "SKU", "จำนวน"]
f = [put("ใบขาย.csv", [SOLD] + sold), put("สินค้า.csv", [GOODS] + goods)]
o = slots(f, "ขอ=จำนวน * ราคาขาย"); t("quantity by the price of the other table", says(o, "LINKED", f"total {fmt(sum(r[4] * price[r[3]] for r in sold))}"), o)
o = slots(f[::-1], "ขอ=จำนวน * ราคาขาย"); t("the same with the files the other way round", f"total {fmt(sum(r[4] * price[r[3]] for r in sold))}" in o, o)
o = slots(f, "ขอ=จำนวน * (ราคาขาย - ต้นทุน) แยก=กลุ่ม"); t("profit by a group of the other table", all(fmt(sum(r[4] * (price[r[3]] - cost[r[3]]) for r in sold if kind[r[3]] == k)) in o for k in ("เขียน", "เก็บ")), o)
o = slots(f, "ขอ=จำนวน เฉพาะ=กลุ่ม = เก็บ"); t("a condition of the other table", f"total {fmt(sum(r[4] for r in sold if kind[r[3]] == 'เก็บ'))}" in o, o)
o = slots(f, "ขอ=ต้นทุน เฉพาะ=ลูกค้า = เอก"); t("a cost that would come back with every row is not added up", "NOT CALCULATED" in o or "NOT ADDED UP" in o and "LINKED" not in o, o)
o = slots(f, "ขอ=จำนวน * ราคาขาย แยก=สี"); t("a column that neither has", "LINKED" not in o and "the skill failed" not in o, o)
more = sold + [["2026-10-30", "S30", "เอก", "A9", 50]]
o = slots([put("ใบขาย.csv", [SOLD] + more), f[1]], "ขอ=จำนวน * ราคาขาย"); t("a code without a price is told", says(o, "LEFT OUT", "A9", f"total {fmt(sum(r[4] * price[r[3]] for r in sold))}"), o)
o = slots([put("ใบขาย.csv", [SOLD] + sold), put("สองราคา.csv", [GOODS] + goods + [["A2", "ดินสอ", "เขียน", 9, 3]])], "ขอ=จำนวน * ราคาขาย"); t("a code with two prices is refused", "LINKED" not in o, o)
o = slots([f[0], put("สินค้า.csv", [GOODS] + goods + [goods[0]])], "ขอ=จำนวน * ราคาขาย"); t("the same price written twice counts once", f"total {fmt(sum(r[4] * price[r[3]] for r in sold))}" in o, o)
o = slots([f[0], put("อื่น.csv", [GOODS] + [["Z" + g[0]] + g[1:] for g in goods])], "ขอ=จำนวน * ราคาขาย"); t("codes that do not meet are not linked", "LINKED" not in o, o)
o = slots([f[0], put("สินค้า.csv", [GOODS] + goods)], "ขอ=จำนวน"); t("one table is enough: nothing is linked", "LINKED" not in o and fmt(sum(r[4] for r in sold)) in o, o)

# without slots: what used to be a figure of something else, without a word
R = random.Random(3)
days = [[f"{d:02}/{m}/2569", R.choice(("ตรัง", "พังงา", "ระนอง")), R.choice(("ผัก", "เนื้อ")), R.randint(1, 9), R.randint(10, 90), R.randint(100, 999)] for m in (10, 11, 12) for d in range(1, 31)]
f = [put("รายวัน.csv", [["วันที่", "สาขา", "หมวด", "จำนวน", "ราคา", "ยอดเงิน"]] + days)]
ask_ = lambda q: ask.answer([*f, q])
money = lambda keep: fmt(sum(r[5] for r in days if keep(r)))
some = money(lambda r: r[0][3:5] == "11" and 5 <= int(r[0][:2]) <= 20)
for q in ("ตั้งแต่วันที่ 5 ถึง 20 พ.ย.", "วันที่ 5 ถึง 20 พ.ย.", "จากวันที่ 5-20 พ.ย. 2569", "ระหว่างวันที่ 5 ถึง 20 พ.ย."):
    o = ask_(f"ยอดเงินรวม{q}"); t(q, f"total {some}," in o, o)
o = ask_("ยอดเงินรวมตั้งแต่วันที่ 5 พ.ย."); t("from the 5th on has no end", f"total {money(lambda r: r[0][3:5] == '12' or r[0][3:5] == '11' and int(r[0][:2]) >= 5)}," in o, o)
o = ask_("ตั้งแต่เดือน 10 ถึง 11 ยอดเงินรวมเท่าไร"); t("months by their numbers", f"total {money(lambda r: r[0][3:5] != '12')}," in o, o)
pairs = {(b, k): money(lambda r: r[1:3] == [b, k]) for b in ("ตรัง", "พังงา", "ระนอง") for k in ("ผัก", "เนื้อ")}
for q in ("แยกตามสาขาและหมวด", "แต่ละสาขาแต่ละหมวด", "แยกตามสาขา, หมวด"):
    o = ask_(f"ยอดเงินรวม{q}"); t(q, all(re.search(rf"^{b}, {k}\|\d+\|{v}$", o, re.M) for (b, k), v in pairs.items()), o)
o = ask_("ยอดเงินรวมทุกสาขาแต่ละหมวด"); t("all branches together", "GROUPS by หมวด:" in o and money(lambda r: r[2] == "ผัก") in o, o)
o = ask_("ยอดเงินรวมแยกตามสาขาและสี"); t("a second column that is not there is told", says(o, "GROUPS by สาขา:", "NOT APPLIED: 'สี'"), o)
o = ask_("ยอดเงินรวมแยกตามสาขา"); t("one column: as before", "GROUPS by สาขา:" in o and "NOT APPLIED" not in o, o)
times = fmt(sum(r[3] * r[4] for r in days))
for q in ("ราคาคูณจำนวนรวมทั้งหมด", "ราคา x จำนวน รวมเท่าไร", "(ราคา คูณ จำนวน) รวมเท่าไร"):
    o = ask_(q); t(q, f"total {times}," in o, o)
o = ask_("ราคาคูณจำนวนรวมแยกตามสาขา"); t("a product of each branch", all(fmt(sum(r[3] * r[4] for r in days if r[1] == b)) in o for b in ("ตรัง", "พังงา", "ระนอง")), o)
o = ask_("ยอดเงินหารจำนวนรวมเท่าไร"); t("no total of quotients", fmt(sum(r[5] / r[3] for r in days)) not in o and says(o, "ยอดเงิน:", "จำนวน:"), o)

# the highest without slots, where a date stands in front: the whole row, for the date alone names nothing
R = random.Random(9)
bills = [[f"2026-{R.randint(8, 10):02}-{R.randint(1, 28):02}", f"B{1000 + i}", R.choice(("ตรัง", "พังงา")), R.choice(("คุณเอก", "คุณโท", "คุณตรี")), i * 7 % 997 + 100] for i in range(300)]
f = [put("บิล.csv", [["วันที่", "เลขที่", "สาขา", "ลูกค้า", "ยอดเงิน"]] + bills)]
top = max(bills, key=lambda r: r[4]); low = min((r for r in bills if r[2] == "ตรัง"), key=lambda r: r[4])
o = ask.answer([*f, "รายการไหนยอดเงินสูงสุด ของลูกค้าคนไหน"]); t("the row of the highest", any(l.startswith("its row") and says(l, top[1], top[3]) for l in o.split("\n")), o)
o = ask.answer([*f, "รายการของตรังที่ยอดเงินต่ำสุด ลูกค้าคนไหน"]); t("the row of the lowest of a branch", any(l.startswith("its row") and says(l, low[1], low[3]) for l in o.split("\n")), o)
o = ask.answer([*f, "ยอดเงินรวมเท่าไร"]); t("no row where none is asked", "its row" not in o, o)

# what SKILL.md no longer says with every question stands below the result when it is needed, and only then
up = ask.with_orders
t("a row job: how to run it", says(up("FILE a\nROW JOB: x"), "rows FILE", "--dry", "--labels ส่ง-ดี"))
t("a finished job: not opened again", "Do not open" in up("FILE a\nJOB DONE by haiku, 5 tokens"))
t("a change not yet applied", "work that change into the number" in up("FILE a\n* ก: NOT YET APPLIED TO THE NUMBER: 1/1 x"))
t("else nothing is added", up("FILE a\nยอด: count 2, total 5") == "FILE a\nยอด: count 2, total 5")

# a question that looks at every row once takes about as long as a sum: 20,000 rows were 25 seconds and more for the highest, as it was sought again for every row
import time
put("big.csv", [["วันที่", "สาขา", "ราคา"]] + [[f"2026-{i % 12 + 1:02d}-{i % 28 + 1:02d}", ("ตรัง", "กระบี่")[i % 2], i * 7919 % 19997] for i in range(20000)])
def took(q):
    at = time.time(); o = slots(["big.csv"], q); t("many rows: an answer", "20,000 of 20,000 rows" in o, o); return time.time() - at
plain = min(took("ขอ=ราคา แยก=สาขา") for _ in range(2))
for q in ("ขอ=ราคา สูงที่สุด", "ขอ=ราคา ต่ำที่สุด", "ขอ=ราคา เทียบ=ตรัง,กระบี่"): x = took(q); t(f"many rows: {q}", x < 4 * plain + 2, (x, plain))

print(f"gaps {good} ok {bad} bad"); sys.exit(bool(bad))
