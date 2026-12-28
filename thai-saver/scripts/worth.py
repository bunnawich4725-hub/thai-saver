# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What a question about value, cost, profit or sales multiplies: the right price by the right quantity, or what the file lacks for it.

The sum of a column of unit prices looks like an answer and is none, so it is never given for one."""
import re
from words import IN_STOCK

STOCK = IN_STOCK + r"|balance|มีอยู่|คงคลัง"
SOLD = r"ขายต่อ|ขายได้|ขายไป|ขายออก|จำนวนขาย|จำนวนที่ขาย|sold|(?:qty|quantity|units?) sales?|^ขาย$"
PIECE = "ชิ้น|หน่วย|อัน|ตัว|ชุด|units?|pcs|pieces?|each|ea|รายการ|item"  # any single thing
MEASURE = {"kg": r"กก\.?|กิโล(?:กรัม)?|kgs?|kilos?|โล", "g": r"กรัม|g|grams?", "ขีด": "ขีด", "ton": "ตัน|tons?|tonnes?", "l": r"ลิตร|l|lit(?:er|re)s?", "m": r"เมตร|ม\.|met(?:er|re)s?|m", "m2": r"ตร\.?\s*ม\.?|ตารางเมตร|sq\.?\s*m|m2|ตร\.?ว\.?|ตารางวา",
           "ไร่": "ไร่", "box": "กล่อง|ลัง|box(?:es)?|cartons?|cases?", "pack": "แพ็?[คก]|ห่อ|ถุง|ซอง|packs?|bags?", "dozen": "โหล|dozens?", "bottle": "ขวด|bottles?", "h": "ชั่วโมง|ชม\\.?|hours?|hrs?", "day": "วัน|คืน|days?|nights?", "month": "เดือน|งวด|months?", "year": "ปี|years?", "week": "สัปดาห์|อาทิตย์|weeks?", "person": "คน|หัว|ท่าน|persons?|people|heads?", "trip": "เที่ยว|รอบ|trips?|rounds?", "times": "ครั้ง|times?", "room": "ห้อง|rooms?", "car": "คัน|cars?", "table": "โต๊ะ|tables?", "piece": PIECE}
ANY = "|".join(sorted(MEASURE.values(), key=len, reverse=True))
TIME = ("h", "day", "week", "month", "year")  # ขายต่อเดือน is how fast, not how many go into one
RATE = {"daily": "day", "hourly": "h", "monthly": "month", "weekly": "week", "yearly": "year", "annual": "year", "nightly": "day"}
PER = re.compile(rf"(?:ต่อ|/|\bper\s)\s*({ANY})(?![ก-ฮa-z])|({ANY})ละ|\b({'|'.join(RATE)})\b|(?:^|\W)(unit)\s+(?:price|cost)|(ต่อหน่วย|ต่อชิ้น)", re.I)
ANY_RATE = re.compile(r"(?:ต่อ|/|\bper\s)\s*(?!เนื่อง|เติม|รอง|ไป|มา|อายุ|ภาษี)([ก-๙a-z.]+)|([ก-๙.]+?)ละ(?=\s|$|\()", re.I)  # ค่าสอนต่อคาบ: a rate, though nobody listed คาบ
QTY = re.compile(rf"(?:จำนวน|ปริมาณ|q'?ty\.?|quantity|count)\s*(?:สินค้า|ของ)?\s*(?:{ANY})?|(?:{ANY})", re.I)  # a heading that says "how many" and nothing more
COUNTS = re.compile(r"จำนวน|ปริมาณ|q'?ty|quantity|\bunits?\b|\bpcs\b|pieces|รับเข้า|เบิก", re.I)
NOT_QTY = re.compile(r"เงิน|บาท|ราคา|ทุน|มูลค่า|วัน|เดือน|ปี|ครั้ง|คน|ลูกค้า|ราย|สาขา|ต่อ|/|\bper\b|ขั้นต่ำ|สูงสุด|จุดสั่ง|จุดเติม|price|cost|amount|min|max|reorder|customer|days?\b|people", re.I)
MONEY = re.compile(r"ราคา|ทุน|price|cost", re.I)
LINE = re.compile(r"มูลค่า|เป็นเงิน|รวมเงิน|จำนวนเงิน|ยอดเงิน|เงินรวม|(?:ราคา|ทุน)\s*(?:รวม|ทั้งหมด|สุทธิ)|^รวม(?:\s|$|\()|ยอดรวม|\bamount\b|sub.?total|\btotal\b|^value\b|(?:stock|inventory) value|ext(?:ended)?\.? price", re.I)
SALES = re.compile(r"ยอดขาย|รายได้|รายรับ|revenue|\bsales\b", re.I)
PERIOD = re.compile("เดือน|วัน|ปี|ไตรมาส|สัปดาห์|สาขา|โครงการ|แผนก|month|date|day|year|quarter|week|branch|project|department", re.I)
TOTAL = r"รวม|ทั้งหมด|ทั้งสิ้น|ทั้งร้าน|ทั้งคลัง|ทั้งไฟล์|ทุกรายการ|ทุกตัว|\btotal\b|\ball\b|\boverall\b"
EACH = r"เฉลี่ย|สุด|อันดับ|เรียง|ต่อชิ้น|ต่อหน่วย|ชิ้นละ|หน่วยละ|ตัวละ|average|per unit|each|most|least|highest|lowest|ไหน|กว่า|เกิน|ไม่ถึง"
# ways to say one thing: (in a question, in a heading)
NOUNS = [("ค่าแรง|ค่าจ้าง|จ่าย(?:ช่าง|คนงาน|ลูกจ้าง|พนักงาน)|\\bwages?\\b|\\blabou?r\\b|\\bpay\\b", "ค่าแรง|ค่าจ้าง|\\bwages?\\b|\\blabou?r\\b|\\bpay\\b|(?:daily|hourly) rate|^rate per"), ("โอที|ล่วงเวลา|\\bot\\b|overtime",) * 2, ("ค่าเช่า|\\brent(?:al)?\\b",) * 2, ("ค่าไฟ|electric",) * 2,
         ("ค่าน้ำ(?!มัน)|\\bwater",) * 2, ("ค่าน้ำมัน|\\bfuel|\\bgas\\b",) * 2, ("ค่า(?:จัด|ขน)?ส่ง|shipping|delivery fee",) * 2, ("ส่วนลด|ลดราคา|ลดไป|ลดให้|discount", "ส่วนลด|discount"), ("เงินเดือน|\\bsalar",) * 2, ("ภาษี|\\bvat\\b|\\btax",) * 2, ("ประกันสังคม|social security",) * 2,
         ("มัดจำ|\\bdeposit",) * 2, ("ค้าง|outstanding|unpaid",) * 2, ("ค่าคอม|commission",) * 2, ("ค่าใช้จ่าย|รายจ่าย|\\bexpenses?\\b",) * 2, ("รายรับ|รายได้|ยอดขาย|\\bincome\\b|\\brevenue\\b|\\bsales\\b",) * 2]
SPENT = r"จ่าย(?:เงิน)?(?:ไป)?|ใช้เงิน|ใช้จ่าย|ซื้อ(?:ของ|มา|ไป|วัตถุดิบ)?|ค่าวัตถุดิบ|ค่าของ|\bspen[dt]\b|\bpaid\b"
SOLD_FOR = r"(?:ขาย(?:ได้|ไป|รวม)|เก็บ(?:เงิน)?ได้)(?!\S*(?:จำนวน|ชิ้น))\S{0,24}\s*(?:กี่บาท|เท่าไ|เท่าใด|เงิน)|how much.*\b(?:sell|sold|earn)"
bare = lambda f: re.sub(r"\s*\(.*?\)", "", f).strip().lower()


class Worth:
    """on: whether the question asks for such a figure; sums: the formulas; says: lines for the reader; hide: columns whose bare sum would mislead."""
    def __init__(self):
        self.on, self.sums, self.says, self.hide = False, [], [], set()


def counts(t):
    """The one column that says how many and nothing more, or None."""
    hit = [f for f in t.numeric if QTY.fullmatch(bare(f)) and not NOT_QTY.search(bare(f)) and not MONEY.search(f) and unit(f) in ("", "piece")]
    return hit[0] if len(hit) == 1 else None


def unit(f, label=""):
    """What one of a price is for, or what a quantity is counted in: "" when the heading does not say."""
    m = PER.search(f)
    if m and m[3]:
        return RATE[m[3].lower()]
    if m:
        w = m[1] or m[2] or "ชิ้น"
    else:
        m = re.search(rf"\(\s*(?:บาท\s*/\s*)?({ANY})\s*\)|^(?:จำนวน|ปริมาณ|qty|quantity)?\s*({ANY})$", f, re.I) or re.search(rf"\(\s*({ANY})\s*\)$", label, re.I)
        w = m and next((g for g in m.groups() if g), "")
    return next((k for k, v in MEASURE.items() if w and re.fullmatch(v, w, re.I)), "")


def worth(t, q):
    """The Worth of a question about a Table."""
    out, low = Worth(), re.sub(r"(?:ภาษี)?มูลค่าเพิ่ม|ขาดทุน|หุ้นทุน", " ", apart(q.lower()))
    some = [f for f in t.calc if sum(f in v for v in t.num.values()) > len(t.num) / 2]
    prices = [f for f in some if MONEY.search(f) and (not LINE.search(f) or PER.search(f)) and not SALES.search(f)]
    cost = [f for f in prices if re.search("ทุน|cost", f.lower())]
    sale = [f for f in prices if f not in cost and not re.search("ส่ง|wholesale", f.lower())] or [f for f in prices if f not in cost]
    best = [f for f in sale if re.search("ราคาขาย|ขายปลีก|ราคาปลีก|sell|retail", f.lower())]
    sale = best if len(best) == 1 else sale
    come = [f for f in some if SALES.search(f) and not re.search(r"ชิ้น|จำนวน|qty|units|%|เป้า|target", f.lower()) and not PER.search(f)]
    if cost and not sale and not any(PER.search(f) or "ราคา" in f or "price" in f.lower() for f in cost) and (come or PERIOD.match(t.first or "")):
        prices, whole, cost = [], cost, []  # the cost of a month, a branch or a project, beside what it sold for: one amount for each row, and the sum is right
    else:
        whole = []
    lines = [f for f in some if LINE.search(f) and not PER.search(f) and not re.search("ภาษี|vat|tax", f.lower())]
    named = lambda f: len(bare(f)) > 1 and bare(f) in low
    each, total = re.search(EACH, low), re.search(TOTAL, low)
    spent = bool(re.search(SPENT, low)) and bool(total or re.search("กี่บาท|เท่าไ|เท่าใด|how much", low)) and not each
    if re.search(SOLD_FOR, low) and not each:
        total = total or True
    value = bool(re.search(r"มูลค่า|\bworth\b|\bvalue\b", low))
    gain = not value and bool(re.search(r"กำไร|\bprofit", low)) and bool(total or not each) and not (each and not total)
    paid = not value and not gain and bool(re.search(r"ทุน|\bcosts?\b", low)) and bool(total or re.search("กี่บาท", low)) and not each
    sales = not value and not gain and not paid and bool(SALES.search(low) or re.search(SOLD_FOR, low)) and bool(total or not each)
    left_over = [f for f in some if SALES.search(f)] and re.search("(?<!ค่า)ใช้จ่าย|รายจ่าย|expense", " ".join(some).lower().replace("ค่าใช้จ่าย", "รายจ่าย")) and re.search("เหลือเงิน|เงินเหลือ|เหลือกี่บาท|สุทธิ", low)
    if left_over and not each:
        value, gain, paid, sales = False, True, False, False
    if not value and not gain and not (paid and prices) and (total or spent or sales) and not each and not any(stem(f) in low for f in t.why if len(stem(f)) > 2 and ("words" not in t.why[f] or re.match("ค่า|เงิน|ราคา|ยอด|ทุน|รวม", f))):  # แผนก only chooses the rows
        if not (sales and (prices or lines)) or any(re.search(NOUNS[-1][1], f.lower()) for f in some):
            said = plain_totals(t, low, Worth(), some, prices, each, total) if not sales else Worth()
            if said.on or said.says:
                return said
            hit = by_name(t, low, out, [f for f in some if f not in prices])
            if hit:
                return hit
    money = not value and not gain and not paid and not sales and (spent or bool(re.search(r"เป็นเงิน|เงินรวม|รวมเงิน|ยอดเงิน|เงินจม|จมอยู่|(?:รวม|ทั้งหมด|ทั้งสิ้น)\S{0,20}\s*กี่\s*บาท|กี่บาท(?:ทั้งหมด|รวม)|ยอดรวม\s*(?:ทั้งหมด|ทั้งสิ้น)?\s*(?:เท่าไ|เท่าใด|กี่บาท|คือ|$)|\btotal amount\b|\bgrand total\b", low))) and not each and not any(named(f) for f in some)
    if not (value or gain or paid or sales or money):
        said = plain_totals(t, low, out, some, prices, each, total)
        return said if said.on or said.says or not total or each else unsure(t, low, out, some)
    if t.match(q)[0] and not (value or total):
        return out  # one thing by name: its own price or margin is meant
    if gain and not any(re.search(r"กำไร|\bprofit", f.lower()) for f in some) and come and (not sale or any(re.search("ทุน|cost", f.lower()) for f in lines)):
        go = whole or [f for f in lines if re.search("ทุน|cost", f.lower())] or [f for f in some if re.search("ค่าใช้จ่าย|รายจ่าย|expense", f.lower())]
        out.on = True
        if len(come) == len(go) == 1:
            out.sums = [f"{come[0]} - {go[0]}"]
            return out
        return missing(out, "profit, because " + ("the file has no cost column" if not go else f"more than one column could be meant: {', '.join(come + go)}. Ask the user which"))
    # the file may hold the figure itself
    own = {"gain": r"กำไร|\bprofit", "sales": SALES.pattern}.get("gain" if gain else "sales" if sales else "")
    ready = [f for f in some if own and re.search(own, f.lower()) and not re.search(r"ชิ้น|จำนวน|%|อัตรา|margin|qty|units", f.lower()) and not PER.search(f)] or [f for f in some if named(f) and f not in prices and (LINE.search(f) or SALES.search(f))]
    if not ready and (value or money or sales) and lines and not re.search("ทุน|cost", low):
        ready = [f for f in lines if not re.search("ทุน|cost", f.lower())]
    if not ready and paid:
        ready = [f for f in lines if re.search("ทุน|cost", f.lower())]
    if len(ready) == 1 and (not value or LINE.search(ready[0])):
        out.on, out.sums, out.hide = True, [ready[0]], set(prices)
        return out
    if len(ready) > 1 or not prices:
        return out  # told by the columns' own names, or no prices whose sum could mislead
    goods = len(prices) > 1 or bool(sale) or any(PER.search(f) for f in prices)
    counted = [f for f in some if f not in prices and f not in lines and not SALES.fullmatch(bare(f))]
    left, sold, plain, maybe = quantities(counted)
    if not goods and not (left or sold or plain or maybe):
        return out  # โครงการ, รายได้, ต้นทุน: one amount for each row, and the sum is right
    out.on, out.hide = True, set(prices)
    want = next(w for w, on in (("value", value), ("gain", gain), ("paid", paid), ("sales", sales), ("money", money)) if on)
    found = price_of(low, out, want, cost, sale, named)
    return times_quantity(t, low, out, want, *found, some, counted, named) if found else out


def quantities(counted):
    """Columns that may say how many: what is left, what was sold, a count and nothing more, and those that may count something else."""
    left = [f for f in counted if re.search(STOCK, f.lower()) and not NOT_QTY.search(f)]
    sold = [f for f in counted if re.search(SOLD, f.lower())]
    plain = [f for f in counted if QTY.fullmatch(bare(f)) and not NOT_QTY.search(bare(f))]
    maybe = [f for f in counted if COUNTS.search(f) and not NOT_QTY.search(bare(f)) and f not in left + sold + plain]
    return left, sold, plain, maybe


def price_of(low, out, want, cost, sale, named):
    """The price the question means: (what is multiplied, the columns it is made of), or None when that is not certain and out says why."""
    at = [w for w, x in (("cost", r"ทุน|\bcost"), ("sale", r"ราคา(?!\s*(?:ต้น)?ทุน)|(?<!ผู้)(?<!ร้าน)ขาย(?!หมด|ไป|ได้)|\bprice|selling")) if re.search(x, low)]
    if want == "gain":
        if len(cost) != 1 or len(sale) != 1:
            what = "no cost column" if not cost else "no selling price column" if not sale else f"more than one price that could be meant ({', '.join(cost + sale)})"
            missing(out, f"profit, because the file has {what}")
            return None
        return [f"({sale[0]} - {cost[0]})"], [sale[0], cost[0]]
    else:
        pick = cost if want == "paid" or want == "value" and at == ["cost"] else sale if want == "sales" or want == "money" or at == ["sale"] else cost + sale
        said = [f for f in pick if named(f)]
        pick = said if len(said) == 1 else pick
        if pick == cost and not cost and len(sale) == 1 and stem(sale[0]) in ("ราคา", "price", "unit price"):
            pick = sale
            out.says.append(f"READ AS: the file has no cost column; the figure uses '{sale[0]}'. Say so")
        if not pick:
            missing(out, "the cost, because the file has no cost column" if want == "paid" or at == ["cost"] else "the figure, because the file has no selling price column")
            return None
        if len(pick) > 1 and not (len(cost) == len(sale) == 1):
            missing(out, f"the figure, because more than one price could be meant: {', '.join(pick)}. Ask the user which")
            return None
        return list(pick), list(pick)


def times_quantity(t, low, out, want, price, basis, some, counted, named):
    """The Worth with the price times the one column that says how many of what the price is for, or with why there is none."""
    left, sold, plain, maybe = quantities(counted)
    per = {unit(f, t.label.get(f, "")) for f in basis} - {""}
    by = [f for f in counted if per and unit(f, t.label.get(f, "")) in per - {"piece"}]
    tied = ratios(some)
    each_box = [f for f in left + sold + plain + maybe if unit(f, t.label.get(f, "")) not in ("", "piece", *TIME)]
    if tied and per or per == {"piece"} and each_box:  # จำนวนลัง, ชิ้นต่อลัง, ราคาต่อชิ้น: one more step between the count and the price
        way = chain(t, next(iter(per)), some, tied) if len(per) == 1 else None
        if way:
            out.sums = [f"{p} * {' * '.join(way)}" for p in price]
            return out
        if tied and any(v[1] in {unit(f, t.label.get(f, "")) for f in each_box} for v in tied.values()) or each_box and not [f for f in left + sold + plain if f not in each_box]:
            return missing(out, f"the figure, because '{basis[0]}' and '{(each_box or list(tied))[0]}' are for different things, and no column tells how many of one go into the other. Ask the user")
    elif each_box and any(v[1] == unit(each_box[0], t.label.get(each_box[0], "")) for v in tied.values()):
        return missing(out, f"the figure, because it is not told whether '{basis[0]}' is for one piece or for one of '{each_box[0]}'. Ask the user")
    asked = [f for f in dict.fromkeys(left + sold + plain + maybe + by) if named(f) and len(bare(f)) > 3]
    if per - {"piece"}:
        some_ = by or [f for f in left + plain if unit(f, t.label.get(f, "")) in ("",)]
        count = [f for f in plain + left + maybe if f not in by]
        if by and count:
            return missing(out, f"the figure, because the price is for one {'/'.join(sorted(per))} and it is not told whether '{by[0]}' is for the row or for one of '{count[0]}'. Ask the user")
        if not some_:
            other = left + plain + maybe
            return missing(out, f"the figure, because {basis[0]} is not for one of what " + (f"'{other[0]}' counts" if other else "any column counts"))
        sets = [some_]
    elif re.search(STOCK + r"|คลัง|inventory", low) and want == "value":
        sets = [left, plain]
    elif want == "sales" or want == "gain":
        sets = [sold, plain, [] if left and want == "sales" else maybe, left if want == "gain" else []]
    else:
        sets = [left, plain, maybe + sold]
    have = [asked] if len(asked) == 1 else sets
    qty = next((s for s in have if s), [])
    if not qty and want == "money" and not maybe and not per:  # a list of what was paid has one amount for each row
        out.sums = price
        out.says.append(f"CHECK: '{price[0]}' was added up once for each row, because no column tells how many of each there are. If it is the price of one piece, this is not the value of the goods. Say so")
        return out
    if not qty and maybe:
        return missing(out, f"the figure, because no column tells what is in stock; {', '.join(repr(f) for f in maybe[:6])} may count something else. Ask the user")
    if not qty:
        why = [f for f in t.why if (QTY.fullmatch(bare(f)) or re.search(STOCK, f.lower())) and f not in t.calc]
        what = "how many were sold" if want == "sales" or want == "gain" else "how many of each there are"
        return missing(out, f"the figure, because no column tells {what}" + (f" ({why[0]} can't be used: {t.why[why[0]]})" if why else "") + f". {' and '.join(basis)} is for one piece, so adding up that column is not the answer")
    if len(qty) > 1:
        return missing(out, f"the figure, because more than one column could be the quantity: {', '.join(repr(f) for f in qty[:6])}. Ask the user which")
    if want == "gain" and qty[0] in left:
        out.says.append(f"READ AS: no column tells how many were sold, so the profit is what comes in if all of '{qty[0]}' is sold. Say so")
    out.sums = [f"{p} * {qty[0]}" for p in price]
    off = [f for f in t.raw if re.search("ส่วนลด|discount", f.lower())]
    if off:
        out.says.append(f"CHECK: '{off[0]}' is not taken off in the figure. Say so")
    return out


def ratios(some):
    """The columns that tie two counts together: {ชิ้นต่อลัง: (piece, box)}."""
    out = {}
    for f in some:
        if PER.search(f) and unit(f) not in TIME and not MONEY.search(f) and not re.match("ค่า|เงิน|เบี้ย|rate|fee|pay", bare(f)):
            head = re.sub("^จำนวน\\s*", "", stem(f)) or "ชิ้น"
            inside = re.search(rf"\(\s*({ANY})\s*\)", f, re.I)
            out[f] = next((k for k, v in MEASURE.items() if re.fullmatch(v, (inside[1] if inside else head).strip(), re.I)), ""), unit(f)
    return out


def chain(t, u, some, tied):
    """The columns that multiplied give how many of u there are: [จำนวนลัง, ชิ้นต่อลัง]; None when there is no way, or more than one."""
    plain = [f for f in some if f not in tied and not PER.search(f) and not MONEY.search(f) and not NOT_QTY.search(bare(f)) and unit(f, t.label.get(f, "")) == u]
    if plain:
        return plain if len(plain) == 1 else None
    last = [f for f, (what, _) in tied.items() if what == u]
    if len(last) != 1:
        return None
    way = chain(t, tied[last[0]][1], some, {f: v for f, v in tied.items() if f != last[0]})
    return way and way + last


def pieces(t, q):
    """มีของรวมกี่ชิ้น with จำนวนลัง and ชิ้นต่อลัง: (the formula, None), (None, why it can't be told), or (None, None) when the question is about something else."""
    m = re.search(rf"กี่\s*({ANY})(?![ก-ฮa-z])", q.lower())
    some = [f for f in t.calc if sum(f in v for v in t.num.values()) > len(t.num) / 2]
    u = m and next(k for k, v in MEASURE.items() if re.fullmatch(v, m[1], re.I))
    if not u or not re.search(TOTAL + "|มี", q.lower()) or re.search(EACH, q.lower()):
        return None, None
    tied = ratios(some)
    counted = [f for f in some if QTY.fullmatch(bare(f)) and not NOT_QTY.search(bare(f))]
    other = [f for f in counted if unit(f, t.label.get(f, "")) not in ("", "piece", u)]
    if not other or len(other) < len(counted) or u != "piece" and u not in {a for a, _ in tied.values()}:
        return None, None
    way = chain(t, u, some, tied)
    return (" * ".join(way), None) if way else (None, f"no column tells how many {m[1]}; '{other[0]}' counts something else")


def apart(q):
    """A space where Thai and Latin letters touch: ขอยอดรวมrentหน่อย."""
    return re.sub(r"(?<=[ก-๙])(?=[a-z])|(?<=[a-z])(?=[ก-๙])", " ", q)


def known(t, q):
    """The words of the question that are another way to say one of the headings, so that nobody takes them for a name the file lacks."""
    low = apart(q.lower())
    return [m[0] for asked, heading in NOUNS if any(re.search(heading, f.lower()) for f in t.raw) for m in re.finditer(asked, low)]


def stem(f):
    """A heading without what one of it is for: ค่าแรง of ค่าแรงต่อวัน."""
    if not rate_of(f):
        return bare(f)
    known_ = rf"\s*(?:(?:ต่อ|/|\bper\s)\s*(?:{ANY})(?![ก-ฮa-z]).*|(?:{ANY})ละ.*)$"
    return re.sub(known_ if PER.search(f) else rf"\s*(?:{ANY_RATE.pattern}).*$", "", bare(f), flags=re.I).strip()


def rate_of(f):
    """What a rate is for, as a pattern: วัน|คืน... of ค่าแรงต่อวัน, คาบ of ค่าสอนต่อคาบ; "" when the heading is no rate."""
    if re.search("ร้อยละ|เปอร์เซ็นต์|%", f):
        return ""
    if PER.search(f):
        return MEASURE[unit(f)]
    m = ANY_RATE.search(bare(f))
    return re.escape(m[1] or re.sub("^(?:ราคา|ค่า)", "", m[2])) if m else ""


def counts_in(c, u):
    """Does the column count or measure in this unit? จำนวนวัน, วันทำงาน, ระยะทาง (กม.), เช่ากี่วัน, and ผู้เรียน for people; not วันที่ and วันเกิด."""
    return bool(re.match(rf"(?:จำนวน|รวม|(?:no\.?|number) of )?\s*(?:{u})(?!ที่(?!ใช้|ทำ)|ละ|เกิด|หมด|รับ|เริ่ม)", bare(c)) or re.search(rf"\(\s*(?:{u})\s*\)|กี่\s*(?:{u})$", c.lower())
                or u == MEASURE["person"] and re.match("(?:จำนวน)?(?:ผู้(?:เรียน|เข้า|โดยสาร|สมัคร|ใช้|พัก)|นักเรียน|สมาชิก|แขก)", bare(c)))


def one_of_each(t, u):
    """Is every row one of them, such as a month in a table by month?"""
    first = bare(t.first or "")
    return bool(re.match(rf"(?:{u})", first) or any(re.search(a, u) and re.match(b, first) for a, b in (("วัน", "วันที่|date"), ("เดือน", "month"), ("คน", "ชื่อ|name|ลูกค้า|พนักงาน"))))


def by_name(t, low, out, some):
    """The columns the question names, by their heading or by another word for it, each added up; a rate times the count it goes with."""
    rest, hit = low, []
    for f in sorted(some, key=lambda f: -len(stem(f))):
        for w in dict.fromkeys((bare(f), stem(f), re.sub("^(?:ยอด|หัก|เงิน(?!เดือน))", "", stem(f)))):
            if len(w) > 2 and w in rest and not re.search(rf"{re.escape(w)}\s*(?:ที่)?\s*\d", rest) and not (w.isascii() and not re.search(rf"\b{re.escape(w)}\b", rest)):
                hit.append(f)
                rest = rest.replace(w, " ")
                break
    rates = {f: w for f in some for w in [rate_of(f)] if w}
    everything = re.search(NOUNS[-2][0], rest) and not hit
    for asked, heading in NOUNS:
        if re.search(asked, rest):
            more = [f for f in some if f not in hit and re.search(heading, f.lower())]
            if more or not everything or asked != NOUNS[-2][0]:
                hit += more
                rest = re.sub(asked, " ", rest) if more else rest
    if everything and not hit:  # no column is called expenses: every cost of the row is one
        hit = [f for f in some if re.match("ค่า|เงินเดือน|โอที", bare(f)) and f not in rates]
        if len(hit) > 1:
            out.says.append(f"READ AS: 'ค่าใช้จ่าย' as {' + '.join(hit)}. Say so")
    hit = [f for f in some if f in hit]
    m = re.search(rf"กี่\s*({ANY})(?![ก-ฮa-z])", low)
    if not hit and m:  # มีคนทั้งหมดกี่คน, with a column จำนวนคน
        hit = [f for f in some if re.fullmatch(rf"(?:จำนวน|(?:no\.?|number) of )\s*{re.escape(m[1])}", bare(f))]
    if not hit:
        return None
    out.on, out.hide = True, set(t.raw)
    for f in hit:
        u = rates.get(f)
        if not u or re.search(rf"(?:ต่อ|/|\bper\s)\s*(?:{u})|(?:{u})ละ", low) or one_of_each(t, u):
            out.sums.append(f)
            continue
        times = [c for c in some if c not in rates and counts_in(c, u)]
        said = re.sub(r"\\|\|.*|\?", "", u)
        if len(times) == 1:
            out.sums.append(f"{f} * {times[0]}")
        elif not times and re.search("เดือน|ปี|month|year", u):
            out.sums.append(f)
            out.says.append(f"CHECK: '{f}' is for one {said}, and no column tells how many; the total is for one {said} only. Say so")
        else:
            return missing(out, f"the figure, because '{f}' is for one {said}, and " + (f"more than one column could count them: {', '.join(times)}. Ask the user which" if times else "no column tells how many of them each row has"))
    if len(hit) > 1:
        out.sums.append(" + ".join(f"({x})" if "*" in x else x for x in out.sums))
    return out


def missing(out, what):
    out.sums = []
    out.says = [f"NOT CALCULATED: {what}. Tell the user" if "Ask the user" not in what else f"NOT CALCULATED: {what}"]
    return out


def unsure(t, low, out, some):
    """A question for a total that names no column of the file: the totals sent are of other things, and that has to be said."""
    if not any(stem(f) in low for f in t.raw if len(stem(f)) > 2):
        out.hide = {f for f in some if rate_of(f)}
        out.says.append("CHECK: the question names no column of the file. Every total here is of the column it is written after; if none of them is what is asked, say that the file does not tell it")
    return out


def plain_totals(t, low, out, some, prices, each, total):
    """ราคารวม and น้ำหนักรวม: the column itself is added up, and what times the quantity gives is told beside it."""
    if not total or each:
        return out
    plain = [f for f in some if QTY.fullmatch(bare(f)) and not NOT_QTY.search(bare(f)) and not (unit(f) not in ("", "piece"))]
    left = [f for f in some if re.search(STOCK, f.lower()) and not NOT_QTY.search(f)]
    qty = plain if len(plain) == 1 else left if not plain and len(left) == 1 else []
    if any(bare(f) in low for f in plain + left):
        return out  # the quantity itself is asked for, and the price only chooses the rows
    for f in some:
        stem = re.sub(r"\s*(?:ต่อ|/|per ).*", "", bare(f))
        if not qty or f in qty or len(stem) < 3 or stem not in low or not (f in prices or re.search("น้ำหนัก|ปริมาตร|weight|volume", f.lower())):
            continue
        if PER.search(f) and unit(f) == "piece":
            out.on, out.hide = True, {f}
            out.sums.append(f"{f} * {qty[0]}")
        else:
            out.says.append((f, qty[0]))
    return out


def money(t):
    """{a column of prices beside a quantity: the formula that gives money, or "" when it is not certain which quantity}."""
    w = worth(t, "มูลค่ารวม")
    if not w.hide or not (w.sums or re.search("more than one column could be the quantity|may count something else|different things|not told whether", " ".join(x for x in w.says if isinstance(x, str)))):
        return {}
    times = next((x.split(" * ", 1)[1] for x in w.sums if " * " in x), "")
    return {f: f"{f} * {times}" if times else "" for f in w.hide} if times or not w.sums else {}
