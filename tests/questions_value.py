"""Value, cost, profit and sales: price times the right quantity, or a line on what is missing. The sum of the unit prices is never the answer."""
import random
R = random.Random(17)
N = [f"{a}{b}" for a in ("แชมพู", "สบู่", "ยาสีฟัน", "ผงซักฟอก", "น้ำยาล้างจาน", "กระดาษทิชชู") for b in ("ใหญ่", "กลาง", "เล็ก", "เติม", "ซอง", "คู่", "พิเศษ", "ประหยัด", "หอม", "เย็น", "สดชื่น", "อ่อนโยน", "เข้มข้น")]
E = [f"{a} {b}" for a in ("Soap", "Shampoo", "Brush", "Towel", "Lotion", "Candle") for b in ("small", "large", "red", "blue", "green", "white", "black", "pink", "grey", "gold", "mini", "travel", "deluxe")]
ALL = lambda r: True
MONEY = lambda h: any(w in h.lower() for w in ("ราคา", "ทุน", "บาท", "price", "cost", "เงิน", "มูลค่า", "กำไร", "amount"))


def table(head, names=N, **fixed):
    rows = []
    for n in names:
        r = {head[0]: n}
        for h in head[1:]:
            r[h] = R.randint(20, 400) if MONEY(h) else R.randint(1, 60)
        if any("ทุน" in h or "cost" in h.lower() for h in head):  # a cost is below its price
            c = next(h for h in head if "ทุน" in h or "cost" in h.lower())
            p = next((h for h in head if h != c and ("ราคา" in h or "price" in h.lower())), None)
            if p: r[c] = max(5, r[p] - R.randint(3, 15))
        rows.append(r)
    return rows


x = lambda a, b: (lambda r: r[a] * r[b])
gain = lambda s, c, n: (lambda r: (r[s] - r[c]) * r[n])
col = lambda a: (lambda r: r[a])
VALUE = ["มูลค่าสต็อกรวมเท่าไร", "มูลค่ารวมเท่าไร", "สินค้าทั้งหมดมีมูลค่าเท่าไร", "มูลค่าสินค้าทั้งร้านกี่บาท"]
SALES = ["รวมทั้งหมดกี่บาท", "ยอดรวมเท่าไร", "ยอดขายรวมเท่าไร", "รวมเป็นเงินเท่าไร", "ยอดเงินรวมทั้งหมดเท่าไร"]
SETS = []


def add(title, head, right=(), none=(), names=N):
    SETS.append((title, head, table(head, names), [(q, ALL, v) for qs, v in right for q in qs] + [(q, None, None) for q in none]))


# one bare quantity
for h in ("จำนวน", "จำนวนชิ้น", "จำนวน (ชิ้น)", "ชิ้น", "Qty", "ปริมาณ"):
    add(f"{h}", ["สินค้า", "ราคา", h], [(VALUE + SALES, x("ราคา", h))])
for h in ("คงเหลือ", "สต็อก", "จำนวนคงเหลือ"):
    add(f"{h}", ["สินค้า", "ราคา", h], [(VALUE, x("ราคา", h))], ["ยอดขายรวมเท่าไร"])
for p, h in (("Price", "Qty"), ("Unit price", "Quantity"), ("Price (THB)", "Units"), ("Price", "Pcs")):
    add(f"{p}, {h}", ["Item", p, h], [(VALUE + SALES + ["total stock value", "what is the total value", "total sales"], x(p, h))], names=E)
add("cost, price, quantity", ["Item", "Cost", "Price", "Quantity"], [(["total cost", "ต้นทุนรวมเท่าไร", "มูลค่าสต็อกตามทุนเท่าไร", "มูลค่าตามราคาทุนรวมเท่าไร"], x("Cost", "Quantity")), (["total profit", "กำไรรวมเท่าไร"], gain("Price", "Cost", "Quantity")), (["มูลค่าสต็อกตามราคาขายเท่าไร"], x("Price", "Quantity"))], names=E)
add("ทุน ราคาขาย จำนวน", ["สินค้า", "ทุน", "ราคาขาย", "จำนวน"], [(["ต้นทุนรวมเท่าไร", "ทุนทั้งหมดเท่าไร", "มูลค่าสต็อกคิดตามทุนเท่าไร"], x("ทุน", "จำนวน")), (["กำไรรวมเท่าไร", "กำไรทั้งหมดกี่บาท"], gain("ราคาขาย", "ทุน", "จำนวน")), (["ยอดขายรวมเท่าไร", "มูลค่าสต็อกตามราคาขายเท่าไร"], x("ราคาขาย", "จำนวน")), (["ต้นทุนเฉลี่ยเท่าไร"], col("ทุน")), (["ราคาขายเฉลี่ยเท่าไร"], col("ราคาขาย"))])
# which quantity: sold for sales, what is left for stock
add("คงเหลือ และ จำนวนขาย", ["สินค้า", "ราคา", "คงเหลือ", "จำนวนขาย"], [(VALUE, x("ราคา", "คงเหลือ")), (["ยอดขายรวมเท่าไร", "รายได้รวมเท่าไร"], x("ราคา", "จำนวนขาย"))])
add("ทุน คงเหลือ จำนวนขาย", ["สินค้า", "ต้นทุน", "ราคาขาย", "คงเหลือ", "จำนวนขาย"], [(["กำไรรวมเท่าไร"], gain("ราคาขาย", "ต้นทุน", "จำนวนขาย")), (["มูลค่าสต็อกตามทุนรวมเท่าไร"], x("ต้นทุน", "คงเหลือ"))])
# more than one could be it: asked about, unless the question names one
add("สั่ง และ รับ", ["สินค้า", "ราคา", "จำนวนสั่ง", "จำนวนรับ"], [(["มูลค่ารวมตามจำนวนรับเท่าไร"], x("ราคา", "จำนวนรับ")), (["มูลค่ารวมของจำนวนสั่งเท่าไร"], x("ราคา", "จำนวนสั่ง"))], VALUE + ["ต้นทุนรวมเท่าไร", "กำไรรวมเท่าไร", "รวมเป็นเงินเท่าไร"])
add("ordered and received", ["Item", "Price", "Qty ordered", "Qty received"], [], VALUE + ["total value"], names=E)
add("two stocks", ["สินค้า", "ราคา", "สต็อกร้าน", "สต็อกโกดัง"], [], VALUE)
# no quantity at all
add("no quantity", ["สินค้า", "ราคา", "ชั้นวาง"], [(["ราคาเฉลี่ยเท่าไร", "รวมเป็นเงินเท่าไร", "รวมทั้งหมดกี่บาท"], col("ราคา"))], VALUE + ["ต้นทุนรวมเท่าไร", "กำไรรวมเท่าไร", "ยอดขายรวมเท่าไร"])
add("no quantity, cost and price", ["สินค้า", "ทุน", "ราคาขาย", "ชั้นวาง"], [], VALUE + ["ต้นทุนรวมเท่าไร", "กำไรรวมเท่าไร"])
add("no quantity, English", ["Item", "Cost", "Price", "Shelf"], [], ["total value", "total stock value", "total cost", "total profit", "มูลค่ารวมเท่าไร"], names=E)
add("pack size is no quantity", ["สินค้า", "ราคา", "จำนวนต่อกล่อง"], [], VALUE)
add("no cost column", ["สินค้า", "ราคาขาย", "คงเหลือ"], [], ["มูลค่าสต็อกตามทุนเท่าไร", "ต้นทุนรวมเท่าไร", "กำไรรวมเท่าไร"])
# a column that is the money of the row already
for h in ("รวมเงิน", "มูลค่า", "จำนวนเงิน", "ราคารวม", "Amount"):
    add(f"line total {h}", ["สินค้า", "ราคา", "จำนวน", h], [(["มูลค่ารวมเท่าไร", "รวมเป็นเงินเท่าไร"], col(h))])
# by weight
add("price by weight", ["สินค้า", "ราคาต่อกก.", "น้ำหนัก (กก.)"], [(VALUE + ["รวมเป็นเงินเท่าไร"], x("ราคาต่อกก.", "น้ำหนัก (กก.)"))])
add("price by the piece beside a weight", ["สินค้า", "ราคาต่อชิ้น", "น้ำหนัก (กก.)", "จำนวน"], [(VALUE, x("ราคาต่อชิ้น", "จำนวน")), (["น้ำหนักรวมเท่าไร"], col("น้ำหนัก (กก.)"))])
add("price by weight, weight and pieces", ["สินค้า", "ราคาต่อกก.", "น้ำหนัก (กก.)", "จำนวน (ชิ้น)"], [], VALUE)
add("price of a box, count of pieces", ["สินค้า", "ราคาต่อกล่อง", "จำนวน (ชิ้น)"], [], VALUE)
add("weight of one", ["สินค้า", "น้ำหนักต่อชิ้น (กก.)", "จำนวน"], [(["น้ำหนักรวมเท่าไร"], x("น้ำหนักต่อชิ้น (กก.)", "จำนวน"))])
# boxes, pieces in each box, price of a piece: the chain is followed to its end or refused
for box, each_, price in (("จำนวนลัง", "ชิ้นต่อลัง", "ราคาต่อชิ้น"), ("จำนวน (กล่อง)", "จำนวนชิ้นต่อกล่อง", "ราคาชิ้นละ"), ("แพ็ค", "ชิ้น/แพ็ค", "ราคา/ชิ้น")):
    add(f"chain {box}", ["สินค้า", box, each_, price], [(VALUE + ["รวมเป็นเงินเท่าไร"], (lambda b, e, p: lambda r: r[b] * r[e] * r[p])(box, each_, price)), (["มีของรวมกี่ชิ้น", "มีสินค้าทั้งหมดกี่ชิ้น"], x(box, each_))])
add("chain in English", ["Item", "Boxes", "Pieces per box", "Price per piece"], [(["total value", "มูลค่ารวมเท่าไร"], lambda r: r["Boxes"] * r["Pieces per box"] * r["Price per piece"])], names=E)
add("chain by land", ["แปลง", "ไร่", "ผลผลิตต่อไร่ (กก.)", "ราคาต่อกก."], [(["มูลค่ารวมเท่าไร", "ขายได้เงินรวมเท่าไร"], lambda r: r["ไร่"] * r["ผลผลิตต่อไร่ (กก.)"] * r["ราคาต่อกก."]), (["ผลผลิตรวมเท่าไร"], x("ไร่", "ผลผลิตต่อไร่ (กก.)"))])
add("no link in the chain", ["สินค้า", "จำนวนลัง", "ราคาต่อชิ้น"], [], VALUE + ["มีของรวมกี่ชิ้น"])
add("price of what, beside boxes and pieces", ["สินค้า", "จำนวนลัง", "ชิ้นต่อลัง", "ราคา"], [], VALUE)
add("rent by the day", ["รถ", "ค่าเช่าต่อวัน", "เช่ากี่วัน"], [(["ค่าเช่ารวมเท่าไร", "ค่าเช่ารถรวมกี่บาท"], x("ค่าเช่าต่อวัน", "เช่ากี่วัน"))])
add("fee for each person", ["คอร์ส", "ค่าเรียนต่อคน", "ผู้เรียน"], [(["ค่าเรียนรวมเท่าไร", "รายได้ค่าเรียนรวมเท่าไร"], x("ค่าเรียนต่อคน", "ผู้เรียน"))])
# tables that are not about goods stay as they were
add("projects", ["โครงการ", "รายได้", "ต้นทุน"], [(["ต้นทุนรวมเท่าไร"], col("ต้นทุน")), (["รายได้รวมเท่าไร"], col("รายได้"))])
add("months with a count", ["เดือน", "จำนวน (ชิ้น)", "ยอดขาย (บาท)", "ต้นทุน (บาท)"], [(["ต้นทุนรวมเท่าไร"], col("ต้นทุน (บาท)")), (["ยอดขายรวมเท่าไร"], col("ยอดขาย (บาท)")), (["กำไรรวมเท่าไร"], lambda r: r["ยอดขาย (บาท)"] - r["ต้นทุน (บาท)"])])
add("cost by project", ["โครงการ", "จำนวน", "ต้นทุน"], [(["ต้นทุนรวมเท่าไร"], col("ต้นทุน"))])
add("goods with a cost only", ["สินค้า", "จำนวน", "ต้นทุน"], [(["ต้นทุนรวมเท่าไร", "มูลค่าสต็อกเท่าไร"], x("ต้นทุน", "จำนวน"))])
add("income and expense", ["แผนก", "รายได้", "ค่าใช้จ่าย"], [(["กำไรรวมเท่าไร"], lambda r: r["รายได้"] - r["ค่าใช้จ่าย"])])
add("sales by branch", ["สาขาที่", "ยอดขาย", "จำนวนลูกค้า"], [(["ยอดขายรวมเท่าไร"], col("ยอดขาย"))])

from totals import as_csv
T = {"shop.csv": as_csv(["สินค้า", "หมวด", "ราคา", "จำนวน"], [{**r, "หมวด": "ABC"[i % 3]} for i, r in enumerate(table(["สินค้า", "ราคา", "จำนวน"]))])}
B = {"shop.csv": T["shop.csv"].replace("จำนวน", "ชั้นวาง")}
W = {"shop.csv": as_csv(["สินค้า", "ราคา", "จำนวน", "น้ำหนัก (กก.)"], table(["สินค้า", "ราคา", "จำนวน", "น้ำหนัก (กก.)"]))}
D = {"shop.csv": as_csv(["สินค้า", "ราคา", "จำนวน", "ส่วนลด"], table(["สินค้า", "ราคา", "จำนวน", "ส่วนลด"]))}
CHECKS = [
    ("value of every group", T, "shop.csv มูลค่ารวมแยกตามหมวดเท่าไร", (), lambda o: "total ราคา * จำนวน" in o and "total ราคา|" not in o),
    ("value of every group without a quantity", B, "shop.csv มูลค่ารวมแยกตามหมวดเท่าไร", (), lambda o: "NOT CALCULATED" in o and "total ราคา" not in o),
    ("the most valuable", T, "shop.csv สินค้าไหนมีมูลค่ามากที่สุด", (), lambda o: "ราคา * จำนวน: count 78" in o and "highest" in o),
    ("two quantities are named", {"shop.csv": T["shop.csv"].replace("หมวด,ราคา,จำนวน", "จำนวนรับ,ราคา,จำนวนสั่ง").replace(",A,", ",4,").replace(",B,", ",5,").replace(",C,", ",6,")}, "shop.csv มูลค่ารวมเท่าไร", (), lambda o: "จำนวนรับ" in o.split("NOT CALCULATED")[-1] and "จำนวนสั่ง" in o.split("NOT CALCULATED")[-1]),
    ("ราคารวม says what it adds", T, "shop.csv ราคารวมทั้งหมดเท่าไร", (), lambda o: "ราคา * จำนวน" in o),
    ("น้ำหนักรวม says what it adds", W, "shop.csv น้ำหนักรวมเท่าไร", (), lambda o: "น้ำหนัก (กก.) * จำนวน" in o),
    ("a discount is told", D, "shop.csv รวมเป็นเงินเท่าไร", (), lambda o: "ราคา * จำนวน" in o and "CHECK" in o and "ส่วนลด" in o),
    ("profit of a stock list is if all is sold", {"shop.csv": as_csv(["สินค้า", "ทุน", "ราคาขาย", "คงเหลือ"], table(["สินค้า", "ทุน", "ราคาขาย", "คงเหลือ"]))}, "shop.csv กำไรรวมเท่าไร", (), lambda o: "(ราคาขาย - ทุน) * คงเหลือ" in o and "ราคาขาย - ทุน: count" not in o and "READ AS" in o),
    ("if all of it sells", T, "shop.csv ถ้าขายหมดจะได้เงินเท่าไร", (), lambda o: "ราคา * จำนวน: count 78" in o),
    ("the quantity itself, and a price that chooses rows", {"shop.csv": T["shop.csv"].replace("ราคา", "ราคา/ชิ้น")}, "shop.csv จำนวนรวมของรายการราคา 250 บาทขึ้นไป", (), lambda o: "ราคา/ชิ้น *" not in o),
    ("a seller is no selling price", {"shop.csv": as_csv(["สินค้า", "ผู้ขาย", "ต้นทุน", "ราคาขาย", "คงเหลือ"], [{**r, "ผู้ขาย": "ร้าน" + "กขค"[i % 3]} for i, r in enumerate(table(["สินค้า", "ต้นทุน", "ราคาขาย", "คงเหลือ"]))])}, "shop.csv แต่ละผู้ขายมีมูลค่าสต็อกรวมเท่าไร", (), lambda o: "total ต้นทุน * คงเหลือ" in o and "total ราคาขาย * คงเหลือ" in o),
    ("a sum of what was paid says what it adds", B, "shop.csv รวมทั้งหมดกี่บาท", (), lambda o: "ราคา: count 78" in o and "CHECK" in o),
    ("tax is no value", {"shop.csv": T["shop.csv"]}, "shop.csv ราคาเฉลี่ยก่อนภาษีมูลค่าเพิ่มเท่าไร", (), lambda o: "ราคา * จำนวน: count" not in o and "is the price of one" in o),
]
