# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What a person typed, as a question that bridge.ask works out: {"c": question} or one thing to ask back, {"ask": key, "say": why, "options": [{label, mean}]}.

No model and no guess. Every word has to be accounted for: a heading of the file, a value of the file, a day, a limit, a way to work it out, or one of the few words
that change nothing (ช่วย, หน่อย, ครับ). A word left over is asked about, with choices out of the file, and nothing is worked out before it is answered."""
import difflib, re

import dates
from figures import DIGITS
from heard import cells, headings
from spell import closest, perhaps, split
from worth import money

HEAR = {"sum": "ผลรวม|ยอดรวม|รวมยอด|รวมเป็น|รวมกัน|รวมทั้งหมด|รวมทั้งสิ้น|รวม|บวกกัน|บวก|total|sum", "mean": "ค่าเฉลี่ย|โดยเฉลี่ย|เฉลี่ย|average|mean|avg", "median": "ค่ามัธยฐาน|มัธยฐาน|ค่ากลาง|median"}
MOST = r"(?:มาก|สูง|เยอะ|แพง|ใหญ่|นาน|หนัก)\s*(?:ที่)?\s*สุด|มากสุด|ค่าสูงสุด|ขายดี\s*(?:ที่)?\s*สุด|max(?:imum)?|highest"
LEAST = r"(?:น้อย|ต่ำ|ถูก|เล็ก|เบา)\s*(?:ที่)?\s*สุด|ค่าต่ำสุด|min(?:imum)?|lowest"
COUNT = r"กี่\s*(?:แถว|รายการ|ครั้ง|บรรทัด)|จำนวน(?:แถว|รายการ|ครั้ง)|นับ(?:จำนวน)?(?:แถว|รายการ|ครั้ง)|how many rows"
BY = r"แยกเป็นราย|แยกตาม|แยกเป็น|แยกราย|แยก|แบ่งตาม|แบ่งเป็น|แบ่ง|จำแนกตาม|จำแนก|จัดกลุ่มตาม|ในแต่ละ|ของแต่ละ|แต่ละ|ราย|ต่อ|ตาม|group by|by|per"
WHICH = "ไหน|ใด|อะไร|ใคร"
NOT = r"ไม่รวมถึง|ไม่รวม|ไม่นับรวม|ไม่นับ|ไม่เอา|ไม่ใช่|ไม่ได้|ยกเว้น|นอกจาก|เว้น|ไม่|except|without|not"
AND = r"(?:\s|,|และ|กับ|หรือ|รวมถึง|แล้วก็|and|or|&|\+|/)*"
SCALE = {"ร้อย": 1e2, "พัน": 1e3, "หมื่น": 1e4, "แสน": 1e5, "ล้าน": 1e6}
NUM = r"(?:\d[\d,]*(?:\.\d+)?\s*(?:ร้อย|พัน|หมื่น|แสน|ล้าน)*|(?:ร้อย|พัน|หมื่น|แสน|ล้าน)+)"
UNIT = r"(?:\s*(?:บาท|ชิ้น|กล่อง|ตัว|อัน|ใบ|คน|ครั้ง|วัน|กก\.?|กิโลกรัม|กิโล|ลิตร|เมตร|ขวด|แพ็ค|ซอง|ถุง|%|เปอร์เซ็นต์|baht|pcs))?"
MORE, LESS = r"มากกว่า|เกินกว่า|เกิน|สูงกว่า|เยอะกว่า|แพงกว่า|หลัง|>", r"น้อยกว่า|ต่ำกว่า|ไม่ถึง|ถูกกว่า|ก่อน|<"
LEAST_OF, MOST_OF = r"ไม่น้อยกว่า|ไม่ต่ำกว่า|อย่างน้อย|ตั้งแต่|>=|≥", r"ไม่มากกว่า|ไม่สูงกว่า|ไม่เกิน|อย่างมาก|<=|≤"
VERB = r"ขายได้|ขายไป|ขายออก|ขาย|สั่งซื้อ|สั่ง|ซื้อ|จ่าย|ใช้ไป|ใช้|จอง|พัก|เหลือ|ทำได้|ผลิตได้|ผลิต|ได้"
GOODS = r"สินค้า|ทั้งร้าน|ทั้งหมดทุกอย่าง"
WORTH = r"มูลค่า(?:\s*(?:รวม|สต็อก|สต๊อก|สินค้า|คงคลัง|คงเหลือ|ของ|ใน)){0,4}|เป็นเงิน|ยอดเงิน|ยอดขาย|รายได้|ได้เงิน"
IDLE = """ช่วย ขอ อยากรู้ อยากทราบ อยากได้ อยากดู ต้องการ รบกวน หน่อย ที ครับ ด้วย ค่ะ คะ คับ ค่า จ้า จ้ะ จ๊ะ นะ นะคะ นะครับ สวัสดี ขอบคุณ ที่ ของ ใน มี เป็น คือ อยู่ ว่า เท่าไหร่ เท่าไร เท่าใด เท่าไหร่บ้าง กี่บาท บาท
ทั้งหมด ทั้งสิ้น ทั้งไฟล์ ทุกรายการ ทุกแถว ให้ ดู บอก หา คำนวณ คิด สรุป แสดง และ แต่ ได้ไหม ได้มั้ย ไหม บ้าง เฉพาะ เฉพาะของ จาก ไฟล์นี้ ไฟล์ ตารางนี้ ตาราง นี้ ยอด ค่า ผล แล้ว จะ มา ออกมา ไป คำตอบ รู้ ทราบ ผม ฉัน เรา หนู ดิฉัน พี่ กัน
ตอนนี้ รายการ ช่วง ตัวเลข การ เอา แค่ กับ , . ? ! : ; ( ) " ' - / the of in for is what please show me all how much and""".split()
IDLE.sort(key=len, reverse=True)
MARK = 0xE200  # one letter of the private area stands for a word of the file
TOK = "[\ue200-\uf7ff]"
JOIN_AFTER = "ัิีึืฺุู็่้๊๋์ํ๎ะาำๅ"
plain = lambda s: " ".join(re.sub("[\u200b-\u200d\ufeff]", "", s).replace("ํา", "ำ").translate(DIGITS).lower().split())


def figure(s):
    """12, 1,200, 1.5 หมื่น, แสน."""
    m = re.match(r"[\d,.]+", s)
    x = float(m[0].replace(",", "")) if m else 1.0
    for k in re.findall("|".join(SCALE), s):
        x *= SCALE[k]
    return f"{x:.10f}".rstrip("0").rstrip(".")


def fits(q, a, b):
    """Is q[a:b] a word of its own? Latin letters and figures need an edge, and no Thai letter loses the vowel over it; a word of one or two Thai letters needs an edge too."""
    left, right, w = q[a - 1:a], q[b:b + 1], q[a:b]
    if right and right in JOIN_AFTER:
        return False
    for edge, near in ((w[0], left), (w[-1], right)):
        if near and re.match(r"[a-z0-9]", edge) and re.match(r"[a-z]" if edge.isalpha() else r"[\d.]", near):
            return False
    return len(w) > 2 or not (re.match(r"[ก-๎]", left) or re.match(r"[ก-๎]", right)) or not re.match(r"[ก-๎]", w)


class Sheet:
    """The words of one table."""
    def __init__(self, t):
        self.t, self.heads = t, headings(t)
        self.date = {f: d for f in self.heads if f not in t.calc for d in [dates.column(cells(t, f), dates.today())] if d}
        self.number = [f for f in self.heads if f in t.calc]
        self.order = [f for f in self.heads if f in t.places() and f not in self.date]
        self.text = [f for f in self.heads if f not in self.date and f not in self.number and f not in self.order]
        self.names, self.cells, self.inside = {}, {}, {}
        for f in self.heads:
            self.names.setdefault(plain(f), []).append(f)
        for f in self.heads:  # ราคา (บาท) is also ราคา when no other column is
            k = re.split(r"\s*[(\[]", plain(f))[0].strip()
            if len(k) > 1 and sum(plain(g).startswith(k) for g in self.heads) == 1:
                self.names.setdefault(k, [f])
            k = re.split(r"\s*ต่อ", plain(f))[0] if f in self.number else plain(f)[4:].strip() if plain(f).startswith("ชื่อ") else ""  # ราคาต่อหน่วย: ราคา, ชื่อสินค้า: สินค้า
            if len(k) > 2 and sum(plain(g).startswith(k) for g in self.heads if g != f) == 0:
                self.names.setdefault(k, [f])
        for f in self.text:
            for v in t.kinds(f, t.rows):
                k = plain(v)
                if k and v not in ("(blank)", "(no name)"):
                    self.cells.setdefault(k, {}).setdefault(f, []).append(v)
                    for w in set(re.split(r"[\s(),/]+", k)) if " " in k or "(" in k else ():
                        if len(w) > 1 and not w.isdigit():
                            self.inside.setdefault(w, {}).setdefault(f, []).append(v)
        for f in self.text:  # สีดำ, where the column is สี and the cell says ดำ
            if len(plain(f)) < 4 and len(t.kinds(f, t.rows)) < 200:
                for v in t.kinds(f, t.rows):
                    if v not in ("(blank)", "(no name)") and plain(f) + plain(v) not in self.cells:
                        self.cells[plain(f) + plain(v)] = {f: [v]}
        self.also = {w: x for w, x in self.inside.items() if w in self.cells}  # ตรัง, where ตรัง สอง stands in the file too
        self.inside = {w: x for w, x in self.inside.items() if w not in self.cells}


class Ask(Exception):
    """One thing to ask back."""
    def __init__(self, key, say, options):
        self.key, self.say, self.options = key, say, options


class Again(Exception):
    """A word that is to be read as a value of the file."""


def pick(label, **mean):
    return {"label": label, "mean": mean}


class Reader:
    def __init__(self, s, q, given):
        self.s, self.q, self.given, self.tok = s, plain(q), given, {}
        self.first = self.q
        self.c = {"table": 0, "op": None, "col": None, "times": None, "where": [], "by": None}
        self.measures, self.texts, self.limits, self.unused, self.vague, self.told = [], [], [], [], [], []

    def mark(self, kind, *what):
        ch = chr(MARK + len(self.tok))
        self.tok[ch] = (kind, *what)
        return ch

    def words(self, table, make, loose=False):
        """Puts a mark in place of each word of the table that the question has, the longest first."""
        for w in sorted((w for w in table if w in self.q), key=len, reverse=True):
            at = self.q.find(w)
            while at >= 0:
                if fits(self.q, at, at + len(w)) or loose and self.q[at + len(w):at + len(w) + 1] not in [*JOIN_AFTER]:
                    self.q = self.q[:at] + make(w) + self.q[at + len(w):]
                at = self.q.find(w, at + 1)

    def sub(self, pattern, of):
        self.q = re.sub(pattern, of, self.q)

    def cls(self, *kinds):
        """The marks of these kinds as a class of letters that is never empty."""
        return "[" + ("".join(ch for ch, k in self.tok.items() if k[0] in kinds) or "\uf8ff") + "]"

    def read(self):
        s, t = self.s, self.s.t
        for w, mean in self.given.items():  # what was asked back and answered
            if not w.startswith("#") and w in self.q:
                self.q = self.q.replace(w, {"skip": lambda: " ", "col": lambda: self.mark("col", mean.get("col")), "count": lambda: " กี่รายการ ",
                                            "values": lambda: self.mark("val", {mean.get("in"): mean.get("values")}, mean.get("word", "")), "say": lambda: " " + mean.get("say", "") + " "}[next(iter(k for k in ("skip", "count", "values", "say", "col") if k in mean))]())
        both = {**s.inside, **s.cells}
        timely = {w for w in s.names if re.fullmatch(r"วันที่|วัน|เดือน|ปี|ไตรมาส|date|day|month|year", w)}
        table = {**{w: ("val",) for w in both}, **{w: ("col",) for w in s.names if w not in timely}}
        self.words(table, self.word)
        self.days()
        self.words({w: 1 for w in timely}, self.word, True)
        self.limit()
        self.sub(r"(?:ต่อ|ตาม|ราย|แยก)\s*ๆ", " ")
        self.products()
        self.groups()
        self.ways()
        self.conditions()
        self.leave()
        return self.settle()

    def word(self, w):
        s = self.s
        if w in s.names:
            if len(s.names[w]) > 1:
                raise Ask("#same", f"ไฟล์นี้มีคอลัมน์ชื่อ {w} มากกว่าหนึ่งคอลัมน์ ให้เปลี่ยนชื่อในไฟล์ก่อน", [])
            f = s.names[w][0]
            if w in s.cells:  # a value too
                return self.mark("val", s.cells[w], "")
            return self.mark("col", f)
        return self.mark("val", s.cells[w], "") if w in s.cells else self.mark("val", s.inside[w], w)

    def days(self):
        s = self.s
        # a period of the file's own words is left alone: every word of the file is a mark by now
        if not s.date or not dates.atoms(self.q, dates.today()):
            return
        named = [k[1] for ch, k in sorted(self.tok.items(), key=lambda x: self.q.find(x[0])) if k[0] == "col" and k[1] in s.date]
        f = self.given.get("#day", {}).get("col") or (named[0] if named else next(iter(s.date)) if len(s.date) == 1 else None)
        if not f:
            raise Ask("#day", "ไฟล์นี้มีวันที่หลายคอลัมน์ ใช้คอลัมน์ไหน", [pick(g, col=g) for g in s.date])
        rest, spans, out, words, why = dates.periods(self.q, list(s.date[f].values()), dates.today())
        if why:
            m = re.search(r"more than one: ([\d, ]+)", why)
            if m:
                raise Ask(words, f"ในไฟล์มี '{words}' หลายปี เอาปีไหน", [pick(f"{words} {y}", say=f"{words} {y}") for y in m[1].split(", ")])
            m = re.search(r"run from (\S+) to (\S+)", why)
            raise Ask("#say", f"ไม่มีแถวของ '{words}' ในไฟล์ วันที่ในไฟล์อยู่ระหว่าง {m[1]} ถึง {m[2]}" if m else f"อ่านช่วงเวลา '{words}' ไม่ออก ลองเขียนใหม่ เช่น ตั้งแต่ 1 ม.ค. 2569 ถึง 31 มี.ค. 2569", [])
        iso = lambda d: "" if d in (dates.D.min, dates.D.max) else d.isoformat()
        self.c["where"].append({"col": f, "how": "range", "spans": [[iso(a), iso(b)] for a, b in spans], "not": out})
        col = "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] == f)
        self.q = re.sub(f"[{col}]" if col and named else "\uf8ff", " ", rest, count=1)

    def limit(self):
        col = "[" + ("".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] in self.s.number + self.s.order) or "\uf8ff") + "]"
        own = lambda m, k: self.tok[m[k]][1] if m[k] else None

        def put(f, lo, hi, past=False, under=False):
            self.limits.append([f, lo, hi, past, under])
            return " "

        def compare(m):
            f = own(m, "a") or own(m, "b") or own(m, "c")
            w, x = m["w"], figure(m["x"])
            return put(f, x if re.fullmatch(MORE + "|" + LEAST_OF, w) else "", x if re.fullmatch(LESS + "|" + MOST_OF, w) else "", bool(re.fullmatch(MORE, w)), bool(re.fullmatch(LESS, w)))
        edge = r"(?![\d.])"
        self.dear = re.search("แพงกว่า|ถูกกว่า", self.q)
        self.sub(rf"(?P<a>{col})?\s*(?:ที่|เป็น|อยู่|มี)*\s*(?:ระหว่าง|ตั้งแต่|จาก)?\s*(?P<x>{NUM}){UNIT}\s*(?:ถึง|-|–|กับ|จนถึง)\s*(?P<y>{NUM}){edge}(?P<b>\s*{col})?{UNIT}",
                 lambda m: put(own(m, "a") or (self.tok[m["b"].strip()][1] if m["b"] else None), figure(m["x"] + ("" if re.search("|".join(SCALE), m["x"]) or float(figure(re.match(r"[\d,.]*", m["x"])[0] or "1")) >= float(figure(re.match(r"[\d,.]*", m["y"])[0] or "1")) else re.sub(r"[\d,.\s]", "", m["y"]))), figure(m["y"])))  # 2 ถึง 5 พัน is 2,000 to 5,000
        self.sub(rf"(?P<a>{col})?\s*(?:ที่|เป็น|อยู่|มี)*\s*(?P<w>{LEAST_OF}|{MOST_OF}|{MORE}|{LESS})\s*(?P<b>{col})?\s*(?P<x>{NUM}){edge}\s*(?P<c>{col})?{UNIT}\s*(?:ขึ้นไป|ลงมา|ลงไป)?", compare)
        self.sub(rf"(?P<a>{col})?\s*(?:ที่|เป็น|อยู่|มี)*\s*(?P<x>{NUM}){edge}\s*(?P<c>{col})?{UNIT}\s*(?P<w>ขึ้นไป|ลงมา|ลงไป|หรือมากกว่า|หรือน้อยกว่า)",
                 lambda m: put(own(m, "a") or own(m, "c"), *((figure(m["x"]), "") if m["w"] in ("ขึ้นไป", "หรือมากกว่า") else ("", figure(m["x"])))))
        exact = "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] in self.s.number + self.s.order)
        self.sub(rf"(?P<a>[{exact or chr(0xf8ff)}])\s*(?:เป็น|เท่ากับ|=|คือ)?\s*(?P<x>{NUM}){edge}{UNIT}", lambda m: put(own(m, "a"), figure(m["x"]), figure(m["x"])))
        for i, (f, lo, hi, past, under) in enumerate(self.limits):
            if f is None and i and self.limits[i - 1][0]:  # ราคาตั้งแต่ 40 แต่ไม่เกิน 100
                f = self.limits[i][0] = self.limits[i - 1][0]
            if f is None:
                f = self.given.get(f"#limit{i}", {}).get("col")
                price = [g for g in self.s.number if re.search("ราคา|price", plain(g))]
                if not f and len(price) == 1 and self.dear:
                    f = price[0]
                if not f:
                    self.limits[i][0] = None
                    raise Ask(f"#limit{i}", f"{'มากกว่า' if past else 'ตั้งแต่' if lo else 'น้อยกว่า' if under else 'ไม่เกิน'} {lo or hi} หมายถึงคอลัมน์ไหน", [pick(g, col=g) for g in self.s.number + self.s.order])
            if f not in self.s.number + self.s.order:
                raise Ask("#say", f"{f} ไม่ใช่ตัวเลข เทียบมากน้อยไม่ได้", [])
            self.c["where"].append({"col": f, "how": "range", "from": lo, "to": hi, "above": past, "below": under})

    def products(self):
        col = self.cls("col")

        def put(m):
            f, g = self.tok[m[1]][1], self.tok[m[2]][1]
            if f in self.s.number and g in self.s.number:
                self.measures.append((f, g))
                return " "
            return m[0]
        self.sub(rf"({col})\s*(?:คูณ(?:กับ|ด้วย)?|x|×|\*)\s*({col})", put)

    def groups(self):
        s, found = self.s, []
        cols = "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] not in s.number) or "\uf8ff"
        part = {"เดือน": "month", "month": "month", "ปี": "year", "year": "year", "วัน": "day", "วันที่": "day", "day": "day"}

        def put(what, which):
            if what in self.tok:
                f = self.tok[what][1]
                found.append(({"col": f, "part": "month" if re.fullmatch("เดือน|month", plain(f)) else "day" if f in s.date else ""}, which))
            elif s.date:
                f = self.given.get("#day", {}).get("col") or next((w["col"] for w in self.c["where"] if "spans" in w), None) or (next(iter(s.date)) if len(s.date) == 1 else None)
                if not f:
                    raise Ask("#day", "ไฟล์นี้มีวันที่หลายคอลัมน์ ใช้คอลัมน์ไหน", [pick(g, col=g) for g in s.date])
                found.append(({"col": f, "part": part[what]}, which))
            else:
                raise Ask("#say", "ไฟล์นี้ไม่มีคอลัมน์ที่อ่านเป็นวันที่ได้ จึงแยกตามเวลาไม่ได้", [])
            return " "
        when = r"เดือน|ปี|วันที่|วัน|month|year|day"
        self.sub(rf"([{cols}]|{when})\s*(?:{WHICH})(?:บ้าง)?", lambda m: put(m[1], True))
        several = rf"([{cols}]|{when})((?:\s*(?:และ|กับ|,|and|&)\s*(?:{BY})?\s*(?:[{cols}]|(?:{when})(?!\w)))*)"  # ตามสาขาและพนักงาน is two

        def each(m):
            for x in [m[1], *re.findall(rf"[{cols}]|{when}", m[2])]:
                put(x, False)
            return " "
        self.sub(rf"(?<![a-z])(?:{BY})(?:\s*(?:{BY}))?\s*{several}(?![a-z])", each)
        self.sub(r"ทุก\s*(เดือน|ปี|วัน)", lambda m: put(m[1], False))
        text = "".join(ch for ch in cols if ch in self.tok and self.tok[ch][1] in s.text) or "\uf8ff"
        self.sub(rf"ทุก\s*[{text}]|[{text}]\s*ทั้งหมด", " ")
        if found:
            self.sub(r"แยก(?:ตาม)?|แบ่ง(?:ตาม)?", " ")  # แยกยอดรวมตาม<สาขา>
        some = {(g["col"], g["part"]): (g, w) for g, w in found}
        if len(some) > 1:
            given = self.given.get("#by", {}).get("by")
            if not given:
                name = {"": "", "month": " รายเดือน", "year": " รายปี", "day": " รายวัน"}
                raise Ask("#by", "แยกได้ทีละอย่าง เอาแบบไหน", [pick(g["col"] + name[g["part"]], by=[g["col"], g["part"]]) for g, _ in some.values()])
            some = {k: v for k, v in some.items() if list(k) == given}
        for g, which in some.values():
            self.c["by"], self.which = g, which

    which = False

    def ways(self):
        cols = self.cls("col")
        self.ops = []

        def distinct(m):
            f = self.tok[m[1]][1]
            if f in self.s.number:
                self.measures.append((f, None))
                return " "
            self.ops.append("distinct"); self.of = f
            return " "
        self.sub(rf"(?:จำนวน\s*|มี\s*)?กี่\s*({cols})", distinct)
        for pattern, op in ((COUNT, "count"), (MOST, "max"), (LEAST, "min"), *((v, k) for k, v in HEAR.items())):
            if re.search(rf"(?<!ไม่)(?:{pattern})", self.q):
                self.ops.append(op)
                self.sub(rf"(?<!ไม่)(?<![a-z])(?:{pattern})(?![a-z])", " ")

    def conditions(self):
        """Values of the file, with the ไม่รวม before them and the heading they stand behind."""
        val, col = self.cls("val"), self.cls("col")
        many = rf"{val}(?:(?:{AND[:-1]}|ของ|รุ่น|ยี่ห้อ)*(?:{col}\s*)?{val})*"

        def put(out):
            def run(m):
                text, last, by, near, joined = m[0], None, {}, None, True
                for ch in re.findall(rf"{TOK}|และ|กับ|หรือ|รวมถึง|แล้วก็|\band\b|\bor\b|[,&+/]", text):
                    k = self.tok.get(ch)
                    if not k:
                        joined = True
                        continue
                    if k[0] == "col":
                        near = k[1]
                        continue
                    where = k[1]
                    f = near if near in where else next(iter(where)) if len(where) == 1 else last if last in where else None
                    f = f or self.given.get("#in" + "/".join(sorted(where)), {}).get("col")
                    if f not in where:
                        raise Ask("#in" + "/".join(sorted(where)), f"'{k[2] or next(iter(where.values()))[0]}' มีอยู่หลายคอลัมน์ หมายถึงคอลัมน์ไหน", [pick(g, col=g) for g in where])
                    if joined or f not in by:
                        by.setdefault(f, []).append([])
                    by[f][-1].append((where[f], k[2]))
                    last, joined = f, False
                if len(by) > 1 and re.search(r"หรือ|\bor\b", text):
                    raise Ask("#say", "คำว่า 'หรือ' ระหว่างคนละคอลัมน์ยังคำนวณให้ไม่ได้ ลองถามทีละเงื่อนไข", [])
                if near and near not in by:  # the heading is not theirs
                    self.texts.append(near)
                for f, groups in by.items():
                    vs, said = [], []
                    if len(groups) > 1 and len(groups[-1]) > 1 and all(len(g) == 1 for g in groups[:-1]) and all(w for g in groups for _, w in g):  # ผ้าเบรกและหัวเทียนของวีออส
                        name = [" ".join(w for _, w in g) for g in groups]
                        tail = " ".join(w for _, w in groups[-1][1:])
                        mix = self.given.get("#mix", {}).get("all")
                        if mix is None:
                            raise Ask("#mix", f"คำว่า {tail} ใช้กับอะไร", [pick(f"ทุกอย่าง ({' และ '.join(w for g in groups for _, w in g[:1])} เฉพาะ {tail})", all=True), pick(f"แค่ {name[-1]}", all=False)])
                        if mix:
                            groups = [g[:1] + groups[-1][1:] for g in groups]
                    for g in groups:
                        if any(w for _, w in g):  # ผ้าเบรก วีออส: both words in one cell
                            some = [v for v in g[0][0] if all(v in x for x, _ in g)]
                            name = " ".join(w or x[0] for x, w in g)
                            if not some:
                                raise Ask("#say", f"ไม่มี {f} ที่มีคำว่า {' กับ '.join(w or x[0] for x, w in g)} อยู่ด้วยกัน ถ้าต้องการทั้งสองอย่างให้ใส่คำว่า หรือ คั่น", [])
                            said.append(name)
                            self.vague.append((f, out, name, some))
                        else:
                            some = [v for x, _ in g for v in x]
                            for v in some:
                                more = [x for x in self.s.also.get(plain(v), {}).get(f, []) if x not in some]
                                if more:
                                    self.told.append(f"ใช้เฉพาะ {f} ที่เขียนว่า '{v}' ทั้งช่อง ไม่ได้ใช้ '{more[0]}'" + (f" และอีก {len(more) - 1} แบบ" if len(more) > 1 else "") + f" ที่มีคำว่า {v} อยู่ด้วย")
                        vs += some
                    self.c["where"].append({"col": f, "how": "out" if out else "in", "values": list(dict.fromkeys(vs)), **({"word": " หรือ ".join(said)} if len(said) == len(groups) else {})})
                return " "
            return run
        idle = r"(?:\s|ของ|ที่|เป็น|พวก|รายการ|ตัว|ได้|ใช่)*"
        text = "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] in self.s.text) or "\uf8ff"
        self.sub(rf"(?:{NOT}){idle}(?:[{text}]\s*)?{idle}{many}", put(True))
        self.sub(rf"(?:[{text}]\s*(?:ที่|เป็น|คือ|=|ชื่อ|ของ|ใน)*\s*)?{many}", put(False))
        same = {}
        for w in self.c["where"]:  # สาขาตรัง ... สาขากระบี่: two values of one column are either of them
            if w["how"] in ("in", "out"):
                k = (w["col"], w["how"])
                if k in same:
                    a = same[k]
                    if w["how"] == "in" and (a.get("word") or w.get("word")):  # ผ้าเบรก ... ของวีออส
                        a["values"] = [v for v in a["values"] if v in w["values"]]
                        a["word"] = f"{a.get('word') or ' หรือ '.join(a['values'][:3])} {w.get('word') or ' หรือ '.join(w['values'][:3])}"
                        if not a["values"]:
                            raise Ask("#say", f"ไม่มี {w['col']} ที่ตรงกับทุกคำที่พิมพ์ ถ้าต้องการหลายอย่างให้ใส่คำว่า หรือ คั่น", [])
                    else:
                        a["values"] += [v for v in w["values"] if v not in a["values"]]
                        if a.get("word") and w.get("word"):
                            a["word"] += " หรือ " + w["word"]
                        else:
                            a.pop("word", None)
                    w["gone"] = True
                else:
                    same[k] = w
        self.c["where"] = [w for w in self.c["where"] if not w.pop("gone", False)]

    def leave(self):
        """The headings that are left, then the words that are left."""
        s = self.s
        for ch in re.findall(TOK, self.q):
            k = self.tok[ch]
            if k[0] == "col":
                (self.measures.append((k[1], None)) if k[1] in s.number + s.order else self.texts.append(k[1]))
        self.q = re.sub(TOK, " ", self.q)
        if re.search(WORTH, self.q):
            pairs = [(f, x.rsplit(" * ", 1)[1]) for f, x in money(s.t).items() if x]
            held = [m for m in self.measures if any(m[0] == f for f, _ in pairs)]
            keys = {p: re.sub(r"ราคา|ต้น|ต่อ.*|\(.*|\s", "", plain(p[0])) for p in pairs}  # ต้นทุน is asked for as ตามทุน
            said = [p for p, k in keys.items() if len(k) > 1 and re.search(rf"(?:ตาม|จาก|ด้วย|เป็น)\s*(?:ราคา|ต้น)*{re.escape(k)}", self.q)]
            if len(said) == 1 and not held:
                held = [said[0]]
                self.q = re.sub(rf"(?:คิด)?(?:ตาม|จาก|ด้วย|เป็น)\s*(?:ราคา|ต้น)*{re.escape(keys[said[0]])}", " ", self.q)
            given = self.given.get("#worth", {}).get("pair")
            if given or len(pairs) == 1 or held:
                f = given or next((p for p in pairs if held and p[0] == held[0][0]), pairs[0])
                self.measures = [tuple(f)]
                self.q = re.sub(WORTH, " ", self.q)
            elif pairs:
                raise Ask("#worth", "คิดเป็นเงินจากราคาไหน", [pick(f"{f} × {g}", pair=[f, g]) for f, g in pairs])
        self.q = re.sub(GOODS, self.verb, self.q)
        if self.measures:
            self.q = re.sub(r"(?:คิด)?ตาม(?=\s|$)", " ", self.q)  # มูลค่าตาม<ทุน>: the column is taken already
            self.q = re.sub(r"กี่\s*[ก-๎]{1,8}(?=\s|$|[^ก-๎])", " ", self.q)  # จำนวนรวมกี่ชิ้น: the column says what is counted
            self.q = re.sub(VERB, self.verb, self.q)
        else:  # ผ้าเบรกเหลือเท่าไร: the one column of figures with that word in its name
            m = re.search(VERB, self.q)
            some = [f for f in s.number if m and m[0] in plain(f) and f not in money(s.t)]
            if len(some) == 1 and m[0] != "ได้":
                self.measures = [(some[0], None)]
                self.q = self.q.replace(m[0], " ", 1)
            elif m:  # หมูขายได้เท่าไร: หมู is asked about, and then which figures
                self.q = re.sub(VERB, self.verb, self.q)
            if m:
                self.q = re.sub(r"กี่\s*[ก-๎]{1,8}(?=\s|$|[^ก-๎])", " ", self.q)
        for run in re.split(r"\s+", self.q):
            word = self.idle(run)
            if word:
                self.other(word)
                raise self.unknown(word)

    def verb(self, m):
        """What was done with the goods changes nothing when no cell tells one kind from another; the person is told that it was not used."""
        w = m[0]
        if any(w in k for k in self.s.cells):
            return w
        if w != "ได้" and not re.fullmatch(GOODS, w):
            self.unused.append(w)
        return " "

    def other(self, word):
        """A name that the file spells in another way, by the rules of the skill (ซัมซุง, Samsung): taken, and told."""
        s = self.s
        known = [k for k in [*s.cells, *s.inside] if 2 < len(k) < 60 and not re.fullmatch(r"[\d\W]+", k)][:20000]
        hit = closest(word, known)
        if not hit and len(word) < 40:
            word, hit = split(word, known) or (word, None)
        if hit and word not in self.given and word in self.first:
            where = s.cells.get(hit) or s.inside[hit]
            if len(where) == 1:
                f = next(iter(where))
                raise Again(word, {"in": f, "values": where[f], "word": "" if hit in s.cells else hit, "auto": True}, f"อ่าน '{word}' เป็น '{where[f][0] if hit in s.cells else hit}' ที่มีในไฟล์")

    def idle(self, run):
        """What is left of a run of letters without the words that change nothing."""
        cut = [True] + [False] * len(run)
        for i in range(len(run)):
            if cut[i]:
                for w in IDLE:
                    if run.startswith(w, i) and (not w.isascii() or not w.isalpha() or not re.match(r"[a-z]", run[i + len(w):i + len(w) + 1])):
                        cut[i + len(w)] = True
        if cut[-1]:
            return ""
        a = max(i for i, x in enumerate(cut) if x)
        end = [False] * len(run) + [True]
        for i in range(len(run) - 1, -1, -1):
            end[i] = any(run.startswith(w, i) and end[i + len(w)] for w in IDLE)
        b = min((i for i, x in enumerate(end) if x and i > a), default=len(run))
        while b < len(run) and run[b] in JOIN_AFTER:
            b += 1
        return run[a:b]

    def unknown(self, w):
        s, options = self.s, []
        heads = [f for f in s.heads if len(w) > 1 and (w in plain(f) or len(plain(f)) > 2 and plain(f) in w)]
        near = [f for k in difflib.get_close_matches(w, s.names, 3, 0.7) for f in s.names[k]]
        for f in dict.fromkeys(heads + near):
            options.append(pick(f"คอลัมน์ {f}", col=f))
        for f in s.text:
            held = [v for v in s.t.kinds(f, s.t.rows) if v not in ("(blank)", "(no name)") and len(w) > 1 and w in plain(v)]
            if held:
                options.append(pick(f"{f} ที่มีคำว่า {w} ({len(held):,} แบบ)" if len(held) > 1 else f"{f} {held[0]}", **{"in": f, "values": held, "word": w if len(held) > 1 else ""}))
        for k in perhaps(w, list(s.cells)[:20000]):
            for f, vs in s.cells[k].items():
                options.append(pick(f"{f} {vs[0]}", **{"in": f, "values": vs}))
        if len(s.cells) < 5000:
            for k in difflib.get_close_matches(w, s.cells, 3, 0.6):
                for f, vs in s.cells[k].items():
                    if not any(o["mean"].get("values") == vs for o in options):
                        options.append(pick(f"{f} {vs[0]}", **{"in": f, "values": vs}))
        if not options or not (self.measures or self.ops):
            options += [pick(f"คอลัมน์ {f}", col=f) for f in s.number if f not in heads + near][:4]
        return Ask(w, f"ไม่แน่ใจว่า '{w}' หมายถึงอะไร", options[:7] + [pick("ไม่ต้องสนใจคำนี้", skip=True)])

    def which_one(self):
        """A word that fits several values (สมชาย ใจดี, สมชาย แซ่ลิ้ม) is asked about: they may be one kind or two people, and only the person knows."""
        t, done = self.s.t, []
        chosen = {g["word"] for g in self.given.values() if g.get("word") and not g.get("auto")}
        for f, out, name, some in self.vague:
            w = next((w for w in self.c["where"] if w["col"] == f and w["how"] == ("out" if out else "in")), None)
            live = [v for v in some if w and v in w["values"]]
            if len(live) < 2 or name in chosen or self.c["by"] and self.c["by"]["col"] == f or any(set(live) <= d for d in done):
                continue
            key = f"#which{f} {name}"
            g = self.given.get(key)
            if not g:
                held = t.kinds(f, t.rows)
                live.sort(key=lambda v: (-len(held[v]), v))
                every = {**pick(f"ทุกแบบที่มีคำว่า {name}", every=True), "rows": sum(len(held[v]) for v in live)}
                each = [{**pick(" ".join(v.split()), only=[v]), "rows": len(held[v])} for v in live[:8]]
                raise Ask(key, f"{f} ที่มีคำว่า '{name}' มี {len(live):,} แบบ {'ไม่เอาแบบไหน' if out else 'เอาแบบไหน'}" + (" ถ้าไม่เห็นในรายการ ให้พิมพ์ชื่อเต็ม" if len(live) > 8 else ""), each + [every] if len(live) < 5 else [every] + each)
            if "only" in g:
                w["values"] = [v for v in w["values"] if v not in live or v in g["only"]]
                w.pop("word", None)
            else:
                done.append(set(live))

    def settle(self):
        """One way to work out one figure, or a question back."""
        self.which_one()
        c, s, ops = self.c, self.s, list(dict.fromkeys(self.ops))
        rank = next((o for o in ops if o in ("max", "min")), None) if c["by"] and self.which else None
        if c["by"] and self.which and not rank and not ops and not self.measures:
            pass
        if rank:
            ops.remove(rank)
        measures = list(dict.fromkeys(self.measures))
        for f in self.texts:
            if c["by"] and c["by"]["col"] == f:
                continue
            k = f"#text{f}"
            g = self.given.get(k)
            if not g and ("max" not in ops and "min" not in ops or c["by"]):
                if f != s.text[0]:  # จำนวนรวมของสินค้า says what the rows are; another column is told
                    self.unused.append(f)
                continue
            if not g:
                raise Ask(k, f"พูดถึง {f} ให้ทำอะไรกับคอลัมน์นี้", [pick(f"แยกยอดตาม {f}", by=f), pick(f"นับว่ามีกี่ {f} ไม่ซ้ำกัน", distinct=f), pick("ไม่ต้องสนใจคำนี้", skip=True)])
            if "by" in g:
                c["by"] = {"col": f, "part": "month" if f in s.date else ""}
                if ops in (["max"], ["min"]):
                    rank = ops.pop()
            elif "distinct" in g:
                ops, self.of = ["distinct"], f
        given = self.given.get("#op", {})
        if "op" in given:
            ops = [given["op"]]
        if len(ops) > 1 and "count" in ops and not measures:
            ops = ["count"]
        if set(ops) == {"sum", "distinct"}:
            ops = ["distinct"]
        if len(ops) > 1:
            raise Ask("#op", "คำนวณได้ทีละอย่าง เอาอย่างไหน", [pick(NAMES[o], op=o) for o in ops])
        op = ops[0] if ops else None
        if op == "distinct":
            return {"c": {**c, "op": op, "col": self.of, "rank": rank}}
        col = self.given.get("#col", {})
        if "col" in col:
            measures = [(col["col"], col.get("times"))]
        elif col.get("count"):
            op, measures = "count", []
        if op == "count" and measures and "op" not in given:
            f = measures[0][0]
            raise Ask("#op", "นับจำนวนแถว หรือเอายอดของคอลัมน์", [pick("นับจำนวนแถว", op="count"), pick(f"ผลรวม {f}", op="sum")])
        if op == "count":
            return {"c": {**c, "op": "count", "rank": rank}}
        code = lambda f: re.search(r"รหัส|เลขที่|เบอร์|โทร", f)
        if not measures:
            some = [f for f in s.number if not code(f)] + ([f for f in s.order] if op in ("max", "min") else [])
            if len(some) == 1 and op:
                measures = [(some[0], None)]
            else:
                pairs = [(f, x.rsplit(" * ", 1)[1]) for f, x in money(s.t).items() if x] if op != "median" else []
                raise Ask("#col", "เอาตัวเลขจากคอลัมน์ไหน", [pick(f"{f} × {g}", col=f, times=g) for f, g in pairs][:2] + [pick(f, col=f) for f in some][:8] + ([pick("นับจำนวนแถว", count=True)] if op in (None, "sum") else []))
        if len(measures) > 1:
            raise Ask("#col", "คำนวณได้ทีละคอลัมน์ เอาคอลัมน์ไหน", [pick(f"{f} × {g}" if g else f, col=f, times=g) for f, g in measures])
        f, times = measures[0]
        price = f in money(s.t) and not times
        if f in s.order and op not in ("max", "min"):
            if rank:
                op = rank
            else:
                raise Ask("#op", f"{f} เป็นปีหรือลำดับ เอาแบบไหน", [pick("ค่าสูงสุด", op="max"), pick("ค่าต่ำสุด", op="min")])
        if not op:
            if rank:
                op = rank if price else "sum"
            elif price or re.search(r"%|ร้อยละ|อัตรา|ราคา", f) and not times:
                raise Ask("#op", f"เอา {f} แบบไหน", [pick(f"{NAMES[o]} {f}", op=o) for o in ("mean", "max", "min", "sum")])
            else:
                op = "sum"
        if op == "mean" and c["by"] and c["by"]["part"] and "#mean" not in self.given and not self.which:
            raise Ask("#mean", "เฉลี่ยแบบไหน", [pick("ค่าเฉลี่ยต่อแถว ของแต่ละช่วงเวลา", ok=True)])
        return {"c": {**c, "op": op, "col": f, "times": times, "rank": rank}}


NAMES = {"sum": "ผลรวม", "mean": "ค่าเฉลี่ย", "median": "มัธยฐาน", "max": "ค่าสูงสุด", "min": "ค่าต่ำสุด", "count": "จำนวนแถว", "distinct": "จำนวนที่ไม่ซ้ำ"}
KEPT = {}


def read(tables, q, given):
    """The question for the table it fits best; two that fit alike are asked about."""
    if not plain(q):
        return {"ask": "#say", "say": "พิมพ์สิ่งที่อยากรู้จากไฟล์นี้", "options": []}
    if KEPT.get("of") != [id(t) for t in tables]:
        KEPT.update(of=[id(t) for t in tables], sheets=[Sheet(t) for t in tables], tables=list(tables))
    best = []
    for i, s in enumerate(KEPT["sheets"]):
        if "#table" in given and given["#table"]["table"] != i:
            continue
        told, more = [], dict(given)
        try:
            for _ in range(6):
                r = Reader(s, q, more)
                try:
                    got = r.read()
                    break
                except Again as a:
                    more[a.args[0]] = a.args[1]
                    told.append(a.args[2])
            else:
                raise Ask("#say", "อ่านคำขอนี้ไม่ออก ลองเขียนให้สั้นลง", [])
            got["told"] = told + list(dict.fromkeys(r.told))
            got["unused"] = list(dict.fromkeys(r.unused))
            got["c"]["table"] = i
            best.append(((0, -len(r.tok)), i, got))
        except Ask as a:
            best.append((({"#": 1}.get(a.key[:1], 2), -len(r.tok)), i, {"ask": a.key, "say": a.say, "options": a.options}))
    best.sort(key=lambda x: x[:2])
    same = [x for x in best if x[0] == best[0][0]]
    if len(same) > 1:
        name = lambda i: tables[i].name or f"ตารางที่ {i + 1}"
        return {"ask": "#table", "say": "เอาจากตารางไหน", "options": [pick(f"{name(i)} ({len(tables[i].rows):,} แถว)", table=i) for _, i, _ in same[:8]]}
    return best[0][2]
