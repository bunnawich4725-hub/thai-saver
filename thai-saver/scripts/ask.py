#!/usr/bin/env python3
"""thai saver Demo: picks the few lines of a data file that a question needs, so no model has to read the file.

ask.py FILE "question"            the matching rows, figures or paragraphs
ask.py FILE table                 the whole file, compact (for several questions in one chat)
ask.py FILE get NAME [NAME ...]   rows by name
ask.py FILE top EXPR [--low] [-n 5] [--in TEXT]    highest or lowest
ask.py FILE where "COND" [--in TEXT]               rows where COND is true, with a count
ask.py FILE sum EXPR [--in TEXT]                   count, total, average
ask.py FILE sum EXPR --by FIELD [--in TEXT]        the same for every value of FIELD, such as every supplier
ask.py big FILE "request"         summarise or translate a very long file in pieces (other models)
ask.py rows FILE "TASK" ...       one simple job on every row (other models), see rows.py
With no arguments, the same words are read from stdin. FILE may be left out when it is clear which file is meant.
EXPR and COND use field names: (ราคาขาย - ต้นทุน) * ขายต่อเดือน, คงเหลือ < จุดสั่งซื้อ
--in keeps only rows that contain TEXT, such as a kind of item, a group or a supplier. --sheet NAME reads one Excel sheet. --haiku summarises with the cheapest model.
"""
import datetime, difflib, json, math, os, re, shlex, subprocess, sys, types
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from query import averages, counted, narrow
from reader import EXCEL, FILES, Sheet, broken_json, clean, json_of, read_text, readable, split_totals, tables
import kept
from paper import DOCS, Paper, WHOLE as WHOLE_PAPER, answer as ask_paper, read as read_paper, table_of
from dates import cell_date, column, today
from marks import DASH, explained
import guard
from said import difference, reworded, rows_told, share, stands_for
from spell import closest, perhaps, split
from thai import DIGITS, NOT, cut, norm, scope
from worth import STOCK, counts, known, pieces, worth

NUM = r"-?\d[\d,]*(?:\.\d+)?"
COMMON, CHANGES = ("ใช้บ่อย", "ข้อมูลร้าน", "เงื่อนไข"), "เปลี่ยนล่าสุด"
WORDS = {  # question word: words to look for in field names
    "ราคา|บาท|แพง|ถูก|เท่าไ": "ราคา|price", "เหลือ|สต็?๊?[อ็]?[กค]|ใกล้หมด|มีของ|ของหมด": "คงเหลือ|เหลือ|สต|stock|qty",
    "ทุน|กำไร|margin|profit": "ทุน|cost|ส่ง", "กำไร|margin|profit": "ราคาขาย|ราคาปลีก|price",
    "ขายดี|ขายได้|ขายออก|ยอดขาย": "ขายต่อ|ยอดขาย|sold|sales", "สั่ง|เติมของ|ใกล้หมด|ของหมด": "จุดสั่ง|reorder|คงเหลือ|สต|stock"}
RANK = (r"สุด|เรียง|อันดับ|รวม|ทั้งหมด|ทุก|เฉลี่ย|กี่รายการ|กี่อย่าง|กี่ตัว|กี่แห่ง|กี่ราย|กี่คน|กี่สาขา|กี่เส้นทาง|กี่ชนิด|อะไรบ้าง|ไหนบ้าง|ตัวไหน|อันไหน|แบบไหน|รุ่นไหน|สินค้าไหน|อะไรที่|มีอะไร"
        r"|ต่ำกว่า|น้อยกว่า|มากกว่า|สูงกว่า|เกิน|ไม่ถึง|ใกล้หมด|ขายดี|บ้าง|most|least|highest|lowest|cheapest|total|average|all |which|under|over|below|above")
WHOLE = int(os.environ.get("ASK_WHOLE", 4500))  # a file this small (tokens) is sent whole
BULK = r"ทุกแถว|ทีละแถว|ทุกข้อความ|ทุกรีวิว|แยกหมวด|จัดหมวด|แยกรีวิว|แยกความเห็น|ติดป้าย|แปลทุก|แปลทีละ|แต่ละแถว|classify|label|each row|every row"
TRANSLATE = r"แปล(?!ว่า|ก|ง)|translate"  # แปลว่าอะไร asks what something means
ALL = r"สรุป|ไหนบ้าง|ทั้งไฟล์|ทั้งหมด|ทุก(?:ข้อ|ชุด|หัวข้อ|เรื่อง|บท|ส่วน|หน้า)|กี่(?:ข้อ|ครั้ง|คน|เรื่อง)|เรียบเรียง|summar"
FIGURE = r"รวม|ยอด|มูลค่า|เฉลี่ย|กี่|นับ|จำนวน|sum|total|average|how many|count"  # asks for figures per group
# a figure per group does not answer these: a condition on the rows, or one item of the group
PICKED = (r"ใกล้หมด|ของหมด|หมดสต|หมดแล้ว|ต่ำกว่า|น้อยกว่า|มากกว่า|สูงกว่า|เกิน|ไม่ถึง|ขึ้นไป|ลงมา|ต้องสั่ง|ต้องเติม|ที่ไม่(?!ใช่)|แพง|ถูก|[<>≤≥]|below|above|under |over |less than|more than"
          r"|(?:สินค้า|ตัว|อัน|รุ่น|ของ|รายการ|ชิ้น)(?:ไหน|ใด|อะไร)|อะไรบ้าง")
OUT = r"หมดสต|ของหมด|สินค้าหมด|(?<!ทั้ง)หมด(?:แล้ว|กี่|เกลี้ยง)|(?:ไหน|อะไร|ที่|ตัว|ชิ้น|รายการ)หมด(?!อายุ)|เหลือ\s*(?:เป็น\s*)?(?:0|ศูนย์)(?![\d.,])|sold.?out|out of stock"
SELL = r"(?<!ที่)ขาย.{0,60}?หมด(?!แล้ว|อายุ).{0,20}?ได้"  # "if all of it sells, how much money": the value of the stock, not what is sold out
LIMITS = {r"ไม่เกิน|<=|≤": "<=", r"ไม่ต่ำกว่า|ไม่น้อยกว่า|ตั้งแต่|>=|≥": ">=", r"น้อยกว่า|ต่ำกว่า|ไม่ถึง|<|below|under|less than": "<", r"มากกว่า|สูงกว่า|เกิน|>|above|over|more than": ">"}
# conditions that limits() may miss: they must not be passed over in silence
CONDITION = (r"ไม่เกิน|ไม่ต่ำกว่า|ไม่น้อยกว่า|ไม่ถึง|น้อยกว่า|ต่ำกว่า|มากกว่า|สูงกว่า|เกิน|ขึ้นไป|ลงมา|ระหว่าง|หมดอายุ|วันที่|<=|>=|[<>≤≥]|(?:below|above|under|over|less than|more than|between)(?![a-z])"
             r"|(?:เดือน|ปี)\s*\d+|มกรา|กุมภา|มีนา|เมษา|พฤษภา|มิถุนา|กรกฎา|สิงหา|กันยา|ตุลา|พฤศจิกา|ธันวา|เมื่อวาน|สัปดาห์|ไตรมาส|เดือนที่แล้ว|เดือนก่อน|ปีที่แล้ว|ปีก่อน")
# asks for one figure and for no list of rows: then the rows stay out of the answer
FIGURE_ONLY = r"รวม|เฉลี่ย|มูลค่า|กี่|นับ|ผลบวก|total|average|sum|how many|count"
LISTS = (r"อะไร|ไหน|ใด|บ้าง|ใคร|รายชื่อ|รายละเอียด|แสดง|ลิสต์|เรียง|อันดับ|สุด|สรุป|แต่ละ|แยก|แบ่ง|ทีละ|เทียบ|ต่างกัน|ทำไม|วิเคราะห์|แนะนำ|ควร|ชื่อ|ตาราง|ตรวจ|เช็[คก]|พร้อม"
         r"|which|what are|list|show|each|every|rank|compare|top|why|name")
KINDS = r"สาขา|หมวด|กลุ่ม|ประเภท|ชั้น|โซน|branch|group|category|zone"  # fields whose numbers are names
# the skill's own lines start with these; a line of the file that does gets a mark in front
OURS = re.compile(r"(?m)^(?=[ \t]*(?:FILE|HELP|REQUEST|CHECK|UNIT|WARNING|INCOMPLETE|BIG FILE|NO DATA|NO FIGURE|READ AS|ROW JOB|JOB DONE|LEFT OUT|COUNTED AS 0|SHEETS NOT|NOT [A-Z]{2,})\b)")
OTHER = (".xls", ".doc", ".rtf", ".odt", ".pptx", ".numbers", ".ods")  # known, but not readable here


def tokens(s):  # fitted to measured counts; Thai letters cost about three times Latin ones
    th = len(re.findall(r"[\u0E00-\u0E7F]", s))
    return round(th * 1.19 + (len(s) - th) * 0.37)


def num(s):
    return float(s.replace(",", ""))


GONE = {"หมด", "ของหมด", "สินค้าหมด", "หมดแล้ว", "หมดสต็อก", "หมดสต๊อก", "soldout", "outofstock"}
NONE = {"", "na", "nan", "null", "none", "nil", "ไม่มี", "ไม่มีข้อมูล", "ไม่ระบุ", "ไม่ทราบ", "ยังไม่ระบุ"}  # norm() turns - and ? into ""
BAHT, MONEY = {"฿", "บาท", "บ.", "บ", "thb", "baht", ".-", "-"}, "฿$€£¥"
# next to a bare number these change what it means, so "24" and "2 โหล" are never added up
SCALE = r"โหล|คู่|กุรุส|ลัง|กล่อง|แพ็?[คก]|ห่อ|มัด|พาเลท|กระสอบ|ร้อย|พัน|หมื่น|แสน|ล้าน|%|เปอร์เซ็นต์|^k$|^m$|dozen|pair|box|pack|case|carton|percent|thousand|million"

ONE = {"ชิ้น", "อัน", "ตัว", "pcs", "pcs.", "pc", "pc.", "piece", "pieces"}  # words for one single piece: these count alike


def cell(text, sold_out=False):
    """What one cell holds: ("number", value, unit), ("zero",), ("none",) when nothing was filled in, or ("words",)."""
    k = norm(text)
    if k in GONE:
        return ("zero",) if sold_out else ("none",)
    if k in NONE or text.startswith("#"):
        return ("none",)
    if re.fullmatch(rf"[฿]?\(\d[\d,]*(?:\.\d+)?\)", text):  # (500) in accounts is minus 500
        return "number", -num(text.strip("฿()")), ""
    m = re.fullmatch(rf"([^\d\s-]*)\s*({NUM})\s*(\D*)", text)
    if not m or m[1].lower() not in ("", "thb") and m[1] not in MONEY:
        return ("words",)
    unit = m[3].strip().lower()
    if unit and unit not in BAHT and not re.search(r"[^\W\d_]|%", unit):
        return ("words",)  # a range, a + or a bracket
    unit = "บาท" if unit in BAHT else unit
    front = "บาท" if m[1].lower() in ("฿", "thb") else m[1]
    return "number", num(m[2]), front if unit in ("", front) else f"{front} {unit}".strip()


def few(names, n=30):
    names = list(names)
    return ", ".join(names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def quiet(text):
    """Text of the file, so that none of its lines looks like an order of the skill."""
    return OURS.sub("› ", text)


def fmt(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


EVERY = re.compile(r"ทุก(?:ๆ)?\s*(?:กอง|สาขา|แผนก|ฝ่าย|สำนัก|หน่วยงาน|หน่วย|ร้าน|คลัง|โกดัง|อาคาร|ตึก|ชั้น|ห้อง|จังหวัด|อำเภอ|เขต|โซน|ภาค|หมวดหมู่|หมวด|ประเภท|ชนิด|กลุ่ม|ยี่ห้อ|แบรนด์|รุ่น|ขนาด|สี|ทีม|โรงเรียน|หมู่บ้าน)(?=\s|$|รวม|มี|กี่|เท่า|ใช้|ได้|เป็น|แล้ว|คิด|เหลือ|เดือน|ปี|วัน|ต่อ|ละ|ตก|อยู่|จ่าย|ขาย|ซื้อ)")
LEAST = re.compile("(?:น้อย|ต่ำ|ถูก|สั้น|เบา|เล็ก)\\s*(?:ที่)?สุด|least|lowest|cheapest|fewest")


class Table:
    def __init__(self, fields, rows, common, changes):
        self.common, self.changes, self.warn = common, changes, []
        self.name, self.titles, self.totals, self.base, self.sheetcol, self.first = "", [], [], {}, None, ""
        self.parts, self.file, self.asked, self.valued = [], "", (None, None), (None, None)
        self.late = False  # does the question leave something out at its end, see thai.scope
        self.two = False  # are two groups compared, see said.compared
        self.given = None  # a formula that the words of the question stand for, see worth.pieces
        # move what every row repeats (units, prefixes, identical text) out of the rows
        self.shared, self.fields, self.label, self.rows = [], [], {}, {n: {} for n, _ in rows}
        self.num = {n: {} for n, _ in rows}
        self.raw, self.zero, self.units, self.why, self.mixed = {}, {}, {}, {}, {}
        self.counts = []  # fields that answer "how many glasses", also when every row says 1
        self.dates, self.part = None, False  # is the first column a date; were rows cut away for a period or a range
        self.marked = {}  # by field: rows whose mark the question explains as sold out
        # by field: cells as written, rows sold out, rows with a unit where others have none, why it can't be calculated, rows and numbers by unit when units differ
        for f in fields:
            vals = {n: r[f].strip() for n, r in rows if r.get(f, "").strip()}
            self.raw[f] = vals
            self.figures(f, vals)
            if not vals:
                continue
            if len(vals) == len(rows) > 3 and len(set(vals.values())) == 1:
                self.shared.append(f"{f}: {next(iter(vals.values()))}")
                continue
            m = {n: re.fullmatch(rf"(\D*?)({NUM})(?:\s*(\D*))?", v) for n, v in vals.items()}
            pre = {(x[1], x[3] or "") for x in m.values() if x}
            if all(m.values()) and len(pre) == 1:
                a, b = next(iter(pre))
                self.label[f] = f"{f} ({(a + '…' if a.strip() else '') + b.strip()})" if (a + b).strip() else f
                for n, x in m.items():
                    self.rows[n][f] = x[2]
            else:
                words = [v.split(" ", 1) for v in vals.values()]
                lead = {w[0] for w in words}
                cut = len(words) > 3 and len(lead) == 1 and all(len(w) == 2 for w in words)
                self.label[f] = f"{f} ({next(iter(lead))} …)" if cut else f
                for n, v in vals.items():
                    self.rows[n][f] = v.split(" ", 1)[1] if cut else v
            self.fields.append(f)
        self.calc = [f for f in self.raw if f not in self.why]  # fields a formula may use
        self.numeric = [f for f in self.fields if f in self.calc and sum(f in v for v in self.num.values()) > len(rows) / 2]
        self.note, done = {}, set()
        for date, n, text in sorted(changes, reverse=True):  # newest first
            hit = [f for f in self.fields if f in text]
            f = max(hit, key=len) if hit else None
            if n not in self.rows:
                self.warn.append(f"CHECK: change for unknown name: {date} | {n} | {text}")
                continue
            self.note.setdefault(n, []).append(f"{date} {text}")
            if not f or (n, f) in done:
                continue
            done.add((n, f))
            found = re.findall(NUM, text.replace(f, "", 1))
            if len(found) == 1 and "%" not in text and re.search(rf"(?:เป็น|=|:)\s*{NUM}", text):
                self.rows[n][f], self.num[n][f] = found[0], num(found[0])
                self.zero.get(f, set()).discard(n)
            else:
                self.note[n][-1] = "NOT YET APPLIED TO THE NUMBER: " + self.note[n][-1]

    def figures(self, f, vals):
        """Reads the numbers of one field, or notes why it has none to calculate with."""
        got = {n: cell(v, bool(re.search(STOCK, f.lower()))) for n, v in vals.items()}
        nums, words = {n: x for n, x in got.items() if x[0] == "number"}, [n for n, x in got.items() if x[0] == "words"]
        zero, units = {n for n, x in got.items() if x[0] == "zero"}, Counter(x[2] for x in nums.values())
        if not nums or len(words) >= len(nums) + len(zero):
            self.why[f] = "it holds words, not numbers" if words else "it has no numbers"
            return
        named = [u for u in units if u]
        if len(named) > 1 and not ONE.issuperset(named) or named and units[""] and re.search(SCALE, named[0]):
            say = [f"{c} rows '{u}'" if u else f"{c} rows with no unit" for u, c in units.most_common(6)]
            self.why[f] = "its rows use different units (" + ", ".join(say) + (", ..." if len(units) > 6 else "") + "), which can't be added or compared as they stand"
            self.mixed[f] = {u: {n: x[1] for n, x in nums.items() if x[2] == u} for u in units}
            return
        if len(units) > 1:
            self.units[f] = {n: x[2] for n, x in nums.items()}
        self.zero[f] = zero
        for n in vals:
            if n in nums or n in zero:
                self.num[n][f] = nums[n][1] if n in nums else 0.0

    def by_date(self):
        """Is the first column a date? Then the 10 of 10/12/2569 names nothing."""
        if self.dates is None:
            self.dates = bool(self.rows) and column({n: self.base.get(n, n) for n in self.rows}, today()) is not None
        return self.dates

    def cut(self, keep):
        """Keeps only these rows."""
        self.part = True
        some = lambda d: {n: v for n, v in d.items() if n in keep}
        self.rows, self.num = some(self.rows), some(self.num)
        self.raw = {f: some(v) for f, v in self.raw.items()}
        self.zero = {f: v & keep for f, v in self.zero.items()}
        self.mixed = {f: {u: some(v) for u, v in by.items()} for f, by in self.mixed.items()}
        self.note = some(self.note)

    def dated(self, f, n):
        return cell_date(self.base.get(n, n) if f == self.first else self.raw[f].get(n, ""), today()) is not None

    def told(self, zero, q):
        """Takes the marks the question explains as sold out for 0, in the fields for stock or else in those it names."""
        if not zero:
            return
        is_zero = lambda x: (x.lower() if x not in DASH else "-") in {z.lower() for z in zero}
        some = [f for f in self.raw if re.search(STOCK, f.lower())] or [f for f in self.calc if norm(re.sub(r"\(.*", "", f)) in norm(q)]
        for f in some:
            hit = {n for n in self.rows if f in self.calc and f not in self.num[n] and is_zero(self.raw[f].get(n, ""))}
            for n in hit:
                self.num[n][f] = 0.0
            if hit:
                self.marked[f] = hit

    def unsaid(self, used, names, n=30, asked=(), every=()):
        """What the reader has to know about figures from these fields: rows left out, rows taken as 0, units missing.
        asked: fields of a condition that chose the names out of every; a cell with no number there may belong too."""
        some, out = list(names), []
        for f in dict.fromkeys(used):
            names = list(every) if f in asked and every else some
            gone = [x for x in names if f not in self.num[x]]
            zero = [x for x in names if x in self.zero.get(f, ())]
            units = self.units.get(f, {})
            with_ = [x for x in names if units.get(x)]
            named = Counter(units[x] for x in with_)
            if gone:
                out.append(self.gone(f, gone, names, n))
            told = [x for x in names if x in self.marked.get(f, ())]
            if told:
                what = ", ".join(dict.fromkeys(repr(self.raw[f][x]) if x in self.raw[f] else "blank" for x in told))
                out.append(f"COUNTED AS 0: {len(told)} rows where {f} is {what}, as the question says: {few(told, n)}")
            if zero:
                out.append(f"COUNTED AS 0: {len(zero)} rows where {f} says sold out (หมด): {few(zero, n)}")
            bare = [x for x in names if units.get(x) == ""]
            if len(named) > 1:
                each = [f"'{u}' {c} rows, total {fmt(sum(self.num[x][f] for x in with_ if units[x] == u))}" for u, c in named.most_common()]
                each += [f"no unit {len(bare)} rows, total {fmt(sum(self.num[x][f] for x in bare))}"] if bare else []
                out.append(f"UNIT: {f} is written in different words ({'; '.join(each)}); all were counted as single pieces and added together. Say so")
            elif with_ and bare:
                out.append(f"UNIT: {f} is written with '{next(iter(named))}' in {len(with_)} rows and with no unit in the others; all were read as the same unit. Say so: {few(with_, n)}")
        return out

    def gone(self, f, gone, names, n):
        kinds = Counter(self.raw[f].get(x) or "blank" for x in gone)
        return f"LEFT OUT: {len(gone)} of {len(names)} rows have no number in {f} ({few((f'{k}: {c}' for k, c in kinds.most_common()), 5)}). They are not in the figures and were not taken as 0. Tell the user this and which: {few(gone, n)}"

    def head(self):
        return "ชื่อ|" + "|".join(self.label[f] for f in self.fields)

    def row(self, n):
        return quiet(n + "|" + "|".join(self.rows[n].get(f, "-") for f in self.fields))

    def notes(self, names):
        return [f"* {n}: {t}" for n in names for t in self.note.get(n, [])]

    def table(self, names=None):
        names = list(names or self.rows)
        return [self.head()] + [self.row(n) for n in names] + self.notes(names)

    def pack(self):
        return ["# START"] + self.common + self.about() + [f"ทุกรายการ {s}" for s in self.shared] + ["# MIDDLE"] + [self.head()] + [self.row(n) for n in self.rows] + ["# END"] + self.notes(self.rows) + self.warn

    def about(self):
        """What stands around the table: the text above it and the file's own total rows."""
        return [f"above the table: {t}" for t in self.titles] + [f"total row written in the file (not counted as an item): {t}" for t in self.totals[:12]]

    def within(self, text):
        k = norm(text)
        out = [n for n in self.rows if k in norm(n)]
        return out or [n for n, r in self.rows.items() if any(k in norm(v) for v in r.values())]

    def value(self, expr):
        """EXPR as a function of a row; None where a number is missing. Raises ValueError unless every word of it is a field or a number."""
        text, used = expr.translate(DIGITS), []
        for x, y in ("−", "-"), ("×", "*"), ("÷", "/"), ("≤", "<="), ("≥", ">="):
            text = text.replace(x, y)
        short = Counter(norm(re.sub(r"\(.*?\)", "", f)) for f in self.raw)
        names = {f.lower(): f for f in self.raw}
        for f in self.raw:  # "ราคา" for the field "ราคา (บาท)"
            k = re.sub(r"\s*\(.*?\)\s*", "", f)
            if k and short[norm(k)] == 1:
                names.setdefault(k.lower(), f)

        def field(m):
            f = names[m[0].lower()]
            if f in self.why:
                raise ValueError(f"cannot calculate '{expr}': {f} can't be used because {self.why[f]}. Nothing was calculated; tell the user why")
            if f not in used:
                used.append(f)
            return f" v[{used.index(f)}] "
        edge = lambda k: (r"(?<![A-Za-z0-9_])" if re.match(r"\w", k, re.A) else "") + re.escape(k) + (r"(?![A-Za-z0-9_])" if re.search(r"\w$", k, re.A) else "")
        code = re.sub("|".join(edge(k) for k in sorted(names, key=len, reverse=True)) or "$^", field, text, flags=re.I)
        known = r"v\[\d+\]|(?<![\w.])\d[\d,]*(?:\.\d+)?(?![\w.])|<=|>=|==|!=|[-+*/()<>]|\band\b|\bor\b"
        odd = [x.strip() for x in re.sub(known, "\n", code).split("\n") if x.strip()]
        if re.search(r"\*\s*\*|/\s*/", code):
            raise ValueError(f"cannot calculate '{expr}': only + - * / and comparisons are worked out")
        if odd or not used:
            near = [f for x in odd for f in self.raw if len(norm(x)) > 1 and (norm(x) in norm(f) or difflib.SequenceMatcher(None, norm(x), norm(f)).ratio() > 0.6)]
            raise ValueError(f"cannot calculate '{expr}': " + (f"no field is called {', '.join(repr(x) for x in odd)}" if odd else "it names no field") + ". Nothing was calculated. "
                             + (f"Did you mean {', '.join(dict.fromkeys(near))}? " if near else "") + "Number fields: " + ", ".join(self.calc))
        code = compile(re.sub(r"(\d),(?=\d{3})", r"\1", code).strip(), "expr", "eval")

        def get(n):
            v = [self.num[n].get(f) for f in used]
            if None in v:
                return None
            try:
                return eval(code, {"__builtins__": {}}, {"v": v})
            except ZeroDivisionError:
                return None
            except OverflowError:
                raise ValueError(f"cannot calculate '{expr}': the numbers are too large")
        return get, used

    def ranked(self, expr, names, low=False):
        get, used = self.value(expr)
        v = [(n, get(n)) for n in names]
        if any(x[1] is not None and not math.isfinite(x[1]) for x in v):
            raise ValueError(f"cannot calculate '{expr}': the numbers are too large")
        return sorted([x for x in v if x[1] is not None], key=lambda x: x[1], reverse=not low), used

    def kinds(self, by, names):
        """The rows of every value of one field, the first column included: {value: rows}."""
        out, said = {}, {}
        for n in names:
            v = " ".join((self.base.get(n, n) if by == self.first else self.raw[by].get(n, "")).split()) or "(blank)"
            out.setdefault(said.setdefault(v.lower(), v), []).append(n)
        return out

    def grouped(self, by, exprs, names, mean=False, most=60):
        """Count and totals for every value of a field, largest first. Exact: every group is worked out here."""
        of = guard.money(self)
        exprs = [y for x in exprs for y in ([of[x]] if of.get(x) and of[x] not in exprs else []) + [x]]  # money beside a bare price
        got = [self.value(x) for x in exprs]
        val = {n: [get(n) for get, _ in got] for n in names}

        def cells(rows):
            out = [str(len(rows))]
            for i in range(len(exprs)):
                v = [val[n][i] for n in rows if val[n][i] is not None]
                some = f" ({len(v)} of {len(rows)} rows)" if v and len(v) < len(rows) else ""
                out += [(fmt(sum(v)) if v else "no number") + some] + ([fmt(sum(v) / len(v)) if v else "-"] if mean else [])
            return "|".join(out)
        size = lambda rows: sum(val[n][0] or 0 for n in rows) if exprs else len(rows)
        kinds = sorted(self.kinds(by, names).items(), key=lambda x: -size(x[1]))
        out = [f"GROUPS by {by}: {len(kinds)}, over {len(names)} rows, largest first",
               f"{by}|rows" + "".join(f"|total {x}" + (f"|average {x}" if mean else "") for x in exprs)]
        out += [f"{k}|{cells(rows)}" for k, rows in kinds[:most]]
        if len(kinds) > most:
            out.append(f"({len(kinds) - most} more groups together)|" + cells([n for _, rows in kinds[most:] for n in rows]))
        if self.two and len(kinds) == 2 and len(exprs) == 1:
            when = lambda rows: min(filter(None, (cell_date(self.base.get(n, n) if f == self.first else self.raw[f].get(n, ""), today()) for n in rows for f in [self.first, *self.raw] if f)), default=None)
            order = sorted(kinds, key=lambda x: when(x[1])) if by in ("ช่วง", "เดือน") else kinds
            out += difference([k for k, _ in order], [size(rows) for _, rows in order], order is not kinds)
        bare = [x for x in exprs if x in of]
        note = [f"CHECK: total {', '.join(bare)} adds up prices of one, not money" + ("" if of[bare[0]] else ". It is not certain which column tells how many")] if bare else []
        return out + ["(all)|" + cells(names)] + note + self.unsaid([f for _, used in got for f in used], names, 12)

    def by(self, name):
        """The field a person means by this name."""
        plain = lambda f: norm(re.sub(r"\(.*?\)", "", f))
        every = list(dict.fromkeys([self.first, *self.raw])) if self.first else list(self.raw)
        hit = [f for f in every if f.lower() == name.lower()] or [f for f in every if plain(f) == norm(name)]
        if len(hit) != 1:
            raise ValueError(f"no single field is called '{name}'. Fields: " + ", ".join(every))
        return hit[0]

    def asked_by(self, q):
        """The field whose values the question wants figures for: แยกตามผู้ขาย, แต่ละผู้ขาย, ผู้ขายไหน...มากสุด. Returns it and the words that say so."""
        if not re.search(FIGURE + "|(?:ไหน|ใด).*ขาย(?:ดี|ได้)", q.lower()) or re.search(PICKED, re.sub(SELL, " ", q.lower()) if self.sell(q) else q.lower()) or self.match(q)[0] or "เฉพาะ" in q and not self.group(q)[1]:
            return None, ""
        for f in sorted(filter(None, [self.first, *self.raw]), key=len, reverse=True):
            k = re.escape(re.sub(r"\s*\(.*?\)", "", f).strip().lower())
            if f in self.numeric or len(k) < 2:
                continue
            m = re.search(rf"(?:แยก|แบ่ง|จัดกลุ่ม|แต่ละ|ทุก|ราย|\bper|\bby|\beach)\s*(?:ออก)?\s*(?:ตาม|เป็น)?\s*(?:ราย|แต่ละ|กลุ่ม)?\s*(?:ชื่อ)?{k}|{k}(?:เจ้า|ราย|คน)?(?:ไหน|ใด|แต่ละ).*(?:สุด|รวม)", q.lower())
            if m and 1 < len(self.kinds(f, self.rows)) <= len(self.rows) * 0.6:
                return f, m[0]
        return None, ""

    def money(self):
        """The fields for cost, selling price and what is left, each None when it is missing or not clear."""
        of = lambda words, but="$^": [f for f in self.numeric if re.search(words, f.lower()) and not re.search(but, f.lower())]
        one = lambda *sets: next((x[0] for x in sets if len(x) == 1), None)
        return one(of("ทุน|cost")), one(of("ราคาขาย|ขายปลีก|ราคาปลีก"), of("ราคา|price", "ทุน|cost|ส่ง")), one(of(STOCK)) or (None if of(STOCK) else counts(self)), one(of("ขายต่อ|ขายได้|จำนวนขาย|sold"))

    def sell(self, q):
        """The formula for "if all of it sells, how much will it bring": ถ้าขายของวีออสหมดสต็อกจะได้เงินเท่าไหร่."""
        if not (re.search(SELL, q.lower()) and re.search(r"ถ้า|หาก|สมมติ|จะ\s*ได้", q)):
            return []
        cost, sale, left, _ = self.money()
        if "กำไร" in q:
            return [f"({sale} - {cost}) * {left}"] if cost and sale and left else []
        return [f"{sale} * {left}"] if sale and left else []

    def formulas(self, q):
        """Formulas the question writes out in brackets, or the value of the stock when it asks for that."""
        if self.given:
            return [self.given]
        out = []
        for x in re.findall(r"\(([^()]+)\)", q):
            x = re.sub(r"(?<=[\s\u0E00-\u0E7F])[xX](?=[\s\u0E00-\u0E7F])|คูณ(?:ด้วย|กับ)?", "*", x)
            if re.search(r"[-+*/×÷−]", x):
                try:
                    self.value(x)
                    out.append(" ".join(x.split()))
                except (ValueError, SyntaxError):
                    pass
        if out:
            return out
        if self.sell(q):
            return self.sell(q)
        asked = self.worth(q)
        if asked.on:  # value, cost, profit or sales of many rows, see worth.py
            return asked.sums
        cost, sale, _, sold = self.money()
        if re.search("กำไร|profit", q.lower()) and cost and sale:
            out.append(f"{sale} - {cost}")
            if sold and re.search("รวม|เดือน|ทั้งหมด|month|total", q.lower()):
                out.append(f"({sale} - {cost}) * {sold}")
        return out

    def worth(self, q):
        if self.valued[0] != q:
            self.valued = q, worth(self, q)
        return self.valued[1]

    def beside(self, q, pool):
        """What the reader has to know of a value, or of a column added up as it stands."""
        out = []
        for x in [] if self.sell(q) else self.worth(q).says:
            if isinstance(x, tuple):
                v, _ = self.ranked(f"{x[0]} * {x[1]}", pool)
                x = f"CHECK: '{x[0]}' was added up once for each row. If it is for one piece, the total is {x[0]} * {x[1]}: {fmt(sum(y for _, y in v))}. Say which one you give"
            out.append(x)
        return out

    def match(self, q):
        """Names the question mentions, best first; letters shared by many names count little."""
        k, names = norm(q), list(self.rows)
        if self.by_date():
            exact = [n for n in names if norm(self.base.get(n, n)) in k]
            return exact, [], 1.0 if exact else 0
        grams = {n: {norm(n)[i:i + 3] for i in range(max(1, len(norm(n)) - 2))} for n in names}
        df = Counter(g for s in grams.values() for g in s)
        w = {g: math.log((len(names) + 1) / c) + 0.1 for g, c in df.items()}
        best = sorted(((sum(w[g] for g in s if g in k) / sum(w[g] for g in s), n) for n, s in grams.items()), reverse=True)
        exact = [n for n in names if norm(n) in k]
        exact = [n for n in exact if not any(n != m and norm(n) in norm(m) for m in exact)]
        if self.base:  # the same name on several rows: every one of them counts
            exact += [n for n in names if self.base.get(n) in exact and n not in exact]
        near = [n for s, n in best if s >= max(0.45, best[0][0] * 0.6) and n not in exact] if best else []
        return exact, near[:8], best[0][0] if best else 0

    def scope(self, q):
        """The rows the question means, see thai.py."""
        if self.asked[0] != q:
            whole, q = q, EVERY.sub("ทั้งหมด", q)  # ทุกกอง leaves no row out, though some names hold the word กอง
            values = {f: v for f, v in self.raw.items() if f in self.why and f not in self.mixed or re.search(KINDS, f.lower())}
            bare = [re.sub(r"\(.*?\)", "", f) for f in self.raw]
            bare += [x for x in (re.sub(r"\s*(?:ต่อ|/).*", "", f) for f in bare) if len(x) > 3 and x not in bare]  # น้ำหนัก of น้ำหนักต่อชิ้น
            bare += known(self, q)
            about = [self.name, self.file, *self.parts, *(w for t in self.titles for w in t.split())]
            self.asked = whole, scope(q, {n: "" if self.by_date() else self.base.get(n, n) for n in self.rows}, values, [self.first, *self.raw, *bare], about, self.noun(), self.late)
        return self.asked[1]

    def noun(self):
        """What every row is, when the first heading says it: อู่ in ชื่ออู่. The word chooses no rows, though some names begin with it."""
        m = re.match(r"(?:ราย)?ชื่อ\s*(.{2,})|(.{2,}?)\s*name$", re.sub(r"\(.*?\)", "", self.first or "").strip().lower())
        return (m[1] or m[2]).strip() if m else ""

    def yes_no(self, q):
        """The rows a question means by a column of มี and ไม่มี: อู่ที่มีรถให้ยืม. Returns (rows, what to say, the question without it), or None."""
        for f, v in self.raw.items():
            said = {norm(x) for x in v.values()}
            if len(said) == 2 and any(a in said and "ไม่" + a in said for a in ("มี", "ได้", "ใช่", "ผ่าน", "เป็น")) and len(norm(f)) > 3:
                yes = min(said, key=len)
                m = re.search(rf"(ไม่\s*)?(?:{yes}|มี|เป็น)?\s*{re.escape(re.sub(r'[(].*?[)]', '', f).strip())}(\s*ไม่{yes})?", q)
                if m and re.match(rf"(?:ไม่\s*)?(?:{yes}|มี|เป็น)", m[0]) or m and m[2]:
                    want = "ไม่" + yes if m[1] or m[2] else yes
                    keep = {n for n in self.rows if norm(v.get(n, "")) == want}
                    return keep, f"{f} = {want}", q[:m.start()] + " " + q[m.end():]
        return None

    def group(self, q):
        """The words that name some of the rows, and those rows; nothing when the question means all of them or can't be read."""
        s = self.scope(q)
        return (s.said, [n for n in self.rows if n in s.rows]) if s.rows is not None else ("", [])


def split_md(text):
    out, name = [], None
    for l in text.splitlines():
        m = re.match(r"#{1,4} +(.+?)\s*$", l)
        if m:
            out.append((m[1], []))
        elif out:
            out[-1][1].append(l.strip())
        elif l.strip():
            out.append(("", [l.strip()]))
    return [(n, [x for x in b if x]) for n, b in out]


def grid(s):
    """A Sheet as a Table, or as text parts when it is one column of writing."""
    s = split_totals(s)
    head, rows = s.head, s.rows
    if not rows:
        return None
    if len(head) < 2:
        return [(f"row {i + 1}", r[0]) for i, r in enumerate(rows)]
    # a running number or a code says nothing in a question; the name column goes first
    named = next((i for i, h in enumerate(head) if i and re.search(r"^(?:ชื่อ|รายการ|สินค้า|รายละเอียด|name|item|product|description)", h.lower())), None)
    if not named and re.match(r"(?:ลำดับ|ที่|no\.?|#)$", head[0].lower()):  # only a running number in front: the first column of words that tells the rows apart
        named = next((k for k in range(1, len(head)) if len({r[k] for r in rows}) > len(rows) * 0.9 and sum(bool(re.search(r"[^\W\d_]", r[k])) for r in rows) > len(rows) * 0.9
                      and not re.search(r"วัน|เดือน|เวลา|date|time", head[k].lower())), None)
    if re.match(r"(?:ลำดับ|ที่$|no\.?$|#$|รหัส|sku|code|barcode|บาร์โค้ด|(?:item |product )?(?:id|code)$)", head[0].lower()) and named or named and len({r[0] for r in rows}) < len(rows) * 0.6:
        order = [named] + [i for i in range(len(head)) if i != named]
        head, rows = [head[i] for i in order], [[r[i] for i in order] for r in rows]
    seen, out, base = Counter(), [], {}
    for r in rows:
        r = [re.sub(r"\s*[\r\n]+\s*", " ", c).replace("|", "¦") if "\n" in c or "\r" in c or "|" in c else c for c in r]  # one row, one line
        n = r[0] or "(no name)"
        seen[n] += 1
        if seen[n] > 1:
            base[f"{n} #{seen[n]}"] = n
        out.append((n if seen[n] == 1 else f"{n} #{seen[n]}", dict(zip(head[1:], r[1:]))))
    t = Table(head[1:], out, [], [])
    t.name, t.titles, t.totals, t.base, t.warn, t.sheetcol, t.parts, t.first = s.name, s.titles, s.totals, base, s.warn, getattr(s, "sheetcol", None), s.parts, head[0]
    for f in head[1:]:  # 1, 2, 3 ... down the table: a figure of nothing
        if re.match(r"(?:ลำดับ(?:ที่)?|ที่|no\.?|#)$", f.lower()) and [t.num[n].get(f) for n, _ in out] == list(range(1, len(out) + 1)):
            t.numeric, t.calc = [x for x in t.numeric if x != f], [x for x in t.calc if x != f]
    return t


def joined(parts):
    """All parts as one text, each heading written once."""
    out, last = [], ""
    for h, b in parts:
        out.append((f"## {h}\n" if h and h != last else "") + b)
        last = h
    return "\n\n".join(out)


def load(path, sheet=None):
    """[(sheet name, Table or list of text parts)]; the name is empty unless the file has several tables."""
    if path.lower().endswith(DOCS):
        return [("", kept.read(path, read_paper))]
    found = tables(path, sheet)
    if found:
        out = [(s.name, grid(s)) for s in found]
        return [(n, d) for n, d in out if d]
    if path.lower().endswith(EXCEL):
        return []
    text = read_text(path)
    data = load_text(text)
    if isinstance(data, list) and data:
        found = json_of(text)
        data = Parts(data)
        data.warn = found.warn if found else broken_json(path, text)
    return [("", data)] if data else []


class Parts(list):
    """Text parts [(name, text)] with what the user has to be told of the file."""
    warn = ()


def load_text(text):
    found = json_of(text)
    if found:
        beside = [("beside the records", x) for x in cut("\n".join(f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in found.beside.items()), 1200, True)]
        name = lambda g, i: f"{g} {i + 1}" if g else f"record {i + 1}"
        return [(name(g, i), x) for g, rows in found.groups.items() for i, t in enumerate(map(readable, rows)) for x in cut(t, 1200, True)] + beside
    lines = [l for l in text.splitlines() if l.strip()]
    if lines and lines[0].strip() == "# START" and "# MIDDLE" in lines and "# END" in lines:  # a pack
        a, b = lines.index("# MIDDLE"), lines.index("# END")
        head = lines[a + 1].split("|")
        plain = [re.sub(r" \([^()]*\)$", "", h) for h in head]
        t = grid(Sheet("", [], plain, [(l.split("|") + [""] * len(plain))[:len(plain)] for l in lines[a + 2:b]])) if len(head) > 1 else None
        if t:
            t.label.update({f: h for f, h in zip(plain, head) if f in t.label})
            t.common = lines[1:a]
            for l in lines[b + 1:]:
                n, _, x = l.lstrip("* ").partition(": ")
                t.note.setdefault(n, []).append(x)
            return t
        text = "\n".join(lines[a + 1:b]) + f"\n## {CHANGES}\n" + "\n".join(lines[b + 1:])
    parts = split_md(text)
    info = [l.lstrip("- ") for n, b in parts if n in COMMON for l in b]
    changes = [tuple(p.strip() for p in l.lstrip("- ").split("|", 2)) for n, b in parts if n == CHANGES for l in b]
    items = [(n, b) for n, b in parts if n and b and n not in COMMON and n != CHANGES]
    info += [n for n, b in parts if n and not b and n not in COMMON and n != CHANGES]  # a title over the list, or a name with nothing below it
    count, rows = Counter(), []
    for n, b in items:
        r, last = {}, []
        for l in b:
            m = re.match(rf"(?:- )?([^\d:|]{{1,40}}?)\s*:\s*(.+)$", l) or re.match(rf"(?:- )?([^\d:|]{{1,40}}?)\s+({NUM}.*)$", l) or re.match(r"(?:- )?(\S{1,40})\s+(.{1,60})$", l)
            if m and m[1] not in r:
                r[m[1]] = m[2]
            else:
                last.append(l)
        count.update(r.keys())
        if last:
            r["อื่น ๆ"] = " / ".join(last)
        rows.append((n, r))
    keep = [f for f, c in count.items() if c >= max(2, len(rows) * 0.3)]
    if len(rows) >= 3 and keep and len(dict(rows)) == len(rows) and sum(len(" ".join(b)) for _, b in items) / len(rows) < 1200:
        for _, r in rows:  # rare lines stay readable instead of becoming columns
            rest = [f"{f} {v}" for f, v in r.items() if f not in keep and f != "อื่น ๆ"] + ([r["อื่น ๆ"]] if "อื่น ๆ" in r else [])
            for f in list(r):
                if f not in keep:
                    del r[f]
            if rest:
                r["อื่น ๆ"] = " / ".join(rest)
        return Table(keep + ["อื่น ๆ"], rows, info, [c for c in changes if len(c) == 3])
    out, head = [], ""
    for block in re.split(r"\n\s*\n|\n(?=#)", text):
        block = block.strip()
        m = re.match(r"#+ +(.+)", block)
        if m:
            out += [(head, "")] if head and (not out or out[-1][0] != head) else []  # a title over the next heading, with no text of its own
            head, block = m[1].strip(), block[m.end():].strip()
        out += [(head, x) for x in cut(block, 1200, True)]
    return out + ([(head, "")] if head and (not out or out[-1][0] != head) else [])


def ask_text(parts, q, room=1500):
    """The paragraphs sharing the rarest letter groups with the question."""
    k = norm(q)
    qg = {k[i:i + n] for n in (3, 4) for i in range(len(k) - n + 1)}
    docs = [norm(h + b) for h, b in parts]
    df = {g: sum(g in d for d in docs) for g in qg}
    w = {g: math.log((len(docs) + 1) / (c + 0.5)) for g, c in df.items() if c}
    score = sorted(((sum(x for g, x in w.items() if g in d) / (1 + len(d) / 4000), i) for i, d in enumerate(docs)), reverse=True)
    out, used, seen = [], 0, set()
    for s, i in score:
        h, b = parts[i]
        cost = tokens(b)
        if b in seen or (out and used + cost > room) or (out and s < score[0][0] * 0.55):
            continue
        seen.add(b)
        used += cost
        out.append((i, quiet(f"[part {i + 1}{' ' + h if h else ''}] {b}")))
        if len(out) == 6:
            break
    kind = f"{len({h for h, _ in parts})} records" if parts[0][0] == "record 1" else f"{len(parts)} parts"
    return [f"{kind}; best {len(out)} for this question:"] + [t for _, t in sorted(out)]


def ask_groups(t, q, by):
    """Figures for every value of a field, in place of long lists the reader would have to add up."""
    k, (kind, members) = norm(q), t.group(q)
    said = [f for f in dict.fromkeys([*t.fields, *t.counts]) if f in t.calc and norm(re.sub(r"\(.*", "", f)) in k]
    sums = t.formulas(q)
    if not sums and re.search("ขายได้|ยอดขาย|รายได้|มูลค่า", q) and not said:  # จังหวัดไหนขายได้เท่าไร: the money of each, not the sum of its prices
        sums = [x for x in t.worth("มูลค่ารวม" if "มูลค่า" in q else "ยอดขายรวม").sums]
    for a, b in WORDS.items():
        if not sums and re.search(a, q.lower()) and not any(re.search(b, f.lower()) for f in said):
            said += [f for f in t.numeric if re.search(b, f.lower()) and f not in said]
    said = [f for f in said if f not in t.worth(q).hide]
    out = [f"figures for the {len(members)} rows of '{kind}' only:"] if members else []
    out += t.grouped(by, (sums + [f for f in said if f not in sums] or [f for f in t.numeric if not t.worth(q).on])[:4], members or list(t.rows), mean=bool(re.search("เฉลี่ย|average", q.lower())))
    out += [f"NOT CALCULATED: {f}, because {t.why[f]}. Tell the user" for f in wanted(t, q)[1]]
    out += t.beside(q, members or list(t.rows))
    if t.part or by not in t.fields and by != t.first:  # a command would not know the period, nor the months
        return out
    return out + [f"Another figure per group: sum \"EXPR\" --by \"{by}\""]


def wanted(t, q):
    """Number fields the question is about, and those it names that can't be calculated with."""
    k = norm(q)
    said = lambda f: norm(f) in k or norm(re.sub(r"\(.*", "", f)) in k
    want = [f for f in dict.fromkeys([*t.fields, *t.counts]) if f in t.calc and said(f) and not re.search(KINDS, f.lower())]
    cannot = [f for f in t.why if said(f) and "units" in t.why[f]]
    named = list(want)
    low = q.lower() if not (want or cannot) or "ขาย" in q else re.sub("เท่าไ", " ", q.lower())  # "how much" is about the price only when no field is named
    for a, b in WORDS.items():
        if re.search(a, low) and not any(re.search(b, f.lower()) for f in named):
            want += [f for f in t.numeric if re.search(b, f.lower()) and f not in want]
            cannot += [f for f in t.why if re.search(b, f.lower()) and "units" in t.why[f] and f not in cannot]
    return (want or ([] if cannot else t.numeric))[:4], cannot


def limits(t, q):
    """Conditions the question writes as a field, a comparison and a number: คงเหลือไม่ถึง 10."""
    out = []
    for f in sorted(t.calc, key=len, reverse=True):
        k = re.escape(re.sub(r"\s*\(.*?\)", "", f).strip().lower())
        for m in re.finditer(rf"{k}(?:\s|ที่|รวม|เหลือ|อยู่|มี|ชิ้น|ละ)*({'|'.join(LIMITS)})\s*(หรือเท่ากับ)?\s*({NUM})(?![\d.,]*\d)\s*(%|โหล|ร้อย|พัน|หมื่น|แสน|ล้าน|เท่า|k\b)?", q.lower()):
            sign = next(v for w, v in LIMITS.items() if re.fullmatch(w, m[1]))
            if not m[4] and not any(m[0] in q.lower() and m[0] in x[1] for x in out):
                out.append((f"{f} {sign if not m[2] or '=' in sign else sign + '='} {m[3]}", m[0]))
    return out


def figure_only(q):
    return bool(re.search(FIGURE_ONLY, q.lower()) and not re.search(LISTS, q.lower()))


def facts(t, q, pool, cannot):
    """What the question asks to have worked out, done here so that nobody has to call again for it. Every line names its formula."""
    low, out, used, done, met = q.lower(), [], [], set(), []
    most = 8 if figure_only(q) else 80  # names are listed in full only when they are asked for

    def only(words, hit, cond):  # the rows a condition leaves: what is worked out after it is about them
        if re.search(rf"(?:ที่|ซึ่ง|สินค้า|ของ|รายการ|เฉพาะ)\s*(?:มี\s*)?(?:{words})", low):
            met.append((set(hit), cond))
    if re.search(OUT, low) and not t.sell(q):
        for f in [f for f in t.calc if re.search(STOCK, f.lower())][:2]:
            hit = [n for n in pool if t.num[n].get(f) == 0]
            out.append(f"{f} = 0: {len(hit)} of {len(pool)} rows" + (f": {few(hit, most)}" if hit else ""))
            only(OUT, hit, f"{f} = 0")
            used, done = used + [f], done | {f}
    if re.search("ใกล้หมด|ต้องสั่ง|ต้องเติม|ควรสั่ง|ควรเติม|จุดสั่ง|เติมของ|reorder", low):
        left, point = ([f for f in t.calc if re.search(w, f.lower())] for w in (STOCK, "จุดสั่ง|จุดเติม|ขั้นต่ำ|reorder|minimum"))
        if len(left) == len(point) == 1 and left != point:
            a, b = left[0], point[0]
            rows = [n for n in pool if a in t.num[n] and b in t.num[n]]
            hit = sorted((n for n in rows if t.num[n][a] < t.num[n][b]), key=lambda n: t.num[n][a] / t.num[n][b])
            even = [n for n in rows if t.num[n][a] == t.num[n][b]]
            show = lambda names: few((f"{n} {fmt(t.num[n][a])}/{fmt(t.num[n][b])}" for n in names), most)
            out.append(f"{a} < {b}: {len(hit)} rows" + (f", shortest first, written {a}/{b}: {show(hit)}" if hit else ""))
            out.append(f"{a} = {b}: {len(even)} rows" + (f": {show(even)}" if even else ""))
            only("ใกล้หมด|ต้องสั่ง|ต้องเติม|ควรสั่ง|ควรเติม", hit, f"{a} < {b}")
            used, done = used + [a, b], done | {a, b}
    m = re.search(r"(เกิน|เหลือ(?:จาก)?|ต่ำกว่า|ไม่ถึง|ขาด)\s*(?:จาก)?\s*(งบ|เป้า|แผน)", low)
    over = ""
    if m:  # spent above the budget: the figure is one column less another
        plan = [f for f in t.numeric if m[2] in f and not re.search("จริง|ใช้ไป|จ่าย|เหลือ|ส่วนต่าง", f)]
        real = [f for f in t.numeric if re.search("จริง|ใช้ไป|จ่าย|ทำได้", f) and not re.search("เหลือ|ส่วนต่าง", f)]
        if len(plan) == len(real) == 1:
            over, up = m[0], m[1] == "เกิน"
            x = f"{real[0]} - {plan[0]}" if up else f"{plan[0]} - {real[0]}"
            v, some = t.ranked(x, pool)
            hit = [(n, y) for n, y in v if y > 0]
            out.append(f"{x} above 0: {len(hit)} of {len(v)} rows" + (f", most first: {few((f'{n} {fmt(y)}' for n, y in hit), most)}" if hit else ""))
            used, done = used + some, done | set(some)
    found = limits(t, q)
    for x, _ in found:
        get, some = t.value(x)
        hit = sorted((n for n in pool if get(n)), key=lambda n: t.num[n][some[0]], reverse=">" in x)
        out.append(f"{x}: {len(hit)} rows" + (f": {few((f'{n} {fmt(t.num[n][some[0]])}' for n in hit), most)}" if hit else ""))
        used, done = used + some, done | set(some)
        only(re.escape(re.sub(r"\s*\(.*?\)", "", some[0]).strip().lower()), hit, x)
    if met:
        pool = [n for n in pool if all(n in hit for hit, _ in met)]
    sums = t.formulas(q)
    if met and pool:
        out.append(f"from here on only the {len(pool)} rows where " + " and ".join(c for _, c in met) + ":")
    for x in sums:
        v, some = t.ranked(x, pool)
        used, done = used + some, done | set(some)
        if not v:
            continue
        line = f"{x}: count {len(v)}, total {fmt(sum(y for _, y in v))}, average {fmt(sum(y for _, y in v) / len(v))}"
        if re.search(r"สุด|อันดับ|เรียง|ไหน|อะไรบ้าง|most|least|top|highest|lowest|which", low) and len(v) > 1:
            m = re.search(r"(\d+)\s*(?:อันดับ|ตัว|รายการ|ชิ้น|อย่าง)|(?:อันดับ|top)\s*(\d+)", low)
            k = min(max(int(m[1] or m[2]) if m else 0, 5), 40)
            part = lambda n, y: f"{n} {fmt(y)} (" + ", ".join(f"{f} {fmt(t.num[n][f])}" for f in some) + ")"

            def first(rows):
                same = sum(y == rows[min(k, len(rows)) - 1][1] for _, y in rows[k:])
                return "; ".join(part(n, y) for n, y in rows[:k]) + (f"; and {same} more rows as high or low as the last one" if same else "")
            if not re.search("น้อยสุด|น้อยที่สุด|ต่ำสุด|ต่ำที่สุด|least|lowest", low) or re.search("มากสุด|มากที่สุด|สูงสุด|สูงที่สุด", low):
                line += "; highest: " + first(v)
            if re.search("น้อยสุด|น้อยที่สุด|ต่ำสุด|ต่ำที่สุด|least|lowest", low):
                line += "; lowest: " + first(v[::-1])
        out.append(line)
    for f in list(cannot):
        by = {u: [x for n, x in rows.items() if n in set(pool)] for u, rows in t.mixed.get(f, {}).items()}
        by = {u: v for u, v in by.items() if v}
        out.append(f"{f}, by unit: " + "; ".join(f"{len(v)} rows " + (f"in '{u}'" if u else "with no unit") + f", total {fmt(sum(v))}" for u, v in by.items()))
        size = {u: re.search(rf"(?<![\d.])(?:1\s*)?{re.escape(u)}\s*(?:ละ|=|เท่ากับ|เท่า|มี|คือ)\s*({NUM})\s*([\u0E00-\u0E7Fa-z]*)", low) for u in by if u}
        small = {u for u in by if u and not size[u]}
        base = {m[2] for m in size.values() if m}
        if any(size.values()) and len(base) == 1 and small <= base:  # every other unit is the small one or is unnamed
            all_ = sum(sum(v) * (num(size[u][1]) if size.get(u) else 1) for u, v in by.items())
            out.append(f"{f} with " + ", ".join(f"1 {u} = {m[1]}" for u, m in size.items() if m) + f", as the question says{', and rows with no unit as single pieces' if '' in by else ''}: count {sum(map(len, by.values()))}, total {fmt(all_)}")
            cannot.remove(f)
        gone = [n for n in pool if not any(n in rows for rows in t.mixed.get(f, {}).values())]
        if gone:
            out.append(t.gone(f, gone, pool, 12))
    rest = low.replace(over, " ") if over else low
    for _, words in found:
        rest = rest.replace(words, " ")
    missed = [m[0] for m in re.finditer(CONDITION, rest) if not any(norm(m[0]) in norm(p) for p in t.parts)]
    return out, list(dict.fromkeys(used)), done, pool, bool(met), missed


def lost(t, q, why):
    """What to say when the rows can't be told: no figure, and the words the file does have."""
    words = Counter(w for n in t.rows for w in dict.fromkeys(re.split(r"\s+", t.base.get(n, n))) if len(norm(w)) > 1)
    out = [f"NOT CALCULATED: {why}. Nothing was added up, and figures for the whole file would not answer this. If one of the words below is what the user means, ask once more with it. If the word that does not match is only a way of speaking, ask once more without it. Otherwise tell the user"]
    if not t.by_date():
        out.append("words in the names: " + few([w for w, _ in words.most_common()], 40))
    for f in t.fields:
        v = Counter(t.raw[f].values())
        if f in t.why and f not in t.mixed and len(v) <= 40 and len(v) < len(t.rows):
            out.append(f"{f}: " + few([x for x, _ in v.most_common()], 20))
    return out


def ask_table(t, q):
    q, zero, odd = explained(q.translate(DIGITS))
    whole = q
    t.told(zero, q)
    chosen = t.yes_no(q) if not re.search(BULK, q.lower()) else None
    if chosen and chosen[0]:
        keep, say, q = chosen
        first = [f"only the {len(keep)} of {len(t.rows)} rows where {say}. Every figure below is about these:"]
        t.cut(keep)
        t.asked = None, None
        return first + ask_table(t, q)
    out = averages(t, q, with_conditions(t, q), fmt)
    s = t.asked[1]
    out += guard.prices(t, whole, out, [n for n in t.rows if not s or s.stop or s.rows is None or n in s.rows], fmt) + guard.unheard(t, whole, out)
    return out + [f"NOT APPLIED: '{', '.join(dict.fromkeys(odd))}' in the question. Go by it when you answer"] if odd else out


def respelled(t, q):
    """The question with names written as the file writes them, and a line for every one that was read so."""
    said = []
    for _ in range(4):
        s = t.scope(q)
        if not s.stop or not s.pieces:
            break
        known = {}
        for n in t.rows:
            n = t.base.get(n, n)
            for w in [n, *re.split(r"[^\w\u0E00-\u0E7F.]+", n)]:
                known[w] = 1
        for f, v in t.raw.items():
            if f in t.why and f not in t.mixed:
                for c in set(v.values()):
                    for w in [c, *re.split(r"[^\w\u0E00-\u0E7F.]+", c)]:
                        known[w] = 1
        known = [w for w in known if len(w) > 2 and len(w) < 60 and not re.fullmatch(r"[\d\W]+", w)][:20000]
        for w in s.pieces:
            hit = closest(w, known)
            if not hit and len(w) < 40:
                w, hit = split(w, known) or (w, None)
            at = hit and re.search(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, w)), q.lower())
            if at:
                said.append(f"READ AS: '{q[at.start():at.end()]}' in the question as '{hit}' in the file. Say so")
                q = f"{q[:at.start()]} {hit} {q[at.end():]}"
                break
        else:
            for w in s.pieces:
                some = perhaps(w, known)
                if some:  # another name may sound almost the same, so nothing is worked out for it
                    said.append(f"CHECK: '{w}' is not in the file. The nearest name there is {' or '.join(some)}, which may be something else, so no figure is given for it. Tell the user that '{w}' was not found and ask whether {' or '.join(some)} is meant")
                    break
            break
    return q, said


def with_conditions(t, q):
    """The answer over the rows that fit the period and the ranges in the question."""
    if re.search(BULK, q.lower()):
        return answer_table(t, q)
    q, say, t.two = reworded(t, q)
    t.late, t.asked = bool(NOT.search(norm(q), 1)) and not NOT.match(norm(q)), (None, None)
    t.given, none = pieces(t, q)
    meant = None if t.given or none or t.two else stands_for(t, q)
    if meant:
        t.given, q, read_as = meant
    elif t.given:  # the pieces of all boxes: two columns together
        q, read_as = re.sub(r"กี่\s*", " รวม", q, count=1), f"READ AS: the question as {t.given}. Say so"
    elif none:
        read_as = ""
    else:
        q, read_as, none = counted(t, q)
    q, keep, lines, stop, used = narrow(t, q, [w for _, w in limits(t, q)])
    if none and t.scope(q).rows is None:
        stop = stop or none
    elif none:  # the rows of one thing are few: show them, and say what is missing
        read_as = f"CHECK: {none}. Tell the user what the figures are"
    q, read = respelled(t, q) if not stop else (q, [])
    read += say + ([read_as] if read_as else []) if not stop else []
    out = rows_told(t, q) if keep is None and not stop else None
    if out:
        return t.common + t.about() + out + say + t.warn
    out = kept_rows(t, q, keep, lines, stop, used)
    if not stop and not t.scope(q).stop:
        out += share(t, q, t.formulas(q), t.scope(q).rows, list(t.rows))
    return out + [l for l in read if l != read_as or not any(x.startswith("NOT CALCULATED: no name") or x.startswith("NO DATA") for x in out)]


def kept_rows(t, q, keep, lines, stop, used):
    if stop:
        return [f"NOT CALCULATED: {stop}. Nothing was added up. Tell the user"] + t.warn
    if keep is None:
        return answer_table(t, q)
    every, s = list(t.rows), t.scope(q)
    left = [n for n in every if n in keep and (s.rows is None or n in s.rows)]
    if not s.stop and not left:
        return [f"NO DATA: no row{f' for {s.said!r}' if s.said else ''} fits {'; '.join(lines)}. Nothing was added up. Tell the user"]
    said = [f"only the {len(keep)} of {len(every)} rows that fit {'; '.join(lines)}. Every figure below is about these:"]
    lost = [f"LEFT OUT: {len(gone)} of {len(every)} rows have no {'number' if f in t.calc else 'date'} in {f}, so it is not known whether they fit. Tell the user: {few(gone, 12)}"
            for f in used for gone in [[n for n in every if (f not in t.num[n] if f in t.calc else not t.dated(f, n))]] if gone]
    t.cut(keep)
    s.rows, s.each = s.rows and s.rows & set(t.rows), [x & set(t.rows) for x in s.each]
    t.asked = q, s
    return said + answer_table(t, q) + lost


def answer_table(t, q):
    by, words = t.asked_by(q)
    if by and re.search(BULK, q.lower().replace(words, " ")):
        by = None
    if not by and len(t.rows) > 30 and re.search(BULK, q.lower()):
        return [f"{len(t.rows)} rows, fields: " + ", ".join(["(first column)"] + t.fields), "ROW JOB: this is one job on every row; use the rows command, don't read the rows. Samples:"] + [t.row(n)[:200] for n in list(t.rows)[:3]]
    small = tokens("\n".join(t.pack())) <= WHOLE
    exact, near, score = t.match(q)
    s, (kind, members) = t.scope(q), t.group(q)
    if s.left_out:
        exact, near = [], []
    elif exact and members:  # a name and a branch, say: the rows of both
        exact = [n for n in exact if n in s.rows] or exact
        if any(not x & set(exact) for x in s.each):  # and another name, which is not written in full
            exact = []
    stop = s.stop if not exact or NOT.search(norm(q)) else ""
    check = [f"CHECK: '{', '.join(s.odd)}' in the question was not used to choose rows. If it is a condition, tell the user it was not applied"] if s.odd and not exact else []
    top = [] if small else ([] if t.part else [f"{len(t.rows)} rows in the file; only what matches the question is below."]) + t.common + t.about() + [f"every row: {x}" for x in t.shared]
    if by and not stop:
        groups = ask_groups(t, q, by)
        bare = small and tokens("\n".join(t.pack())) > 200 and not wanted(t, q)[1]  # the figures answer it: the rows stay out
        if bare:
            return t.common + t.about() + groups + check + t.notes(list(t.note)[:20]) + t.warn
        return (t.pack() if small else top) + ask_groups(t, q, by) + check + ([] if small else t.notes(list(t.note)[:20]) + t.warn)
    rank = re.search(RANK, q.lower()) or t.part and re.search("สรุป|ภาพรวม|summar", q.lower())
    want, cannot = wanted(t, q)
    asked = t.worth(q)
    if asked.on and not t.sell(q):  # the bare sum of a column of prices would pass for the answer
        want = [f for f in want if f not in asked.hide] if any(norm(re.sub(r"\(.*", "", f)) in norm(q) for f in want) else []
    if t.given:
        want = []
    if asked.hide and not asked.on:
        want = [f for f in want if f not in asked.hide]
    pool = exact or members or list(t.rows)
    plain = lambda f, v: f"{f}: count {len(v)}, total {fmt(sum(v))}, average {fmt(sum(v) / len(v))}"
    known, used, done, met, missed = [], [], set(), False, []
    if exact or members or rank or score < 0.75:
        known, used, done, pool, met, missed = facts(t, q, pool, cannot)
    if stop and (known or rank or by):
        rows = small and tokens("\n".join(t.pack())) <= 600  # rows that answer nothing are not worth sending
        return (t.pack() if rows else t.common + t.about() if small else top + (["closest names:"] + t.table(near) if near else [])) + lost(t, q, stop) + ([] if rows else t.warn)
    listed = rank and members and len(members) <= 40 and len(exact) < 2 and not met
    if (small or listed or exact) and re.search("รวม|บวก|เฉลี่ย|total|average", q.lower()):  # no adding up by eye
        more = [f for f in want if (met or f not in done) and any(f in t.num[n] for n in pool)]
        known, used = known + [plain(f, [t.num[n][f] for n in pool if f in t.num[n]]) for f in more], used + more
    base = exact or members or list(t.rows)
    if known:
        known.insert(0, f"worked out from {'all ' if len(base) == len(t.rows) else 'only the '}{len(base)} rows" + ("" if len(base) == len(t.rows) else f" of '{few(dict.fromkeys(t.base.get(n, n) for n in exact), 5) if exact else kind}'") + ":")
    if missed and (known or rank):
        check.append(f"NOT APPLIED: '{', '.join(dict.fromkeys(missed))}' in the question. The totals here also cover rows that do not meet it. Use where \"COND\", or tell the user")
    cant = [f"NOT CALCULATED: {f}, because {t.why[f]}. Tell the user" for f in cannot]
    beside = t.beside(q, pool)
    brief = figure_only(q) and (known or asked.on and beside) and not (stop or missed or cannot or exact and len(exact) < 4)
    if small and brief and tokens("\n".join(t.pack())) > 200:
        small, near, exact = False, [], exact and pool
        top = t.common + t.about()
        return top + known + beside + t.unsaid(used, pool, 12, done, base) + check + t.notes([n for n in t.note if n in set(pool)][:20]) + t.warn
    if small:
        return t.pack() + known + beside + t.unsaid(used, pool, 12, done, base) + (cant + check if known else [])
    out, shown = list(top), []
    if members:  # the kind is certain even when the rest is spelled another way
        close = [n for n in near if n in members]
        near = [n for n in members if n not in exact] if len(members) <= 12 else close or near
    told = any(norm(c)[i:i + 5] in norm(q) for c in t.common for i in range(max(0, len(norm(c)) - 4)))
    if listed:
        shown = members
        out += [f"all {len(members)} rows for '{kind}':"] + t.table(members)
    elif exact and len(exact) > 40 and known:
        shown = exact
    elif exact or near and not (known and rank and score < 0.75):
        shown = exact + near
        out += ["exact names first, then closest:" if exact and near else "" if exact else "no exact name; the file may spell it differently. Closest:"] + t.table(shown)
    out += known
    if rank and shown is not members and len(exact) < 2:
        if members and not met:
            out.append(f"figures for the {len(members)} rows of '{kind}' only:")
        less = []
        if not known and re.search("สั่ง|ใกล้หมด|ต่ำกว่า|น้อยกว่า|below|reorder|หมด", q.lower()):
            for a in want:
                for b in want:
                    if a != b and t.label[a].replace(a, "") == t.label[b].replace(b, ""):
                        get, _ = t.value(f"{a} < {b}")
                        hit = [n for n in pool if get(n)]
                        if 0 < len(hit) <= max(1, len(pool) / 2):
                            less.append(f"{a} < {b}: {len(hit)} rows: " + ", ".join(hit))
        full = not less and re.search(r"\d|เรียง|ทุก|ทั้งหมด|sort|all ", re.sub("|".join(map(re.escape, exact)) or "$^", "", q))
        for f in want:
            r, _ = t.ranked(f, pool)
            v = [x[1] for x in r]
            if not v:
                continue
            line = lambda x: "; ".join(f"{n} {fmt(y)}" for n, y in x)
            down = "high to low"
            if LEAST.search(q.lower()) and not re.search("มาก(?:ที่)?สุด|สูง(?:ที่)?สุด|แพง(?:ที่)?สุด|highest|most", q.lower()):
                r, down = r[::-1], "low to high"
            ends = "" if f in done or figure_only(q) else f"; {down}: " + (line(r) if len(r) <= (150 if full else 24) else line(r[:8]) + f" ... {len(r) - 16} more ... " + line(r[-8:]))
            if " more ... " in ends and r[0][1] == r[7][1]:  # the head of the list holds only some of those that are first
                ends += f". CHECK: {sum(x[1] == r[0][1] for x in r)} rows share the {'least' if down[0] == 'l' else 'most'}, {fmt(r[0][1])}: say how many, do not name these as the only ones"
            out.append(plain(f, v) + ends)
        out += less + t.unsaid(dict.fromkeys([*want, *used]), pool, 12, done, base)
        out += t.notes([n for n in t.note if n not in shown][:20])
    else:
        out += t.unsaid(used, pool, 12, done, base)
        if not known and not exact and not told and (score < 0.75 and not members or not shown):
            names = ", ".join(members or t.rows)
            out.append(("" if shown else f"no name matches the whole question; names of kind '{kind}': " if members else "no name matches. ") + (f"All names: {names}" if tokens(names) <= 1500 else "Fields: " + ", ".join(t.fields)))
    out += beside + cant
    return [l for l in out if l] + (check if known or rank else []) + t.warn


def size_of(data):
    return tokens("\n".join(text_of(d) for _, d in data))


def text_of(d):
    return joined(d) if isinstance(d, list) else "\n".join(d.pack())


def titled(name, lines, many):
    return ([f"## sheet {name}"] if many else []) + lines


def named_part(t, q):
    """A joined table cut to the sheets the question names, such as one month."""
    if not isinstance(t, Table) or not t.sheetcol or t.sheetcol not in t.fields:
        return t, []
    k = norm(q)
    said = [p for p in t.parts if len(norm(p)) > 1 and re.search(re.escape(norm(p)) + (r"(?!\d)" if norm(p)[-1].isdigit() else ""), k)]
    said = [p for p in said if not any(p != o and norm(p) in norm(o) for o in said)]
    if not said or len(said) == len(t.parts):
        return t, []
    keep = [n for n in t.rows if t.rows[n].get(t.sheetcol) in said]
    t.rows, t.num = {n: t.rows[n] for n in keep}, {n: t.num[n] for n in keep}
    t.totals = [x for x in t.totals if any(x.endswith(f"{t.sheetcol} {p}") for p in said)]
    t.titles = [x for x in t.titles if any(x.startswith(f"[{p}]") for p in said)]
    return t, [f"only the sheets named in the question: {', '.join(said)} (of {len(t.parts)}: {', '.join(t.parts)})"]


def ask_one(d, q):
    if isinstance(d, list):
        return [quiet(joined(d))] if tokens(joined(d)) <= 1500 else ask_text(d, q)
    d, note = named_part(d, q)
    return note + ask_table(d, q)


def ask_many(data, q):
    """Several different tables in one file: all of them when small, else those the question touches; the rest are named."""
    if re.search(BULK, q.lower()):
        return ["ROW JOB on a file with several different sheets. Pick one with --sheet NAME (ask the user if unclear), then use the rows command:"] + [f"{n}: {len(d.rows) if isinstance(d, Table) else len(d)} rows, fields: " + (", ".join(d.fields) if isinstance(d, Table) else "one column") for n, d in data]
    if size_of(data) <= WHOLE:
        return [l for n, d in data for l in titled(n, d.pack() if isinstance(d, Table) else [quiet(joined(d))], True)]
    k, score = norm(q), {}
    for n, d in data:
        score[n] = 3 * (len(norm(n)) > 1 and norm(n) in k)
        if isinstance(d, Table):
            exact, _, near = d.match(q)
            score[n] += 4 * bool(exact) + (2 * near if near >= 0.6 else 0) + 2 * bool(d.group(q)[1]) + any(len(norm(f)) > 2 and norm(f) in k for f in d.fields)
    best = max(score.values())
    show = [n for n in score if best and score[n] >= best * 0.4] or list(score)[:3]
    out = [l for n, d in data if n in show for l in titled(n, ask_one(d, q), True)]
    rest = [f"{n} ({len(d.rows)} rows: {', '.join(d.fields[:8])})" if isinstance(d, Table) else f"{n} (text)" for n, d in data if n not in show]
    return out + (["SHEETS NOT SHOWN, ask again with --sheet NAME if the answer may be there: " + "; ".join(rest)] if rest else [])


# ---------------------------------------------------------------- which file

def files_here(top="."):
    """Data files under this folder, without what this skill or Office wrote."""
    found, home = [], os.path.realpath(top) == os.path.realpath(os.path.expanduser("~"))
    for d, sub, names in os.walk(top):
        deep = d[len(top):].count(os.sep)
        sub[:] = [] if home or deep >= 3 else sorted(s for s in sub if not s.startswith(".") and s not in ("node_modules", "__pycache__", "scripts", "evals", "venv"))
        found += [os.path.join(d, n) for n in sorted(names) if n.lower().endswith(FILES) and not n.startswith(("~$", ".", "thai-token-log", "thai-saver-log"))
                  and n.lower() not in ("readme.md", "claude.md", "agents.md", "skill.md", "requirements.txt", "package.json", "package-lock.json", "tsconfig.json")]
        if len(found) > 300:
            break
    return found


MADE = r"-(?:สรุป|แปล|quick|work)\d*\.md$|^result(?:-\d+)?\.csv$"  # results of this skill


def by_content(files, q):
    """The one file with a row whose name is in the question."""
    k, hits = norm(q), []
    for p in files[:15]:
        try:
            if os.path.getsize(p) > 4_000_000:
                continue
            names = [norm(n) for _, d in load(p) if isinstance(d, Table) for n in d.rows]
        except (ValueError, OSError, KeyError, IndexError):
            continue
        best = max((len(n) for n in names if len(n) > 3 and n in k), default=0)
        if best:
            hits.append((best, p))
    hits.sort(reverse=True)
    return hits[0][1] if hits and (len(hits) == 1 or hits[0][0] > hits[1][0]) else None


def find(words):
    """The data file meant by the words. Returns the path, the other words, and how it was chosen if that is not plain."""
    for i in range(len(words)):
        for j in range(len(words), i, -1):
            p = os.path.expanduser(" ".join(words[i:j]).strip("\"'“”,").lstrip("@"))
            if p.lower().endswith(FILES) and os.path.isfile(p):
                return p, words[:i] + words[j:], ""
    text, found = " ".join(words), files_here()
    base = lambda p: norm(os.path.basename(p))
    stem = lambda p: norm(os.path.splitext(os.path.basename(p))[0])
    drop = lambda p: [w for w in words if norm(os.path.basename(w)) != base(p)]
    typed = [w.strip("\"'“”,").lstrip("@") for w in words if re.search(r"\.[A-Za-z]{2,7}[\"'”,]*$", w) and w.strip("\"'“”,").lower().endswith(FILES + OTHER)]
    if typed:  # a file name was given: never answer from a different one
        same = [p for p in found if base(p) == norm(os.path.basename(typed[0])) or base(p) in norm(text) and base(p).endswith(norm(os.path.basename(typed[0])))]
        if len(same) == 1:
            return same[0], [w for w in drop(same[0]) if w not in typed], ""
        if typed[0].lower().endswith(OTHER):
            raise ValueError(f"cannot read {os.path.splitext(typed[0])[1]} files. Readable: {' '.join(FILES)}. An old .xls, .doc or .ppt: save it as .xlsx, .docx or .pdf first")
        if not same and not os.path.dirname(typed[0]):
            for d in ("Downloads", "Desktop", "Documents"):
                p = os.path.join(os.path.expanduser("~"), d, typed[0])
                if os.path.isfile(p):
                    return p, [w for w in words if w.strip("\"'“”,").lstrip("@") != typed[0]], f"from the {d} folder"
        near = same or [p for p in found if difflib.SequenceMatcher(None, base(p), norm(os.path.basename(typed[0]))).ratio() > 0.6]
        raise ValueError(f"no single file '{typed[0]}' here. " + ("Ask the user which one is meant: " if near else "Files here: " if found else "") + listing(near or found))
    if not found:
        raise ValueError("no data file here. Start Claude Code in the folder that holds the file, or give the full path")
    named = [p for p in found if len(stem(p)) > 1 and stem(p) in norm(text)]
    named = [p for p in named if not any(stem(p) != stem(o) and stem(p) in stem(o) for o in named)]
    if len(named) == 1:
        return named[0], drop(named[0]), "from its name"
    pool = named or [p for p in found if not re.search(MADE, os.path.basename(p))] or found
    if len(pool) == 1:
        return pool[0], words, "the only data file here"
    first = norm(words[0]) if words else ""
    part = [p for p in pool if len(first) > 2 and first in stem(p)]
    if len(part) == 1:
        return part[0], words, f"name contains '{words[0]}'"
    p = by_content(part or pool, text)
    if p:
        return p, words, "the only file with that item"
    raise ValueError("several data files here and the request does not say which. Ask the user to pick one: " + listing(part or pool))


def unnamed(q, path):
    """The question without the name of its own file, however often it is said: Claude writes "a.csv ดูไฟล์ a.csv ...". Other files stay in."""
    q = q.replace(os.path.abspath(path), " ").replace(path, " ") if os.path.dirname(path) else q
    return re.sub(rf"(?<![A-Za-z0-9_-])(?:(?:[A-Za-z]:|[A-Za-z0-9_.~-]+)?[\\/](?:[^\s\"'“”()]*[\\/])?)?{re.escape(os.path.basename(path))}(?![A-Za-z0-9])", " ", q, flags=re.I)


def listing(files):
    return "; ".join(os.path.relpath(p) for p in files[:20]) + (f"; and {len(files) - 20} more" if len(files) > 20 else "") if files else "there are no data files here"


FORGET = ("forget", "ล้างความจำ", "ลืมไฟล์", "ลืมไฟล์ทั้งหมด")
HELP = """HELP: show this to the user as it is.
thai saver Demo: ถามเรื่องในไฟล์ โดยไม่ต้องให้ Claude อ่านทั้งไฟล์
พิมพ์ /thai-saver ตามด้วยสิ่งที่อยากรู้ เช่น
- /thai-saver ผ้าเบรกวีออสเหลือกี่ชุด
- /thai-saver stock.xlsx ตัวไหนใกล้หมด
- /thai-saver คู่มือ.txt สรุปทั้งไฟล์
- /thai-saver คู่มือ.txt สรุปทั้งไฟล์ --haiku  (ใช้รุ่นที่ถูกที่สุด)
- /thai-saver review.csv แยกหมวดทุกแถว สินค้า ราคา จัดส่ง
- /thai-saver ล้างความจำ  (ลบสำเนา Word และ PDF ที่จำไว้ในเครื่องนี้)
ไม่ต้องพิมพ์ชื่อไฟล์ ถ้าในโฟลเดอร์มีไฟล์เดียวหรือชื่อสินค้าอยู่แค่ในไฟล์เดียว"""


def kit():
    """What paper.py needs from here."""
    def of_document(t, q):  # a table there is one of many things to send, so only a small one goes whole
        global WHOLE
        keep, WHOLE = WHOLE, min(WHOLE, 500)
        try:
            return ask_table(t, q)
        finally:
            WHOLE = keep
    return types.SimpleNamespace(tokens=tokens, clean=clean, grid=grid, ask_table=of_document, quiet=quiet, Table=Table)


def flag(words, name, default=None):
    if name in words:
        i = words.index(name)
        v = words[i + 1] if i + 1 < len(words) else default
        del words[i:i + 2]
        return v
    return default


def command(t, cmd, rest):
    """get, top, where or sum on one table."""
    if cmd == "get":
        names = []
        for w in rest:
            e, near, _ = t.match(w)
            names += [n for n in ([w] if w in t.rows and not t.base else e or near[:4] or t.within(w)[:8]) if n not in names]
        if not names:
            raise ValueError("no such name. All names: " + ", ".join(list(t.rows)[:200]))
        return t.common + t.table(names)
    rest = list(rest)
    n, only, low, by = int(flag(rest, "-n", 5)), flag(rest, "--in"), "--low" in rest, flag(rest, "--by")
    if by and cmd != "sum":
        raise ValueError('--by goes with sum: sum "EXPR" --by FIELD')
    expr = " ".join(w for w in rest if w != "--low")
    names = t.within(only) if only else list(t.rows)
    if only and not names:
        raise ValueError(f"nothing contains '{only}'")
    if cmd == "where":
        get, used = t.value(expr)
        if not re.search(r"[<>≤≥]|[=!]=", expr):
            raise ValueError(f"'{expr}' compares nothing. Write it like: คงเหลือ < 5")
        hit = [x for x in names if get(x)]
        return [f"{len(hit)} of {len(names)} rows: {expr}"] + t.unsaid(used, names) + [f"{x}: " + ", ".join(f"{f} {t.rows[x].get(f) or t.raw[f].get(x)}" for f in used) for x in hit] + t.notes(hit)
    if by:
        return t.grouped(t.by(by), [expr] if expr else [], names, mean=True)
    r, used = t.ranked(expr, names, low)
    more = t.unsaid(used, names)
    lost = [x for x in names if all(f in t.num[x] for f in used) and x not in dict(r)]
    if lost:
        more.append(f"LEFT OUT: {len(lost)} rows divide by 0: {few(lost)}")
    v = [x[1] for x in r]
    if not v:
        raise ValueError("no numbers there. " + " ".join(more))
    if cmd == "sum":
        out = [f"{expr}: count {len(v)}, total {fmt(sum(v))}, average {fmt(sum(v) / len(v))}"]
        return out + guard.prices(t, "", out, names, fmt) + more
    cut = v[min(n, len(v)) - 1]
    hit = [x for x in r if (x[1] <= cut if low else x[1] >= cut)]
    return [f"{expr}, {'lowest' if low else 'highest'} of {len(names)}:"] + [f"{x}: {fmt(y)}" for x, y in hit] + more + t.notes([x for x, _ in hit])


def log(**x):
    """Off unless THAI_SAVER_LOG=1: one line per question in thai-saver-log.jsonl in the current folder."""
    if os.environ.get("THAI_SAVER_LOG") == "1":
        with open("thai-saver-log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), **x}, ensure_ascii=False) + "\n")


def hinted(words):
    """The request, and what stands after a lone //: words the AI thinks the document may use. They only help to find the place, and are no part of the question."""
    for i, w in enumerate(words):
        m = re.search(r"(?:^|\s)//(?:\s|$)", w)
        if m:
            return [x for x in words[:i] + [w[:m.start()].strip()] if x], " ".join([w[m.end():]] + words[i + 1:]).strip()[:200]
    return words, ""


def run(words):
    big = words[0].lower() == "big"
    sheet, cheap = flag(words, "--sheet"), "--haiku" in words
    words, hint = hinted([w for w in words if w != "--haiku"])
    path, words, how = find(words[1:] if big else words)
    if not words and hint and not big:  # FILE // question: nothing stands before the //, so what follows is the question
        words, hint = hinted([hint])
    first = f"FILE {os.path.relpath(path) if os.path.splitdrive(os.path.abspath(path))[0] == os.path.splitdrive(os.getcwd())[0] else path}" + (f" ({how})" if how else "")
    cmd = words[0] if words and words[0] in ("table", "get", "top", "where", "sum") else "ask"
    data = load(path, sheet)
    if not data:
        raise ValueError(f"{path} has no readable data")
    for _, d in data:
        if isinstance(d, Table):
            d.file = os.path.splitext(os.path.basename(path))[0]
    paper = data[0][1] if isinstance(data[0][1], Paper) else None
    if paper:
        first += f", {paper.count} pages" if paper.count > 0 else ""
        if cmd in ("get", "top", "where", "sum"):  # figures: from the tables of the document
            data = [(f"{i + 1} [{paper.place(p)}] {p.title}".strip(), t) for i, (p, t) in enumerate((p, table_of(paper, p, kit())) for p in paper.parts if p.rows) if t]
            if not data:
                raise ValueError(f"{paper.name} has no table to calculate with")
    rest = words[1:] if cmd != "ask" else words
    q, warn = " ".join(rest), [w for _, d in data if isinstance(d, Table) for w in d.warn] + (paper.warn if paper else []) + [w for _, d in data if isinstance(d, Parts) for w in d.warn]
    text, many = all(isinstance(d, list) for _, d in data), len(data) > 1
    if cmd == "ask":
        q = unnamed(q, path)
    if cmd == "ask" and not q.strip():
        raise ValueError(f"the file is {os.path.basename(path)}, but there is no question. Ask the user what they want to know")
    if big:
        from job import job
        return [first] + job(path, data, q, cheap, ask_big=False)
    if cmd == "table":
        out = [l for n, d in data for l in titled(n, d.pack() if isinstance(d, Table) else [quiet(joined(d))], many)]
    elif cmd != "ask":
        out, bad = [], []
        for n, d in data:
            try:
                if isinstance(d, Table):
                    out += titled(n, command(d, cmd, rest), many)
            except (ValueError, SyntaxError) as e:
                bad.append(f"{n}: {e}" if many else str(e))
        if not out:
            raise ValueError("; ".join(bad) or "this file is plain writing, not a table")
        other = [b.split(":")[0] for b in bad if "no field is called" in b]  # another kind of table
        bad = [b[:300] for b in bad if "no field is called" not in b]
        out += [f"sheets without these fields: {', '.join(other)}"] if other else []
        out += [f"NOT CALCULATED for some sheets. Tell the user: {'; '.join(bad)}"] if bad else []
    elif text:
        whole = "\n".join(text_of(d) for _, d in data)
        size, change = tokens(whole), bool(re.search(TRANSLATE, q.lower()))
        every, why = change or bool(WHOLE_PAPER.search(q.lower()) if paper else re.search(ALL, q.lower())), ""
        if every and size > (800 if change else WHOLE):  # needs every part: a cheaper model reads it, not this chat
            try:
                from job import job
                return [first] + job(path, data, q, cheap)
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                why = str(e)
        parts = [p for _, d in data for p in d]
        if size <= (WHOLE if every else 0 if paper else 1500):
            out = (["Say in the answer which page or heading it comes from."] if paper and not change and not re.search("สรุป|summar", q.lower()) else []) + [quiet(whole)]
        elif paper:
            out, hint = ask_paper(paper, q, kit(), hint=hint), ""
        else:
            out = ask_text(parts, q)
            if every:
                out.insert(0, f"INCOMPLETE: the request needs the whole file ({size:,} tokens), but the other model could not read it ({why[:200]}). Below are only {len(out) - 1} of {len(parts)} parts. "
                              "Begin the answer by telling the user that it covers only part of the file, and why. To read it all here, at that cost, run this command with: FILE table")
    else:
        out = ask_many(data, q) if many else ask_one(data[0][1], q)
    out += [w for w in warn if w not in out]
    if hint and not paper:
        out.append(f"CHECK: the words after // were not used: {quiet(hint)[:200]}. If they are part of the question, ask again without //")
    log(cmd=cmd, q=q, sent_tokens=tokens("\n".join(out)), file_tokens=size_of(data))
    return [first] + out


def split_words(text):
    """Shell-like words. On Windows a backslash is part of a path."""
    s = shlex.shlex(text, posix=True)
    s.whitespace_split, s.commenters = True, ""
    if os.name == "nt":
        s.escape = ""
    try:
        return list(s)
    except ValueError:
        return text.split()


def answer(words):
    """What to show for these words, as text. A failure is told in it too: nothing is raised."""
    if " ".join(words).strip().lower() in FORGET:
        gone, size, stuck = kept.forget()
        return f"HELP: show this to the user as it is.\n" + (f"ลบไฟล์ที่จำไว้แล้ว {gone} ไฟล์ ({size / 1e6:.1f} MB)" if gone else "ไม่มีไฟล์ที่จำไว้") + (f" ลบไม่ได้ {stuck} ไฟล์ ให้ลบเองที่ {kept.folder()}" if stuck else "")
    try:
        return "\n".join(run(words)) if words else HELP + "\nไฟล์ในโฟลเดอร์นี้: " + listing([p for p in files_here() if not re.search(MADE, os.path.basename(p))])
    except PermissionError as e:
        return f"NO DATA: this computer does not let the file be read or written ({e.filename}). Tell the user to close it in Excel, check that it is not locked, and try again; on a Mac also allow Files and Folders for the terminal in System Settings, Privacy & Security"
    except (ValueError, OSError, SyntaxError, subprocess.SubprocessError) as e:
        return f"NO DATA: {e}"
    except Exception as e:  # never silent: with nothing printed, nobody would know why
        return f"NO DATA: the skill failed on this file or request ({type(e).__name__}: {str(e)[:200]}). Tell the user"


if __name__ == "__main__":
    for f in (sys.stdin, sys.stdout, sys.stderr):  # Thai also on a screen set to another encoding
        f.reconfigure(encoding="utf-8", errors="replace")
    words = sys.argv[1:]
    if words[:1] == ["rows"]:
        from rows import main
        sys.exit(main(words[1:]))
    if not words:
        asked = os.environ.pop("THAI_SAVER_ASKED", None)  # from ts.ps1
        words = split_words((sys.stdin.read() if asked is None else asked).lstrip("\ufeff").strip().replace("$ARGUMENTS", ""))
    print(answer(words))  # and exit 0: a failing command would stop the whole skill from loading
