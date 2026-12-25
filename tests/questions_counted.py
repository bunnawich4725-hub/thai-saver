"""'How many glasses': the counting word is not in the file, so the field that counts has to be found, and named in the answer."""
import datetime, os, random
os.environ["ASK_TODAY"] = "2026-12-25"
R = random.Random(21)
M = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()
D = [datetime.date(2026, 1, 1) + datetime.timedelta(R.randrange(300)) for _ in range(300)]
SALES = [{"วันที่": f"{d.day} {M[d.month - 1]} {d.year + 543}", "สาขา": R.choice(["รังสิต", "บางนา", "สยาม"]), "เมนู": R.choice(["กาแฟเย็น", "โกโก้", "ชาเขียว", "น้ำส้ม"]), "จำนวน": R.randint(1, 9), "ราคา": R.choice([40, 55, 65]), "_d": d} for d in D]
H1 = ["วันที่", "สาขา", "เมนู", "จำนวน", "ราคา"]
QTY = [dict(r, qty=r["จำนวน"]) for r in SALES]
H1E = ["วันที่", "สาขา", "เมนู", "qty", "ราคา"]
STOCK = [{"สินค้า": f"{a} {b} {i}", "ผู้ขาย": R.choice(["เจริญชัย", "รุ่งเรือง"]), "ราคาขาย": R.randint(10, 900), "คงเหลือ": R.randint(0, 80), "ขายต่อเดือน": R.randint(1, 60), "จุดสั่งซื้อ": 10} for i, (a, b) in enumerate((a, b) for a in ("น้ำปลา", "ซอสพริก", "น้ำมันพืช", "กะทิ") for b in ("เล็ก", "กลาง", "ใหญ่") for _ in range(10))]
H2 = ["สินค้า", "ผู้ขาย", "ราคาขาย", "คงเหลือ", "ขายต่อเดือน", "จุดสั่งซื้อ"]
n, month = (lambda r: r["จำนวน"]), (lambda *m: lambda r: r["_d"].month in m)
at, is_ = (lambda x: lambda r: r["สาขา"] == x), (lambda *x: lambda r: any(r["เมนู"].startswith(y) for y in x))
AND = lambda *p: lambda r: all(f(r) for f in p)
ALL = lambda r: True
S1 = [("เดือนมีนาคม 2569 ขายได้กี่แก้ว", month(3), n), ("ไตรมาส 2 ปี 2569 ขายไปกี่แก้ว", month(4, 5, 6), n), ("มี.ค. 69 รังสิตขายรวมกี่แก้ว", AND(month(3), at("รังสิต")), n), ("กาแฟกับโกโก้ เดือนพฤษภาคม 2569 รวมกี่แก้ว", AND(month(5), is_("กาแฟ", "โกโก้")), n), ("สาขาสยามขายโกโก้ได้ทั้งหมดกี่แก้ว", AND(at("สยาม"), is_("โกโก้")), n), ("ทั้งปีขายกี่ถ้วย", ALL, n), ("โกโก้ขายไปกี่ขวดแล้ว", is_("โกโก้"), n), ("ขายได้ทั้งหมดกี่ชิ้น", ALL, n), ("จำนวนแก้วรวมเดือนมีนาคม 2569", month(3), n), ("น้ำส้มออกไปกี่แก้ว เดือน มิ.ย. 69", AND(month(6), is_("น้ำส้ม")), n), ("เดือนมีนาคม 2569 มีคนสั่งกี่แก้ว", month(3), n),
      ("มัทฉะขายได้กี่แก้ว", None, n), ("เดือนมีนาคม 2569 มัทฉะขายได้กี่แก้ว", None, n), ("สาขาลาดพร้าวขายกี่แก้ว", None, n)]
S2 = [("รังสิตขายได้กี่แก้ว", at("รังสิต"), n), ("เดือนมีนาคม 2569 ขายได้กี่แก้ว", month(3), n)]
left, sold = (lambda r: r["คงเหลือ"]), (lambda r: r["ขายต่อเดือน"])
kind = lambda x: lambda r: r["สินค้า"].startswith(x)
S3 = [("น้ำปลาเหลือกี่ขวด", kind("น้ำปลา"), left), ("กะทิเหลืออยู่ทั้งหมดกี่กล่อง", kind("กะทิ"), left), ("ของเจริญชัยเหลือรวมกี่ชิ้น", lambda r: r["ผู้ขาย"] == "เจริญชัย", left), ("ซอสพริกขายได้เดือนละกี่ขวด", kind("ซอสพริก"), sold), ("น้ำตาลเหลือกี่ถุง", None, left)]
SETS = [("glasses", H1, SALES, S1), ("glasses, qty", H1E, QTY, S2), ("bottles", H2, STOCK, S3)]
csv_ = lambda h, rows: "\n".join([",".join(h)] + [",".join(str(r[x]) for x in h) for r in rows])
BOTH = csv_(["เมนู", "จำนวนขาย", "จำนวนแถม"], [{"เมนู": f"ชา{i}", "จำนวนขาย": i, "จำนวนแถม": 2} for i in range(1, 61)])
TWO = csv_(["เมนู", "จำนวนเช้า", "จำนวนบ่าย"], [{"เมนู": f"ชา{i}", "จำนวนเช้า": i, "จำนวนบ่าย": 2} for i in range(1, 61)])
MONEY = csv_(["เมนู", "ราคา"], [{"เมนู": f"ชา{i}", "ราคา": i} for i in range(1, 61)])
SOLD = csv_(H2, STOCK)
told = lambda f: lambda o: "READ AS" in o and f"'{f}'" in o
CHECKS = [("counted: the field is named", {"a.csv": csv_(H1, SALES)}, "a.csv ขายได้กี่แก้ว", (), told("จำนวน")),
          ("counted: the verb picks the field", {"a.csv": BOTH}, "a.csv ขายได้กี่แก้ว", (), lambda o: "จำนวนขาย: count 60, total 1,830" in o and "จำนวนแถม: count" not in o and told("จำนวนขาย")(o)),
          ("counted: two fields could be it, both shown", {"a.csv": TWO}, "a.csv ขายได้กี่แก้ว", (), lambda o: "จำนวนเช้า: count 60, total 1,830" in o and "จำนวนบ่าย: count 60, total 120" in o and "more than one" in o),
          ("counted: no field counts, so no figure", {"a.csv": MONEY}, "a.csv ขายได้กี่แก้ว", (), lambda o: "NOT CALCULATED" in o and "total" not in o),
          ("counted: per branch", {"a.csv": csv_(H1, SALES)}, "a.csv แต่ละสาขาขายได้กี่แก้ว", (), lambda o: "total จำนวน" in o and f"(all)|300|{sum(map(n, SALES)):,}" in o),
          ("counted: per day", {"a.csv": csv_(H1, SALES)}, "a.csv เฉลี่ยขายได้วันละกี่แก้ว", (), lambda o: f"= {round(sum(map(n, SALES)) / len(set(D)), 2):g}" in o),
          ("counted: sold out is counted in rows", {"a.csv": SOLD}, "a.csv ของหมดมีกี่ขวด", (), lambda o: "คงเหลือ = 0:" in o and "READ AS" not in o),
          ("counted: rows under a limit stay rows", {"a.csv": SOLD}, "a.csv สินค้าที่คงเหลือไม่ถึง 10 มีกี่ตัว", (), lambda o: "READ AS" not in o),
          ("counted: nothing to add up, so the rows stay out", {"a.csv": csv_(H1, SALES)}, "a.csv เดือนมีนาคมถึงมิถุนายน 2569 มัทฉะขายได้กี่แก้ว", (), lambda o: "NOT CALCULATED" in o and o.count("\n") < 25),
          ("counted: one glass on every row", {"a.csv": "เมนู,สาขา,จำนวน,ราคา\n" + "\n".join(f"ชา{i},{'สยาม' if i % 3 else 'บางนา'},1,{i + 30}" for i in range(1, 91))}, "a.csv สาขาสยามขายได้กี่แก้ว", (), lambda o: "จำนวน: count 60, total 60" in o),
          ("counted: boxes and pieces are not added", {"a.csv": "สินค้า,จำนวน\n" + "\n".join(f"ของ{i},{i} {'กล่อง' if i % 2 else 'ชิ้น'}" for i in range(1, 91))}, "a.csv ขายได้กี่กล่อง", (), lambda o: "NOT CALCULATED" in o and "in 'กล่อง', total 2,025" in o)]
