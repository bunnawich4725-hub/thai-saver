"""Questions as people say them, from the first round on real Claude: python3 totals.py SKILL questions_said.py

Two groups compared, a figure for every month, a share of the whole, what has run out, what is left out."""
import random, re
from totals import as_csv, fmt

SETS, CHECKS = [], []
R = random.Random(18)
M = ["", "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย."]


def rows(n, **cols):  # Python writes ำ in a keyword as two letters
    cols = {k.replace("\u0e4d\u0e32", "ำ"): v for k, v in cols.items()}
    return [{k: (v(i) if callable(v) else R.choice(v)) for k, v in cols.items()} for i in range(n)]


def has(*want, no=()):
    """The output holds every one of these figures, and none of the others."""
    say = lambda x: x if isinstance(x, str) else fmt(x)
    hit = lambda o, w: re.search(rf"(?<![\d,.]){re.escape(say(w))}(?![\d]|,\d|\.\d)", o)
    return lambda o: all(hit(o, w) for w in want) and not any(hit(o, w) for w in no)


def ask(name, file, text, cases):
    for q, ok in cases:
        CHECKS.append((f"{name}: {q}", {file: text}, f"{file} {q}", (), ok))


def study(tag, sale, stock, wage, order, words):
    """The same faults on two sets of tables: one to work with, one kept aside."""
    w = words
    s = rows(260, วันที่=lambda i: f"{i % 28 + 1:02d}/{i % 5 + 1:02d}/2569", **{w["place"]: w["places"], w["item"]: w["items"]}, จำนวน=lambda i: R.randint(1, 9), ราคา=lambda i: R.choice([35, 45, 60, 85]))
    text, money = as_csv(["วันที่", w["place"], w["item"], "จำนวน", "ราคา"], s), lambda some: sum(r["ราคา"] * r["จำนวน"] for r in some)
    at = {p: money([r for r in s if r[w["place"]] == p]) for p in w["places"]}
    bare = {p: sum(r["ราคา"] for r in s if r[w["place"]] == p) for p in w["places"]}
    of = {m: money([r for r in s if int(r["วันที่"][3:5]) == m]) for m in range(1, 6)}
    a, b, *_ = w["places"]; x = w["items"][0]; mine = money([r for r in s if r[w["item"]] == x])
    ask(f"{tag} two compared", sale, text, [(q.format(a=a, b=b, p=w["place"]), has(at[a], at[b], abs(at[a] - at[b]), no=(bare[a], bare[b]))) for q in w["two"]])
    ask(f"{tag} each month", sale, text, [(q, has(*of.values(), no=(sum(r["ราคา"] for r in s),))) for q in w["month"]])
    ask(f"{tag} each place", sale, text, [(q.format(p=w["place"]), has(*at.values())) for q in w["split"]])
    ask(f"{tag} growth", sale, text, [(q, has(of[3], of[4], abs(of[4] - of[3]), f"{abs(of[4] - of[3]) / of[3] * 100:.1f}%")) for q in w["grow"]])
    ask(f"{tag} share", sale, text, [(q.format(x=x), has(mine, money(s), f"{mine / money(s) * 100:.2f}%")) for q in w["share"]])
    ask(f"{tag} average of a row", sale, text, [(q, has(round(money(s) / len(s), 2), no=(round(sum(r["ราคา"] for r in s) / len(s), 2),))) for q in w["mean"]])
    CHECKS.append((f"{tag} the bare sum of prices says so", {sale: text}, "", (sale, "sum", "ราคา"), lambda o, m=money(s): "CHECK" in o and fmt(m) in o))
    CHECKS.append((f"{tag} the bare sum of prices by place says so", {sale: text}, "", (sale, "sum", "ราคา", "--by", w["place"]), lambda o: "CHECK" in o and has(*at.values())(o)))
    CHECKS.append((f"{tag} a whole formula by command is left alone", {sale: text}, "", (sale, "sum", "ราคา * จำนวน", "--by", w["place"]), lambda o: "CHECK" not in o))

    n = rows(90, สินค้า=lambda i: f"{w['goods'][i % len(w['goods'])]} {i + 1}", **{w["box"]: lambda i: max(0, R.randint(-1, 20)), w["each"]: [6, 12, 24], w["cost"]: lambda i: R.randint(11, 95), w["low"]: lambda i: R.randint(3, 10)})
    text = as_csv(["สินค้า", w["box"], w["each"], w["cost"], w["low"]], n)
    below, gone = [r for r in n if r[w["box"]] < r[w["low"]]], [r for r in n if not r[w["box"]]]
    ask(f"{tag} below the reorder point", stock, text, [(q, lambda o, k=below: re.search(rf"{re.escape(w['box'])} < {re.escape(w['low'])}: {len(k)} rows", o) and "NOT APPLIED" not in o) for q in w["below"]])
    ask(f"{tag} sold out", stock, text, [(q, lambda o, k=gone: re.search(rf"= 0: {len(k)} rows", o) and all(r["สินค้า"] in o for r in k)) for q in w["gone"]])
    ask(f"{tag} boxes at cost", stock, text, [(q, has(sum(r[w["box"]] * r[w["each"]] * r[w["cost"]] for r in n))) for q in w["value"]])

    p = rows(70, ชื่อ=lambda i: f"คนที่ {i + 1:02d}", แผนก=w["teams"], ค่าแรงต่อวัน=[400, 450, 520], **{w["days"]: lambda i: R.randint(12, 25) if i % 23 else 26}, ชั่วโมงโอที=lambda i: R.randint(0, 20), ค่าโอทีต่อชั่วโมง=[60, 70, 80])
    text, team = as_csv(["ชื่อ", "แผนก", "ค่าแรงต่อวัน", w["days"], "ชั่วโมงโอที", "ค่าโอทีต่อชั่วโมง"], p), w["teams"][0]
    pay, over = (lambda k: sum(r["ค่าแรงต่อวัน"] * r[w["days"]] for r in k)), (lambda k: sum(r["ชั่วโมงโอที"] * r["ค่าโอทีต่อชั่วโมง"] for r in k))
    ask(f"{tag} without overtime", wage, text, [(q, has(pay(p), no=(pay(p) + over(p),))) for q in w["plain"]])
    ask(f"{tag} overtime of a team", wage, text, [(q.format(t=team), has(over([r for r in p if r["แผนก"] == team]))) for q in w["over"]])
    ask(f"{tag} most days", wage, text, [(q, lambda o, k=[r for r in p if r[w["days"]] == 26]: all(r["ชื่อ"] in "".join(l for l in o.split("\n") if "highest" in l or "มากที่สุด" in l or "rows" in l and "= " in l) for r in k)) for q in w["most"]])

    o_ = rows(150, order=lambda i: i + 1, เมนู=w["dishes"], จำนวน=lambda i: R.randint(1, 5), สถานะ=[w["out"], "ส่งแล้ว", "รอส่ง"])
    d, e = w["dishes"][:2]
    text, some = as_csv(["order", "เมนู", "จำนวน", "สถานะ"], o_), lambda f: sum(r["จำนวน"] for r in o_ if f(r))
    ask(f"{tag} leaving out, then what to keep", order, text, [(q.format(d=d, x=w["out"]), has(some(lambda r: r["เมนู"] == d and r["สถานะ"] != w["out"]), no=(some(lambda r: r["เมนู"] != d and r["สถานะ"] != w["out"]),))) for q in w["not"]])
    ask(f"{tag} leaving out two of one kind", order, text, [(q.format(d=d, e=e), has(some(lambda r: r["เมนู"] not in (d, e)))) for q in w["not2"]])
    ask(f"{tag} not clear what is left out", order, text, [(f"ขายได้กี่จาน ไม่นับที่{w['out']} {d}", lambda o: "NOT CALCULATED" in o and not has(some(lambda r: r["เมนู"] != d and r["สถานะ"] != w["out"]))(o))])


study("work", "ขาย.csv", "คลัง.csv", "แรง.csv", "order.csv", dict(place="สาขา", places=["บางแค", "อยุธยา", "พัทยา", "ตาก"], item="เมนู", items=["ชาเย็น", "ลาเต้", "โกโก้"], goods=["สบู่", "แชมพู", "ผงซักฟอก"], teams=["ครัว", "บริการ", "ส่งของ"], dishes=["ผัดไทย", "ต้มยำ", "ข้าวมันไก่", "ส้มตำ"], out="ยกเลิก",
      box="จำนวนลัง", each="ชิ้นต่อลัง", cost="ทุนต่อชิ้น", low="จุดสั่งซื้อ (ลัง)", days="จำนวนวัน",
      two=["{a}กับ{b}ใครขายได้เงินมากกว่า ต่างกันกี่บาท", "{a}กับ{b}ยอดขายต่างกันเท่าไร", "เทียบยอดขาย{a}กับ{b}"], month=["ขายได้เดือนละกี่บาท", "ยอดขายเดือนละเท่าไร", "แต่ละเดือนขายได้กี่บาท"], split=["แยกยอดขายเป็นบาทตาม{p}", "ยอดขายแยกตาม{p}"],
      grow=["มีนาคมกับเมษายน ยอดขายโตขึ้นหรือลดลงกี่เปอร์เซ็นต์", "ยอดขายเมษายนเทียบกับมีนาคมเพิ่มขึ้นกี่เปอร์เซ็นต์"], share=["{x}คิดเป็นกี่เปอร์เซ็นต์ของยอดขายทั้งหมด", "ยอดขาย{x}เป็นกี่ % ของทั้งหมด"], mean=["เฉลี่ยขายรายการละกี่บาท", "ยอดขายเฉลี่ยต่อรายการเท่าไร"],
      below=["มีสินค้ากี่รายการที่เหลือต่ำกว่าจุดสั่งซื้อ", "สินค้าอะไรเหลือน้อยกว่าจุดสั่งซื้อบ้าง"], gone=["ของหมดเกลี้ยงมีกี่รายการ อะไรบ้าง", "สินค้าหมดแล้วมีอะไรบ้าง"], value=["มูลค่าสต็อกทั้งคลังตามราคาทุนเท่าไร"], plain=["ต้องจ่ายค่าแรงรวมเท่าไร ไม่รวมโอที", "ค่าแรงทั้งหมดไม่รวมค่าโอทีเท่าไร"],
      over=["แผนก{t}จ่ายค่าโอทีรวมกี่บาท", "ค่าโอทีรวมของแผนก{t}"], most=["ใครทำงานหลายวันที่สุด กี่วัน"], **{"not": ["ไม่นับที่{x} {d}ขายได้กี่จาน", "ไม่รวม{x} {d}ขายได้กี่จาน"]}, not2=["ไม่นับ{d}กับ{e} ขายได้กี่จาน"]))
study("aside", "sales.csv", "stock.csv", "wage.csv", "delivery.csv", dict(place="ร้าน", places=["นครปฐม", "หัวหิน", "ลำปาง"], item="สินค้า", items=["เสื้อยืด", "กางเกง", "หมวก", "ถุงเท้า"], goods=["น้ำปลา", "ซอสพริก"], teams=["ขนส่ง", "คลังสินค้า", "ขาย"], dishes=["ข้าวผัด", "ราดหน้า", "โจ๊ก"], out="คืนเงิน",
      box="จำนวน (กล่อง)", each="ขวดต่อกล่อง", cost="ต้นทุนต่อขวด", low="ขั้นต่ำ", days="วันทำงาน",
      two=["ระหว่าง{a}กับ{b} ร้านไหนยอดขายสูงกว่า ห่างกันเท่าไร", "{a}ขายได้มากกว่า{b}กี่บาท"], month=["รายได้เดือนละเท่าไหร่", "เดือนหนึ่งขายได้กี่บาท แยกทุกเดือน"], split=["แยกรายได้ทั้งหมดตาม{p}"],
      grow=["ยอดขายเดือนเมษายนโตจากเดือนมีนาคมกี่เปอร์เซ็นต์"], share=["{x}มีสัดส่วนกี่เปอร์เซ็นต์ของรายได้ทั้งหมด"], mean=["เฉลี่ยแล้วขายได้รายการละเท่าไร"],
      below=["มีของกี่อย่างที่ต่ำกว่าขั้นต่ำ"], gone=["ของที่หมดสต็อกมีกี่อย่าง อะไรบ้าง"], value=["ต้นทุนของในคลังรวมเป็นเงินเท่าไร"], plain=["ค่าแรงรวมกี่บาท ยังไม่นับโอที"],
      over=["ค่าล่วงเวลาแผนก{t}รวมเท่าไร"], most=["ใครมาทำงานหลายวันสุด"], **{"not": ["ยกเว้นที่{x} {d}ขายไปกี่จาน"]}, not2=["ยกเว้น{d} {e} ขายไปกี่จาน"]))

study("held", "ยอด.csv", "ของ.csv", "คน.csv", "ครัว.csv", dict(place="จังหวัด", places=["ระยอง", "น่าน", "ตรัง"], item="รายการ", items=["กาแฟดำ", "น้ำแดง", "ขนมปัง"], goods=["ปากกา", "สมุด", "ยางลบ"], teams=["ช่าง", "บัญชี"], dishes=["ก๋วยเตี๋ยว", "ข้าวต้ม", "ยำวุ้นเส้น"], out="ทิ้ง",
      box="จำนวนแพ็ค", each="ชิ้นต่อแพ็ค", cost="ราคาทุนต่อชิ้น", low="จุดเติมของ", days="มาทำงาน (วัน)",
      two=["{b}กับ{a}ที่ไหนขายได้เงินเยอะกว่ากัน ต่างกันกี่บาท", "เปรียบเทียบยอดขายระหว่าง{a}และ{b}", "ยอดขาย{a}ต่างจาก{b}เท่าไหร่"], month=["ขายได้กี่บาทในแต่ละเดือน", "ยอดขายรายเดือนเป็นเท่าไร", "เดือนละเท่าไรยอดขาย"], split=["แบ่งยอดขายตาม{p}ให้หน่อย", "{p}ไหนขายได้เท่าไรบ้าง ขอยอดขายทุก{p}"],
      grow=["ยอดขายเดือนเมษายนเพิ่มจากเดือนมีนาคมกี่ %", "มีนาคมเทียบเมษายน ยอดขายต่างกันกี่เปอร์เซ็นต์"], share=["{x}กี่เปอร์เซ็นต์ของยอดขายรวม"], mean=["ขายเฉลี่ยรายการละกี่บาท"],
      below=["อะไรเหลือไม่ถึงจุดเติมของบ้าง"], gone=["มีอะไรหมดแล้วบ้าง"], value=["มูลค่าของทั้งหมดคิดตามทุนกี่บาท"], plain=["จ่ายค่าแรงทั้งหมดกี่บาทไม่คิดโอที"],
      over=["โอทีของแผนก{t}ทั้งหมดกี่บาท"], most=["ใครมาทำงานหลายวันที่สุด"], **{"not": ["ไม่เอาที่{x} {d}ขายได้กี่จาน"]}, not2=["ไม่รวม{d}และ{e}ขายได้กี่จาน"]))
# figures that no column holds by name, where the columns make them certain
n40 = lambda *cols: [{k: (f"{v} {i + 1}" if isinstance(v, str) else v(i)) for k, v in cols} for i in range(40)]
FUEL = n40(("เส้นทาง", "สาย"), ("ลิตร", lambda i: 10 + i * 7 % 30), ("ราคาต่อลิตร", lambda i: 30 + i % 5))
MILK = n40(("ฟาร์ม", "ฟาร์ม"), ("กก.", lambda i: 10 + i * 7 % 30), ("ราคาต่อกก.", lambda i: 30 + i % 5))
DORM = n40(("ห้อง", "ห้อง"), ("ค่าห้อง", lambda i: 3500), ("ค่าน้ำ", lambda i: 80 + i), ("ค่าไฟ", lambda i: 400 + i * 13 % 300))
COST = n40(("เดือน", "งวด"), ("ค่าห้อง", lambda i: 3500), ("ค่าน้ำ", lambda i: 80 + i), ("จำนวนคน", lambda i: 1 + i % 3))
PLAN = n40(("โครงการ", "งาน"), ("งบประมาณ", lambda i: 50000 + i * 700), ("ใช้ไป", lambda i: 20000 + i * 900))
PLAN2 = n40(("โครงการ", "งาน"), ("งบประมาณ", lambda i: 50000 + i * 700), ("ใช้ไป", lambda i: 20000 + i * 900), ("ใช้ไปเดือนนี้", lambda i: 100))
DEBT = n40(("ลูกค้า", "ร้าน"), ("ยอดหนี้", lambda i: 9000 + i * 70), ("ชำระแล้ว", lambda i: 2000 + i * 90))
LAND = n40(("แปลง", "แปลง"), ("ไร่", lambda i: 3 + i % 9), ("ผลผลิตต่อไร่", lambda i: 400 + i))
add = lambda t, f: sum(map(f, t))
refused = lambda *bad: (lambda o: ("NOT CALCULATED" in o or "CHECK" in o) and not any(has(b)(o) for b in bad))
for name, t, cases in (
        ("fuel", FUEL, [(["ค่าน้ำมันรวมเท่าไร", "จ่ายค่าน้ำมันไปทั้งหมดกี่บาท"], has(add(FUEL, lambda r: r["ลิตร"] * r["ราคาต่อลิตร"])))]),
        ("no fuel here", MILK, [(["ค่าน้ำมันรวมเท่าไร"], refused(add(MILK, lambda r: r["กก."] * r["ราคาต่อกก."])))]),
        ("collected", DORM, [(["เก็บเงินได้ทั้งหมดเท่าไร", "เก็บเงินได้รวมกี่บาท"], has(add(DORM, lambda r: r["ค่าห้อง"] + r["ค่าน้ำ"] + r["ค่าไฟ"])))]),
        ("collected from nobody", COST, [(["เก็บเงินได้ทั้งหมดเท่าไร"], lambda o: not has(add(COST, lambda r: r["ค่าห้อง"] + r["ค่าน้ำ"]))(o))]),
        ("budget left", PLAN, [(["งบเหลือรวมเท่าไร", "งบประมาณคงเหลือทั้งหมดกี่บาท"], has(add(PLAN, lambda r: r["งบประมาณ"] - r["ใช้ไป"])))]),
        ("two columns of spending", PLAN2, [(["งบเหลือรวมเท่าไร"], lambda o: not has(add(PLAN2, lambda r: r["งบประมาณ"] - r["ใช้ไป"]))(o))]),
        ("debt left", DEBT, [(["หนี้ค้างรวมเท่าไร", "ยอดค้างชำระทั้งหมดเท่าไร"], has(add(DEBT, lambda r: r["ยอดหนี้"] - r["ชำระแล้ว"])))]),
        ("land", LAND, [(["มีที่ดินกี่ไร่", "ปลูกทั้งหมดกี่ไร่"], has(add(LAND, lambda r: r["ไร่"])))])):
    text = as_csv(list(t[0]), t)
    for qs, ok in cases: ask(name, "ข้อมูล.csv", text, [(q, ok) for q in qs])

DOC = "# หม้อสมมติ รุ่น QX-7\n\n## ก่อนใช้\nล้างด้วยน้ำอุ่น\n\n## การใช้\nตั้งไฟ 170 องศา\n\n# ภาคผนวก\n\n## อะไหล่\n\n### ตะแกรง\nรหัส 55\n\n## ติดต่อ\n"
CHECKS += [("every line of a short document is sent", {"วิธี.md": DOC}, "วิธี.md แปลทั้งไฟล์เป็นอังกฤษ", (), lambda o: all(l.lstrip("# ") in o for l in DOC.split("\n") if l)),
           ("a title over a list of goods is sent", {"ของ.md": "# ร้านสมมติ สาขาเลย\n\n" + "".join(f"## ของ {i}\nราคา: {i * 7}\nจำนวน: {i}\n\n" for i in range(1, 6))}, "ของ.md แปลทั้งไฟล์เป็นอังกฤษ", (), lambda o: "ร้านสมมติ สาขาเลย" in o and "35" in o)]
T = {"ขาย.csv": as_csv(["สินค้า", "ราคา"], [{"สินค้า": f"ของ {i}", "ราคา": i} for i in range(1, 41)])}
for words in (("ขาย.csv // ราคารวมเท่าไร",), ("ขาย.csv", "//", "ราคารวมเท่าไร"), ("ขาย.csv // ราคารวมเท่าไร // ยอดเงิน",)):
    CHECKS.append((f"what follows // after a file name alone is the question: {words}", T, "", words, lambda o: "820" in o and "NO DATA" not in o))

# whatever the words: a bare price is never money without a mark, and a word that leaves out is never passed over
SHOP = [{"วันที่": f"{i % 28 + 1:02d}/{i % 4 + 1:02d}/2569", "จังหวัด": ["ตาก", "เลย", "แพร่"][i % 3], "สินค้า": ["ไข่", "ข้าว", "ปลา"][i % 7 % 3], "จำนวน": i * 7 % 19 + 1, "ราคา": [12, 35, 60][i % 7 % 3], "สถานะ": ["สำเร็จ", "ยกเลิก"][i % 5 == 0]} for i in range(240)]
TEXT = as_csv(list(SHOP[0]), SHOP)
MONEY_ = lambda o: "ราคา * จำนวน" in o or "is the price of one" in o or "prices of one" in o
for q in ("ราคารวมของแต่ละจังหวัด", "ราคาเฉลี่ยแต่ละจังหวัด", "เฉลี่ยบิลละเท่าไร ราคา", "ราคาของตากเฉลี่ยครั้งละเท่าไร", "ราคาสูงสุดอยู่ที่ไหน", "เรียงราคาจากมากไปน้อย", "ตากมากกว่าเลยเท่าไร ราคา"):
    CHECKS.append((f"a bare price is marked: {q}", {"ร้าน.csv": TEXT}, f"ร้าน.csv {q}", (), lambda o: "ราคา" not in o or "NOT CALCULATED" in o or MONEY_(o)))
for q in ("หักที่ยกเลิก จำนวนรวมเท่าไร", "ตัดยกเลิกออก จำนวนรวมของไข่", "จำนวนรวมทั้งหมด ไม่สนใจที่ยกเลิก", "จำนวนรวมของตาก เว้นแต่ยกเลิก"):
    CHECKS.append((f"what is left out is heard: {q}", {"ร้าน.csv": TEXT}, f"ร้าน.csv {q}", (), lambda o, f=sum(r["จำนวน"] for r in SHOP if r["สถานะ"] != "ยกเลิก"): "NOT APPLIED" in o or "NOT CALCULATED" in o or "without ยกเลิก" in o))
for q in ("จำนวนรวมไม่เกินเดือนนี้ใช่หรือไม่", "ไม่ทราบว่าจำนวนรวมเท่าไร", "จำนวนรวมของตากเท่าไร"):
    CHECKS.append((f"nothing is left out: {q}", {"ร้าน.csv": TEXT}, f"ร้าน.csv {q}", (), lambda o: "NOT APPLIED: 'ไม่" not in o))
