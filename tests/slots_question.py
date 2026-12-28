"""The question and its slots together: the rows are those that both of them mean, and a slot never makes the question wider. slots_question.py SKILL_FOLDER [-v]

    parts.csv ผ้าเบรกวีออสของเทียบเหลือกี่ชุด // ขอ=คงเหลือ        one row, 17; it once was the total of all 128 rows

What could go wrong, each with tests below:
- a name, a part of a name, a limit, a period or a leave-out stands only in the question and is lost (BOTH)
- a slot value that is only a part of the names is refused, or is taken in two columns at once (PARTS)
- a word that may be a limit or a name is passed over, and the figure is of the whole file (UNKNOWN)
- the question and the slots contradict each other, and one of them wins without a word (AGAINST)
- the code reads something into a question that its slots already say in full: a doubt, or fewer rows (FULL)
Every figure is added up here, apart from the skill."""
import csv, os, random, re, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.join(S, "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask
R = random.Random(11); os.chdir(tempfile.mkdtemp())


def table(name, head, rows):
    with open(name, "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows([head, *rows])
    return [dict(zip(head, x)) for x in rows]


KIND, CAR = ["ผ้าเบรก", "กรองอากาศ", "น้ำมันเครื่อง", "หัวเทียน", "แบตเตอรี่", "ไส้กรองน้ำมัน", "สายพาน", "โช้คอัพ"], ["วีออส", "ซีวิค", "แจ๊ส", "ยาริส", "ดีแมกซ์", "รีโว่", "ซิตี้", "อัลติส"]
names = [k + c + m for k in KIND for c in CAR for m in ("ของแท้", "ของเทียบ")]
P = table("parts.csv", ["ชื่อสินค้า", "คงเหลือ", "ราคา"], [(n, 17 if n == "ผ้าเบรกวีออสของเทียบ" else R.randint(0, 150), R.randint(80, 3500)) for n in names])
Q = table("จุดสั่ง.csv", ["ชื่อสินค้า", "คงเหลือ", "จุดสั่งซื้อ", "ทุน"], [(n, R.randint(0, 60), R.randint(5, 25), R.randint(50, 900)) for n in names])
A = table("ขาย.csv", ["วันที่", "จังหวัด", "สินค้า", "จำนวน", "ราคา", "สถานะ"], [(f"{R.randint(1, 28):02}/{R.randint(1, 4):02}/2569", R.choice(["นนทบุรี", "ชลบุรี", "ตรัง"]), R.choice(["หมูปิ้ง", "ข้าวเหนียวหมู", "ข้าวเหนียวไก่", "น้ำพริก"]), R.randint(1, 20), R.choice([10, 15, 60]), R.choice(["สำเร็จ", "สำเร็จ", "ยกเลิก"])) for _ in range(400)])
W = table("สองช่อง.csv", ["ชื่อสินค้า", "ผู้ขาย", "คงเหลือ"], [(f"{k}{c}", R.choice(["ร้านวีออสอะไหล่", "ร้านซีวิคการช่าง", "โกดังกลาง"]), R.randint(0, 40)) for k in KIND for c in CAR])
left, one, cash, n = (lambda x: x["คงเหลือ"]), (lambda x: 1), (lambda x: x["จำนวน"] * x["ราคา"]), (lambda x: x["จำนวน"])
total = lambda some, keep, f: sum(f(x) for x in some if keep(x))
name = lambda *words: (lambda x: all(w in x["ชื่อสินค้า"] for w in words))
BOTH, PARTS, UNKNOWN, AGAINST, FULL = [], [], [], [], []


def both(file, q, slots, keep, f, into=BOTH):
    rows = {"parts.csv": P, "จุดสั่ง.csv": Q, "ขาย.csv": A, "สองช่อง.csv": W}[file]
    into.append((f"{file} {q} // {slots}", total(rows, keep, f), total(rows, keep, one)))


both("parts.csv", "ผ้าเบรกวีออสของเทียบเหลือกี่ชุด", "ขอ=คงเหลือ", name("ผ้าเบรกวีออสของเทียบ"), left)
both("parts.csv", "ผ้าเบรกวีออสของเทียบเหลือกี่ชุด", "ขอ=จำนวน", name("ผ้าเบรกวีออสของเทียบ"), left)
both("parts.csv", "กรองอากาศของซีวิคเหลือเท่าไร", "ขอ=จำนวน", name("กรองอากาศ", "ซีวิค"), left)
both("parts.csv", "เฉพาะสินค้าวีออส เหลือกี่ชิ้น", "ขอ=คงเหลือ", name("วีออส"), left)
both("parts.csv", "ผ้าเบรกทั้งหมดเหลือกี่ชิ้น", "ขอ=คงเหลือ", name("ผ้าเบรก"), left)
both("parts.csv", "สินค้าคงเหลือไม่ถึง 5 มีกี่รายการ", "ขอ=กี่รายการ", lambda x: left(x) < 5, one)
both("parts.csv", "ผ้าเบรกที่คงเหลือเกิน 50 มีกี่รายการ", "ขอ=กี่รายการ", lambda x: name("ผ้าเบรก")(x) and left(x) > 50, one)
both("parts.csv", "ผ้าเบรกที่คงเหลือเกิน 50 มีกี่รายการ", "ขอ=กี่รายการ เฉพาะ=ผ้าเบรก", lambda x: name("ผ้าเบรก")(x) and left(x) > 50, one)
both("parts.csv", "ไม่รวมของเทียบ เหลือกี่ชิ้น", "ขอ=คงเหลือ", lambda x: not name("ของเทียบ")(x), left)
both("parts.csv", "ผ้าเบรกไม่รวมของเทียบ เหลือกี่ชิ้น", "ขอ=คงเหลือ เฉพาะ=ผ้าเบรก", lambda x: name("ผ้าเบรก")(x) and not name("ของเทียบ")(x), left)
both("parts.csv", "ผ้าเบรกของวีออสเหลือกี่ชิ้น", "ขอ=คงเหลือ เฉพาะ=วีออส", name("ผ้าเบรก", "วีออส"), left)
both("parts.csv", "ผ้าเบรกวีออสกับซีวิคเหลือกี่ชุด", "ขอ=คงเหลือ", lambda x: name("ผ้าเบรก")(x) and (name("วีออส")(x) or name("ซีวิค")(x)), left)
both("parts.csv", "ของเทียบเหลือกี่ชิ้น", "ขอ=คงเหลือ", name("ของเทียบ"), left)
both("parts.csv", "ผ้าเบรกของแท้กับของเทียบเหลือกี่ชิ้น", "ขอ=คงเหลือ", name("ผ้าเบรก"), left)
both("parts.csv", "ผ้าเบรกซีวิคและยาริสของแท้เหลือกี่ชิ้น", "ขอ=คงเหลือ เฉพาะ=ผ้าเบรก", lambda x: name("ผ้าเบรก", "ของแท้")(x) and (name("ซีวิค")(x) or name("ยาริส")(x)), left)
both("จุดสั่ง.csv", "ตัวไหนใกล้หมดบ้าง มีกี่รายการ", "ขอ=กี่รายการ", lambda x: left(x) < x["จุดสั่งซื้อ"], one)
both("จุดสั่ง.csv", "ผ้าเบรกที่ต่ำกว่าจุดสั่งซื้อมีกี่รายการ", "ขอ=กี่รายการ เฉพาะ=ผ้าเบรก", lambda x: name("ผ้าเบรก")(x) and left(x) < x["จุดสั่งซื้อ"], one)
both("จุดสั่ง.csv", "ของหมดแล้วมีกี่รายการ", "ขอ=กี่รายการ", lambda x: left(x) == 0, one)
both("ขาย.csv", "ตัดที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้", "ขอ=จำนวน เฉพาะ=หมูปิ้ง", lambda x: x["สินค้า"] == "หมูปิ้ง" and x["สถานะ"] != "ยกเลิก", n)
both("ขาย.csv", "ตัดที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้", "ขอ=จำนวน ไม่นับ=ยกเลิก", lambda x: x["สินค้า"] == "หมูปิ้ง" and x["สถานะ"] != "ยกเลิก", n)
both("ขาย.csv", "ตัดที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้", "ขอ=จำนวน", lambda x: x["สินค้า"] == "หมูปิ้ง" and x["สถานะ"] != "ยกเลิก", n)
both("ขาย.csv", "หมูปิ้งที่ตรังขายได้กี่บาท", "ขอ=เงิน เฉพาะ=หมูปิ้ง", lambda x: x["สินค้า"] == "หมูปิ้ง" and x["จังหวัด"] == "ตรัง", cash)
both("ขาย.csv", "หมูปิ้งเดือนมีนาคมขายได้กี่บาท", "ขอ=เงิน เฉพาะ=หมูปิ้ง", lambda x: x["สินค้า"] == "หมูปิ้ง" and x["วันที่"][3:5] == "03", cash)
both("ขาย.csv", "ยกเว้นตรัง ขายได้กี่บาท", "ขอ=เงิน", lambda x: x["จังหวัด"] != "ตรัง", cash)
both("ขาย.csv", "บิลที่จำนวนเกิน 15 ขายได้กี่บาท", "ขอ=เงิน", lambda x: n(x) > 15, cash)
both("ขาย.csv", "นอกจากยกเลิก ที่ตรังกับชลบุรีมีกี่บิล", "ขอ=กี่บิล", lambda x: x["จังหวัด"] in ("ตรัง", "ชลบุรี") and x["สถานะ"] != "ยกเลิก", one)

for q, slots, keep in (("วีออสเหลือกี่ชิ้น", "เฉพาะ=วีออส", name("วีออส")), ("ผ้าเบรกเหลือกี่ชิ้น", "เฉพาะ=ผ้าเบรก", name("ผ้าเบรก")), ("ไม่นับของเทียบ เหลือกี่ชิ้น", "ไม่นับ=ของเทียบ", lambda x: not name("ของเทียบ")(x)),
                       ("ผ้าเบรกวีออสเหลือกี่ชิ้น", "เฉพาะ=ผ้าเบรก,วีออส", name("ผ้าเบรก", "วีออส")), ("ผ้าเบรกของแท้เหลือกี่ชิ้น", "เฉพาะ=ผ้าเบรก ไม่นับ=ของเทียบ", name("ผ้าเบรก", "ของแท้")), ("วีออสเหลือกี่ชิ้น", "เฉพาะ=ชื่อสินค้า=วีออส", name("วีออส")), ("วีออสกับซีวิคเหลือกี่ชิ้น", "เฉพาะ=วีออส,ซีวิค", lambda x: name("วีออส")(x) or name("ซีวิค")(x)),
                       ("", "เฉพาะ=วีออส", name("วีออส")), ("", "ไม่นับ=ของเทียบ", lambda x: not name("ของเทียบ")(x)), ("", "เฉพาะ=ผ้า เบรก", name("ผ้าเบรก"))):
    both("parts.csv", q, f"ขอ=คงเหลือ {slots}", keep, left, PARTS)
both("ขาย.csv", "ข้าวเหนียวขายได้กี่บาท", "ขอ=เงิน เฉพาะ=ข้าวเหนียว", lambda x: "ข้าวเหนียว" in x["สินค้า"], cash, PARTS)

both("parts.csv", "อะไหล่รถซิตี้เหลือกี่ชิ้น", "ขอ=คงเหลือ", name("ซิตี้"), left)
both("parts.csv", "ลูกค้าโทรมาถามผ้าเบรกซีวิค มีกี่ชุด", "ขอ=คงเหลือ", name("ผ้าเบรก", "ซีวิค"), left)
both("parts.csv", "สายพานที่เหลือไม่ถึงสิบเส้นมีกี่รายการ", "ขอ=กี่รายการ", lambda x: name("สายพาน")(x) and left(x) < 10, one)
both("parts.csv", "ยกเว้นแบตเตอรี่กับสายพานเหลือเท่าไร", "ขอ=คงเหลือ", lambda x: not name("แบตเตอรี่")(x) and not name("สายพาน")(x), left)
both("จุดสั่ง.csv", "ของที่ใกล้จะหมดแล้วต้องสั่งเพิ่มมีกี่รายการ", "ขอ=กี่รายการ", lambda x: left(x) < x["จุดสั่งซื้อ"], one)
for lead in ("ทิ้งที่ยกเลิกไป", "ทิ้งบิลที่ยกเลิกไปก่อน", "ทิ้งยกเลิกไปเลย"):
    for slots in ("ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก", "ขอ=จำนวน เฉพาะ=หมูปิ้ง", "ขอ=จำนวน"):
        both("ขาย.csv", f"{lead} หมูปิ้งขายได้กี่ไม้", slots, lambda x: x["สินค้า"] == "หมูปิ้ง" and x["สถานะ"] != "ยกเลิก", n)
UNKNOWN += [("ขาย.csv ทิ้งที่ยกเลิกไป หมูปิ้งขายได้กี่ไม้", "NOT APPLIED"), ("parts.csv ของที่ราคาแพงมีกี่ตัว // ขอ=กี่รายการ", "NOT CALCULATED.*แพง"), ("parts.csv สินค้าขายดีเหลือกี่ชิ้น // ขอ=คงเหลือ", "NOT CALCULATED.*ขายดี"), ("parts.csv ของที่ใกล้จะหมดแล้วเหลือกี่ชิ้น // ขอ=คงเหลือ", "NOT CALCULATED.*ใกล้หมด"),("parts.csv ตัวไหนใกล้หมดบ้าง // ขอ=คงเหลือ", "NOT CALCULATED.*ใกล้หมด"), ("parts.csv ผ้าเบรกตัวไหนใกล้หมดบ้าง // ขอ=คงเหลือ เฉพาะ=ผ้าเบรก", "NOT APPLIED.*ใกล้หมด"), ("parts.csv คลัตช์เหลือกี่ชุด // ขอ=คงเหลือ", "NOT CALCULATED.*คลัตช์"),
            ("parts.csv ผ้าเบรกของฟอร์จูนเนอร์เหลือกี่ชุด // ขอ=คงเหลือ เฉพาะ=ผ้าเบรก", "NOT APPLIED.*ฟอร์จูนเนอร์|NOT CALCULATED.*ฟอร์จูนเนอร์"), ("ขาย.csv ลูกค้าที่ยังไม่จ่ายกี่บาท // ขอ=เงิน", "NOT CALCULATED|NOT APPLIED"),
            ("ขาย.csv หมูปิ้งที่อยุธยาขายได้กี่บาท // ขอ=เงิน เฉพาะ=หมูปิ้ง", "(?:NOT APPLIED|NOT CALCULATED).*อยุธยา"), ("parts.csv ไม่รวมของมือสอง เหลือกี่ชิ้น // ขอ=คงเหลือ", "NOT CALCULATED|NOT APPLIED"), ("parts.csv เหลือน้อยมีกี่ตัว // ขอ=กี่รายการ", "NOT CALCULATED.*เหลือน้อย"),
            ("parts.csv สินค้าไม่ถึง 5 มีกี่รายการ // ขอ=กี่รายการ", "NOT CALCULATED.*5|NOT APPLIED.*5"), ("สองช่อง.csv วีออสเหลือกี่ชิ้น // ขอ=คงเหลือ เฉพาะ=วีออส", "NOT CALCULATED: เฉพาะ='วีออส'.*ชื่อสินค้า.*ผู้ขาย"), ("สองช่อง.csv วีออสเหลือกี่ชิ้น // ขอ=คงเหลือ ไม่นับ=วีออส", "NOT CALCULATED: ไม่นับ='วีออส'.*ชื่อสินค้า.*ผู้ขาย")]
AGAINST += [("ขาย.csv ชลบุรีขายได้กี่บาท // ขอ=เงิน เฉพาะ=ตรัง", "ชลบุรี", "ตรัง"), ("parts.csv ผ้าเบรกวีออสเหลือกี่ชิ้น // ขอ=คงเหลือ เฉพาะ=ซีวิค", "วีออส", "ซีวิค"), ("ขาย.csv หมูปิ้งขายได้กี่ชิ้น // ขอ=จำนวน ไม่นับ=หมูปิ้ง", "หมูปิ้ง", "left out|ไม่นับ"),
            ("ขาย.csv ตัดที่ยกเลิกออก ขายได้กี่บาท // ขอ=เงิน เฉพาะ=ยกเลิก", "without ยกเลิก", "only สถานะ"), ("ขาย.csv เดือนมกราคมขายได้กี่บาท // ขอ=เงิน เฉพาะ=มีนาคม", "1/1/2569", "1/3/2569"), ("parts.csv คงเหลือเกิน 100 มีกี่รายการ // ขอ=กี่รายการ เฉพาะ=คงเหลือ < 10", "100", "10")]
for q, slots, keep, f in (("ผ้าเบรกวีออสของเทียบเหลือกี่ชุด", "ขอ=คงเหลือ เฉพาะ=ผ้าเบรกวีออสของเทียบ", name("ผ้าเบรกวีออสของเทียบ"), left), ("ตัวไหนใกล้หมดบ้าง", "ขอ=กี่รายการ เฉพาะ=คงเหลือ < 10", lambda x: left(x) < 10, one), ("ของปลอมเหลือกี่ชิ้น", "ขอ=คงเหลือ เฉพาะ=ของเทียบ", name("ของเทียบ"), left),
                          ("สินค้าคงเหลือไม่ถึง 5 มีกี่รายการ", "ขอ=กี่รายการ เฉพาะ=คงเหลือ < 5", lambda x: left(x) < 5, one), ("ตอนนี้ในร้านมีของเหลือทั้งหมดกี่ชิ้นครับ", "ขอ=คงเหลือ", one, left)):
    both("parts.csv", q, slots, keep, f, FULL)
for q, slots, keep, f in (("น้องๆ ช่วยดูหน่อย ตัดบิลที่ยกเลิกทิ้งไปก่อน แล้วหมูปิ้งที่ตรังขายได้กี่ไม้", "ขอ=จำนวน เฉพาะ=หมูปิ้ง,ตรัง ไม่นับ=ยกเลิก", lambda x: x["สินค้า"] == "หมูปิ้ง" and x["จังหวัด"] == "ตรัง" and x["สถานะ"] != "ยกเลิก", n), ("ขายได้กี่บาทไม่รวมคนที่เปลี่ยนใจ", "ขอ=เงิน ไม่นับ=ยกเลิก", lambda x: x["สถานะ"] != "ยกเลิก", cash)):
    both("ขาย.csv", q, slots, keep, f, FULL)

MARK = "NOT CALCULATED|NO DATA|NOT APPLIED|CHECK"
show = lambda x: f"{x:,}"
holds = lambda out, x: re.search(rf"(?<![\d,.]){re.escape(show(x))}(?![\d]|,\d|\.\d)", out)
figure = lambda out: re.search(r"(?m): count [\d,]+, total|^rows: \d", out)
good = bad = 0; seen = {}


def t(kind, line, ok, out):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok); seen.setdefault(kind, [0, 0])[not ok] += 1
    if not ok and "-v" in sys.argv: print("BAD", kind, "|", line, "\n     ", "\n      ".join(x[:260] for x in out.split("\n")[1:7]))


def answer(line):
    try: return ask.answer([line])
    except Exception as e: return f"*** {type(e).__name__}: {e}"


for kind, some in (("both", BOTH), ("parts", PARTS), ("full", FULL)):
    for line, want, rows in some:
        out = answer(line); body = out.split("\n", 1)[-1]
        t(kind, f"{line} want {show(want)} of {rows}", holds(body, want) and re.search(rf"(?<![\d,]){show(rows)} (?:of|rows|row)", body) and not re.search("NOT CALCULATED|NOT APPLIED|NO DATA|\\*\\*\\*", out) and (kind != "full" or "CHECK" not in out), out)
for line, mark in UNKNOWN:
    out = answer(line); t("unknown", f"{line} want {mark}", re.search(mark, out) and not ("NOT CALCULATED" in mark and "NOT APPLIED" not in mark and figure(out)), out)
for line, a, b in AGAINST:
    out = answer(line); t("against", f"{line} both {a} / {b}", re.search("NOT CALCULATED", out) and re.search(a, out.split("\n", 1)[-1]) and re.search(b, out.split("\n", 1)[-1]) and not figure(out), out)
out = answer("parts.csv ผ้าเบรกวีออสของเทียบเหลือกี่ชุด // ขอ=คงเหลือ")
t("told", "which rows the question kept", re.search("by the question: only .*ผ้าเบรกวีออสของเทียบ.*1 row", out), out)
out = answer("parts.csv ไม่นับของเทียบ เหลือกี่ชิ้น // ขอ=คงเหลือ ไม่นับ=ของเทียบ")
t("told", "how many rows and names a part of a name took", re.search(r"ของเทียบ.*64 names.*64 rows", out), out)
out = answer("parts.csv น้ำมันเหลือกี่ชิ้น // ขอ=คงเหลือ เฉพาะ=น้ำมัน")
t("told", "a part that begins some names and stands inside others", re.search("CHECK.*น้ำมัน", out) and "น้ำมันเครื่อง" in out and "ไส้กรองน้ำมัน" in out, out)
# what the figures stand on: rows with no number, units, a file that changes while its reading is remembered
table("ขาด.csv", ["ชื่อสินค้า", "คงเหลือ", "ราคา"], [("ผ้าเบรกวีออส", 5, 100), ("ผ้าเบรกซีวิค", "", 120), ("กรองอากาศวีออส", 9, "")])
out = answer("ขาด.csv ผ้าเบรกเหลือกี่ชุด // ขอ=คงเหลือ"); t("base", "a row of the question without a number is told", holds(out, 5) and re.search("LEFT OUT|no number|blank|COUNTED AS 0", out), out)
table("ลัง.csv", ["ชื่อสินค้า", "จำนวนลัง", "ชิ้นต่อลัง"], [("สบู่มะนาว", 3, 12), ("สบู่นม", 2, 24), ("แชมพูมะนาว", 10, 6)])
out = answer("ลัง.csv สบู่มีกี่ชิ้น // ขอ=กี่ชิ้น"); t("base", "boxes times pieces, only for the rows of the question", holds(out, 84) and "2 of 3 rows" in out, out)
out = answer("ลัง.csv มะนาวมีกี่ชิ้น // ขอ=กี่ชิ้น เฉพาะ=สบู่"); t("base", "two parts of a name, one in the question and one in a slot", holds(out, 36) and "1 of 3 rows" in out, out)
table("น้ำหนัก.csv", ["ชื่อสินค้า", "น้ำหนัก"], [("ปูนช้าง", "50 กก."), ("ปูนเสือ", "40 กก."), ("สีช้าง", "3 ลิตร")])
out = answer("น้ำหนัก.csv ปูนหนักเท่าไร // ขอ=น้ำหนัก"); t("base", "units that differ are not added", "NOT CALCULATED" in out or not holds(out, 93), out)
table("ทุนขาย.csv", ["ชื่อสินค้า", "คงเหลือ", "ราคาทุน", "ราคาขาย"], [("ก๊อกน้ำ", 4, 50, 80), ("ฝักบัว", 3, 90, 150)])
for w, x in (("มูลค่าขาย", 770), ("มูลค่าตามราคาขาย", 770), ("มูลค่าทุน", 470)):
    out = answer(f"ทุนขาย.csv ของมีค่าเท่าไร // ขอ={w}"); t("base", f"worth by its price: {w}", holds(out, x), out)
os.environ["THAI_SAVER_CACHE"] = os.path.join(os.getcwd(), "kept"); line = "จำ.csv ช้างเหลือกี่ชิ้น // ขอ=คงเหลือ"
for k in (7, 7, 8):
    table("จำ.csv", ["ชื่อสินค้า", "คงเหลือ"], [("ปูนช้าง", k), ("ปูนเสือ", 40)]); out = answer(line); t("base", f"the file is remembered, and read again when it changes: {k}", holds(out, k) and "1 of 2 rows" in out, out)
os.environ["THAI_SAVER_CACHE"] = "0"
print("slots and question", {k: f"{g} ok {b} bad" for k, (g, b) in seen.items()}); print("question", good, "ok", bad, "bad"); sys.exit(bad > 0)
