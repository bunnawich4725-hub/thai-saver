# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Questions as people say them, turned into words the rest of the code already answers, and the lines that go with them.

Every function here returns nothing when the file does not make the meaning certain; the question then goes on as it was asked."""
import re

import dates, units
from worth import ANY, MEASURE, NOT_QTY, NOUNS, PER, QTY, STOCK, bare, counts_in, unit, worth

COMPARED = r"เทียบ|(?:ต่าง|ห่าง)(?:กัน|จาก)|กว่ากัน|(?:ใคร|ไหน).*กว่า(?!\s*\d)|กว่า(?!\s*\d).*(?:กี่บาท|เท่าไ|เท่าใด)|(?:โต|เพิ่ม|ลด)(?:ขึ้น|ลง|จาก).*(?:กี่|เท่าไ|เท่าใด)"
COMPARING = r"ระหว่าง|(?:เปรียบ)?เทียบ(?:กับ|กัน)?|(?:ใคร|(?:ที่|อัน|ฝั่ง|เจ้า|FIELDS)?ไหน)(?=.*กว่า)|(?:มาก|น้อย|สูง|ต่ำ|เยอะ|ดี)กว่า(?:กัน)?|(?:ต่าง|ห่าง)(?:กัน|จาก)|(?:โต|เพิ่ม|ลด)(?:ขึ้น|ลง)?(?:จาก)?|หรือ(?=\s|$)|กี่\s*(?:เปอร์เซ็นต์|เปอร์เซนต์|%|บาท)|เท่าไห?ร่?|เท่าใด"
MONEY_OF = r"ขาย(?:ได้|ไป)?\s*(?:เป็น)?(?:เงิน)?|เก็บเงินได้"
THINGS = r"กี่\s*(?:ชิ้น|แก้ว|จาน|กล่อง|ขวด|ถุง|ตัว|อัน|ใบ|ลัง|คน|ครั้ง|รายการ)"


def headed(t, words):
    return any(re.search(words, f.lower()) for f in t.raw)


def sells(t, q):
    """The question with ยอดขาย for ขายได้, when money can only be meant."""
    if re.search(THINGS, q) or "ยอดขาย" in q or headed(t, "ขาย"):
        return q
    return re.sub(MONEY_OF, " ยอดขาย ", q, count=1)


def compared(t, q):
    """บางนากับรังสิตใครขายได้มากกว่า, เมษายนโตจากมีนาคมกี่เปอร์เซ็นต์: a figure for each of the two. Returns the question, or None."""
    if not re.search(COMPARED, q.lower()) or t.match(q)[0]:
        return None
    between = lambda m: " กับ " if re.search("(?:จาก|กับ|กว่า|เทียบ)$", m[0]) and re.match(r"\s*(?!ต่าง|ห่าง|กี่|เท่า|กัน)\S", q[m.end():]) else " "  # โตจากมีนาคม, มากกว่ารังสิต
    words = COMPARING.replace("FIELDS", "|".join(re.escape(bare(f)) for f in [t.first, *t.raw] if f))
    new = " ".join(sells(t, re.sub(words, between, q)).split())
    days = {n: d for f in [t.first, *t.raw] if f for n in t.rows for d in [dates.cell_date(t.base.get(n, n) if f == t.first else t.raw[f].get(n, ""), dates.today())] if d}
    if len(days) > len(t.rows) / 2:
        rest, spans, out, _, stop = dates.periods(new, list(days.values()), dates.today())
        if len(spans) == 2 and not out and not stop:
            return new + " รวม" if not t.scope(rest).stop else None
        if spans or stop:
            return None
    s = t.scope(new)
    if s.stop or s.left_out or len(s.each) < 2:
        return None
    for f in [x for x in t.raw if x not in t.calc]:
        some = {t.raw[f].get(n) for n in s.rows or ()}
        if len(some) == 2 and all(len({t.raw[f].get(n) for n in e}) == 1 for e in s.each):
            return f"{new} รวม แยกตาม{bare(f)}"
    return None


def reworded(t, q):
    """(the question in words the code knows, a line for the reader, whether two groups are compared)."""
    low, say = q.lower(), []
    if len(q) > 300:
        return q, say, False
    for asked, heading in NOUNS:  # ไม่รวมโอที leaves out a column, not rows
        m = re.search(rf"(?:ยัง)?ไม่(?:รวม|นับ|เอา|คิด)(?:ถึง|รวม)?\s*(?:ค่า)?\s*(?:{asked})", low)
        if m and headed(t, heading):
            new = f"{q[:m.start()]} {q[m.end():]}".strip()
            w = worth(t, new)
            if w.on and w.sums and not any(re.search(heading, x.lower()) or x in t.raw and re.search("รวม|สุทธิ|ทั้งหมด|total|net", x.lower()) for x in w.sums):
                q, low = new, new.lower()
                say.append(f"READ AS: '{m[0].strip()}' in the question as a column that is left out of the figure. Say so")
            break
    if re.search("สัดส่วน", low) and not headed(t, "สัดส่วน"):
        q = re.sub(r"(?:คิดเป็น|มี)?\s*สัดส่วน(?:เท่าไห?ร่?|เท่าใด)?", " " if "กี่" in q else " กี่ % ", q, count=1)
    two = compared(t, q)
    if two:
        return two, say, True
    if re.search("เดือนละ|เดือนหนึ่ง(?=ขาย|ได้)", low) and "เฉลี่ย" not in low and not headed(t, "เดือน"):
        q = sells(t, re.sub("เดือนละ|เดือนหนึ่ง", " แต่ละเดือน ", q, count=1)) + " รวม"
    m = re.search(r"(?:แยก|แบ่ง)(?!ตาม)([^\s]{2,25}?)(?:เป็น(?:เงิน|บาท))?\s*ตาม", q)
    new = m and q[:m.start()] + f"{m[1]} แยกตาม" + q[m.end():] + " รวม"
    if new and t.asked_by(new)[0]:
        q = new
    if re.search(r"เฉลี่ย.*ขาย.*(?:รายการ|แถว)ละ|(?:ยอดขาย|ขายได้|ขาย)เฉลี่ย(?:ต่อ|)\s*(?:รายการ|แถว)", low) and not headed(t, "เฉลี่ย|รายการละ|ต่อรายการ"):
        q = sells(t, re.sub(r"เฉลี่ย(?:แล้ว)?|(?:ต่อ)?\s*(?:รายการ|แถว)(?:ละ)?|(?<=\s)ละ", " ", q)) + " รวม"
    return q, say, False


LESS = [  # what is left: (in the question, the whole, what is taken off it)
    (r"งบ(?:ประมาณ)?\s*(?:คง)?เหลือ|เหลืองบ", "งบ|budget", "ใช้ไป|จ่ายไป|เบิกไป|เบิกจ่าย|ใช้จริง|ใช้แล้ว|spent|actual"),
    (r"(?:ยอด)?(?:หนี้)?\s*(?:คง)?ค้าง(?:ชำระ|จ่าย|อยู่|รับ)?|หนี้\s*(?:คง)?เหลือ", "ยอดหนี้|หนี้ทั้งหมด|หนี้รวม|^หนี้$|debt", "ชำระ|จ่ายแล้ว|จ่ายมาแล้ว|รับแล้ว|paid")]
PAYERS = "ห้อง|ผู้เช่า|ลูกค้า|ลูกบ้าน|บ้าน|แผง|ล็อก|สมาชิก|นักเรียน|ผู้เรียน|ชื่อ"


def stands_for(t, q):
    """A figure no column holds by its name, where the columns make it certain: (formula, the question without its words, a line for the reader), or None."""
    low, some = q.lower(), [f for f in t.calc if sum(f in v for v in t.num.values()) > len(t.num) / 2]
    if re.search(r"เฉลี่ย|สุด|แต่ละ|ไหน|กว่า|เกิน|ละกี่|ละเท่า", low) or not re.search(r"รวม|ทั้งหมด|ทั้งสิ้น|กี่|เท่าไ", low):
        return None
    given = lambda m, x: (x, f"{q[:m.start()]} {q[m.end():]} รวม", f"READ AS: '{m[0].strip()}' in the question as {x}. Say so")
    for asked, whole, off in LESS:
        m = re.search(asked, low)
        a, b = ([f for f in t.raw if re.search(x, f.lower())] for x in (whole, off))
        if m and not headed(t, asked) and len(a) == len(b) == 1 and a != b and a[0] in some and b[0] in some:
            return given(m, f"{a[0]} - {b[0]}")
    m = re.search(r"(?:จ่าย)?ค่าน้ำมัน|(?:จ่าย)?ค่าเติมน้ำมัน", low)
    rate, litres = [f for f in some if re.search("ราคา|บาท", f) and unit(f) == "l"], [f for f in some if not re.search("ราคา|บาท", f) and unit(f) == "l"]
    if m and not headed(t, "น้ำมัน|ค่า") and len(rate) == len(litres) == 1:
        return given(m, f"{litres[0]} * {rate[0]}")
    m = re.search("เก็บเงินได้|เก็บได้|เก็บเงิน", low)
    if m and len(some) > 1 and all(re.match("ค่า", f) and not PER.search(f) for f in some) and re.match(PAYERS, t.first or ""):
        return given(m, " + ".join(some))
    m = re.search(rf"(?:มี|ปลูก|ใช้)(?:ที่ดิน|พื้นที่|ที่)?\s*(?:ทั้งหมด|รวม)?\s*กี่\s*({ANY})(?![ก-ฮa-z])", low)
    hit = [f for f in some if m and re.fullmatch(rf"(?:จำนวน|พื้นที่|ขนาด)?\s*{re.escape(m[1])}", bare(f))]
    if len(hit) == 1 and unit(hit[0]) not in ("", "piece"):
        return given(m, hit[0])
    return None


def share(t, q, sums, rows, every):
    """ชาไทยคิดเป็นกี่เปอร์เซ็นต์: what the rows asked about are of all of them."""
    if not re.search(r"กี่\s*(?:เปอร์เซ็นต์|เปอร์เซนต์|%)|ร้อยละเท่า", q) or len(sums) != 1 or not rows or len(rows) == len(every):
        return []
    get, _ = t.value(sums[0])
    by, mine = units.kinds(t, sums[0], every), set(rows)
    if by:
        pairs = [(u, sum(get(n) or 0 for n in some if n in mine), sum(get(n) or 0 for n in some), any(n in mine for n in some)) for u, some in by.items()]
        return [f"of all {len(every)} rows: {units.named(sums[0], u)}: total {b:,.15g}; the rows asked about are {a / b * 100:.2f}% of it" for u, a, b, has in pairs if has and b > 0 and a >= 0]
    part, whole = (sum(get(n) or 0 for n in some) for some in (rows, every))
    return [f"of all {len(every)} rows: {sums[0]}: total {whole:,.15g}; the rows asked about are {part / whole * 100:.2f}% of it"] if whole > 0 and part >= 0 else []


def one(t, words):
    """The one column that says how many there are now, or None."""
    left = [f for f in t.calc if re.search(words, f.lower()) and not NOT_QTY.search(bare(f))]
    left = left or [f for f in t.calc if QTY.fullmatch(bare(f)) and not NOT_QTY.search(bare(f))]
    return left[0] if len(left) == 1 else None


def rows_of(t, q):
    """What a question for certain rows asks of the numbers: (formula, sign, column or number to compare with or None for the highest, the question without it)."""
    low = q.lower()
    for f in sorted(t.calc, key=len, reverse=True):
        m = re.search(rf"(?:เหลือ|อยู่|มี|ที่)*\s*(?:ต่ำกว่า|น้อยกว่า|ไม่ถึง)\s*{re.escape(bare(f))}", low)
        a = m and one(t, STOCK)
        if a and a != f and (unit(a) == unit(f) or "" in (unit(a), unit(f))):
            return a, "<", f, low[:m.start()] + " " + low[m.end():]
    m = re.search(r"(?:ของ|สินค้า)?(?:ที่)?หมด(?:เกลี้ยง|สต็?[อ๊็]?[กค]|แล้ว|คลัง)", low)
    if m and not headed(t, STOCK) and one(t, STOCK) and not re.search("ถ้า|หาก|กำไร|มูลค่า|บาท|วันหมด", low):
        return one(t, STOCK), "=", 0, low[:m.start()] + " " + low[m.end():]
    m = re.search(rf"\S{{0,8}}?หลาย\s*({ANY})(?:ที่)?สุด", low)
    u = m and next(v for v in MEASURE.values() if re.fullmatch(v, m[1], re.I))
    hit = [f for f in t.calc if counts_in(f, u)] if u else []
    return (hit[0], "most", None, low[:m.start()] + " " + low[m.end():]) if len(hit) == 1 else None


def rows_told(t, q):
    """The rows below the reorder point, sold out, or with the most days, all of them by name: lines, or None."""
    what = rows_of(t, q)
    if not what:
        return None
    a, sign, b, rest = what
    s = t.scope(re.sub(r"กี่\s*\S+|อะไร|บ้าง|ใคร|รายการ|อย่าง|สินค้า|ของ|ทำงาน|มา|มี|ที่|ไหน", " ", rest))
    if s.stop or s.left_out:
        return None
    pool = [n for n in t.rows if s.rows is None or n in s.rows]
    have = [n for n in pool if a in t.num[n] and (b not in t.calc or b in t.num[n])]
    if not have:
        return None
    if sign == "most":
        top = max(t.num[n][a] for n in have)
        hit, head = [n for n in have if t.num[n][a] == top], f"{a}, highest of {len(have)}: {top:,.15g}"
    else:
        hit = [n for n in have if (t.num[n][a] < t.num[n][b] if sign == "<" else t.num[n][a] == b)]
        head = f"{a} {sign} {b}"
    names = [f"{n} ({t.num[n][a]:,.15g} < {t.num[n][b]:,.15g})" if sign == "<" else str(n) for n in hit]
    more = f" and {len(names) - 150} more" if len(names) > 150 else ""
    return [f"worked out from {'all' if len(pool) == len(t.rows) else 'only the'} {len(pool)} rows{'' if s.rows is None else f' of {s.said!r}'}:", f"{head}: {len(hit)} rows" + (": " + "; ".join(names[:150]) + more if hit else "")] + t.unsaid([a] + ([b] if b in t.calc else []), pool)

