"""Cells that hold a number and a unit. Words for one single piece add up, and the answer says so; a dozen, a box or a weight never does by itself."""
import csv, io


def f(cells, head=("ชื่อ", "ราคา", "จำนวน"), more=()):
    s = io.StringIO(); csv.writer(s).writerows([head] + [(f"ของ{i:02}", 10 + i, c, *(x[i] for x in more)) for i, c in enumerate(cells)]); return s.getvalue()


ONE = [40, "25 ตัว", "-", 3, "7 อัน", "ไม่ได้นับ", 11, 30, "20 ชิ้น", 5, 12, "20 ชิ้น"]     # 173 in 10 rows
NAMED = ["25 ตัว", "7 อัน", "20 ชิ้น", "20 ชิ้น", "3 pcs", "1 ตัว"]                              # 76, a unit in every row
BOX = [40, "25 ตัว", "-", 3, "7 กล่อง", "ไม่ได้นับ", 11, "20 ชิ้น", 5, 12]
KG = ["5 กก.", "300 กรัม", "2 กก.", "-", "4 กก.", "250 กรัม"]
DOZEN = ["2 โหล", "5 ชิ้น", "1 โหล", "-", "7 ชิ้น", "4 ชิ้น"]
WHO = ["ก", "ข"] * 6
total = lambda n, x: lambda o: f"count {n}, total {x}" in o
told = lambda o: "LEFT OUT: 2 of" in o and "ของ02" in o and "ของ05" in o and "ไม่ได้นับ: 1" in o
apart = lambda o: "count 8, total" not in o and "123" not in o and "can't be added" in o
SETS = []
CHECKS = [
    ("single pieces add up", {"a.csv": f(ONE)}, "a.csv จำนวนรวมทั้งหมดเท่าไหร่", (), total(10, "173")),
    ("single pieces: the units are told", {"a.csv": f(ONE)}, "a.csv จำนวนรวมทั้งหมดเท่าไหร่", (), lambda o: "UNIT: จำนวน" in o and all(x in o.split("UNIT: จำนวน")[1] for x in ("ตัว", "อัน", "ชิ้น", "no unit"))),
    ("single pieces: cells with no number are told", {"a.csv": f(ONE)}, "a.csv จำนวนรวมทั้งหมดเท่าไหร่", (), told),
    ("single pieces, sum", {"a.csv": f(ONE)}, "", ("a.csv", "sum", "จำนวน"), lambda o: total(10, "173")(o) and "UNIT: จำนวน" in o and told(o)),
    ("single pieces, times the price", {"a.csv": f(ONE)}, "", ("a.csv", "sum", "ราคา * จำนวน"), lambda o: total(10, "2,613")(o) and "UNIT: จำนวน" in o),
    ("single pieces, a unit in every row", {"a.csv": f(NAMED)}, "a.csv จำนวนรวมเท่าไหร่", (), lambda o: total(6, "76")(o) and "UNIT: จำนวน" in o),
    ("single pieces, per maker", {"a.csv": f(ONE, ("ชื่อ", "ราคา", "จำนวน", "ผู้ขาย"), (WHO,))}, "a.csv จำนวนรวมแยกตามผู้ขาย", (), lambda o: "(all)|12|173" in o and "UNIT: จำนวน" in o and told(o)),
    ("one unit in every row needs no line", {"a.csv": f(["5 ชิ้น", "6 ชิ้น", "7 ชิ้น"])}, "a.csv จำนวนรวมเท่าไหร่", (), lambda o: total(3, "18")(o) and "UNIT:" not in o),
    ("a box among pieces is not added", {"a.csv": f(BOX)}, "a.csv จำนวนรวมทั้งหมดเท่าไหร่", (), apart),
    ("a box among pieces: cells with no number are told", {"a.csv": f(BOX)}, "a.csv จำนวนรวมทั้งหมดเท่าไหร่", (), told),
    ("a box among pieces, per maker: told, not passed over", {"a.csv": f(BOX, ("ชื่อ", "ราคา", "จำนวน", "ผู้ขาย"), (WHO,))}, "a.csv จำนวนรวมแยกตามผู้ขาย", (), lambda o: "NOT CALCULATED: จำนวน" in o),
    ("a box among pieces, sum is refused", {"a.csv": f(BOX)}, "", ("a.csv", "sum", "จำนวน"), lambda o: "NO DATA" in o and "count" not in o),
    ("weights are not added", {"a.csv": f(KG)}, "a.csv จำนวนรวมทั้งหมดเท่าไหร่", (), lambda o: "561" not in o and "can't be added" in o and "LEFT OUT: 1 of 6" in o and "ของ03" in o),
    ("a dozen with its size is added", {"a.csv": f(DOZEN)}, "a.csv จำนวนรวมกี่ชิ้น 1 โหล = 12 ชิ้น", (), lambda o: total(5, "52")(o) and "LEFT OUT: 1" in o and "ของ03" in o and "can't be added" not in o),
    ("a dozen without its size is not", {"a.csv": f(DOZEN)}, "a.csv จำนวนรวมกี่ชิ้น", (), lambda o: "can't be added" in o and "count 5, total" not in o),
]
CHECKS += [
    ("เท่าไหร่ after a named field is not a question about the price", {"a.csv": f([5, 6, 7])}, "a.csv จำนวนรวมเท่าไหร่", (), lambda o: total(3, "18")(o) and "ราคา: count" not in o),
    ("เท่าไหร่ with ขาย is about money: price times quantity", {"a.csv": f([5, 6, 7])}, "a.csv จำนวนรวมเท่าไหร่ ขายรวมเท่าไหร่", (), lambda o: "ราคา * จำนวน: count 3, total 200" in o),
    ("เท่าไหร่ alone still is", {"a.csv": f([5, 6, 7])}, "a.csv ทั้งหมดรวมเท่าไหร่", (), lambda o: "ราคา: count" in o),
]
