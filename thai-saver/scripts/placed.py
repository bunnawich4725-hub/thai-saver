# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""Whether every figure of an answer stands beside its own name, column and unit: 185 of ลำไยอบ told as the price of มะม่วงกวน.

The answer is read as (name, column, figure, unit) and each is looked up among the rows the AI was sent, as Wiseman and others
check text made from tables (Challenges in Data-to-Document Generation, 2017). A figure is doubted only when the rows do hold it
and hold it somewhere else than the answer says. One that stands in no row is another check's work, and one that could be a
total, a count, or a figure of the question is left alone.
"""
import re

from figures import DIGITS
from words import IN_STOCK

NUMBER = re.compile(r"(?<![\d.,/:A-Za-z\-])[-−]?\d[\d,]*(?:\.\d+)?(?![\d/:]|[.,]\d|-\d)")
LIKE = [re.compile(x) for x in (  # words of an answer and of a column that mean one thing
    IN_STOCK + "|จำนวน", "ราคาขาย|ราคา(?!ทุน)|ขาย(?!ได้|ดี)", "ต้นทุน|ราคาทุน|ทุน", "กำไร", "ยอดขาย|ขายได้|รายได้", "วันลา", "อายุงาน|ทำงานมา", "ลูกค้า", "ค่าใช้จ่าย|รายจ่าย")]
UNITS = [re.compile("^(?:" + x + ")") for x in (
    "บาท|฿|thb", "ดอลลาร์|ดอลล่าร์|usd|เหรียญ|ยูโร|เยน", "ชิ้น|อัน|ตัว|ชุด|ขวด|กล่อง|ถุง|ใบ|เล่ม|แผ่น|คัน|เครื่อง|หน่วย|ห่อ|แพ็ค", "คน|ราย(?!การ)|ท่าน", "วัน(?!ที่)", "เดือน", "ปี", "ชั่วโมง|ชม", "นาที", "กิโลกรัม|กก|กิโล(?!เมตร)|kg", "กรัม", "ตัน", "กิโลเมตร|กม|km", "เมตร", "%|เปอร์เซ็นต์", "ตารางเมตร|ตร\\.?\\s?ม", "ไร่", "ลิตร", "มิลลิลิตร|มล", "เซนติเมตร|ซม", "มิลลิเมตร|มม", "มิลลิกรัม|มก", "ล้านบาท", "พันบาท")]
TOTALS = re.compile(r"total|average|count|\(all\)|^รวม|ทั้งหมด|ทั้งสิ้น")


def plain(s):
    return "".join(c for c in s.translate(DIGITS).replace("ํา", "ำ").lower() if c.isalnum() or "ั" <= c <= "๎")


def value(s):
    """The figure of a cell, or None: ฿1,200 and 1,200 are one."""
    m = re.fullmatch(r"\s*[฿$]?\s*([-−(]?)\s*(\d[\d,]*(?:\.\d+)?)\)?\s*(?:บาท|%)?\s*", s.translate(DIGITS))
    return abs(float(m[2].replace(",", ""))) if m else None


def unit(s):
    s = s.strip().lower()
    return next((i for i, u in reversed(list(enumerate(UNITS))) if u.match(s)), None)


GROUP = re.compile(r"(?:^|(?<=[ ,]))([ก-๙]{2,16}) ?(\d[\d,]*(?:\.\d+)?) ?([ก-๙%]{1,10})(?=[ ,]|$)")


def as_row(l):
    """(name, [(what, figure, unit)]) of a sentence that is nothing but a name and two or more figures with what they are; else None. Read once from left to right: one long pattern for all of it went back and forth for minutes."""
    some = list(GROUP.finditer(l)) if len(l) < 300 else []
    if len(some) < 2 or not 0 < len(l[:some[0].start()].split()) <= 3 or l[some[-1].end():].strip(" ,"):
        return None
    if any(l[a.end():b.start()].strip(" ,") for a, b in zip(some, some[1:])):
        return None
    return l[:some[0].start()].strip(), [m.groups() for m in some]


def tables(lines):
    """[(heads, rows)] of what was sent: tables, and sentences that are rows in truth, such as SKU-A ราคา 100 บาท คงเหลือ 50 ชิ้น."""
    out, head = [], None
    for l in "\n".join(lines).split("\n"):
        l = re.sub(r"^\[.*?\] ", "", l).strip()
        cells = [c.strip() for c in l.split("|")]
        if len(cells) > 1 and not re.match(r"- |[A-Z ]{4,}\b", l):
            if head and len(cells) == len(head):
                out[-1][1].append(cells)
            elif sum(value(c) is not None for c in cells) <= len(cells) // 3:
                head = cells
                out.append((head, []))
            continue
        head = head if l.startswith(("# ", "...")) else None
        one = as_row(l)
        if one:
            heads = ["ชื่อ"] + [f"{what} ({u})" for what, _, u in one[1]]
            if not out or out[-1][0] != heads:
                out.append((heads, []))
            out[-1][1].append([one[0]] + [n for _, n, _ in one[1]])
    return [t for t in out if t[1]]


class Table:
    def __init__(self, heads, rows):
        self.heads, self.rows = heads, rows
        self.figures = [i for i in range(len(heads)) if sum(value(r[i]) is not None for r in rows) * 2 > len(rows) and not re.match(r"ลำดับ|ที่$|ข้อ(?:ที่)?$|no\.?$|#|ชื่อ|รหัส|เลข|เบอร์|หมายเลข", heads[i].lower())]  # not a running number or the number of a room
        self.names = {}  # a name in letters only: the rows that hold it
        for n, r in enumerate(rows):
            for i, c in enumerate(r):
                if i not in self.figures and len(plain(c)) > 1 and (not re.fullmatch(r"[\d\s/.:\-]+", c) or re.fullmatch(r"\d{2,6}", c) and not re.match("ลำดับ|ที่$", heads[i])):
                    for x in {plain(c), plain(c.split()[0]) if len(plain(c.split()[0])) > 2 else plain(c)}:
                        self.names.setdefault(x, set()).add(n)
        self.units = {i: unit(m[1]) if unit(m[1]) is not None else plain(m[1]) for i in self.figures for m in [re.search(r"\((.+?)\)", heads[i])] if m}

    def unit(self, after):
        """The unit behind a figure: one that everybody writes, or one that a head of this table has."""
        near = unit(after)
        return near if near is not None else next((u for u in self.units.values() if isinstance(u, str) and u and plain(after).startswith(u)), None)

    def without_unit(self, words):
        """The words between two figures without the unit of the first: บาทต่อคืน, เม็ด."""
        first, _, rest = words.strip().partition(" ")
        return " " + rest if rest.strip() or any(isinstance(u, str) and plain(first) == u for u in self.units.values()) or unit(first) is not None and len(first) < 8 else words

    def columns(self, words):
        """The columns the words before a figure speak of: the whole head, else a word that means the same."""
        bare = {i: plain(re.sub(r"\(.*?\)", "", self.heads[i])) for i in self.figures}
        words = re.sub(r"(?:เกิน|กว่า|ขาด|จาก|เทียบ(?:กับ)?|ถึง|ตาม|ไม่ได้|พ้น)\s*(?:" + "|".join(re.escape(re.sub(r"\s*\(.*?\)", "", self.heads[i])) for i in self.figures) + ")", " ", words) if self.figures else words  # เกินเป้า 3,900: how far from it, not it
        said = plain(words)
        sure = {i for i, h in bare.items() if len(h) > 2 and h in said}
        if sure:
            return {i for i in sure if not any(j != i and bare[i] in bare[j] for j in sure)}
        four = {i: {x[k:k + 4] for x in re.split("(?:สูง|ต่ำ|มาก|น้อย)(?:ที่)?สุด|จาก", h) for k in range(len(x) - 3)} for i, h in bare.items()}
        own = {i for i in four if any(g in w for w in map(plain, words.split()) for g in four[i] - set().union(*(four[j] for j in four if j != i)))}  # แก้วใหญ่ of ราคาแก้วใหญ่, beside ราคาแก้วเล็ก
        if own:
            return own
        for one in LIKE:
            has = {i for i, h in bare.items() if one.search(h)}
            if has and one.search(said):
                return has
        return set()


def mentions(table, text):
    """[(start, end, rows)] of the names in a text, the longest first where they overlap; two that share rows and stand together are one."""
    letters, where = "", []
    for i, c in enumerate(text):
        p = plain(c)
        letters += p
        where += [i] * len(p)
    found, taken = [], set()
    for name in sorted(table.names, key=len, reverse=True):
        i = letters.find(name)
        while i >= 0:
            spot = range(i, i + len(name))
            if not taken & set(spot) and (not name.isdigit() or re.search(r"(?:ห้อง|รหัส|เลขที่|หมายเลข|เบอร์|โต๊ะ|เที่ยว|สาย|รุ่น)\s*$", text[:where[i]])) and not (name[-1].isdigit() and letters[i + len(name):i + len(name) + 1].isdigit()) and (len(name) > 3 or not re.match("[ก-๙]", name) or re.search(r"[\s.(,\"]$|^$|สาขา$|เดือน$|รุ่น$|สี$|หมวด$|และ$|กับ$|หรือ$|คือ$|ของ$|ส่วน$|เป็น$", text[:where[i]]) or "." in text[where[i]:where[i] + 6]):
                found.append((where[i], where[i + len(name) - 1] + 1, table.names[name]))
                taken |= set(spot)
            i = letters.find(name, i + 1)
    return sorted(found)


def groups(found, text):
    """Names that stand together with no figure between them; ผ้าเบรกหน้า (BP-101) is one name, กะปิและน้ำพริกเผา are two."""
    out = []
    for a, b, rows in found:
        if out and not NUMBER.search(text[out[-1][-1][1]:a]):
            last = out[-1][-1]
            if last[2] & rows:
                out[-1][-1] = (last[0], b, last[2] & rows)
            else:
                out[-1].append((a, b, rows))
        else:
            out.append([(a, b, rows)])
    return out


def misplaced(text, lines, question, quotes=None):
    """What is wrong with the place of a figure, in Thai for the user; "" when nothing is seen. quotes: the sentences of a document the answer rests on, whose figures need no row."""
    text = re.sub(r"\[.*?\]|(?m:^\s*\d+[.)]\s)", lambda m: " " * len(m[0]), text.translate(DIGITS).replace("ํา", "ำ"))
    some = [Table(*t) for t in tables(lines)]
    free = {value(x) for x in NUMBER.findall(question.translate(DIGITS))}
    free |= {value(x) for q in quotes or () if "|" not in q and not tables([q]) for x in NUMBER.findall(q.translate(DIGITS))}
    for l in lines:
        if "|" not in l or TOTALS.search(l):
            free |= {value(x) for l_ in [l.translate(DIGITS)] if TOTALS.search(l_) for x in NUMBER.findall(l_)}
    for table in some:
        cells = {}
        for n, r in enumerate(table.rows):
            for i in table.figures:
                if value(r[i]) is not None:
                    cells.setdefault(value(r[i]), set()).add((n, i))
        about = mentions(table, question)
        for line in re.split(r"\n\s*\n", text):
            first, other = (check(table, cells, free, line, about, question, way, quotes is None) for way in (True, False))
            why = other if other is not None and (other or early(table, cells, free, line)) else first if other is None else ""
            if why and (first or early(table, cells, free, line)):
                return why
    for l in lines:  # a total has the unit of its column
        m = re.match(r"(?:- )?(.+?) ?\(([^()]+)\): (?:count \d[\d,]*, )?total ([\d,.]*\d)(?:, average ([\d,.]*\d))?", l)
        for x in NUMBER.finditer(text) if m and unit(m[2]) is not None else ():
            own = unit(text[x.end():x.end() + 14])
            if value(x[0]) in {value(m[3]), value(m[4] or "")} - {value(x) for x in NUMBER.findall(question)} and own is not None and value(x[0]) not in {v for t in some for row in t.rows for v in map(value, row)} and own != unit(m[2]):
                return f"{x[0]} เป็นยอดของ '{m[1]} ({m[2]})' แต่คำตอบใช้คนละหน่วย"
    return ""


APART = re.compile("ส่วนต่าง|ผลต่าง|แตกต่าง|เปลี่ยนแปลง|เทียบ|กำไร")  # a column whose sign says over or under
FALLEN = re.compile("ต่ำกว่า|น้อยกว่า|ไม่ถึง(?=เป้า|งบ)|ขาด(?=เป้า|ไป|อีก|ทุน)|ติดลบ")
MOST = re.compile("(?:สูง|มาก|แพง|เยอะ|นาน|หนัก|ไกล|ใหญ่|ยาว)(?:ที่)?สุด")
LEAST = re.compile("(?:ต่ำ|น้อย|ถูก|เบา|ใกล้|เล็ก|สั้น)(?:ที่)?สุด")


def signed(s):
    x = value(s)
    return x if x is None else -x if re.match(r"\s*[฿$]?\s*[-−(]", s) else x


def not_first(text, lines, question):
    """Another row than the one with the most or the least of the column that is asked about, when every row was sent and one column fits."""
    if bool(MOST.search(question)) == bool(LEAST.search(question)) or any(re.match(r"only |from here on|\.\.\.|INCOMPLETE|NOT ", l) for l in lines):
        return ""
    for t in tables(lines):
        table = Table(*t)
        below, over = FALLEN.search(question), re.search("เกิน(?!ไป)|สูงกว่า|มากกว่า", question)
        columns = {i for i in table.figures if APART.search(table.heads[i])} if below or over else table.columns(question)
        if len(columns) != 1:
            continue
        i, few = next(iter(columns)), bool(LEAST.search(question)) != bool(below)
        rows = {n for n, r in enumerate(table.rows) if signed(r[i]) is not None}
        for _, _, some in mentions(table, question):
            rows = rows & some or rows
        best = (min if few else max)(signed(table.rows[n][i]) for n in rows) if rows else None
        said = mentions(table, re.sub(r"\[.*?\]", " ", text))
        named = set().union(*(x[2] for x in said)) & rows
        if said and named and not any(signed(table.rows[n][i]) == best for n in named):
            first = next(n for n in sorted(rows) if signed(table.rows[n][i]) == best)
            who = next((c for j, c in enumerate(table.rows[first]) if j not in table.figures), "").split(" #")[0]
            return f"ในตาราง '{table.heads[i]}' ที่{'น้อย' if few else 'มาก'}ที่สุดเป็นของ {who} {table.rows[first][i]}"
    return ""


def early(table, cells, free, text):
    """Whether a figure of the table stands before every name, as in 70 บาทสำหรับกะปิ."""
    found = mentions(table, text)
    return any(value(m[0]) in cells and value(m[0]) not in free and m.end() <= found[0][0] for m in NUMBER.finditer(text)) if found else False


def check(table, cells, free, text, about, question, ahead, rows_only=False):
    """The first figure that stands wrong when every name is read as said before its figures, or after them; None when the names can't be read that way."""
    named = mentions(table, text)
    found = groups(named, text)
    spots = [(m.start(), m.end(), value(m[0])) for m in NUMBER.finditer(text) if not any(a <= m.start() < b for a, b, _ in named)]  # not the 4 of ชั้น 4
    if not spots:
        return ""
    if not ahead and (not found or any(s[2] in cells and s[2] not in free and not any(g[0][0] >= s[1] and not any(s[1] <= z[0] < g[0][0] for z in spots) for g in found) for s in spots)):
        return None
    asked = [x for g in groups(about, question) for x in g]
    label, last = set(), 0
    bare = "".join(" " if any(a <= i < b for a, b, _ in named) else c for i, c in enumerate(text))  # the words between the names
    for k, (a, b, n) in enumerate(spots):
        behind = [g for g in found if g[-1][1] <= a]
        before = [g for g in found if g[0][0] >= b]
        if ahead:
            names = behind[-1] if behind else []
        else:
            names = before[0] if before else []
        start = names[-1][1] if ahead and names else 0
        end = min([g[0][0] for g in found if g[0][0] >= b] or [len(text)]) if ahead else len(text)
        here = [s for s in spots if start <= s[0] < end] if ahead else [spots[k]]
        new = table.columns(table.without_unit(bare[last:a]) if last else bare[:a])
        label, last = new or label, b
        if n not in cells or n in free or n == len({t[:2] for t in named if t[0] >= b}) and table.unit(text[b:b + 14]) not in table.units.values():  # 2 วิชา, and two follow
            continue
        if re.search(r"(?:อื่น|เทียบกับ|แทนที่จะ|แทน)[^\n]{0,40}$", text[start:a]):
            continue  # 5 บาท เทียบกับ 40 บาท, รุ่นอื่นที่ประกัน 1 ถึง 2 ปี: a figure of a row that is not named
        own = table.unit(text[b:b + 14])
        behind_it = {i for i in table.figures for h in [plain(re.sub(r"\(.*?\)", "", table.heads[i]))] if len(h) > 3 and plain(text[b:b + 20]).startswith(h)}  # 4 หน่วยกิต
        has_unit = {i for i, u in table.units.items() if u == own} if own is not None else set()
        columns = label = behind_it or label
        new = behind_it or new
        if has_unit and not columns & has_unit:
            columns = has_unit if not new else columns
        rows = set().union(*(x[2] for x in names)) if names else set()
        if names and len(names) == len(here) > 1 and len({unit(text[s[1]:s[1] + 14]) for s in here[-1:]}) == 1:
            rows = names[here.index(spots[k])][2]
        if not rows and not found and asked:
            rows = set().union(*(x[2] for x in asked))
            rows = set.intersection(*(x[2] for x in asked)) or rows
        if rows and asked and names:  # ม.ค. alone, when ตรัง was asked about
            both = [rows & x[2] for x in asked if rows & x[2]]
            rows = set.intersection(rows, *both) or rows if both else rows
        if rows and names and ahead:  # a name said before narrows the later one: ตรัง ม.ค. ..., ก.พ. ...
            for g in found:
                if g[-1][1] <= names[0][0]:
                    for x in g:
                        rows = rows & x[2] or rows
        if names and ahead and re.search(r"กว่า\s*$", text[:names[0][0]]):  # A เร็วกว่า B 5 นาที แต่แพงกว่า คือ 65 บาท: A again
            rows = rows.union(*(x[2] for g in found if g[-1][1] <= names[0][0] for x in g))
        spot = cells[n]
        if columns and any(i in columns and (not rows or r in rows) for r, i in spot):
            wrong = [i for r, i in spot if i in columns and (not rows or r in rows)]
            if own is not None and all(i in table.units and table.units[i] != own for i in wrong):
                return f"{text[a:b]} ในตารางเป็น '{table.heads[wrong[0]]}' แต่คำตอบใช้คนละหน่วย"
            continue
        in_row = [(r, i) for r, i in spot if not rows or r in rows]
        if in_row and not columns:
            other = {table.units.get(i) for _, i in in_row}
            if rows and (names or rows_only) and isinstance(own, int) and all(isinstance(u, int) for u in other) and own not in other:
                return f"{text[a:b]} ในตารางเป็น '{table.heads[in_row[0][1]]}' แต่คำตอบใช้คนละหน่วย"
            continue
        if in_row:
            if new or has_unit and not any(i in has_unit for _, i in in_row):  # a head carried on from the figure before is no proof when the unit fits
                return f"{text[a:b]} ในตารางเป็น '{table.heads[in_row[0][1]]}' ไม่ใช่ '{table.heads[min(columns)]}'"
            continue
        if rows and (names or not found):
            r, i = min((r, i) for r, i in spot)
            whose = next((c for j, c in enumerate(table.rows[r]) if j not in table.figures), "").split(" #")[0]
            if not columns or any(i in columns for _, i in spot) or new or has_unit:
                return f"{text[a:b]} ในตารางเป็น '{table.heads[i]}' ของ {whose}"
    return ""



MINUS = re.compile("ขาดทุน|ติดลบ|ลบ(?!ล้าง)|ลด|หัก|ต้นทุน|ต่ำกว่า|น้อยกว่า|น้อยลง|เกินงบ|ใช้เกิน|หายไป|หาย|ขาด(?!ว่า)|ค่า(?!ส่วนต่าง|เฉลี่ย|ผล|ความ|ที่|เป็น)[ก-๙]|จ่าย|ถอน|เป็นหนี้|ค้าง|คืน|ใต้|โอนออก|เบิก|ชำระ|เสีย")
SIGNED = re.compile(r"(?<![\w.)\-/])[-−](?=\d)")


def signs(text, lines, question):
    """A minus sign that was lost, or made up. It may go only with a word that says the same: ขาดทุน 350 บาท is -350, กำไร 350 บาท is not."""
    text = re.sub(r"\[.*?\]", " ", text.translate(DIGITS).replace("ํา", "ำ"))
    held = {True: {}, False: {}}  # below nothing or not: the figure and the lines that hold it
    for n, l in enumerate("\n".join(lines).translate(DIGITS).split("\n")):
        l = re.sub(r"(?:^|(?<=\|))\(([\d,.]+)\)(?=\||$)", r"-\1", l)  # (500) in a cell, as in accounts
        for m in re.finditer(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", l):
            held[bool(SIGNED.search(l[max(0, m.start() - 2):m.start() + 1]))].setdefault(value(m[0]), set()).add(l)
    names = [c for l in lines if "|" in l for c in l.split("|") if len(plain(c)) > 2 and value(c) is None]
    about = {plain(c) for c in names if plain(c) in plain(text)} or {plain(c) for c in names if plain(c) in plain(question)}
    near = lambda some: {l for l in some if any(a in plain(l) for a in about)} if about else some
    for m in re.finditer(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", text):
        below, above = (held[way].get(value(m[0]), set()) for way in (True, False))
        below, above = near(below) or below, near(above) if near(below) else above
        minus = bool(SIGNED.search(text[max(0, m.start() - 2):m.start() + 1]))
        said = re.split(r"\d|\n", text[:m.start()])[-1] + re.split(r"\d|\n| และ| ส่วน", text[m.end():])[0]
        if below and not above and not minus and not MINUS.search(said) and (re.search("กำไร", said) or not MINUS.search(question)):
            return f"ในไฟล์เป็น -{m[0]} แต่คำตอบไม่มีเครื่องหมายลบ"
        if above and not below and FALLEN.search(said) and not re.search("ไม่(?:ได้)?(?:ต่ำกว่า|น้อยกว่า|ขาด|ติดลบ)", said):
            for heads, rows in tables(lines):
                if any(APART.search(heads[i]) and value(c) == value(m[0]) for r in rows for i, c in enumerate(r) if not about or any(plain(x) in about for x in r)):
                    return f"ในไฟล์เป็น {m[0]} ไม่ติดลบ แต่คำตอบว่า{FALLEN.search(said)[0]}"
        if above and not below and (minus or re.search("ขาดทุน|ติดลบ", said) and not re.search("ไม่(?:ได้)?(?:ขาดทุน|ติดลบ)|ค่าใช้จ่าย|รายจ่าย", said) and any("กำไร" in l for l in lines) and not any("ขาดทุน" in l for l in above)):
            return f"ในไฟล์เป็น {m[0]} ไม่ติดลบ แต่คำตอบว่าติดลบ"
    return ""
