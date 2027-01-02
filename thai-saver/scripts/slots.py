# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What the calling AI understood of a question about a table, sent along with it in the asker's own words:

    ตัดที่ยกเลิกออก หมูปิ้งขายได้กี่ไม้ // ขอ=จำนวน เฉพาะ=หมูปิ้ง ไม่นับ=ยกเลิก แยก=เดือน เทียบ=ตรัง,ชลบุรี

Every word is matched with the headings and values of the file, and only what fits one of them for certain is used. A word that does not fit is told with the
nearest ones, nothing is guessed, and what the question says beside its slots is told too. Without slots nothing here is used."""
import copy, difflib, re, statistics

import dates, guard, links, query, units, worth
from collections import Counter
from figures import DIGITS, few, fmt, norm, quiet
from lookup import unused_line
from heard import MADE, cells, headings, left_away, listen, sorts, tidy, values_said
from marks import DASH
from reader import FILES
from table import KINDS, Table, difference
from words import EARNED, MONTHS
from worth import STOCK, counts, counts_in, money, pieces, rate_of

NAMES = {"ขอ": "ขอ|want|ask", "เฉพาะ": "เฉพาะ|only|filter", "ไม่นับ": "ไม่นับ|ไม่รวม|not|exclude|without", "แยก": "แยก|group|by", "เทียบ": "เทียบ|compare"}
SLOT = re.compile(r"(?:^|(?<=[\s,;|/\]\"'”]))(?:" + "|".join(f"(?P<s{i}>{w})" for i, w in enumerate(NAMES.values())) + r")\s*(?:=(?!=)|[:：])\s*", re.I)
FILE = re.compile(r"\S+(?:" + "|".join(map(re.escape, FILES)) + r")(?=$|[\s,;\"'”])", re.I)
NOTHING = {"", "-", "–", "ไม่มี", "ไม่ระบุ", "none", "n/a", "null"}
JOIN = r"\s*(?:,(?!\d{3}(?!\d))|;|\||、|\n)\s*"
AND = r"\s*(?:และ|กับ|หรือ|รวมถึง|\+|&|/|\band\b|\bor\b|\bvs\.?(?=\s))\s*"
LEAD = r"^(?:(?:รายการ|บิล|แถว|ของ|สินค้า|ที่|ซึ่ง|เป็น|อยู่|ใน|เฉพาะ|rows?|the)\s*)+"
MOST, LEAST = r"(?:ที่)?(?:ขายดี|มาก|สูง|เยอะ|แพง|นาน)\s*(?:ที่)?\s*สุด|\bmax(?:imum)?\b|highest|\bmost\b", r"(?:ที่)?(?:น้อย|ต่ำ|ถูก)\s*(?:ที่)?\s*สุด|\bmin(?:imum)?\b|lowest|\bleast\b"
LIST = r"(?:ราย)?ชื่อ|รายการ(?:ไหน|อะไร)?(?:บ้าง)?|อะไรบ้าง|ตัวไหน(?:บ้าง)?|names?|list|which"
LEFT = r"(?:จำนวน)?(?:ที่|คง)*เหลือ(?:อยู่)?|(?:จำนวน)?สต[๊็]*อ?[กค]|stock|left"
MEAN, SHARE = r"(?:ค่า|โดย)?เฉลี่ย(?:ต่อ(?:บิล|รายการ|แถว|ครั้ง))?|average|\bavg\b|\bmean\b", r"(?:คิดเป็น)?(?:สัดส่วน|(?:กี่)?เปอร์เซ็น(?:ต์|ต)?|ร้อยละ|(?:กี่\s*)?%|share|percent(?:age)?)(?:\s*ของ)?"
MIDDLE = r"(?:ค่า)?มัธยฐาน|\bmedian\b"
DIFFERENT = r"(?:ที่|แบบ|โดย)?\s*ไม่\s*(?:นับ)?\s*(?:ตัว|คน|ราย)?ซ้ำ(?:\s*กัน)?|\b(?:unique|distinct|different)\b"  # every one counted once
ROWS = r"(?:มี)?(?:กี่|จำนวน|นับ)\s*(?:จำนวน)?\s*(รายการ|บิล|แถว|ใบเสร็จ|ออเดอร์|ครั้ง|คน|ราย|อย่าง|โครงการ|เรื่อง|แห่ง|ที่|ชนิด|ประเภท|รุ่น|งาน|ร้าน|สาขา)|count|rows?|number of rows|นับ"
VALUE, SALES, BAHT = "มูลค่า|value|worth", r"ยอดขาย|รายได้|sales|revenue|ขายได้", r"เงิน|ราคารวม|ยอดเงิน|จำนวนเงิน|บาท|กี่บาท|ยอด|ยอดรวม|amount|money|baht"
QUANTITY = r"จำนวน|ปริมาณ|จำนวนชิ้น|จำนวนที่ขาย(?:ได้)?|qty|quantity|units?|pieces"
PERIOD = r"(?:ราย|ตาม|แต่ละ|ทุก|ต่อ)*\s*(วัน|สัปดาห์|เดือน|ไตรมาส|ปี)(?:ที่)?"
IN_MONEY = r"กี่บาท|เท่าไห?ร่?บาท|" + EARNED + r"|\bbaht\b|revenue|sales"
MONEY = re.compile(worth.MONEY.pattern + "|งบ|จ่าย|กำไร|ค่า|ยอดขาย|ยอดเงิน|รายได้|sales|revenue|total", re.I)


SHOWN = 3  # the highest or lowest rows, whole


class Unclear(ValueError):
    """A slot that can't be matched for certain; the text goes to the AI."""


def cut(words):
    """(the words without the slots, {slot: what it says}), or None when there are none."""
    if any(w in ("table", "get", "top", "where", "sum", "big") for w in words[:3]):
        return None
    text = " ".join(words)
    found = list(SLOT.finditer(text))
    if not found:
        return None
    left, given = [text[:found[0].start()]], {}
    for m, after in zip(found, [x.start() for x in found[1:]] + [len(text)]):
        name = list(NAMES)[int(next(k for k, v in m.groupdict().items() if v)[1:])]
        value, _, more = text[m.end():after].partition("//")
        left += [more, *FILE.findall(value)]  # a file name or the question may stand behind the slots
        value = FILE.sub(" ", value).translate(DIGITS)
        value = re.sub(r"[\[\]{}\"“”'‘’]", "", value).strip(" \t\n,;|")
        value = re.sub(r"(?<=\S)\s+[-.•]+$", "", value)
        if value:
            given.setdefault(name, []).append(value)
    question = re.sub(r"(?:^|\s)//(?=\s|$)", " ", " ".join(left))
    return question.split(), given


def heading(t, word):
    """The one heading that is called this, or None."""
    k = norm(word)
    if not k:  # #, %
        return next((f for f in headings(t) if f.strip() == word.strip()), None)
    for test in (lambda f: norm(f) == k, lambda f: norm(tidy(f)) == k):
        hit = [f for f in headings(t) if k and test(f)]
        if hit:
            return hit[0] if len(hit) == 1 else None
    return None


def near(word, known):
    known, k = list(dict.fromkeys(known)), norm(word)
    some = [w for w in known if len(k) > 1 and (k in norm(w) or len(norm(w)) > 1 and norm(w) in k)]
    return list(dict.fromkeys(some + difflib.get_close_matches(word, known, 4, 0.5)))[:6]


def lost(t, slot, word, why=""):
    """The refusal for a word the file does not have, with the nearest words it does have."""
    values = {v: f for f in headings(t) if f in t.why or f == t.first for v in cells(t, f).values() if len(v) < 60}
    if slot in ("ขอ", "แยก"):
        say = "Headings: " + ", ".join(headings(t))
        some = near(word, headings(t))
    else:
        some = [f"{w} ({values[w]})" if w in values else f"{w} (a heading)" for w in near(word, [*values, *headings(t)])]
        kinds = [(f, list(dict.fromkeys(cells(t, f).values()))) for f in dict.fromkeys(values.values())]
        say = "; ".join(f"{f}: {few(v, 12)}" for f, v in kinds if len(v) <= 40 and len(v) < len(t.rows)) or "Headings: " + ", ".join(headings(t))
    return Unclear(f"{slot}='{word}' {why or 'is not in the file'}. " + (f"Nearest: {', '.join(some)}. " if some else "") + say)


class Part:
    """Some rows, and how they were chosen: key is the column, or the kind of condition; parts with one key are joined, others have to fit together."""
    def __init__(self, rows, say, key, values=(), spans=(), limits=()):
        self.rows, self.say, self.key, self.values, self.spans, self.limits = set(rows), say, key, list(dict.fromkeys(values)), list(spans), list(limits)
        self.doubt = ""


def month(text):
    """1 to 12 for a cell or a word that is a month and nothing more: ม.ค., มกรา, เดือนมกราคม, January."""
    m = re.fullmatch(rf"(?:เดือน)?\s*({dates.MONTH}|{MONTHS})", text.strip(), re.I)
    k = m and m[1].lower()
    return next((i + 1 for i, w in enumerate(dates.FULL) if len(k) > 3 and w.startswith(k)), None) or dates.month_of(k) if m else None


def one_value(t, slot, word, f=None):
    """The rows with this value, in the column f or in the only one that has it; None when no cell says it."""
    k = norm(word)
    if not k:
        return None
    of = {g: {n for n, v in cells(t, g).items() if norm(v) == k} for g in ([f] if f else headings(t))}
    of = {g: rows for g, rows in of.items() if rows}
    if len(of) > 1 and any(g in t.why or g == t.first for g in of):  # a name before a bare number that happens to be the same
        of = {g: rows for g, rows in of.items() if g in t.why or g == t.first}
    if not of and month(word):  # ม.ค. where the file writes มกราคม
        of = {g: rows for g in ([f] if f else headings(t)) for rows in [{n for n, v in cells(t, g).items() if month(v) == month(word)}] if rows}
    if not of:  # สบู่ of สบู่ 1, สบู่ 2: the names that begin with it as a whole word
        begins = lambda v: re.match(re.escape(" ".join(word.lower().split())) + r"(?=[\s\d(/,-])", " ".join(v.lower().split()))
        of = {g: rows for g in ([f] if f else headings(t)) if g in t.why or g == t.first for rows in [{n for n, v in cells(t, g).items() if begins(v)}] if rows}
        if len(of) == 1:
            g, rows = next(iter(of.items()))
            said = cells(t, g)
            names = list(dict.fromkeys(said[n] for n in t.rows if n in rows))
            return Part(rows, f"{g} beginning with '{word}' ({few(names, 6)})", g, names)
    if len(of) > 1:
        raise Unclear(f"{slot}='{word}' is in more than one column: " + ", ".join(f"{g} ({len(r)} rows)" for g, r in of.items()) + f". Ask again with the heading, such as {slot}={next(iter(of))}={word}")
    if not of:
        return None
    g, rows = next(iter(of.items()))
    v = cells(t, g)
    names = list(dict.fromkeys(v[n] for n in t.rows if n in rows))
    others = list(dict.fromkeys(x for x in v.values() if g in t.why and norm(x).startswith(k) and norm(x) != k and len(x) < 60)) if month(word) is None else []
    return Part(rows, f"{g} = {names[0]}" + (f" (not {few(others, 5)})" if others else ""), g, names)


def inside(t, slot, word, f=None):
    """The rows whose name or value holds this word: วีออส of ผ้าเบรกวีออสของแท้. None when no value does; refused when values of several columns do."""
    k = norm(word)
    if len(k) < 2 or not re.search(r"[^\W\d]", k):
        return None
    edge = [x if re.search(y, k) else "" for x, y in ((r"(?<![a-z])", r"^[a-z]"), (r"(?![a-z])", r"[a-z]$"))]  # not the ice of rice
    spot = re.compile(edge[0] + r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, k)) + edge[1] + r"(?![ะ-ฺ็-๎])")
    of = {}
    for g in [f] if f else headings(t):
        if (g in t.why or g == t.first) and t.why.get(g) != MADE and not dates.column(cells(t, g), dates.today()):
            hit = {v: m.start() for v in set(cells(t, g).values()) if v for m in [spot.search(v.lower())] if m}
            if hit:
                of[g] = hit
    if len(of) > 1:
        raise Unclear(f"{slot}='{word}' is a part of the values of more than one column: " + ", ".join(f"{g} ({few(v, 3)})" for g, v in of.items()) + f". Ask again with the heading, such as {slot}={next(iter(of))}={word}")
    if not of:
        return None
    g, hit = next(iter(of.items()))
    rows = {n for n, v in cells(t, g).items() if v in hit}
    said = cells(t, g)
    names = list(dict.fromkeys(said[n] for n in t.rows if n in rows))
    first = [v for v in names if hit[v] == 0 or not re.match(r"[\w\u0E00-\u0E7F]", v[hit[v] - 1])]
    p = Part(rows, f"{g} with '{word}' in it ({len(names):,} name{'s' * (len(names) > 1)}: {few(names, 4)})", g, [word, *names])
    if first and len(first) < len(names):  # น้ำมันเครื่อง, and ไส้กรองน้ำมัน
        p.doubt = f"CHECK: '{word}' begins some names ({few(first, 3)}) and stands inside others ({few([v for v in names if v not in first], 3)}). All of them were taken. Tell the user, or ask again with the full names"
    return p


def limit(t, slot, word):
    """The rows a comparison leaves: ราคา > 100, จำนวนลัง < จุดสั่งซื้อ, จำนวนเกิน 15."""
    if re.search(r"[<>≤≥]|[!=]=", word):
        try:
            get, used = t.value(re.sub(r"(?<![<>!=])=(?!=)", "==", word) if not re.search("[<>≤≥!=]=", word) else word)
        except (ValueError, SyntaxError) as e:
            raise Unclear(f"{slot}='{word}': {e}")
        return Part([n for n in t.rows if get(n)], " ".join(word.split()), "limit " + " ".join(word.split()), limits=re.findall(r"\d[\d,.]*", word)), used
    seen = copy.copy(t)
    seen.numeric = t.numeric + [f for f in t.places() if f not in t.numeric]
    rest, some, odd, _ = query.ranges(seen, word, [])
    if odd:
        raise Unclear(f"{slot}='{word}': it is not clear which column the number is about. Write it with a heading, such as {(t.numeric or ['heading'])[0]} > 10")
    if some and norm(rest) in {"", *(norm(tidy(f)) for f, _, _ in some)}:
        rows = [n for n in t.rows if all(f in t.num[n] and query.TEST[s](t.num[n][f], x) for f, s, x in some)]
        say = " and ".join(f"{f} {s} {query.show(x)}" for f, s, x in some)
        return Part(rows, say, "limit " + say, limits=[x for _, _, x in some]), [f for f, _, _ in some]
    return None, []


def period(t, slot, word):
    """The rows of a time: มีนาคม, ปี 2569, 1-15 ม.ค.; None when the word names none."""
    now = dates.today()
    if not dates.atoms(word, now):
        return None
    days, column, why = query.date_field(t, word, now)
    if not days:
        raise Unclear(f"{slot}='{word}': {why or 'the file has no column of dates'}")
    rest, spans, out, _, stop = dates.periods(word, list(days.values()), now)
    if stop:
        raise Unclear(f"{slot}='{word}': {stop}")
    if out or len(spans) != 1 or norm(re.sub(re.escape(column.lower()) + "|เดือน|วันที่|ช่วง|ปี", "", rest.lower())):
        return None
    say = " or ".join(dates.thai(a) if a == b else f"until {dates.thai(b)}" if a == dates.D.min else f"from {dates.thai(a)}" if b == dates.D.max else f"{dates.thai(a)} to {dates.thai(b)}" for a, b in spans)
    return Part([n for n, d in days.items() if any(a <= d <= b for a, b in spans)], f"{column} {say}", column, spans=spans)


def part(t, slot, word):
    """The rows one word of a slot means, or None."""
    word = " ".join(word.split())
    m = re.fullmatch(r"(.*?)\s*(?:!=|≠|<>|(?:ที่)?ไม่(?:ใช่|เท่ากับ|เอา|รวม|นับ)|ยกเว้น|\bnot\b)\s*(.+)", word, re.I) if slot == "เฉพาะ" and not one_value(t, slot, word) else None
    if m and (not m[1] or heading(t, m[1])):  # the others are what is kept
        hit = part(t, slot, f"{m[1]}={m[2]}" if m[1] else m[2])
        return hit and Part(set(t.rows) - hit.rows, f"not {hit.say}", f"not {hit.say}")
    hit = one_value(t, slot, word)
    if hit:
        return hit
    bare = re.sub(LEAD, "", word)
    hit = bare and bare != word and one_value(t, slot, bare)
    if hit:
        return hit
    m = re.match(r"([^<>=!≤≥]+?)\s*(?:==?|:)\s*([^<>=]+)$", word)
    if m and heading(t, m[1]):
        f, v = heading(t, m[1]), m[2].strip()
        hit = one_value(t, slot, v, f)
        if not hit and f in t.calc and re.fullmatch(r"-?[\d,.]+", v):
            x = float(v.replace(",", ""))
            hit = Part([n for n in t.rows if t.num[n].get(f) == x], f"{f} = {v}", f, [v], limits=[x])
        hit = hit or period(t, slot, v) or inside(t, slot, v, f)
        if not hit:
            raise Unclear(f"{slot}='{word}': the column {f} has no '{v}'. It holds: {few(dict.fromkeys(cells(t, f).values()), 20)}")
        return hit
    hit, _ = limit(t, slot, word)
    if hit:
        return hit
    hit = period(t, slot, word)
    if hit:
        return hit
    for f in sorted(headings(t), key=len, reverse=True):  # ฝ่ายช่าง: the heading, then the value
        k = tidy(f).lower()
        if len(k) > 1 and word.lower().startswith(k) and len(word) > len(k):
            rest = word[len(k):].strip(" :=")
            hit = one_value(t, slot, rest, f) or one_value(t, slot, rest)  # ห้องว่าง: the value stands in another column
            if hit:
                return hit
    hit = inside(t, slot, word)
    return hit or (part(t, slot, bare) if bare and bare != word else None)


def split(t, slot, text, of):
    """[(word, what it means)] for a slot that may hold several: as a whole first, then at the commas, at the words for and, and at spaces."""
    text, why = text.strip(), None

    def try_(w):
        nonlocal why
        try:
            return of(t, slot, w)
        except Unclear as e:
            why = why or e
    whole = try_(text)
    if whole:
        return [(text, whole)]
    for cutter in (JOIN, AND):
        words = [w for w in re.split(cutter, text) if w.strip()]
        if len(words) > 1:
            return [x for w in words for x in split(t, slot, w, of)]
    words = text.split()
    for i in range(len(words) - 1, 0, -1):  # หมูปิ้ง เดือน ม.ค.
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if re.search(r"[^\W\d]", a) and re.search(r"[^\W\d]", b) and (one := try_(a)):
            return [(a, one)] + split(t, slot, b, of)
    raise why or lost(t, slot, text)


# ---------------------------------------------------------------- what is asked for

class Want:
    """formulas: what is added up; how: total, most, least, share or rows; mean: is the average asked for; middle: is the median; each: a column whose different values are counted; says: lines for the reader."""
    def __init__(self, formulas, how, says=(), mean=False, each=None):
        self.formulas, self.how, self.says, self.mean, self.each, self.middle = list(dict.fromkeys(formulas)), how, list(says), mean, each, False


def valued(t, words):
    """The formulas for money that a question in these words is answered with, and why there is none."""
    says = []
    for w in words:
        t.valued = None, None
        x = t.worth(w)
        t.valued = None, None
        if x.on and x.sums:
            return list(x.sums), []
        says += [s for s in x.says if isinstance(s, str) and "names no column" not in s]
    return [], says[:1]


COUNTED = re.compile(STOCK + r"|ขั้นต่ำ|จุดสั่ง|จุดเติม|รับ|เบิก|ขาย|ซื้อ|สั่ง|ใช้ไป|reorder|minimum|sold|received", re.I)


def how_many(t, q):
    """(the one column that says how many, or None; the columns that may). A price is never one of them."""
    f = counts(t)
    if f:
        return f, [f]
    some = [f for f in t.numeric if not MONEY.search(f) and (COUNTED.search(f) or worth.QTY.fullmatch(tidy(f)))]
    said = [f for f in some if norm(tidy(f)) in norm(q)] or [f for f in some if re.search(STOCK, f.lower())] * bool(re.search(STOCK, q.lower()))
    best = said if len(said) == 1 else some
    return (best[0] if len(best) == 1 else None), some


def measure(t, base, q=""):
    """(formulas, lines, why not) for what a figure is of: a heading, a formula, or an everyday word for money or quantity. No formulas when it is not certain."""
    f = heading(t, base)
    if f in t.places():
        return [], [], t.only_order(f)
    if f:
        if f in t.why:
            return [], [], f"{f} can't be used because {t.why[f]}"
        rate = rate_of(f) and f not in money(t)
        return [f], [f"CHECK: '{f}' is what one costs or takes, so its total is no total of money or time. Use it only for an average, the most or the least"] if rate else [], ""
    if re.search(r"[-+*/×÷−]", base):
        try:
            _, used = t.value(base)
            return [" ".join(base.split())], [], ""
        except (ValueError, SyntaxError) as e:
            return [], [], str(e)
    word = lambda pattern: re.fullmatch(rf"(?:{pattern})(?:รวม|ทั้งหมด|สุทธิ)?", base, re.I)
    of_price = re.fullmatch(r"(?:มูลค่า|value)\s*(?:รวม)?\s*(?:ตาม)?\s*(?:ราคา)?\s*(ขาย|ทุน)(?:รวม|ทั้งหมด)?", base, re.I)
    if of_price:
        sums, says = valued(t, [f"มูลค่า{of_price[1]}รวม"])
        return sums, [], " ".join(says)
    if word(VALUE):
        sums, says = valued(t, ["มูลค่ารวม"])
        return sums, [], " ".join(says)
    if word(SALES) or word(BAHT):
        plain = [f for f in t.numeric if re.search(r"ยอดขาย|ยอดเงิน|จำนวนเงิน|ยอดรวม|รวมเงิน|ราคารวม|มูลค่ารวม|amount|total|sales|revenue", f, re.I)]
        if len(plain) == 1:
            return plain, [], ""
        stock = any(re.search(STOCK, f.lower()) for f in t.calc) or not any(re.search("ขาย|sold|sale|วันที่|date", f.lower()) for f in headings(t))
        sums, says = valued(t, (["ยอดขายรวม"] if word(SALES) else ["มูลค่ารวม", "ยอดขายรวม"] if stock else ["ยอดขายรวม", "มูลค่ารวม"]))
        columns = [f for f in t.numeric if MONEY.search(f)]
        if not sums and len(columns) == 1 and not rate_of(columns[0]) and columns[0] not in money(t):
            others = [f for f in t.numeric if f not in columns and f != t.first and not re.search(KINDS, f.lower())]
            if others and re.search(r"ราคา|ทุน|price|cost", columns[0], re.I) and not re.search("รวม|total", columns[0], re.I):  # the price of one: how many is not certain
                return [], [], f"{columns[0]} may be the price of one, and it is not certain that {' or '.join(others)} says how many. Write the formula, such as ขอ={columns[0]} * {others[0]}"
            return columns, [], ""
        return sums, [], " ".join(says) or ("the file has more than one column of money: " + ", ".join(columns) if len(columns) > 1 else "")
    if word(LEFT):
        some = [f for f in t.calc if re.search(STOCK, f.lower()) and not MONEY.search(f)]
        return (some, [], "") if len(some) == 1 else ([], [], "more than one column of what is left: " + ", ".join(some) if some else "no column says what is left")
    m = re.match(r"กี่\s*(\S+)$|จำนวน\s*(\S+)$", base)
    if m or word(QUANTITY):
        unit = m and (m[1] or m[2]) or "ชิ้น"
        name = lambda g: re.sub("^ชื่อ|ที่$", "", tidy(g))
        who = next((name(g) for g in headings(t) if g not in t.calc and len(name(g)) > 1 and unit.startswith(name(g)) and not re.match("สินค้า|รายการ|เมนู|ของ|ชนิด|ประเภท", name(g))), None) if m else None
        if who:  # จำนวนวันที่มีการขาย counts days, and no column of quantities holds that
            return [], [], f"it asks how many {who} there are, not for a quantity. Ask again with ขอ=จำนวน{who}ที่ไม่ซ้ำ for the different ones, or ขอ=กี่รายการ for the rows"
        formula, why = pieces(t, f"มีของรวมกี่{unit}")
        if formula or why:
            return [formula] if formula else [], [], why or ""
        some = [f for f in t.numeric if counts_in(f, re.escape(unit)) and not MONEY.search(f)]
        if len(some) == 1:
            return some, [], ""
        f, may = how_many(t, q)
        return ([f], [], "") if f else ([], [], "more than one column says how many: " + ", ".join(may) if may else "no column says how many")
    # ค่าแรง, ค่าโอที, กำไร: another word for a heading, and a rate times what it goes with
    sums, says = valued(t, [f"{base}รวมเท่าไร", f"{base}รวม"])
    k = norm(base)
    used = [f for x in sums for f in t.value(x)[1]]
    rest = k  # every word of it has to be a heading or a filler: จำนวนของหมูปิ้ง is not the sum of จำนวน
    for f in sorted(used, key=len, reverse=True):
        rest = rest.replace(norm(tidy(f)), "")
    if sums and (any(len(k) > 2 and (k in norm(f) or norm(tidy(f)) in k and re.fullmatch("(?:ของ|ที่|ได้|ไป|ขาย|มี|ยอด|ค่า|รวม|จำนวน|เงิน)*", rest)) for f in used) or re.search("กำไร|profit|ต้นทุน|ทุน|cost", base) and len(used) > 1):
        return sums, [], ""
    inside = [f for f in t.numeric if len(k) > 2 and k in norm(tidy(f))]
    if len(inside) == 1 and not rate_of(inside[0]):
        return inside, [], ""
    return [], [], "" if not inside else "may be more than one column: " + ", ".join(inside) if len(inside) > 1 else " ".join(says)


def counting(t, base, q=""):
    """The Want for กี่รายการ, กี่จังหวัด, กี่คน: rows, or the different values of a column; None when it is no such count."""
    m = re.fullmatch(ROWS + r"|(?:มี)?(?:กี่|จำนวน)\s*(\S+)", base, re.I)
    unit = m and (m[1] or m[2]) or ""
    if not m or heading(t, base):
        return None
    if not unit or unit in ("รายการ", "บิล", "แถว", "ใบเสร็จ", "ออเดอร์"):
        return Want([], "rows")
    some = [f for f in t.numeric if counts_in(f, re.escape(unit)) and not MONEY.search(f) and f != t.first]
    if some:
        if m[1] and "กี่" in base:
            raise Unclear(f"ขอ='{base}' may be the rows of the file or the column {', '.join(some)}. Ask again with ขอ=กี่รายการ or ขอ={some[0]}")
        return None
    known = lambda f: len(set(map(norm, cells(t, f).values()))) == len(t.rows)
    of = [f for f in headings(t) if (f in t.why or f == t.first or norm(tidy(f)) == norm(unit)) and norm(unit) in norm(tidy(f))]
    if not of and "กี่" in base:  # ลูกค้ากี่คน: the question names the column
        of = [f for f in headings(t) if f in t.why and norm(tidy(f)) in norm(q)] if t.first and (t.by_date() or not known(t.first)) else []
    exact = [f for f in of if norm(tidy(f)) in (norm(unit), norm("ชื่อ" + unit))] or of
    if len(exact) == 1:
        return Want([], "rows", each=None if known(exact[0]) else exact[0])
    if m[1]:
        repeated = t.first and (t.by_date() or not known(t.first)) and unit != "ครั้ง"
        return Want([], "rows", ["CHECK: this counts rows, and the names come back on more than one row. The numbers of different ones are above: say which you give"] if repeated else [])
    return None


def told_apart(t, text):
    """The column whose different values ขอ asks for: วันที่ of จำนวนวันที่ไม่ซ้ำ. Refused when it is not certain, never another figure."""
    base = " ".join(re.sub(DIFFERENT, " ", text, flags=re.I).split())
    base = re.sub(r"^(?:มี)?(?:จำนวน|กี่|นับ|number of|count(?: of)?)*\s*|\s*(?:ทั้งหมด|กี่\S*)$", "", base, flags=re.I).strip()
    some = [f for f in headings(t) if len(norm(base)) > 1 and norm(base) in norm(tidy(f))]
    f = heading(t, base) or heading(t, "ชื่อ" + base) or heading(t, base + "ที่") or (some[0] if len(some) == 1 else None)
    if not f:
        raise lost(t, "ขอ", text, "asks for the different ones of something, and no single column is called that")
    return f


def wanted(t, text, q):
    """The Want of the slot ขอ, or of the question itself when the slot is left out."""
    text = text.strip()
    if heading(t, text) and heading(t, text) not in t.places():
        return Want([heading(t, text)], "total", measure(t, text)[1])
    if re.search(r"[<>≤≥]|[!=]=", text):
        raise Unclear(f"ขอ='{text}' holds a condition. Write the condition in เฉพาะ=, and in ขอ= only the figure")
    if re.fullmatch(LIST, text, re.I):
        return Want([], "list")
    if re.search(DIFFERENT, text, re.I):
        return Want([], "rows", each=told_apart(t, text))
    if re.search(MIDDLE, text, re.I) and not any(re.search(MIDDLE, f, re.I) and norm(tidy(f)) in norm(text) for f in headings(t)):  # a heading such as Median income is a name
        rest = " ".join(re.sub(MIDDLE, " ", text, flags=re.I).split())
        if not rest or re.search("|".join((MOST, LEAST, MEAN, SHARE)), rest, re.I):
            raise Unclear(f"ขอ='{text}' " + ("does not say of what. Write the column, such as ขอ=มัธยฐาน " + (t.numeric or ["ราคา"])[0] if not rest else "asks for the median and another figure. Ask for one at a time"))
        want = wanted(t, rest, q)
        if not want.formulas:
            raise Unclear(f"ขอ='{text}': a median needs a column of numbers: {', '.join(t.calc)}")
        want.middle, want.says = True, []  # the middle one of prices is as true as any
        return want
    names = values_said(t, text)
    if names:
        raise Unclear(f"ขอ='{text}' holds the name '{names[0][0]}'. Write it in เฉพาะ=, and in ขอ= only the figure")
    base, how, mean = tidy(text) if not re.search(r"[*/×÷()]|[^\s]\s*[-+−]\s*[^\s]", text) else text, "total", False
    for name, words in (("share", SHARE), ("mean", MEAN), ("most", MOST), ("least", LEAST)):
        if re.search(words, base, re.I) and (not heading(t, base) or name in ("most", "least") and norm(base) and not re.search(r"\w", re.sub(words, "", base, flags=re.I))):
            base = " ".join(re.sub(words, " ", base, flags=re.I).split())
            how, mean = (how, True) if name == "mean" else (name, mean)
    if how in ("most", "least") and heading(t, base) in t.places():  # the latest year, the best place: one row, and no total of them
        return Want([heading(t, base)], how)
    base = re.sub(r"^(?:ส่วนต่าง|ผลต่าง|ต่างกัน|difference)|^(?:ของ|ที่)\s*", "", base.strip(" ,;")).strip()
    if how in ("most", "least") and (re.fullmatch("(?:สาขา|บิล|สินค้า|ตัว|อัน|คน|เดือน|ร้าน|วัน|เมนู|รายการ|อะไร|ใคร)(?:ไหน|ใด|ที่)?", base) or heading(t, base) in t.why):
        base = ""  # สาขาที่ขายดีสุด: the slot แยก says of what
    sums, says, whys = [], [], []
    base = re.sub(r"^(?:ขาย|เหลือ|มี|ซื้อ|จ่าย|ได้|ไป|อยู่|แล้ว|รวม|ทั้งหมด)+(?=กี่)", "", base)
    pieces_ = [base] if heading(t, base) else [w for w in re.split(JOIN + r"|\s*(?:และ|กับ|\band\b)\s*", base) if w.strip()]
    for w in pieces_:
        w = re.sub(r"^(?:ผล)?รวม\s*|^(?:ยอดรวม|sum|total)(?:\s*(?:ของ|of))?\s+|\s*(?:ทั้งหมด|เท่าไห?ร่?)$", "", w.strip()).strip()
        count = counting(t, w, q)
        if count and len(pieces_) == 1:
            count.how = how if how == "share" else "rows"
            return count
        if count:
            says += count.says  # the number of rows stands in every line
            continue
        got, more, why = measure(t, w, q)
        if not got and " " in w:  # ค่าน้ำ ค่าไฟ
            each = [measure(t, x, q) for x in w.split()]
            if all(x[0] for x in each):
                got, more = [y for x in each for y in x[0]], [y for x in each for y in x[1]]
        if not got:
            raise lost(t, "ขอ", w, f"can't be told from the columns{': ' + why if why else ''}")
        sums, says = sums + got, says + more
    odd = [] if base else [f for f in t.odd if len(norm(tidy(f))) > 1 and norm(tidy(f)) in norm(text)]
    if odd:
        raise lost(t, "ขอ", text, f"can't be worked out: {odd[0]} can't be used because {t.why[odd[0]]}")
    if not base:  # only เฉลี่ย or สัดส่วน: of what the question itself is about
        base = next((w for p in (IN_MONEY, r"กี่\s*(?:ชิ้น|อัน|ลัง|กล่อง|ขวด|แก้ว)") for w in re.findall(p, q.lower())), "")
        named = [f for f in t.calc if len(norm(tidy(f))) > 2 and norm(tidy(f)) in norm(q)]
        base = named[0] if len(named) == 1 else re.sub("^เป็น", "", base) or "เงิน"
        sums, says, why = measure(t, base, q)
        if not sums:
            raise lost(t, "ขอ", text, f"does not say of what, and {base} can't be told from the columns{': ' + why if why else ''}")
        says = [f"READ AS: ขอ='{text}' as of {base}. Say so"] + says
    if len(set(sums)) > 1 and how in ("share", "most", "least"):
        raise Unclear(f"ขอ='{text}' names more than one figure ({', '.join(dict.fromkeys(sums))}). Ask for one at a time")
    return Want(sums, how, says, mean)


def of_question(t, q):
    """The Want when no slot says it."""
    named = [f for f in t.calc if len(norm(tidy(f))) > 2 and norm(tidy(f)) in norm(q)]
    mean = bool(re.search(MEAN, q))
    m = re.search(ROWS.split("|count")[0], q)
    if re.search(IN_MONEY, q.lower()) and not named:
        return wanted(t, "เงินเฉลี่ย" if mean else "เงิน", q)
    if len(named) == 1:
        return Want(named, "total", measure(t, named[0])[1], mean)
    if m and not named:
        return wanted(t, m[0].replace("มี", ""), q)
    m = re.search(r"กี่\s*(?:ชิ้น|อัน|ไม้|ลัง|กล่อง|ขวด|แก้ว|ถุง)", q)
    if m and not named:
        return wanted(t, "จำนวน", q)
    raise Unclear("no slot says which figure is asked for. Ask again with ขอ= and one of: กี่รายการ, " + ", ".join(t.calc))


# ---------------------------------------------------------------- groups, and what the question says beside its slots

def grouping(t, slot, word):
    """The column to group by; a time makes one from the dates."""
    word = " ".join(word.split())
    bare = re.sub(r"^(?:ตาม|ราย|แต่ละ|ทุก|by|per|each)\s*", "", word)
    f = heading(t, word) or heading(t, bare) or heading(t, "ชื่อ" + bare) or heading(t, "วันที่" if bare in ("วัน", "date") else "")
    m = re.fullmatch(PERIOD + "|(month|day|week|quarter|year)(?:ly)?", bare, re.I)
    if m and not f:
        name = m[1] or query.DAILY[m[2].lower()]
        days, column, why = query.date_field(t, word, dates.today())
        of = query.EVERY.get(name) or (lambda d: dates.thai(d))
        if not days:
            raise Unclear(f"{slot}='{word}': {why or 'the file has no column of dates'}")
        t.raw[name], t.why[name] = {n: of(d) for n, d in days.items()}, MADE
        return name
    return f


def beside(t, q, given, only, out, both, want, groups, left, ask):
    """What the question says and the slots do not, or say differently: a line for each. It changes no figure."""
    low, says = q.lower(), []
    if not q.strip():
        return []
    said = " ".join(v for x in given.values() for v in x).lower()
    leaves = [m.span() for m in guard.OUT.finditer(re.sub(guard.IDLE, lambda m: " " * len(m[0]), low))]
    heard = {" ".join(v.lower().split()) for p in [*only, *out, *both] for v in p.values}
    names = values_said(t, q)
    away = left_away(low, leaves, names)
    handled = False
    for v, f, at in names:
        rows = {n for n, x in cells(t, f).items() if " ".join(x.lower().split()) == v}
        if v in heard:
            if at in away and any(v in {x.lower() for x in p.values} for p in only) and not any(v in {x.lower() for x in p.values} for p in out):
                raise Unclear(f"the question leaves out '{v}', and the slot เฉพาะ keeps it. Ask again with ไม่นับ={v}, or ask the user")
            handled |= at in away
            if not leaves and not re.search("ตัด|ทิ้ง|หัก|ลบ|เอาออก|exclud|without", low) and any(v in {x.lower() for x in p.values} for p in out):
                says.append(f"CHECK: the slot ไม่นับ leaves out '{v}', but the question does not say to leave anything out. Say what was left out")
            continue
        if not rows & left:
            if at in away:
                handled = True
            else:
                says.append(f"CHECK: '{v}' ({f}) is in the question, but the slots keep only other rows ({'; '.join(p.say for p in only) or 'see above'}). Ask again if '{v}' is meant")
        elif ask.read:  # listen() chose the rows by it
            handled |= at in away
        elif left - rows or at in away:
            says.append(f"NOT APPLIED: the question leaves out '{v}' ({f}), and no slot does. Ask again with ไม่นับ={v}, or tell the user" if at in away else
                        f"NOT APPLIED: '{v}' ({f}) is in the question and in no slot, so the figures are not only about it. Ask again with a slot for it, or tell the user")
            handled |= at in away
    used = [f for x in want.formulas for f in t.value(x)[1]]
    for _, e in leaves:  # ไม่รวมโอที: a column, and no part of the figure
        after = re.match(r"\s*(?:รวม|นับ|คิด|เอา)?\s*(?:ค่า)?([^\s,]+)", low[e:])
        near_ = [f for f in t.raw if after and len(norm(after[1])) > 2 and (norm(tidy(f)).startswith(norm(after[1])) or norm(after[1]).startswith(norm(tidy(f))) or norm(after[1]) in norm(f))]
        handled |= bool(near_) and not set(near_) & set(used)
    if leaves and not out and not handled and not ask.left_out and not any("in no slot" in s for s in says) and not re.search("ไม่", said):
        m = guard.OUT.search(low)
        says.append(f"NOT APPLIED: '{m[0]}' in the question. No slot says what to leave out (ไม่นับ=), so nothing was left out. Ask again with it, or tell the user")
    # a time and a limit on a number
    now, spans = dates.today(), [s for p in [*only, *out, *both] for s in p.spans]
    text = q
    for f in headings(t):
        text = text.replace(f, " ")
    found = dates.atoms(text, now)
    if found and not any(norm(text[a:b]) in {norm(v) for v in heard} for a, b, _, _ in found):
        words = ", ".join(text[a:b].strip() for a, b, _, _ in found)
        months = any(re.search(r"\d{4}|\b" + dates.MONTH, v, re.I) for v in heard)
        if not spans and not months and not any(set(re.findall(r"\d+", words)) <= set(re.findall(r"\d+", w)) for w, _ in ask.say) and ask.limits is None and not ask.open:
            says.append(f"NOT APPLIED: '{words}' in the question. No slot says it, so the figures cover all dates. Ask again with เฉพาะ={words}, or tell the user")
        elif spans:
            days, _, _ = query.date_field(t, q, now)
            mine = days and dates.periods(text, list(days.values()), now)
            if mine and mine[1] and not mine[4] and sorted(mine[1]) != sorted(set(spans)):
                says.append(f"CHECK: the question says '{words}', and the slots another time. Say which time the figures are for")
    numbers = set() if ask.limits is None else None
    numbers = None if numbers is None else {float(str(x).replace(",", "").rstrip(".") or 0) for p in [*only, *out] for x in p.limits}
    try:
        _, some, odd, _ = (None, [], [], None) if numbers is None or ask.open else query.ranges(t, "".join(" " * len(m) if dates.atoms(m, now) else m for m in re.split(r"(\s+)", text)), [])
    except ValueError:
        some, odd = [], []
    some = [f"{f} {s} {query.show(x)}" for f, s, x in some if x not in numbers and f not in groups] + [o for o in odd if not any(query.show(x) in o.replace(",", "") for x in numbers)]
    if some:
        says.append(f"NOT APPLIED: '{', '.join(some)}' in the question. No slot says it, so rows that do not fit it are in the figures. Ask again with it in เฉพาะ=, or tell the user")
    # the groups and the kind of figure
    for f in [*headings(t), "เดือน", "ไตรมาส"]:
        k = re.escape(re.sub("^ชื่อ", "", tidy(f)).lower())
        if len(k) > 1 and f not in groups and not both and re.search(rf"(?:แต่ละ|แยก(?:ตาม)?|แบ่งตาม|ราย|ทุก)\s*{k}|{k}\s*ไหน", low) and not (f in t.numeric and "ไหน" in low) and not (want.how in ("most", "least") and f == t.first) and len(set(cells(t, f).values()) if f in headings(t) else "ab") > 1:
            if f not in ("เดือน", "ไตรมาส") or "เดือน" not in heard:
                says.append(f"NOT APPLIED: a figure for each {f} in the question. No slot says it. Ask again with แยก={f}, or tell the user")
                break
    asks_money, asks_count = re.search(r"กี่บาท|เป็นเงิน|มูลค่า|ยอดขาย|รายได้|\bbaht\b", low), re.search(r"กี่\s*(?:ชิ้น|อัน|ไม้|ลัง|กล่อง|ขวด|แก้ว|ถุง|ถ้วย|แพ็ค|จาน|ตัว)", low)
    used = " ".join(want.formulas)
    if want.formulas:
        if asks_money and not asks_count and not MONEY.search(used):
            says.append(f"CHECK: the question asks for money ('{asks_money[0]}'), and the figure is {used}. Ask again with ขอ=เงิน if money is meant")
        if asks_count and not asks_money and MONEY.search(used):
            says.append(f"CHECK: the question asks how many ('{asks_count[0]}'), and the figure is money: {used}. Ask again with ขอ=จำนวน if a count is meant")
        if re.search("กำไร|profit", low) and not re.search("กำไร|profit", used) and " - " not in used:
            says.append(f"CHECK: the question asks for profit, and the figure is {used}")
        if "เหลือ" in low and re.search("งบ", low) and " - " not in used and "เหลือ" not in used:
            says.append(f"CHECK: the question asks what is left, and the figure is {used}")
    elif not want.formulas and asks_money:
        says.append(f"CHECK: the question asks for money ('{asks_money[0]}'), and this counts rows")
    return says


# ---------------------------------------------------------------- the figures

def different(t, f, rows):
    """The different values of a column in these rows, a day written in two ways or with a time being one day; an empty cell is none."""
    said = {n: v for n in rows for v in [cells(t, f).get(n, "")] if v.strip() and v.strip() not in DASH}
    days = dates.column(said, dates.today()) or {} if said else {}
    return {days.get(n) or norm(v) for n, v in said.items()}, len(rows) - len(said)


def figure(t, want, rows):
    """The first figure for some rows; None when none has a number."""
    if not want.formulas:
        return len(different(t, want.each, rows)[0]) if want.each else len(rows)
    get, _ = t.value(want.formulas[0])
    v = [x for x in map(get, rows) if x is not None]
    return (statistics.median(v) if want.middle else sum(v) / len(v) if want.mean else sum(v)) if v else None


def by_unit(t, want, rows):
    """[(unit, its rows)] of the first figure when these rows hold several, else None for the one there is: then nothing is said of it."""
    return list((units.kinds(t, want.formulas[0], rows) if want.formulas else {}).items()) or [(None, rows)]


def both_in(rows, some):
    some = set(some)
    return [n for n in rows if n in some]


def line(t, want, rows, among=None):
    """among: every row of the answer, when these are one side of it."""
    if not want.formulas:
        some, empty = different(t, want.each, rows) if want.each else ((), 0)
        return (f"different {want.each}: {len(some):,}; " if want.each else "") + f"rows: {len(rows):,}" + (f"\nLEFT OUT: {empty} rows with no {want.each}, not counted as one. Tell the user" if empty else "")
    out = []
    for x in want.formulas:
        v = t.ranked(x, rows)[0]
        if x in t.places():  # no total, see places.py
            out += [] if v else [f"{x}: no row has a number"]
            continue
        if want.middle:
            by, got = units.kinds(t, x, among or rows), dict(v)
            each = [(units.named(x, u), [got[n] for n in some if n in got]) for u, some in by.items()] or [(x, [y for _, y in v])]
            out += [f"{head}: count {len(y):,}, median {fmt(statistics.median(y))}" if y else f"{head}: no row has a number" for head, y in each] + ([units.note(t, x, by)] if by and not among else [])
            continue
        out += units.totals(t, x, v, "{:,}".format, among) if v else [f"{x}: no row has a number"]
    return "\n".join(out)


def medians(t, want, by, rows):
    """The median for each group, as a table of groups when one unit holds for all."""
    kinds = t.kinds(by, rows)
    if any(units.kinds(t, x, rows) for x in want.formulas):
        return [f"median for each {by}:"] + [f"{k}: {l}" for k, some in kinds.items() for l in line(t, want, some, rows).split("\n")]
    of = [[v for _, v in t.ranked(x, some)[0]] for some in kinds.values() for x in want.formulas]
    of = [f"{fmt(statistics.median(v))}|{len(v)}" if v else "no number|0" for v in of]
    k = len(want.formulas)
    return [f"GROUPS by {by}: {len(kinds)}, over {len(rows)} rows", by + "".join(f"|median {x}|rows with a number" for x in want.formulas)] + [f"{name}|" + "|".join(of[i * k:i * k + k]) for i, name in enumerate(kinds)]


def ends(pairs, how):
    """The highest or lowest of [(name, figure)], every one that shares it."""
    pairs = [(n, y) for n, y in pairs if y is not None]
    if not pairs:
        return ""
    best = (min if how == "least" else max)(y for _, y in pairs)
    same = [n for n, y in pairs if y == best]
    return f"{'lowest' if how == 'least' else 'highest'}: {few(same, 20)}, {fmt(best)}" + (f" ({len(same)} share it)" if len(same) > 1 else "")


def whole_rows(t, rows):
    """All that the file says of the highest or lowest rows, when they are few: who and when is asked with how much."""
    fields = [f for f in t.raw if t.why.get(f) != MADE]
    return ["its row: " + quiet("; ".join(f"{f} {v if len(v) <= 120 else v[:120] + '…'}" for f, v in [(t.first or "ชื่อ", t.base.get(n, n)), *((f, t.raw[f].get(n, "")) for f in fields)] if v and v != "(no name)")) for n in rows] if len(rows) <= SHOWN else []


def of_unit(u, l):
    """A line about one unit: "highest (ชิ้น): ตรัง, 40"."""
    return l if u is None or not l else re.sub(":", f" ({u or 'no unit'}):", l, count=1)


def joined(t, groups, rows):
    """The column to group by; for two of them one is made that holds both."""
    by = ", ".join(groups)
    if len(groups) > 1:
        held = [cells(t, f) for f in groups]
        t.raw[by], t.why[by] = {n: ", ".join(c.get(n) or "(blank)" for c in held) for n in rows}, MADE
    return by


def unread(ask, q, parts, groups, want):
    """A line for the words of the question that may be a name or a limit and chose no rows; refused when nothing else narrows the question, for then the figure would be of the whole file."""
    words = list(dict.fromkeys(ask.open + ([] if groups or want.how in ("most", "least", "list") else ask.vague)))
    if not words and not ask.unused:
        return []
    said = lambda p: any(norm(v) in norm(q) for v in p.values) or any(query.show(float(str(x).replace(",", "").rstrip(".") or 0)) in q.replace(",", "") for x in p.limits)
    meant = [re.sub(r" in it \(.*", "", p.say) for p in parts if not said(p)]
    if meant:  # the AI put the asker's word into the file's: ของปลอม, เฉพาะ=ของเทียบ
        words = words or ask.unused
        ask.lines.append(f"READ AS: '{', '.join(words)}' in the question as {'; '.join(meant)}, as the slots say. Say so")
        return []
    if not words:
        ask.lines.append(unused_line(ask.unused))
        return []
    if not parts and not ask.say:
        raise Unclear(f"'{', '.join(words)}' in the question may be a name or a limit, no slot says it, and nothing in the file matches it; a figure for the whole file would not answer the question. Ask again with it in เฉพาะ= as the file writes it (a limit: คงเหลือ < 10), or without it if it is only a way of speaking")
    ask.lines.append(f"NOT APPLIED: '{', '.join(words)}' in the question. No slot says it, and it chose no rows. Ask again with it in เฉพาะ=, or tell the user")
    return []


def settled(t, q, parts):
    """The question without the years and places that a slot compares a column with: 2550 in ก่อนปี 2550 is then no row called 2550, and no money."""
    for p in parts:
        some = [f for f in t.places() if p.limits and p.key.startswith("limit") and f in p.say]
        for x in {float(str(x).replace(",", "").rstrip(".") or 0) for x in p.limits} if some else ():
            name = "|".join([r"(?:ใน|ที่|ได้|ช่วง|ของ)*\s*(?:ปี|พ\.ศ\.|ค\.ศ\.|อันดับ(?:ที่)?|ลำดับ(?:ที่)?|ที่|no\.?|#)", *(re.escape(tidy(f)) for f in some if tidy(f))])
            q = re.sub(rf"(?:(?:{query.SIGN}|ก่อน|หลัง(?:จาก)?|ถึง|จาก|ระหว่าง|ช่วง)\s*(?:หรือเท่ากับ)?\s*)?(?:(?:{name})\s*)*(?<![\d.,]){re.escape(query.show(x).replace(',', ''))}(?![.,]?\d)(?:\s*(?:st|nd|rd|th)(?![a-z]))?(?:\s*(?:ขึ้นไป|ขึ้นมา|ลงมา|ลงไป|เป็นต้นไป|เป็นต้นมา))?", " ", q, flags=re.I)
    return q


def of_table(t, q, given):
    """The lines for one table. Raises ValueError when a slot can't be matched, with what to say."""
    given = {s: [x for x in v if x.strip().lower() not in NOTHING or s in ("เฉพาะ", "ไม่นับ") and one_value(t, s, x)] for s, v in given.items()}
    given["เฉพาะ"] = [x for x in given.get("เฉพาะ", []) if not re.fullmatch(r"ทั้งหมด|ทุก\S*|all|everything", x.strip(), re.I) or one_value(t, "เฉพาะ", x)]
    given = {s: v for s, v in given.items() if v}
    parts = lambda slot, of: [x for text in given.get(slot, []) for x in split(t, slot, text, of)]
    asides, away = [], []
    only = [p for _, p in parts("เฉพาะ", part)]
    for text in given.get("เฉพาะ", []):  # two columns have to fit together, which is not what หรือ says
        sides = [{p.key for _, p in split(t, "เฉพาะ", x, part)} for x in re.split(r"หรือ|\bor\b", text, flags=re.I) if x.strip()] if re.search(r"หรือ|\bor\b", text, re.I) and not one_value(t, "เฉพาะ", text) else []
        if any(a != b for a, b in zip(sides, sides[1:])):
            raise Unclear(f"เฉพาะ='{text}' says or between two columns, and only rows that fit both can be kept. Ask for them one at a time")

    def gone(t, slot, w):  # ไม่นับ=โอที where โอที is a column, not a value of one
        hit = part(t, slot, w)
        k = norm(re.sub("^ค่า", "", w))
        some = [f for f in t.raw if len(k) > 1 and k in norm(f)]
        if not hit and some:
            away.append((w, some))
            return Part([], "", "")
        return hit
    out = [p for _, p in parts("ไม่นับ", gone) if p.say]
    groups = [f for _, f in parts("แยก", grouping)]
    both = [(w, heading(t, w) if heading(t, w) in t.calc else None) for text in given.get("เทียบ", []) for w in re.split(JOIN + "|" + AND, text) if w.strip()]
    columns = [f for _, f in both] if both and all(f for _, f in both) else []
    both = [] if columns else parts("เทียบ", part)
    if given.get("เทียบ") and len(columns or both) < 2:
        raise Unclear(f"เทียบ='{given['เทียบ'][0]}' names one thing. Ask again with two, such as เทียบ=A,B")
    want = Want([columns[0]], "total") if columns else wanted(t, " ".join(given["ขอ"]), q) if given.get("ขอ") else of_question(t, q)
    used = [f for x in want.formulas for f in t.value(x)[1]]
    again = [x for x in want.formulas if t.linked and want.how not in ("most", "least") and not links.adds_up(t, x)]
    if again:
        f = next(f for f in t.value(again[0])[1] if f in t.linked)
        raise Unclear(f"{f} stands in {t.linked[f]} once for many rows, so adding up {again[0]} over the rows would count it again and again. Multiply it by a quantity of the row, such as ขอ={f} * {next((g for g in t.numeric if g not in t.linked), 'จำนวน')}, or ask {t.linked[f]} alone with --sheet")
    if (groups or both) and set(used) & set(t.places()):
        raise Unclear(f"ขอ: {t.only_order(want.formulas[0])}. Ask for one {'group' if groups else 'side'} at a time, with เฉพาะ=")
    for w, some in away:
        if set(some) & set(used):
            raise Unclear(f"ไม่นับ='{w}' is the column {', '.join(some)}, and the figure is made of it ({want.formulas[0]}). Ask again with another ขอ=")
        asides.append(f"'{w}' is a column ({', '.join(some)}) and no part of the figure")
    # the rows
    every, keep = list(t.rows), set(t.rows)
    q = settled(t, q, [*only, *out])
    ask = listen(t, q, [v for s in ("เฉพาะ", "ไม่นับ", "เทียบ") for v in given.get(s, [])], " ".join([*given.get("ขอ", []), *given.get("แยก", []), *used, *groups]))
    dropped = set().union(*(p.rows for p in out)) if out else set()
    by_key = {}
    for p in only:
        by_key.setdefault(p.key, []).append(p)
    by_key = {i: [p for p, _ in some] for i, some in enumerate(x for some in by_key.values() for x in sorts([(p, p.rows) for p in some]))}
    for some in by_key.values():
        rows = set().union(*(p.rows for p in some))
        if rows and rows <= dropped:
            raise Unclear(f"เฉพาะ keeps '{some[0].say}' and ไม่นับ leaves the same rows out")
        keep &= rows
    whole = [n for n in every if n not in dropped]
    left = [n for n in whole if n in keep]
    asides += unread(ask, q, [*only, *out, *(p for _, p in both)], groups, want)
    kept = " and ".join(" or ".join(p.say for p in some) for some in by_key.values())
    say = [f"only {kept}"] if kept else []
    base = [n for n in every if n in keep]
    say += [f"left out {'; '.join(f'{p.say} ({len(p.rows & keep):,} rows)' for p in out)}"] if out else []
    head = "by the slots: " + (", ".join(want.formulas) or "rows") + "; " + ("; ".join(say + asides) or "nothing left out") + f". {len(left):,} of {len(every):,} rows:"
    if not left:
        return [f"NO DATA: no row is left ({'; '.join(say)}). Nothing was added up. Tell the user"]
    # and the question: only rows that both of them mean
    mine = [(s, r) for s, r in ask.say if set(left) - r]
    if mine:
        fits = [n for n in left if all(n in r for _, r in mine)]
        told = " and ".join(f"{'' if s.startswith('without') else 'only '}{s or 'what it names'} ({len(r):,} row{'s' * (len(r) != 1)})" for s, r in mine)
        if not fits and (not all(r for _, r in mine) or not say):
            return [f"NO DATA: no row fits the question: {told}. Nothing was added up. Tell the user"]
        if not fits:
            raise Unclear(f"the question and the slots mean different rows, and no row is both: the question, {told}; the slots, {'; '.join(say)} ({len(left):,} rows). Ask again with slots that fit the question, or ask the user which is meant")
        whole = [n for n in whole if ask.limits is None or n in ask.limits]
        left = fits
        head = f"by the question: {told}. " + head[:head.rindex(". ")] + f". {len(left):,} of {len(every):,} rows:"
    lines, small = [head], [p.doubt for p in [*only, *out, *(p for _, p in both)] if p.doubt] + ask.lines
    if len(sorts([(p, p.rows) for p in out if p.key in {x.key for x in out if x is not p}])) > 1:
        small.append(f"CHECK: {'; '.join(p.say for p in out)}: some names hold both, and every row with one of them was left out. If only the rows with both are meant, ask again with the full names")
    if want.how == "share" and not (groups or both or by_key):
        raise Unclear("ขอ=สัดส่วน needs what it is the share of: name it in เฉพาะ= or แยก=")
    if columns:
        lines += [line(t, Want([f], "total"), left) for f in columns] + [l for u, some in by_unit(t, Want(columns, "total"), left) for s in [[(f if u is None else units.named(f, u), sum(t.num[n][f] for n in some if f in t.num[n])) for f in columns]] for l in (difference([f for f, _ in s], [y for _, y in s], False) if len(s) == 2 else [ends(s, "most")])]
        used = columns
    elif both:
        pairs = [(w.strip(), [n for n in left if n in p.rows]) for w, p in both]
        if any(not r for _, r in pairs):
            w = next(w for w, r in pairs if not r)
            raise Unclear(f"เทียบ='{w}' has no row left after the question and the other slots")
        twice = set(pairs[0][1]) & set(pairs[1][1])
        got = [(w, figure(t, want, r)) for w, r in pairs]
        sides = [n for _, r in pairs for n in r]
        cut = by_unit(t, want, sides)
        lines += [f"{w}: {l}" for w, r in pairs for l in line(t, want, r, sides).split("\n")] if cut[0][0] is not None else [f"{w}: {line(t, want, r)}" for w, r in pairs]
        if any(y is None for _, y in got):
            small.append("NOT CALCULATED: one side has no number, so there is no difference")
        elif len(got) == 2:
            when = [p.spans[0] if p.spans else month(p.values[0]) if len(p.values) == 1 else None for _, p in both]
            dated = all(when) and type(when[0]) is type(when[1])
            order = [x for _, x in sorted(zip(when, got))] if dated else got
            for u, some in cut:  # one unit at a time: pieces are not more than litres
                here = order if u is None else [(units.named(w, u), figure(t, want, both_in(dict(pairs)[w], some))) for w, _ in order]
                lines += difference([w for w, _ in here], [y for _, y in here], dated)
        else:
            how = want.how if want.how in ("most", "least") else "most"
            lines += [ends(got, how)] if cut[0][0] is None else [of_unit(u, ends([(w, figure(t, want, both_in(r, some))) for w, r in pairs], how)) for u, some in cut]
        lines += [units.note(t, want.formulas[0], dict(cut))] if cut[0][0] is not None else []
        if groups and set(groups) != {p.key for _, p in both}:
            for w, r in pairs:
                lines += [f"{w}:"] + ([l for l in t.grouped(joined(t, groups, left), want.formulas, r, mean=want.mean, among=sides) if "|" in l] if not want.middle else [f"{k}: {line(t, want, rows, sides)}" for k, rows in t.kinds(joined(t, groups, left), r).items()])
        small += [f"CHECK: {len(twice)} rows are on both sides"] if twice else []
        left = [n for n in left if any(n in r for _, r in pairs)]
    elif groups:
        by = joined(t, groups, left)
        table = t.grouped(by, want.formulas, left, mean=want.mean) if not want.middle else medians(t, want, by, left)
        if want.each:
            table = [f"different {want.each} for each {by}:"] + [f"{k}|{figure(t, want, rows)}" for k, rows in t.kinds(by, left).items()]
        table = [l for l in table if not re.match("COUNTED AS 0|LEFT OUT|UNIT:", l)]
        lines += table
        for u, some in by_unit(t, want, left):
            kinds = {k: figure(t, want, rows) for k, all_ in t.kinds(by, left).items() for rows in [all_ if u is None else both_in(all_, some)] if u is None or rows}
            if want.how == "share":
                total = sum(y or 0 for y in kinds.values())
                lines += [of_unit(u, "share of the total: " + few((f"{k} {(y or 0) * 100 / total:.1f}%" for k, y in kinds.items()), 60))] if total > 0 else []
            lines += [of_unit(u, ends(kinds.items(), want.how))] if want.how in ("most", "least") else []
    elif want.how == "share":
        cut = by_unit(t, want, whole)
        lines.append(line(t, want, left, None if cut[0][0] is None else whole))
        for u, some in cut:
            rows = left if u is None else both_in(left, some)
            a, b = figure(t, want, rows), figure(t, want, some)
            if u is not None and not rows:
                continue
            if a is None or not b or b < 0:
                raise Unclear("the share can't be told: the whole is 0 or has no number")
            lines.append(of_unit(u, f"share: {fmt(a)} of {fmt(b)} = {a * 100 / b:.1f}%" + (" (the whole is without what was left out)" if out else "")))
        lines += [units.note(t, want.formulas[0], dict(cut))] if cut[0][0] is not None else []
    else:
        lines.append(line(t, want, left))
        if want.how in ("most", "least") and want.formulas:
            x, cut = want.formulas[0], by_unit(t, want, left)
            of = {n: f" ({u.strip()})" for n, u in units.of_row(t, x, left).items()}
            apart = cut if cut[0][0] is not None and t.cause[x][0] == "coins" else [(None, left)]  # 900 USD is not less than 1,000 JPY
            for some in [t.ranked(x, r)[0] for _, r in apart]:
                if some:
                    lines.append(ends([((t.base.get(n, n) if t.base else n) + of.get(n, ""), y) for n, y in some], want.how) + ", each row by itself")
                    lines += whole_rows(t, [n for n, y in some if y == (min if want.how == "least" else max)(y for _, y in some)])
        if want.how == "list":
            lines += t.table(left[:40]) + ([f"({len(left) - 40} more rows are not shown: say so)"] if len(left) > 40 else [])
        elif not want.formulas and not want.each:
            few_ = [(f, len({norm(v) for n, v in cells(t, f).items() if n in keep and n not in dropped})) for f in headings(t) if f in t.why or f == t.first and t.base]
            lines += ["different ones among them: " + ", ".join(f"{f} {c}" for f, c in few_ if 1 < c < len(left))] if any(1 < c < len(left) for _, c in few_) else []
    tested = [f for p in only for f in [*t.calc, *t.places()] if p.key.startswith("limit") and f in p.say]
    unknown = [n for n in whole if any(f not in t.num[n] for f in tested)]
    small += [f"LEFT OUT: {len(unknown)} rows have no number in {', '.join(dict.fromkeys(tested))}, so it is not known whether they fit. Tell the user"] if unknown else []
    if want.formulas:
        t.asked = None, None
        small += t.unsaid(dict.fromkeys(used), left, 12) + ([] if want.middle or any("adds up prices" in l for l in lines) else guard.prices(t, "", lines, left, fmt))
    lines = [x for l in lines for x in l.split("\n") if x]
    if len(want.formulas) > 1 and (both and not columns):
        small.append(f"CHECK: the difference is of {want.formulas[0]} only")
    return lines + small + want.says + beside(t, q, given, only, out, [p for _, p in both], want, groups, set(left), ask)


def over_two(data, q, given):
    """(the lines from a table completed with the rows of another, see links.py; why it can't be), when no table has all that the slots name."""
    some, whys = links.linked(data)
    bad = []
    for name, t, tell in some:
        try:
            out = of_table(t, q, given)
        except (ValueError, SyntaxError) as e:
            bad.append(str(e).rstrip(". "))
            continue
        return ([f"## {name}"] if name else []) + out + tell + [w for w in t.warn if w not in out], []
    return [f"NOT CALCULATED: {e}. Nothing was added up. Ask again with that slot corrected, or tell the user" for e in bad[:1]], whys


def answers(data, q, given):
    """The lines for a file: from the one sheet the slots fit, or from each of them by its name."""
    good, bad = [], []
    for name, t in data:
        if isinstance(t, Table):
            try:
                good.append((name, of_table(t, q, given)))
            except (ValueError, SyntaxError) as e:
                bad.append((name, str(e).rstrip(". ")))
    if good:
        real = [x for x in good if not x[1][0].startswith("NO DATA")] or good[:1]
        out = [l for name, lines in real for l in ([f"## sheet {name}"] if len(data) > 1 else []) + lines]
        return out + ([f"CHECK: the slots fit {len(real)} sheets, and the figures above are for each by itself. Say which one you give"] if len(real) > 1 else [])
    out, whys = over_two(data, q, given)
    return (out or [f"NOT CALCULATED: {f'sheet {name}: ' if len(bad) > 1 else ''}{e}. Nothing was added up. Ask again with that slot corrected, or tell the user" for name, e in bad[:3]]) + [f"CHECK: the tables were not put together: {w}. Tell the user" for w in whys[:2]]
