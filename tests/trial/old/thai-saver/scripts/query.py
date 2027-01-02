# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Conditions a question puts on the rows: a period, a range, a limit with its number in words. Turned into rows to keep, with plain rules."""
import re

import dates
from figures import NUM, norm
from words import IN_STOCK, PIECES

UNITS = {"ศูนย์": 0, "หนึ่ง": 1, "เอ็ด": 1, "สอง": 2, "ยี่": 2, "สาม": 3, "สี่": 4, "ห้า": 5, "หก": 6, "เจ็ด": 7, "แปด": 8, "เก้า": 9}
TENS = {"สิบ": 10, "ร้อย": 100, "พัน": 1000, "หมื่น": 10_000, "แสน": 100_000, "ล้าน": 1_000_000}
_big = "ร้อย|พัน(?!ธ)|หมื่น|แสน|ล้าน"
WORDS = rf"(?:(?:{'|'.join(UNITS)}|สิบ|{_big})(?:{'|'.join(UNITS)}|สิบ|{_big})*)"
N = rf"(?:\d[\d,]*(?:\.\d+)?\s*(?:{_big}|k(?![a-z]))?|{WORDS})"
U = r"(?:\s*(?P<{0}>บาท|฿|ชิ้น|อัน|ตัว|หน่วย|กล่อง|ขวด|ถุง|คู่|เส้น|ใบ|แผ่น|เล่ม|เครื่อง|ลูก|ต้น|แก้ว|จาน|baht|pcs))?"
SIGNS = [("<=", "ไม่เกิน(?:กว่า)?|ไม่มากกว่า|ไม่สูงกว่า|ไม่แพงกว่า|อย่างมาก|<=|≤|at most|up to|no more than"), (">=", "ไม่ต่ำกว่า|ไม่น้อยกว่า|ไม่ถูกกว่า|อย่างน้อย|ตั้งแต่|>=|≥|at least"),
         ("<", "น้อยกว่า|ต่ำกว่า|ถูกกว่า|ไม่ถึง|<|less than|under|below|cheaper than"), (">", "มากกว่า|สูงกว่า|แพงกว่า|เยอะกว่า|เกินกว่า|เกิน|>|more than|over|above")]
SIGN = "|".join(w for _, w in SIGNS)
AFTER = {"ขึ้นไป": ">=", "หรือมากกว่า": ">=", "เป็นต้นไป": ">=", "ลงมา": "<=", "ลงไป": "<=", "หรือน้อยกว่า": "<="}
NOT_COUNT = r"(?!\s*(?:อันดับ|วัน|เดือน|ปี|แถว|%|เปอร์เซ็นต์|เท่า|โหล|นาที|ชั่วโมง|ครั้ง|\d|[./]\d))"
LASTING = "วัน|คืน|ชั่วโมง|นาที|เดือน|ปี|ครั้ง"  # a count of these is a condition only where one field counts them
GLUE = r"(?:ที่|ซึ่ง|อยู่|มี|ใน|ช่วง|เป็น|ของ|ละ|รวม|ทั้งหมด|จำนวน|ต่อชิ้น|ต่อหน่วย|ประมาณ|แค่|คือ|is|are|of|\s|:)*$"


def number(text):
    """1,500 / 1.5 พัน / สองร้อยห้าสิบ / พัน as a number."""
    t = text.strip().lower().replace(",", "")
    m = re.fullmatch(rf"(\d+(?:\.\d+)?)\s*({_big}|k)?", t)
    if m:
        return float(m[1]) * (1000 if m[2] == "k" else TENS.get(m[2], 1))
    total = group = one = 0
    seen = False
    for w in re.findall("|".join([*UNITS, *TENS]), t):
        if w in UNITS:
            one, seen = UNITS[w], True
        elif w == "ล้าน":
            total, group, one, seen = (total + group + one or 1) * TENS[w], 0, 0, False
        else:
            group, one, seen = group + (one if seen else 1) * TENS[w], 0, False
    return float(total + group + one)


def show(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


bare = lambda f: re.sub(r"\s*\(.*?\)", "", f).strip().lower()


def field_for(t, q, at, sign, unit, before):
    """The number field a condition is about: named right before it, or meant by its words (แพงกว่า, เหลือ, บาท). None when it is not clear."""
    head = q[:at].lower()
    cost, sale, left, _ = t.money()
    prices = [f for f in t.numeric if re.search("ราคา|price", f.lower()) and not re.search("ทุน|cost", f.lower())]
    price = sale or (prices[0] if len(prices) == 1 else None)
    if re.search("แพง|ถูก|cheap", sign):
        return price
    names = sorted(t.numeric, key=lambda f: -len(bare(f)))
    for f in names:
        i = head.rfind(bare(f))
        if i >= 0 and re.fullmatch(GLUE, head[i + len(bare(f)):]):
            return f
    if unit:
        for f in names:
            if bare(f) == unit:
                return f
        if unit in lasting(t):
            return lasting(t)[unit]
    if before:
        return before
    near = re.search(r"(ราคา|ทุน|เหลือ|สต็?๊?[อ็]?[กค]|price|cost|stock)(?:ที่|ซึ่ง|อยู่|มี|ใน|ช่วง|เป็น|ของ|ละ|\s)*$", head)
    if near:
        return price if near[1] in ("ราคา", "price") else cost if near[1] in ("ทุน", "cost") else left
    if unit in ("บาท", "฿", "baht"):
        money = [f for f in t.numeric if re.search("ราคา|ยอด|เงิน|บาท|ค่า|price|amount|total", f.lower())]
        return price or (money[0] if len(money) == 1 else None)
    if unit:
        count = [f for f in t.numeric if re.search("จำนวน|qty|quantity|units", f.lower())]
        return left or (count[0] if len(count) == 1 else None)
    named = [f for f in names if bare(f) in head]
    named = [f for f in named if not any(f != g and bare(f) in bare(g) for g in named)]
    return named[0] if len(named) == 1 else None


def of_columns(t, q, known=()):
    """The question without the numbers that are a limit on a column: 10 in จำนวนมากกว่า 10 is a quantity, never the row called 10.

    known: what the slots hold. Only where one of them says จำนวน=12 is the 12 of จำนวนเป็น 12 such a limit too: without slots nobody works it out, and ราคา 12 may be the price of row 12."""
    slots = {norm(x) for x in known}
    for f in sorted((f for f in t.calc if f != t.first and bare(f)), key=len, reverse=True):
        for m in reversed(list(re.finditer(rf"{re.escape(bare(f))}(?:ที่|มี|อยู่|\s)*(?:(?P<s>{SIGN})\s*(?:หรือเท่ากับ)?|เป็น|เท่ากับ|=)?\s*(?P<n>{NUM})(?![\d.,/-]*\d)", q, re.I))):
            if m["s"] or {norm(f + m["n"]), norm(bare(f) + m["n"])} & slots:
                q = q[:m.start("n")] + " " + q[m.end("n"):]
    return q


def lasting(t):
    """{"วัน": "จำนวนวัน"}: the one field that counts days, months or times; ขายต่อเดือน is a rate and counts none."""
    out = {}
    for w in LASTING.split("|"):
        some = [f for f in t.numeric if w in f and not re.search(rf"(?:ต่อ|ราย|ละ|/)\s*{w}|{w}(?:ที่|เกิด|ละ)", f)]
        if len(some) == 1:
            out[w] = some[0]
    return out


def ranges(t, q, skip):
    """Every condition on a number: (rest of the question, [(field, sign, number)], conditions that no field fits)."""
    units = "|".join(sorted([re.escape(bare(f)) for f in t.numeric if len(bare(f)) > 1] + list(lasting(t)), key=len, reverse=True))
    not_count = NOT_COUNT
    for w in lasting(t):
        not_count = not_count.replace(f"|{w}", "")
    U_ = U.replace("(?P<{0}>", "(?P<{0}>" + (units + "|" if units else ""))
    lead = r"(?P<lead>ระหว่าง|ตั้งแต่|ช่วง|จาก|between|from)?\s*"
    both = rf"{lead}(?P<a>{N}){U_.format('u')}\s*(?P<j>ถึง|-|–|—|กับ|และ|to|and)\s*(?P<b>{N}){not_count}{U_.format('v')}"
    one = rf"(?P<s>{SIGN})\s*(?P<eq>หรือเท่ากับ|หรือเท่า)?\s*(?P<c>{N}){not_count}{U_.format('w')}(?P<up>\s*(?:ขึ้นไป|เป็นต้นไป))?"
    tail = rf"(?P<d>{N}){U_.format('x')}\s*(?P<t>{'|'.join(AFTER)})"
    out, cut, odd, before = [], [], [], None
    for m in re.finditer(f"(?:{both})|(?:{one})|(?:{tail})", q, flags=re.I):
        if any(a < m.end() and m.start() < b for a, b in skip):
            continue
        if re.search(r"[\dA-Za-z.,/]$", q[:m.start()]) and re.match(r"[\d]", m[0]):
            continue
        if re.match(r"\s*(?:ไหม|มั้ย|หรือ(?:ไม่|เปล่า|ยัง)|รึ(?:เปล่า|ยัง))", q[m.end():]) and re.search(r"(?:รวม|ทั้งหมด)[^\s\d]{0,12}\s*$", q[:m.start()]):
            continue  # is the total over a thousand? a question about the figure, not a limit on the rows
        linked = before if cut and re.fullmatch(r"\s*(?:แต่|และ|จน|หรือ|but|and)?\s*", q[cut[-1][1]:m.start()]) else None
        if m["a"]:
            if m["j"] in ("กับ", "และ", "and") and (m["lead"] or "").lower() not in ("ระหว่าง", "between"):
                continue
            unit = (m["v"] or m["u"] or "").lower()
            f = field_for(t, q, m.start(), "", unit, linked)
            x, y = number(m["a"]), number(m["b"])
            big = re.search(f"({_big}|k)$", m["b"].strip().lower())
            if big and re.fullmatch(r"[\d,.]+", m["a"].strip()) and not m["u"] and x < number(re.sub(f"(?:{_big}|k)$", "", m["b"].strip().lower()) or "1"):
                x *= TENS.get(big[1], 1000)  # 1-2 พัน
            sure = m["lead"] or unit or f and re.fullmatch(GLUE, q[:m.start()].lower().rsplit(bare(f), 1)[-1])
            if f is None and not sure:
                continue
            some = [(f, ">=", min(x, y)), (f, "<=", max(x, y))]
        elif m["s"]:
            sign = next(s for s, w in SIGNS if re.fullmatch(w, m["s"], flags=re.I))
            f = field_for(t, q, m.start(), m["s"], (m["w"] or "").lower(), linked)
            some = [(f, sign if not m["eq"] or "=" in sign else sign + "=", number(m["c"]))]
        else:
            f = field_for(t, q, m.start(), "", (m["x"] or "").lower(), linked)
            some = [(f, AFTER[m["t"]], number(m["d"]))]
        if f is None:
            odd.append(m[0].strip())
            continue
        a = m.start()
        i = q[:a].lower().rfind(bare(f))
        if i >= 0 and re.fullmatch(GLUE, q[i + len(bare(f)):a].lower()) and re.search("(?:ที่|ซึ่ง|ของ|สินค้า|รายการ|บิล|มี)\\s*$", q[:i]):  # ของที่ราคาขาย 100 ถึง 500: the field is there only for the condition
            a = i
        before = f
        out += some
        cut.append((a, m.end()))
    if not out and not odd and len(t.rows) > 3:  # ทัวร์ 4 วัน, where one field counts days: just that many
        for w, f in lasting(t).items():
            m = re.search(rf"(?<![\d.,/])(\d{{1,3}})\s*{w}(?!\s*(?:ที่|ก่อน|หลัง|แรก|สุดท้าย|นี้|ละ|\d|[ก-ฮ]\.|ผ่าน|ล่าสุด|แล้ว|ข้าง))", q)
            if m and re.search("ไหน|อะไร|บ้าง|กี่|รวม|เท่า", q) and not re.search(r"(?:ใน|ภายใน|ช่วง|อีก|รอบ|ล่วงหน้า|เฉลี่ย|ทุก|ก่อน|หลัง)\s*$", q[:m.start()]) and any(t.num[n].get(f) == float(m[1]) for n in t.rows):
                out, cut = [(f, ">=", float(m[1])), (f, "<=", float(m[1]))], [m.span()]
                break
    rest = q
    for a, b in reversed(cut):
        rest = rest[:a] + " " + rest[b:]
    return rest, out, odd, cut


TEST = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
EVERY = {"เดือน": lambda d: f"{dates.SHORT[d.month - 1]} {d.year + 543}", "ปี": lambda d: str(d.year + 543), "ไตรมาส": lambda d: f"ไตรมาส {(d.month + 2) // 3}/{d.year + 543}"}
BY = r"(?:แยก|แบ่ง|แต่ละ|ราย|ทุก)\s*(?:ตาม)?\s*(?:ราย|แต่ละ)?\s*({0})|({0})(?:ไหน|ใด|อะไร)"


def date_field(t, q, now):
    """The column of dates the question is about: {row: date}, its name, and why it can't be told."""
    some = {}
    cells = {f: v for f, v in t.raw.items() if f in t.why}
    if t.first:
        cells = {t.first: {n: t.base.get(n, n) for n in t.rows}, **cells}
    for f, v in cells.items():
        got = dates.column(v, now)
        if got:
            some[f] = got
    if len(some) > 1:
        k = norm(q)
        said = [f for f in some if norm(f) in k]
        if len(said) == 1:
            return some[said[0]], said[0], ""
        return None, "", "the file has more than one column of dates (" + ", ".join(some) + "). Ask which one, or ask again with its name"
    return (next(iter(some.values())), next(iter(some)), "") if some else (None, "", "")


def narrow(t, q, simple):
    """(question without its conditions, rows to keep or None for all, lines that say so, why it can't be told, fields used).

    simple: the text of the conditions that the table reader works out itself."""
    now, lines, keep, used, k = dates.today(), [], None, [], q.lower()
    names = {t.base.get(n, n).lower() for n in t.rows}
    days, column, why = None, "", ""
    if re.search(r"\d|วัน|วาน|เดือน|ปี|ไตรมาส|อาทิตย์|สัปดาห์|[ก-ฮ]\.|" + "|".join([*dates.LOOSE, *(x[:3] for x in dates.ENGLISH)]), k):
        days, column, why = date_field(t, q, now)
    words = {bare(f) for f in [t.first, *t.raw] if f and f != column} | {v.lower() for f, c in t.raw.items() if f != column for v in set(c.values())} | (names if column != t.first else set())
    words = sorted((w for w in words if len(w) > 1 and w not in ("วันที่", "เดือน", "วัน", "ปี") and re.search(r"เดือน|ปี|วัน|\d", w) and re.search(r"[^\W\d_]", w) and w in k), key=len, reverse=True)
    kept = []

    def hide(m):  # ขายเดือนนี้ is a heading, ปฏิทินปี 2569 a name: neither is a period
        kept.append(m[0])
        return chr(0xE200 + len(kept) - 1)
    back = lambda x: re.sub("[\ue200-\uefff]", lambda m: kept[ord(m[0]) - 0xE200], x)
    rest = re.sub("|".join(map(re.escape, words)), hide, q, flags=re.I) if words and len(q) < 3000 else q
    rest = re.sub(r"(?:ไม่เกิน|ภายใน)\s*(?=\d+\s*(?:วัน|สัปดาห์|อาทิตย์|เดือน|ปี)\s*(?:ที่|ที่)?(?:ผ่านมา|ล่าสุด|หลังสุด))", "", rest)  # within the last 30 days is the last 30 days
    if days:
        for word, of in EVERY.items():
            if word not in t.raw and re.search(BY.format(word), rest):
                t.raw[word], t.why[word] = {n: of(d) for n, d in days.items()}, "it holds words, not numbers"
        rest, spans, out, said, stop = dates.periods(rest, list(days.values()), now)
        if stop:
            return q, None, [], stop, []
        if spans:
            hit = {n for n, d in days.items() if any(a <= d <= b for a, b in spans)}
            keep = set(days) - hit if out else hit
            lo, hi, thai = dates.D.min, dates.D.max, dates.thai
            say = " or ".join(thai(a) if a == b else f"until {thai(b)}" if a == lo else f"from {thai(a)}" if b == hi else f"{thai(a)} to {thai(b)}" for a, b in spans)
            lines.append(f"{column} {'not ' if out else ''}{say} ('{back(said)}')")
            if not keep:
                return q, None, [], f"no row is dated {say} ('{back(said)}'); the dates in the file run from {thai(min(days.values()))} to {thai(max(days.values()))}", []
            if len(spans) > 1 and not out and "ช่วง" not in t.raw:  # two months: a figure for each, and for both
                each = {n: next(back(w) for w, (a, b) in zip(said.split(", "), spans) if a <= d <= b) for n, d in days.items() if n in keep}
                t.raw["ช่วง"], t.why["ช่วง"] = each, "it holds words, not numbers"
                rest += " แยกตามช่วง"
            if len(days) < len(t.rows):
                used.append(column)
    elif why and dates.atoms(rest, now):
        return q, None, [], why, []
    rest = back(rest)
    skip = [m.span() for w in words if w in names for m in re.finditer(re.escape(w), rest.lower())]
    known = [m.span() for w in simple for m in re.finditer(re.escape(w), rest.lower())]
    was = rest
    rest, some, odd, cut = ranges(t, rest, skip)
    if keep is None and cut and not odd and all(any(a <= y and x <= b for a, b in known) for x, y in cut) and len(cut) == len(known) == len(some) and (
            not re.search("รวม|เฉลี่ย|มูลค่า|กำไร|total|average", rest.lower()) or all(re.search(rf"(?:ที่|ซึ่ง|สินค้า|ของ|รายการ|เฉพาะ)\s*(?:มี\s*)?{re.escape(bare(f))}", rest.lower()) for f, _, _ in some)):
        rest, some = was, []  # the table reader works these out itself, and lists the rows
    if odd:
        return q, None, [], f"it is not clear which field '{', '.join(odd)}' is about", []
    for f in dict.fromkeys(f for f, _, _ in some):
        mine = [(s, x) for g, s, x in some if g == f]
        hit = {n for n in t.rows if f in t.num[n] and all(TEST[s](t.num[n][f], x) for s, x in mine)}
        keep = hit if keep is None else keep & hit
        used.append(f)
        lines.append(f"{f} " + " and ".join(f"{s} {show(x)}" for s, x in mine))
    return " ".join(rest.split()), keep, lines, "", used


EACH = {"วัน": lambda d: d, "สัปดาห์": lambda d: d.isocalendar()[:2], "อาทิตย์": lambda d: d.isocalendar()[:2], "เดือน": lambda d: (d.year, d.month), "ไตรมาส": lambda d: (d.year, (d.month - 1) // 3), "ปี": lambda d: d.year}
DAILY = {"day": "วัน", "daily": "วัน", "week": "สัปดาห์", "month": "เดือน", "monthly": "เดือน", "quarter": "ไตรมาส", "year": "ปี"}


def averages(t, q, lines, fmt):
    """'Average per day' is the total over the days, not the average of the rows: put both in the line, by name."""
    low = q.lower()
    if not re.search("เฉลี่ย|average|avg", low):
        return lines
    for f in sorted([t.first or "", *t.raw], key=len, reverse=True):  # a field called ขายต่อเดือน is no such question
        if re.search("ต่อ|ละ|per", f.lower()):
            low = low.replace(f.lower(), " ")
    m = re.search(rf"(?:ต่อ|\bper\s*)\s*({'|'.join(EACH)}|{'|'.join(DAILY)})|({'|'.join(EACH)})\s*ละ|\b(daily|monthly)\b", low)
    over, name = {}, ""
    if m:
        name = m[1] or m[2] or m[3]
        name = DAILY.get(name, name)
        days, f, why = date_field(t, q, dates.today())
        if days:
            over = {n: EACH[name](d) for n, d in days.items()}
    else:
        bare = lambda f: re.escape(f.split("(")[0].strip().lower())
        said = [f for f in t.raw if bare(f) and re.search(r"(?:ต่อ|\bper)\s*" + bare(f), low)]
        if len(said) != 1:
            return lines
        name = said[0]
        if name not in t.calc:
            over = {n: v for n, v in t.raw[name].items() if v}
    out, scope = [], (t.asked[1] or t.scope(q)).rows
    for l in lines:
        x = re.match(r"(.+): count ([\d,]+), total (-?[\d,.]+), average (-?[\d,.]+)", l)
        if not x and "|average " in l and name not in l.split("|average ")[0]:  # a table of groups
            l = l.replace("|average ", "|average per row ")
            out.append(f"NOT APPLIED: 'per {name}' in the question. The averages below are per row; for one per {name} ask for one group at a time. Tell the user")
        if not x or x[1] == name:
            out.append(l)
            continue
        rest = l[x.end():]
        l = f"{x[1]}: count {x[2]}, total {x[3]}, average per row {x[4]}"
        for pool in ([scope] if scope is not None else []) + [t.rows]:
            total, some = float(x[3].replace(",", "")), set(pool)
            if x[2] != f"{sum(x[1] in t.num[n] for n in some):,}" and x[1] in t.calc:
                continue
            if name in t.calc:
                size = sum(t.num[n].get(name, 0) for n in some)
                how = f"the total of {name}, {fmt(size)}"
            else:
                size = len({over[n] for n in some if n in over})
                how = f"the {fmt(size)} different {name} that have rows"
            if size:
                l += f"; average per {name} (total / {how}) = {fmt(round(total / size, 2))}"
                gone = sum(n not in over for n in some) if over else 0
                l += f"; {gone} rows have no {name}: tell the user" if gone else ""
                break
        else:
            size = 0
        if not size:
            l += f"\nNOT APPLIED: 'per {name}' in the question, because the file does not tell the {name} of these rows. The average here is per row, not per {name}. Tell the user"
        out.append(l + rest)
    return out


PIECE = "|".join(sorted(map(re.escape, PIECES), key=len, reverse=True))
LEFT, SOLD = IN_STOCK, r"ขาย|sold|sale"
MOVES = {r"รับเข้า|รับมา|ซื้อเข้า|ซื้อมา|ผลิต": r"รับ|ซื้อ|เข้า|ผลิต|received|bought", r"เบิก|จ่ายออก|แถม|เสีย|คืนของ|ส่งคืน": r"เบิก|ออก|แถม|เสีย|คืน|used|returned"}
COUNTS = rf"จำนวน|ปริมาณ|qty|quantity|units?\b|pcs|pieces|{LEFT}|ขายต่อ|ขายได้|ขายไป|sold|รับเข้า|เบิก|แถม|(?:{PIECE})(?:\s|$|ที่|\()"
MONEY = r"ราคา|บาท|ทุน|เงิน|มูลค่า|price|cost|amount|฿|baht|จุดสั่ง|จุดเติม|ขั้นต่ำ|reorder|minimum"


def counted(t, q):
    """'How many glasses' when no field is called glass: the question with the field that counts, what to say of it, and why none can be told."""
    low = q.lower()
    m = re.search(rf"กี่\s*({PIECE})|จำนวน\s*({PIECE})(?=\s|รวม|ทั้งหมด|ที่|เท่า|ขาย|$)", low)
    if not m:
        return q, "", ""
    unit = m[1] or m[2]
    named = [f for f in t.raw if f.split("(")[0].strip().lower() in low]
    if any(unit in f.lower() for f in named) or m[2] and any(unit in str(n).lower() for n in t.rows):
        return q, "", ""
    if re.search(r"(?<!ทั้ง)หมด(?:สต|แล้ว|\s*(?:มี)?\s*กี่)|ของหมด|สินค้าหมด|ใกล้หมด|ต้องสั่ง|ต้องเติม", low):
        return q, "", ""
    verb = re.search(rf"ขาย|เหลือ|สต[อ๊็]|ซื้อ|สั่ง|รวม|ทั้งหมด|เฉลี่ย|ออกไป|{'|'.join(MOVES)}", low)
    if re.search(r"ไม่เกิน|เกิน|ไม่ถึง|กว่า|ขึ้นไป|[<>≤≥]", low) and re.search(r"มี(?:อยู่|ทั้งหมด)?\s*$", low[:m.start()]) or unit in ("ตัว", "อย่าง", "ชิ้น", "อัน") and not verb:
        return q, "", ""  # how many kinds of goods: rows
    said = [f for f in named if f in t.calc and not re.search(MONEY, f.lower())]
    q = q[:m.start()] + " " + q[m.end():]
    if said:
        return q + " รวม", "", ""
    some = [f for f in t.raw if re.search(COUNTS, f.lower()) and not re.search(MONEY, f.lower()) and (f in t.calc or "units" in t.why.get(f, ""))]
    stock = [f for f in some if re.search(LEFT, f.lower())]
    move = next((w for v, w in MOVES.items() if re.search(v, low)), "")
    if re.search("เหลือ|สต[อ๊็]", low):
        some = stock
    elif move:
        some = [f for f in some if re.search(move, f.lower())] or [f for f in some if f not in stock]
    elif "ขาย" in low:
        some = [f for f in some if re.search(SOLD, f.lower())] or [f for f in some if f not in stock and not re.search("|".join(MOVES.values()), f.lower())]
    if not some:
        return q, "", f"no field of the file tells how many {unit}; its fields are {', '.join(t.fields)}"
    t.counts = some
    q = re.sub(r"ขาย(?:ได้|ไป|ออก)?", " ", q) + " " + " ".join(some) + " รวม"
    one = ", ".join(repr(f) for f in some[:4])
    return q, f"READ AS: '{m[0].strip()}' in the question as the field {one}. Say so" if len(some) == 1 else f"READ AS: '{m[0].strip()}' in the question: more than one field could be it, {one}. Give each by its name", ""
