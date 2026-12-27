"""What the calling AI understood, written after the question: slots.py SKILL_FOLDER [-v]

    ร้าน.csv ตัดที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้ // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก

What the slots could break, each with its tests below:
- a question without slots must be answered as before (same.py), and hint words for a document too (HINTS)
- a formula or a heading with = in it taken for a slot (NOT SLOTS)
- a slot filled with a guess, a value of two columns, one value kept and left out, nothing left: a figure for other rows (WRONG)
- a slot that forgets half of the question: a leave-out, a name, a period, a limit (FORGOTTEN)
- loose writing read as part of a value (LOOSE)
Right slots: every figure is added up here, apart from the skill, and has to be in the answer. tests/slots_random.py makes new ones from a seed."""
import csv, io, os, random, re, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.join(S, "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask
R = random.Random(2570); r = R.randint
fmt = lambda x: x if isinstance(x, str) else f"{x:,.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else f"{x:,}"
BOX = tempfile.mkdtemp(); os.chdir(BOX)
RIGHT, WRONG, LOOSE, SAME = [], [], [], []


def table(name, head, rows):
    with open(name, "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows([head, *rows])
    return [dict(zip(head, x)) for x in rows]


M = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน"]; SHORT = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย."]
price = {"หมูปิ้ง": 10, "ข้าวเหนียว": 15, "น้ำพริก": 60, "ไข่เค็ม": 12}
A = table("ร้าน.csv", ["วันที่", "จังหวัด", "สินค้า", "จำนวน", "ราคา", "สถานะ"], [(f"{r(1, 28):02}/{r(1, 4):02}/2569", R.choice(["นนทบุรี", "ชลบุรี", "ตรัง"]), i := R.choice(list(price)), r(1, 20), price[i], R.choice(["สำเร็จ", "สำเร็จ", "ยกเลิก", "คืนสินค้า"])) for _ in range(400)])
B = table("คลัง.csv", ["สินค้า", "หมวด", "จำนวนลัง", "ชิ้นต่อลัง", "ทุนต่อชิ้น", "จุดสั่งซื้อ"], [(f"{R.choice(['สบู่', 'แชมพู', 'ทิชชู่'])} {i + 1}", R.choice(["ห้องน้ำ", "ครัว", "ทั่วไป"]), r(0, 30), R.choice([6, 12, 24]), r(10, 90), r(3, 12)) for i in range(120)])
C = table("แรง.csv", ["ชื่อ", "แผนก", "ค่าแรงต่อวัน", "จำนวนวัน", "ชั่วโมงโอที", "ค่าโอทีต่อชั่วโมง"], [(f"พนักงาน {i + 1:02}", R.choice(["ครัว", "บริการ", "ส่งของ"]), R.choice([400, 450, 520]), r(10, 26), r(0, 20), R.choice([60, 70, 80])) for i in range(80)])
D = table("งบ.csv", ["โครงการ", "ฝ่าย", "งบประมาณ", "จ่ายจริง"], [(f"งานที่ {i + 1}", R.choice(["ช่าง", "บัญชี", "ขาย"]), r(20, 90) * 1000, r(5, 95) * 1000) for i in range(60)])
E = table("bill.csv", ["Date", "Branch", "Item", "Qty", "Unit price", "Status"], [(f"2026-{r(1, 4):02}-{r(1, 28):02}", R.choice(["Rama 9", "Silom", "Ari"]), R.choice(["Latte", "Mocha", "Tea"]), r(1, 9), R.choice([55, 70, 85]), R.choice(["paid", "paid", "void"])) for _ in range(300)])

money, qty, one = (lambda x: x["จำนวน"] * x["ราคา"]), (lambda x: x["จำนวน"]), (lambda x: 1)
month = lambda x: int(x["วันที่"][3:5])
total = lambda some, f: sum(f(x) for x in some)


def right(file, q, slots, *want):
    RIGHT.append((file, q, slots, want))


ASKS = [("ขายได้กี่บาท", money, ["เงิน", "ยอดขาย", "กี่บาท", "มูลค่า", "ยอดเงิน", "รายได้"]), ("ขายได้กี่ชิ้น", qty, ["จำนวน", "จำนวนชิ้น", "กี่ชิ้น", "ปริมาณ"]), ("มีกี่บิล", one, ["กี่รายการ", "จำนวนรายการ", "กี่บิล", "นับรายการ"])]
outs = [("ตัดที่ยกเลิกออก", "ยกเลิก", ["ยกเลิก"]), ("ไม่เอารายการที่คืนสินค้า", "คืนสินค้า", ["คืนสินค้า"]), ("นอกจากยกเลิกกับคืนสินค้า", "ยกเลิก,คืนสินค้า", ["ยกเลิก", "คืนสินค้า"]), ("หักของที่ยกเลิกและคืนสินค้า", "ยกเลิกและคืนสินค้า", ["ยกเลิก", "คืนสินค้า"]), ("ยกเว้นตรัง", "ตรัง", ["ตรัง"])]
ins = [("หมูปิ้ง", "หมูปิ้ง", lambda x: x["สินค้า"] == "หมูปิ้ง"), ("น้ำพริกที่ตรัง", "น้ำพริก,ตรัง", lambda x: x["สินค้า"] == "น้ำพริก" and x["จังหวัด"] == "ตรัง"), ("ไข่เค็มกับข้าวเหนียว", "ไข่เค็มกับข้าวเหนียว", lambda x: x["สินค้า"] in ("ไข่เค็ม", "ข้าวเหนียว")), ("ตรังเดือนมีนาคม", "ตรัง, มีนาคม", lambda x: x["จังหวัด"] == "ตรัง" and month(x) == 3), ("จังหวัดชลบุรี", "จังหวัดชลบุรี", lambda x: x["จังหวัด"] == "ชลบุรี"), ("สองเดือนแรก มกรากับกุมภา", "มกราคม,กุมภาพันธ์", lambda x: month(x) < 3)]
for i, (iq, islot, keep) in enumerate(ins):
    for j, (aq, f, names) in enumerate(ASKS):
        some = [x for x in A if keep(x)]
        right("ร้าน.csv", f"{iq}{aq}", f"ขอ={names[i % len(names)]} เฉพาะ={islot}", total(some, f))
        oq, oslot, gone = outs[(i + j) % 4]
        left = [x for x in some if x["สถานะ"] not in gone]
        right("ร้าน.csv", f"{oq} {iq}{aq}", f"ขอ={names[(i + 1) % len(names)]} เฉพาะ={islot} ไม่นับ={oslot}", total(left, f))
for oq, oslot, gone in outs:
    for aq, f, names in ASKS:
        right("ร้าน.csv", f"{oq} {aq}", f"ขอ={names[0]} ไม่นับ={oslot}", total([x for x in A if not {x["สถานะ"], x["จังหวัด"]} & set(gone)], f))
groups = [("จังหวัด", "จังหวัด", lambda x: x["จังหวัด"]), ("สินค้า", "สินค้า", lambda x: x["สินค้า"]), ("เดือน", "เดือน", month), ("สถานะ", "สถานะ", lambda x: x["สถานะ"])]
for gq, gslot, key in groups:
    for aq, f, names in ASKS:
        by = lambda some: [total([x for x in some if key(x) == k], f) for k in sorted({key(x) for x in A}, key=str)]
        right("ร้าน.csv", f"แต่ละ{gq}{aq}", f"ขอ={names[1]} แยก={gslot}", *by(A))
    for word, pick in (("มากสุด", max), ("น้อยสุด", min), ("มากที่สุด", max)):
        right("ร้าน.csv", f"{gq}ไหนขายได้เงิน{word}", f"ขอ=เงิน{word} แยก={gslot}" if word != "มากที่สุด" else f"ขอ=เงิน,{word} แยก={gslot}", pick(total([x for x in A if key(x) == k], money) for k in {key(x) for x in A}))
right("ร้าน.csv", "แต่ละจังหวัดไม่นับยกเลิกขายได้กี่บาท", "ขอ=เงิน แยก=จังหวัด ไม่นับ=ยกเลิก", *[total([x for x in A if x["จังหวัด"] == k and x["สถานะ"] != "ยกเลิก"], money) for k in ("ตรัง", "ชลบุรี", "นนทบุรี")])
right("ร้าน.csv", "หมูปิ้งแต่ละเดือนขายได้กี่ไม้", "ขอ=จำนวน แยก=เดือน เฉพาะ=หมูปิ้ง", *[total([x for x in A if month(x) == k and x["สินค้า"] == "หมูปิ้ง"], qty) for k in (1, 2, 3, 4)])
right("ร้าน.csv", "ยอดขายแยกจังหวัดกับเดือน", "ขอ=ยอดขาย แยก=จังหวัด,เดือน", *[total([x for x in A if x["จังหวัด"] == k and month(x) == m], money) for k in ("ตรัง", "ชลบุรี") for m in (1, 4)])
for k in ("ตรัง", "ชลบุรี"):
    some = [x for x in A if x["จังหวัด"] == k]; T = total(A, money)
    right("ร้าน.csv", f"{k}คิดเป็นกี่เปอร์เซ็นต์ของยอดขาย", f"ขอ=สัดส่วน เฉพาะ={k}", f"{total(some, money) * 100 / T:.1f}")
    right("ร้าน.csv", f"{k}ขายกี่ % ของเงินทั้งหมด", f"ขอ=เปอร์เซ็นต์ของยอดขาย เฉพาะ={k}", f"{total(some, money) * 100 / T:.1f}")
    right("ร้าน.csv", f"เฉลี่ยแล้ว{k}ขายได้บิลละเท่าไร", f"ขอ=เงินเฉลี่ย เฉพาะ={k}", total(some, money) / len(some))
    right("ร้าน.csv", f"{k}ขายเฉลี่ยครั้งละกี่บาท ไม่นับยกเลิก", f"ขอ=เฉลี่ย เฉพาะ={k} ไม่นับ=ยกเลิก", (lambda z: total(z, money) / len(z))([x for x in some if x["สถานะ"] != "ยกเลิก"]))
    right("ร้าน.csv", f"{k}เฉลี่ยบิลละกี่ชิ้น", f"ขอ=เฉลี่ยจำนวน เฉพาะ={k}", total(some, qty) / len(some))
pair = lambda f, a, b, key: (lambda x, y: (x, y, abs(x - y)))(*[total([x for x in A if key(x) == k], f) for k in (a, b)])
for a, b in (("นนทบุรี", "ตรัง"), ("ชลบุรี", "นนทบุรี"), ("ตรัง", "ชลบุรี")):
    right("ร้าน.csv", f"{a}มากกว่า{b}กี่บาท", f"ขอ=เงิน เทียบ={a},{b}", *pair(money, a, b, lambda x: x["จังหวัด"]))
    right("ร้าน.csv", f"{a}กับ{b}ใครขายได้หลายชิ้นกว่า", f"ขอ=จำนวน เทียบ={a}กับ{b}", *pair(qty, a, b, lambda x: x["จังหวัด"]))
for a, b in ((1, 2), (2, 4), (3, 4)):
    x, y, d = pair(money, a, b, month)
    right("ร้าน.csv", f"ยอดเดือน{M[a - 1]}เทียบ{M[b - 1]}", f"ขอ=เงิน เทียบ={M[a - 1]},{M[b - 1]}", x, y, d, f"{abs(y - x) * 100 / x:.1f}%")
    right("ร้าน.csv", f"{SHORT[a - 1]}กับ{SHORT[b - 1]}ขายต่างกันกี่ชิ้น", f"ขอ=จำนวน เทียบ={SHORT[a - 1]} กับ {SHORT[b - 1]}", *pair(qty, a, b, month))
right("ร้าน.csv", "ข้าวเหนียวกับไข่เค็มอันไหนขายได้เยอะชิ้นกว่า", "ขอ=จำนวน เทียบ=ข้าวเหนียว,ไข่เค็ม ไม่นับ=ยกเลิก", *[total([x for x in A if x["สินค้า"] == k and x["สถานะ"] != "ยกเลิก"], qty) for k in ("ข้าวเหนียว", "ไข่เค็ม")])
right("ร้าน.csv", "บิลไหนจำนวนเกิน 15 มีกี่บิล", "ขอ=กี่บิล เฉพาะ=จำนวน > 15", total([x for x in A if x["จำนวน"] > 15], one))
right("ร้าน.csv", "บิลที่ราคาไม่เกิน 12 ขายได้กี่บาท", "ขอ=เงิน เฉพาะ=ราคาไม่เกิน 12", total([x for x in A if x["ราคา"] <= 12], money))

pieces, value = (lambda x: x["จำนวนลัง"] * x["ชิ้นต่อลัง"]), (lambda x: x["จำนวนลัง"] * x["ชิ้นต่อลัง"] * x["ทุนต่อชิ้น"])
for k in ("ครัว", "ห้องน้ำ", "ทั่วไป"):
    some = [x for x in B if x["หมวด"] == k]
    right("คลัง.csv", f"ของหมวด{k}มูลค่าเท่าไร", f"ขอ=มูลค่า เฉพาะ={k}", total(some, value))
    right("คลัง.csv", f"หมวด{k}มีกี่ลัง", f"ขอ=จำนวนลัง เฉพาะ=หมวด {k}", total(some, lambda x: x["จำนวนลัง"]))
    right("คลัง.csv", f"ไม่รวม{k} มีของรวมกี่ชิ้น", f"ขอ=กี่ชิ้น ไม่นับ={k}", total([x for x in B if x["หมวด"] != k], pieces))
right("คลัง.csv", "มูลค่าของแต่ละหมวด", "ขอ=เงิน แยก=หมวด", *[total([x for x in B if x["หมวด"] == k], value) for k in ("ครัว", "ห้องน้ำ", "ทั่วไป")])
right("คลัง.csv", "มีกี่อย่างที่ต่ำกว่าจุดสั่งซื้อ", "ขอ=กี่รายการ เฉพาะ=จำนวนลัง < จุดสั่งซื้อ", total([x for x in B if x["จำนวนลัง"] < x["จุดสั่งซื้อ"]], one))
right("คลัง.csv", "ของหมดมีกี่อย่าง", "ขอ=กี่รายการ เฉพาะ=จำนวนลัง=0", total([x for x in B if not x["จำนวนลัง"]], one))
right("คลัง.csv", "สบู่ทั้งหมดกี่ลัง", "ขอ=จำนวนลัง เฉพาะ=สบู่", total([x for x in B if x["สินค้า"].startswith("สบู่")], lambda x: x["จำนวนลัง"]))
top = max(x["จำนวนลัง"] for x in B); right("คลัง.csv", "อะไรเหลือเยอะที่สุด", "ขอ=จำนวนลังมากสุด", top, *[x["สินค้า"] for x in B if x["จำนวนลัง"] == top])
top = min(x["ทุนต่อชิ้น"] for x in B); right("คลัง.csv", "อะไรทุนถูกสุด", "ขอ=ทุนต่อชิ้นน้อยสุด", top, *[x["สินค้า"] for x in B if x["ทุนต่อชิ้น"] == top])

wage, over = (lambda x: x["ค่าแรงต่อวัน"] * x["จำนวนวัน"]), (lambda x: x["ชั่วโมงโอที"] * x["ค่าโอทีต่อชั่วโมง"])
for k in ("ครัว", "บริการ", "ส่งของ"):
    some = [x for x in C if x["แผนก"] == k]
    right("แรง.csv", f"แผนก{k}จ่ายค่าแรงเท่าไร", f"ขอ=ค่าแรง เฉพาะ={k}", total(some, wage))
    right("แรง.csv", f"แผนก{k}โอทีกี่บาท", f"ขอ=ค่าโอที เฉพาะ=แผนก{k}", total(some, over))
    right("แรง.csv", f"แผนก{k}มีกี่คน", f"ขอ=กี่คน เฉพาะ={k}", len(some))
right("แรง.csv", "ค่าแรงแต่ละแผนกไม่รวมโอที", "ขอ=ค่าแรง แยก=แผนก ไม่นับ=โอที", *[total([x for x in C if x["แผนก"] == k], wage) for k in ("ครัว", "บริการ", "ส่งของ")])
top = max(x["จำนวนวัน"] for x in C); right("แรง.csv", "ใครมาทำงานหลายวันสุด", "ขอ=จำนวนวันมากสุด", top, *[x["ชื่อ"] for x in C if x["จำนวนวัน"] == top])
right("แรง.csv", "คนที่ทำโอทีเกิน 10 ชั่วโมงมีกี่คน", "ขอ=กี่คน เฉพาะ=ชั่วโมงโอทีเกิน 10", total([x for x in C if x["ชั่วโมงโอที"] > 10], one))

plan, spent = (lambda x: x["งบประมาณ"]), (lambda x: x["จ่ายจริง"])
for k in ("ช่าง", "บัญชี", "ขาย"):
    some = [x for x in D if x["ฝ่าย"] == k]
    right("งบ.csv", f"ฝ่าย{k}ได้งบเท่าไร", f"ขอ=งบประมาณ เฉพาะ=ฝ่าย{k}", total(some, plan))
    right("งบ.csv", f"ฝ่าย{k}เหลืองบเท่าไร", f"ขอ=งบประมาณ - จ่ายจริง เฉพาะ=ฝ่าย={k}", total(some, plan) - total(some, spent))
right("งบ.csv", "งบกับที่จ่ายจริงต่างกันเท่าไร", "เทียบ=งบประมาณ,จ่ายจริง", total(D, plan), total(D, spent), abs(total(D, plan) - total(D, spent)))
right("งบ.csv", "มีกี่โครงการที่จ่ายเกินงบ", "ขอ=กี่โครงการ เฉพาะ=จ่ายจริง > งบประมาณ", total([x for x in D if x["จ่ายจริง"] > x["งบประมาณ"]], one))
right("งบ.csv", "แต่ละฝ่ายจ่ายไปเท่าไร", "ขอ=จ่ายจริง แยก=ฝ่าย", *[total([x for x in D if x["ฝ่าย"] == k], spent) for k in ("ช่าง", "บัญชี", "ขาย")])

en = lambda x: x["Qty"] * x["Unit price"]
for k in ("Silom", "Rama 9"):
    some = [x for x in E if x["Branch"] == k and x["Status"] != "void"]
    right("bill.csv", f"สาขา {k} ขายได้กี่บาท ไม่นับ void", f"ขอ=เงิน เฉพาะ={k} ไม่นับ=void", total(some, en))
    right("bill.csv", f"สาขา {k} ขายได้กี่แก้ว ไม่นับ void", f"ขอ=จำนวน เฉพาะ={k} ไม่นับ=void", total(some, lambda x: x["Qty"]))
right("bill.csv", "ยอดขายแต่ละสาขา", "ขอ=ยอดขาย แยก=Branch", *[total([x for x in E if x["Branch"] == k], en) for k in ("Silom", "Rama 9", "Ari")])

some = [x for x in A if x["จังหวัด"] == "ตรัง"]
right("ร้าน.csv", "ตรังขายได้กี่บาทกี่ชิ้น", "ขอ=เงินและจำนวน เฉพาะ=ตรัง", total(some, money), total(some, qty))
right("ร้าน.csv", "ขายในกี่จังหวัด", "ขอ=กี่จังหวัด", "different จังหวัด: 3")
right("ร้าน.csv", "ตรังเดือน ก.พ. ขายได้กี่บาท", "ขอ=เงิน เฉพาะ=ตรัง เดือน ก.พ.", total([x for x in some if month(x) == 2], money))
right("ร้าน.csv", "ตรังกับชลบุรีแต่ละเดือนขายได้กี่บาท", "ขอ=เงิน เทียบ=ตรัง,ชลบุรี แยก=เดือน", *[total([x for x in A if x["จังหวัด"] == k and month(x) == m], money) for k in ("ตรัง", "ชลบุรี") for m in (1, 2, 3, 4)])
right("ร้าน.csv", "เดือนไหนขายเฉลี่ยต่อบิลมากสุด", "ขอ=เงินเฉลี่ยมากสุด แยก=เดือน", max(total(y, money) / len(y) for m in (1, 2, 3, 4) for y in [[x for x in A if month(x) == m]]))
right("แรง.csv", "ครัวกับบริการค่าแรงรวมโอทีเท่าไร", "ขอ=ค่าแรง,ค่าโอที เฉพาะ=ครัวและบริการ", *[total([x for x in C if x["แผนก"] in ("ครัว", "บริการ")], f) for f in (wage, over)])

right("งบ.csv", "ไม่เอาฝ่ายขาย งบเท่าไร", "ขอ=งบประมาณ เฉพาะ=ไม่ใช่ ขาย", total([x for x in D if x["ฝ่าย"] != "ขาย"], plan))
right("bill.csv", "paid only, sales", "want=sales only=Status != void", total([x for x in E if x["Status"] != "void"], en))
right("bill.csv", "สาขาไหนขายดีสุด", "ขอ=สาขาที่ขายดีสุด แยก=Branch", max(total([x for x in E if x["Branch"] == k], en) for k in ("Silom", "Rama 9", "Ari")))
right("ร้าน.csv", "ตรังขายไปกี่ชิ้น", "ขอ=ขายไปกี่ชิ้น เฉพาะ=ตรัง", total(some, qty))
right("ร้าน.csv", "ตรังได้เงินเท่าไร", "ขอ=ค่าเฉลี่ยของยอดขาย เฉพาะ=ตรัง", total(some, money) / len(some))

# stock by its other names: how many there are, and never the price
names_of_stock = ["คงเหลือ", "สต็อก", "สต๊อก", "ยอดคงเหลือ", "จำนวนคงเหลือ", "เหลือ", "on hand", "Stock", "มีอยู่", "คงคลัง"]
for i, h in enumerate(names_of_stock):
    F = table(f"สต{i}.csv", ["ชื่อ", "คลัง", "หมวด", h, "ราคาทุน", "สภาพ"], [(f"ของ {k + 1:02}", R.choice(["บางนา", "รังสิต"]), R.choice(["ไฟฟ้า", "ประปา"]), r(0, 40), r(20, 300), R.choice(["ดี", "ชำรุด"])) for k in range(60)])
    some = [x for x in F if x["คลัง"] == "บางนา" and x["สภาพ"] != "ชำรุด"]
    for word in ("จำนวน", "กี่ชิ้น"):
        right(f"สต{i}.csv", "ของที่บางนามีกี่ชิ้น ไม่นับชำรุด", f"ขอ={word} เฉพาะ=บางนา ไม่นับ=ชำรุด", total(some, lambda x: x[h]))
    right(f"สต{i}.csv", "ของที่บางนาเป็นเงินกี่บาท ไม่นับชำรุด", "ขอ=เงิน เฉพาะ=บางนา ไม่นับ=ชำรุด", total(some, lambda x: x[h] * x["ราคาทุน"]))
F = table("ขั้นต่ำ.csv", ["ชื่อ", "คลัง", "คงเหลือ", "ขั้นต่ำ", "ราคาทุน"], [(f"ของ {k}", R.choice(["บางนา", "รังสิต"]), r(0, 40), r(2, 9), r(20, 300)) for k in range(40)])
right("ขั้นต่ำ.csv", "บางนาเหลือของกี่ชิ้น", "ขอ=จำนวน เฉพาะ=บางนา", total([x for x in F if x["คลัง"] == "บางนา"], lambda x: x["คงเหลือ"]))

# no doubt where there is none
CLEAR = [("ร้าน.csv", "ตัดบิลที่ยกเลิกทิ้งไปก่อน แล้วหมูปิ้งขายได้กี่ไม้", "ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก"), ("แรง.csv", "ครัวจ่ายค่าแรงเท่าไร ยังไม่รวมชั่วโมงโอที", "ขอ=ค่าแรง เฉพาะ=ครัว"), ("แรง.csv", "ไม่รวมโอที ครัวจ่ายค่าแรงเท่าไร", "ขอ=ค่าแรง เฉพาะ=ครัว")]

# written loosely: the same figure as when written well
z = [x for x in A if x["สินค้า"] == "หมูปิ้ง" and x["สถานะ"] != "ยกเลิก"]; Q = "ตัดรายการที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้"; n675 = fmt(total(z, qty))
for words in (f"{Q} // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก", f"{Q} // ไม่นับ=ยกเลิก เฉพาะ=หมูปิ้ง ขอ=จำนวน", f"{Q} // ขอ = จำนวน  เฉพาะ = หมูปิ้ง  ไม่นับ = ยกเลิก", f"{Q} // ขอ: จำนวน เฉพาะ: หมูปิ้ง ไม่นับ: ยกเลิก", f"{Q} ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก",
              f"// {Q} ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก", f"// {Q} // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก", "// ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก", f"{Q} // ขอ=จำนวน, เฉพาะ=หมูปิ้ง, ไม่นับ=ยกเลิก", f"{Q} // ขอ=จำนวน; เฉพาะ=หมูปิ้ง; ไม่นับ=ยกเลิก", f"{Q} // ขอ=จำนวน | เฉพาะ=หมูปิ้ง | ไม่นับ=ยกเลิก",
              f"{Q} // ขอ=\"จำนวน\" เฉพาะ=\"หมูปิ้ง\" ไม่นับ=\"ยกเลิก\"", f"{Q} // ขอ=จำนวน เฉพาะ=[หมูปิ้ง] ไม่นับ=[ยกเลิก]", f"{Q} // - ขอ=จำนวน - เฉพาะ=หมูปิ้ง - ไม่นับ=ยกเลิก", f"{Q} // want=จำนวน only=หมูปิ้ง not=ยกเลิก", f"{Q} // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก แยก= เทียบ=", f"{Q} // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก แยก=- เทียบ=ไม่มี", f"{Q} // ขอ=จำนวน เฉพาะ=สินค้า=หมูปิ้ง ไม่นับ=สถานะ=ยกเลิก", f"{Q} // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=รายการที่ยกเลิก"):
    LOOSE.append((["ร้าน.csv", *words.split()], n675)); LOOSE.append(([f"ร้าน.csv {words}"], n675))
LOOSE.append((["ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก", "ร้าน.csv"], n675))

# wrong slots: told, and no figure without a mark
MARK = "NOT CALCULATED|NO DATA|NOT APPLIED|CHECK"
two = table("ซ้ำ.csv", ["บิล", "ต้นทาง", "ปลายทาง", "จำนวน", "ราคา"], [(f"บ{i}", "เลย" if i % 2 else "น่าน", "น่าน" if i % 3 else "เลย", 1 + i % 5, 20) for i in range(60)])
wrong = lambda file, q, slots, mark=MARK, figure=False: WRONG.append((file, q, slots, mark, figure))
wrong("ร้าน.csv", "หมูทอดขายได้กี่ชิ้น", "ขอ=จำนวน เฉพาะ=หมูทอด", "NOT CALCULATED: เฉพาะ='หมูทอด'.*หมูปิ้ง")
wrong("ร้าน.csv", "ไม่นับที่ยกเลก ขายได้กี่บาท", "ขอ=เงิน ไม่นับ=ยกเลก", "NOT CALCULATED: ไม่นับ='ยกเลก'.*ยกเลิก")
wrong("ร้าน.csv", "ยอดขายแต่ละสาขา", "ขอ=เงิน แยก=สาขา", "NOT CALCULATED: แยก='สาขา'.*จังหวัด")
wrong("ร้าน.csv", "ตรังกับระยองต่างกันกี่บาท", "ขอ=เงิน เทียบ=ตรัง,ระยอง", "NOT CALCULATED: เทียบ='ระยอง'")
wrong("ร้าน.csv", "กำไรเท่าไร", "ขอ=กำไร", "NOT CALCULATED")
wrong("ร้าน.csv", "น้ำหนักรวมเท่าไร", "ขอ=น้ำหนัก", "NOT CALCULATED: ขอ='น้ำหนัก'")
wrong("ร้าน.csv", "ตรังหรือเปล่าไม่รู้", "ขอ=เงิน เฉพาะ=ตรัง ไม่นับ=ตรัง", "NOT CALCULATED")
wrong("ร้าน.csv", "ตัดที่ยกเลิกออก ขายได้กี่บาท", "ขอ=เงิน เฉพาะ=ยกเลิก", "NOT CALCULATED.*ยกเลิก")
wrong("ร้าน.csv", "ปี 2560 ขายได้กี่บาท", "ขอ=เงิน เฉพาะ=ปี 2560", "NO DATA|NOT CALCULATED")
wrong("ร้าน.csv", "เทียบตรัง", "ขอ=เงิน เทียบ=ตรัง", "NOT CALCULATED: เทียบ")
wrong("ร้าน.csv", "สัดส่วนเท่าไร", "ขอ=สัดส่วน", "NOT CALCULATED")
wrong("ร้าน.csv", "จำนวนเกิน 100 มีกี่บิล", "ขอ=กี่บิล เฉพาะ=จำนวน > 100", "NO DATA|0 of 400")
wrong("ร้าน.csv", "ขายได้เท่าไร", "ขอ= เฉพาะ= ไม่นับ=", ".", True)
wrong("ร้าน.csv", "หมูปิ้งขายได้กี่บาท", "ขอ=จำนวน เฉพาะ=หมูปิ้ง", "CHECK.*(?:เงิน|บาท)", True)
wrong("ร้าน.csv", "ชลบุรีขายได้กี่บาท", "ขอ=เงิน เฉพาะ=ตรัง", "NOT CALCULATED: the question and the slots mean different rows.*ชลบุรี.*ตรัง")
wrong("ซ้ำ.csv", "ของเลยมีกี่ชิ้น", "ขอ=จำนวน เฉพาะ=เลย", "NOT CALCULATED: เฉพาะ='เลย'.*ต้นทาง.*ปลายทาง")
wrong("ซ้ำ.csv", "ไม่นับเลยมีกี่ชิ้น", "ขอ=จำนวน ไม่นับ=เลย", "NOT CALCULATED: ไม่นับ='เลย'.*ต้นทาง.*ปลายทาง")
wrong("คลัง.csv", "มีของเท่าไร", "ขอ=ราคาขาย", "NOT CALCULATED: ขอ='ราคาขาย'")
wrong("งบ.csv", "ฝ่ายช่างเหลือเงินเท่าไร", "ขอ=เงิน เฉพาะ=ช่าง", "NOT CALCULATED|CHECK")
wrong("ร้าน.csv", "จำนวนเกิน 15 กี่ชิ้น", "ขอ=จำนวน > 15", "NOT CALCULATED: ขอ=.*เฉพาะ")
wrong("ร้าน.csv", "หมูปิ้งกี่ชิ้น", "ขอ=จำนวนของหมูปิ้ง", "NOT CALCULATED: ขอ=.*เฉพาะ")
wrong("ร้าน.csv", "มีนาคมขายเท่าไร", "ขอ=ยอดขายเดือนมีนาคม", "NOT CALCULATED")
wrong("ร้าน.csv", "หมูปิ้งหรือตรัง ขายเท่าไร", "ขอ=เงิน เฉพาะ=หมูปิ้งหรือตรัง", "NOT CALCULATED: เฉพาะ")
wrong("ขั้นต่ำ.csv", "บางนามีเท่าไร", "ขอ=จำนวน เฉพาะ=บางนา", "NOT CALCULATED: ขอ='จำนวน'.*more than one column says how many: คงเหลือ, ขั้นต่ำ")
table("ของ.csv", ["ชื่อ", "ราคา", "ช่อง A"], [(f"ของ {k}", 10 + k, k) for k in range(20)])
wrong("ของ.csv", "เป็นเงินเท่าไร", "ขอ=เงิน", "NOT CALCULATED: ขอ='เงิน'.*price of one")
wrong("แรง.csv", "ไม่รวมโอที ครัวจ่ายเท่าไร", "ขอ=ค่าโอที เฉพาะ=ครัว", "NOT APPLIED", True)
# half of the question forgotten by the slots: the question still counts (more of these in slots_question.py)
some = [x for x in A if x["สินค้า"] == "หมูปิ้ง"]
right("ร้าน.csv", "ตัดที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้", "ขอ=จำนวน เฉพาะ=หมูปิ้ง", total([x for x in some if x["สถานะ"] != "ยกเลิก"], qty))
right("ร้าน.csv", "ยกเว้นตรัง ขายได้กี่บาท", "ขอ=เงิน", total([x for x in A if x["จังหวัด"] != "ตรัง"], money))
right("ร้าน.csv", "หมูปิ้งที่ตรังขายได้กี่บาท", "ขอ=เงิน เฉพาะ=หมูปิ้ง", total([x for x in some if x["จังหวัด"] == "ตรัง"], money))
right("ร้าน.csv", "หมูปิ้งเดือนมีนาคมขายได้กี่บาท", "ขอ=เงิน เฉพาะ=หมูปิ้ง", total([x for x in some if month(x) == 3], money))
right("ร้าน.csv", "บิลที่จำนวนเกิน 15 ขายได้กี่บาท", "ขอ=เงิน", total([x for x in A if x["จำนวน"] > 15], money))
wrong("ร้าน.csv", "แต่ละจังหวัดขายได้กี่บาท", "ขอ=เงิน", "NOT APPLIED.*จังหวัด", True)
wrong("ร้าน.csv", "ราคาเฉลี่ยเท่าไร", "ขอ=ราคาเฉลี่ย", "CHECK: 'ราคา'", True)

# not slots: the answer is what it was, to the letter
SAME += [["ร้าน.csv", "(จำนวน * ราคา) รวมเท่าไร"], ["ร้าน.csv", "sum", "จำนวน * ราคา", "--by", "จังหวัด"], ["ร้าน.csv", "where", "จำนวน >= 19"], ["ร้าน.csv", "ยอดขายรวม // เงิน รายได้"], ["ร้าน.csv", "ขอยอดขายรวมหน่อย"], ["ร้าน.csv", "เทียบยอดขายตรังกับชลบุรี"]]


def answer(words):
    try: return ask.answer(list(words))
    except Exception as e: return f"*** {type(e).__name__}: {e}"


def holds(out, x):
    x = fmt(round(x, 2) if isinstance(x, float) else x); return re.search(rf"(?<![\d,.]){re.escape(x)}(?![\d]|,\d|\.\d)" if x[0].isdigit() else re.escape(x), out)


figure = lambda out: re.search(r"(?m): count [\d,]+, total|^\(all\)\|", out)
ok = bad = aside = 0; seen = {}
def t(kind, name, good, out):
    global ok, bad
    ok, bad = ok + bool(good), bad + (not good); seen.setdefault(kind, [0, 0])[not good] += 1
    if not good and "-v" in sys.argv: print("BAD", kind, "|", name, "\n     ", out[:700].replace("\n", " / "))


spend = [0, 0]
for i, (file, q, slots, want) in enumerate(RIGHT):
    out = answer([file, f"{q} // {slots}"]); body = out.split("\n", 1)[-1]
    spend[0] += ask.tokens(out); spend[1] += ask.tokens(answer([file, q]))
    t("right", f"{file} {q} // {slots}  want {[fmt(w) for w in want][:4]}", "***" not in out and "NOT CALCULATED" not in out and all(holds(body, w) for w in want), out)
for words, w in LOOSE:
    out = answer(words); t("loose", " · ".join(words), holds(out, w) and "NOT CALCULATED" not in out, out)
for file, q, slots, mark, fig in WRONG:
    out = answer([file, f"{q} // {slots}"]); t("wrong", f"{file} {q} // {slots}", "***" not in out and re.search(mark, out) and (fig or not figure(out)), out)
for file, q, slots in CLEAR:
    out = answer([file, f"{q} // {slots}"]); t("clear", f"{file} {q} // {slots}", figure(out) and not re.search(MARK, out), out)
if hasattr(ask, "slots"):
    real, ask.slots.cut = ask.slots.cut, lambda *a: None
    plain = [answer(w) for w in SAME]; ask.slots.cut = real
    for w, o in zip(SAME, plain): t("same", " ".join(w), answer(w) == o, o)
print("right slots", len(RIGHT), {k: f"{g} ok {b} bad" for k, (g, b) in seen.items()}, "| tokens a question with slots", spend[0] // len(RIGHT), "without", spend[1] // len(RIGHT))
print("slots", ok, "ok", bad, "bad"); sys.exit(bad > 0)
