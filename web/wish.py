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
SALE = r"ยอดขาย|ราคาขาย|ขายได้|ขายปลีก|ราคาปลีก|รายได้|รายรับ|มูลค่าขาย|\b(?:revenue|sales?|income|selling price)\b"  # headings of what comes in, of what it cost, and of other costs
COST = r"ต้นทุน|ราคาทุน|ราคาซื้อ|^ทุน|รายจ่าย|ค่าใช้จ่าย|\b(?:costs?|expenses?)\b"
SPENT = r"^ค่า(?!เฉลี่ย)|ส่วนลด|ภาษี|คอมมิชชั่น|\b(?:fee|discount|tax|shipping)\b"
SHARE = r"%|ร้อยละ|เปอร์เซ็น|อัตรา|สัดส่วน|มาร์จิ้น"
PROFIT = r"กำไร\s*(?:ขั้นต้น|สุทธิ|(?:หรือ)?ขาดทุน)?|\bprofit\b"
LINK = r"(?:และ|กับ|แล้วก็|รวมถึง|,|;|\n|&|\+|/|\band\b)"
TAKE, ADD = r"ลบ(?:ออก)?(?:ด้วย)?|หัก(?:ลบ|ออก)?(?:ด้วย)?|-|−|–", r"บวก(?:กับ|ด้วย)?|\+"
VERSUS = r"(?:เปรียบ)?เทียบ(?:กับ|กัน)?|ผลต่าง(?:ของ|ระหว่าง)?|ต่าง(?:จาก|กัน)|ห่าง(?:จาก|กัน)"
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


class Split(Exception):
    """Figures that each have a condition of their own are questions of their own."""


def label(some, signs=(" − ", " + ", " × ")):
    """[(sign, column, times or None)] as (ราคาขาย − ต้นทุน) × จำนวน."""
    less, more, by = signs
    join = lambda each: each[0] + "".join((less if s == "-" else more) + x for (s, _, _), x in zip(some[1:], each[1:]))
    if len(some) > 1 and some[0][2] and len({g for _, _, g in some}) == 1:
        return f"({join([f for _, f, _ in some])}){by}{some[0][2]}"
    return join([f + by + g if g else f for _, f, g in some])


parts_of = lambda m: [("+", m[0], m[1]), *(m[2] if len(m) > 2 else ())]  # of a measure: (column, times) or (column, times, ((sign, column, times), ...))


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
        self.was, self.seq, self.versus, self.priced, self.left, self.money = {}, [], False, None, [], False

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
                    ch = make(w)
                    self.was[ch] = w
                    self.q = self.q[:at] + ch + self.q[at + len(w):]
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
        self.parts()
        self.days()
        self.words({w: 1 for w in timely}, self.word, True)
        self.limit()
        self.sub(r"(?:ต่อ|ตาม|ราย|แยก)\s*ๆ", " ")
        self.products()
        self.made()
        self.groups()
        self.ways()
        self.conditions()
        self.leave()
        got = self.settle()
        used = {f for m in self.measures for _, *some in parts_of(m) for f in some}
        left = [f for f in self.left if f not in used]
        if left:
            self.told.append(f"กำไรนี้ยังไม่ได้หัก {', '.join(left[:4])}")
        return got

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
        two = sorted(x[:2] for x in dates.atoms(self.q, dates.today()))[:2] if s.date else []
        if len(two) > 1:  # มกราคมต่างจากกุมภาพันธ์
            a, b = two[0][1], two[1][0]
            m = re.fullmatch(rf"(\D*?)(?:{VERSUS}|{MORE[:-2]}|{LESS[:-2]})(?:เดือน|ปี|\s)*", self.q[a:b])
            if m:
                self.q = f"{self.q[:a]}{m[1]} กับ {self.q[b:]} ต่างกัน"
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

    def parts(self):
        """จำนวนรวมของตรัง และค่าส่งรวมของกระบี่: each figure has its own condition, so they are two questions and never one sum of both."""
        q, num = self.q, "[" + ("".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] in self.s.number) or "\uf8ff") + "]"
        some = [(m.start(), m.end(), "V", "") for m in re.finditer(rf"(?:{num}\s*)?(?:ที่|เป็น|อยู่|มี|\s)*(?:{LEAST_OF}|{MOST_OF}|{MORE}|{LESS}|ระหว่าง|ตั้งแต่)\s*(?:{num}\s*)?{NUM}|{num}\s*(?:เป็น|เท่ากับ|=|คือ)?\s*{NUM}", q)]
        if self.s.date:
            some += [(a[0], a[1], "V", "") for a in dates.atoms(q, dates.today())]
        some += [(m.start(), m.end(), "V", "") for m in re.finditer(self.cls("val"), q)]
        some += [(m.start(), m.end(), "F", self.tok[m[0]][1] if m[0] in self.tok else m[0]) for m in re.finditer(rf"{num}|{WORTH}|{PROFIT}", q) if not any(a < m.end() and m.start() < b for a, b, *_ in some)]
        run = []
        for x in sorted(some):
            if run and run[-1][2] == x[2]:
                run[-1] = (run[-1][0], max(x[1], run[-1][1]), *x[2:])
            else:
                run.append(x)
        kinds = "".join(x[2] for x in run)
        if not re.fullmatch("(?:FV){2,}|(?:VF){2,}", kinds) or re.search(VERSUS, q) and len({x[3] for x in run if x[2] == "F"}) == 1:
            return
        cuts = [0]
        for a, b in zip(run[1::2], run[2::2]):
            m = list(re.finditer(rf"\s*{LINK}\s*", q[a[1]:b[0]])) or list(re.finditer(r"\s+", q[a[1]:b[0]]))
            cuts += [a[1] + m[-1].start()] if m else [a[1]]
        out = [re.sub(rf"^\s*{LINK}", "", q[a:b]).strip() for a, b in zip(cuts, [*cuts[1:], len(q)])]
        by = rf"(?:{BY})\s*(?:{self.cls('col')}|เดือน|ปี|วัน)"
        m = re.search(rf"(?:{by}).*$", out[-1])
        if m and not any(re.search(by, x) for x in out[:-1]):  # ... แยกตามเดือน at the end is for all of them
            out[:-1] = [f"{x} {m[0]}" for x in out[:-1]]
        raise Split([re.sub(TOK, lambda m: self.was.get(m[0], ""), x) for x in out])

    def each(self, some, whole=False):
        """The measure of these parts. A price of one piece has to be multiplied before it stands beside an amount; what can't be told is asked."""
        priced, qty = self.prices(), None
        open_ = [f for _, f, g in some if not g and f in priced]
        if open_:
            qty = next((priced[f] for f in open_ if priced[f]), None) or self.given.get("#qty", {}).get("qty")
            if not qty:
                raise Ask("#qty", "คูณกับจำนวนไหน", [pick(f, qty=f) for f in self.s.number if f not in priced])
            full = [(s, f, g or (qty if f in priced else None)) for s, f, g in some]
            if whole and len(open_) == len(some):
                some = full
            else:
                way = self.given.get("#each")
                if not way:
                    raise Ask("#each", "มีราคาต่อชิ้นอยู่ในยอดนี้ คิดแบบไหน", [pick(label(full), full=True), pick(f"{label(some)} ของแต่ละแถว", full=False)])
                some = full if way["full"] else some
        return some[0][1], some[0][2], tuple(some[1:])

    def prices(self):
        """{a column with the price of one piece: the column of how many, or ""}"""
        if self.priced is None:
            self.priced = {f: x.rsplit(" * ", 1)[1] if x else "" for f, x in money(self.s.t).items()}
        return self.priced

    def paid(self, word):
        """The pairs price × quantity that a word for money may mean: what was sold is never worked out from what it cost."""
        some = [(f, g) for f, g in self.prices().items() if g]
        return [p for p in some if not re.search(COST, plain(p[0]))] or some if re.search("ยอดขาย|รายได้|ได้เงิน", word) else some

    def made(self):
        """Figures that are made of several columns: a difference, a sum of columns, the profit, or money beside another figure."""
        s = self.s
        fig = lambda m: f" {self.mark('fig', m)} "

        def profit(m):
            use = [f for f in s.number if not re.search(r"รหัส|เลขที่|" + SHARE, plain(f))]
            cost = [f for f in use if re.search(COST, plain(f))]
            sale = [f for f in use if re.search(SALE, plain(f)) and f not in cost] or [f for f in use if f in self.prices() and f not in cost]
            if not cost or not sale:
                raise Ask("#say", f"คิดกำไรให้ไม่ได้ เพราะไฟล์นี้ไม่มีคอลัมน์{'ต้นทุนหรือรายจ่าย' if not cost else 'ราคาขายหรือรายรับ'} ถ้ามีในชื่ออื่น ให้พิมพ์ว่าเอาคอลัมน์ไหนลบคอลัมน์ไหน", [])
            given = self.given.get("#profit", {}).get("of") or (len(cost) == len(sale) == 1 and [sale[0], cost[0]])
            if not given:
                raise Ask("#profit", "กำไรคิดจากคอลัมน์ไหน", [pick(f"{a} − {b}", of=[a, b]) for a in sale for b in cost][:8])
            if re.search(r"ราคา|\bprice", plain(given[0])) and given[0] not in self.prices() and "#unit" not in self.given:
                raise Ask("#unit", "ไฟล์นี้มีราคาของหนึ่งชิ้น แต่ไม่มีคอลัมน์ว่าขายไปกี่ชิ้น จึงคิดกำไรรวมให้ไม่ได้", [pick(f"เอา {given[0]} − {given[1]} ของแต่ละแถว", ok=True)])
            left = [f for f in use if re.search(SPENT, plain(f)) and f not in given]
            self.left = left
            return fig(self.each([("+", given[0], None), ("-", given[1], None)], True))
        if re.search(r"กี่\s*(?:%|เปอร์เซ็น)|คิดเป็น\s*(?:%|เปอร์เซ็น|ร้อยละ)|ร้อยละเท่า|สัดส่วน|อัตรากำไร|มาร์จิ้น", self.q) and not any(k[0] == "col" and re.search(SHARE, plain(k[1])) for k in self.tok.values()):
            raise Ask("#say", "ร้อยละหรือสัดส่วนยังคิดให้ไม่ได้ ถามเป็นยอดก่อนได้ เช่น กำไรรวม หรือยอดขายรวม", [])
        self.sub(PROFIT, profit)
        pieces = rf"(?:{VERB})?\s*กี่\s*(?!บาท|เปอร์เซ็น|รายการ|แถว|ครั้ง|บรรทัด|[{TOK[1:-1]}])[ก-๎]{{1,8}}?"
        many = re.search(rf"({pieces})\s*{LINK}\s*(?:เป็น|คิดเป็น|รวม)*\s*({WORTH})|({WORTH})(?:\s|รวม|เท่าไร|เท่าไหร่|กี่บาท)*{LINK}\s*({pieces})(?=\s|$)", self.q)  # ขายได้กี่ชิ้นและได้เงินเท่าไร
        pairs = self.paid(many[2] or many[3]) if many else []
        if len(pairs) == 1:
            a, b = (1, 2) if many[1] else (3, 4)
            first, then = (fig((pairs[0][1], None)), fig(tuple(pairs[0])))[:: 1 if many[1] else -1]
            self.q = self.q[:many.start(a)] + first + self.q[many.end(a):many.start(b)] + then + self.q[many.end(b):]
        one = self.cls("fig")
        num = "[" + one[1:-1] + "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] in s.number) + "]"
        ways = "|".join(HEAR.values())
        fill = rf"(?:\s|{ways}|ทั้งหมด|เท่าไหร่|เท่าไร|เท่าใด|กี่บาท)*"
        m = re.search(rf"{num}{fill}(?:{LINK}|{TAKE}){fill}({WORTH})|({WORTH}){fill}(?:{LINK}|{TAKE}|{ADD}){fill}{num}", self.q)
        m = m or re.search(num, self.q) and re.search(rf"(?=(ยอดขาย|รายได้))\1(?!\s*(?:ตาม|จาก|\())", self.q)  # ยอดขาย ต้นทุน กำไร: what was sold is never the cost that stands beside it
        if m:  # รวมจำนวนและยอดขาย: money is a figure of its own here
            k = 1 if m[1] else 2
            pairs = self.paid(m[k])
            f = self.given.get("#worth", {}).get("pair") or (pairs[0] if len(pairs) == 1 else None)
            if not f and pairs:
                raise Ask("#worth", "คิดเป็นเงินจากราคาไหน", [pick(f"{f} × {g}", pair=[f, g]) for f, g in pairs])
            if f:
                self.q = self.q[:m.start(k)] + fig(tuple(f)) + self.q[m.end(k):]
        num = "[" + num[1:-1] + self.cls("fig")[1:-1] + "]"

        def of(ch, sign="+"):
            k = self.tok[ch]
            return [(sign, k[1], None)] if k[0] == "col" else [(sign if s == "+" else {"+": "-", "-": "+"}[sign], f, g) for s, f, g in parts_of(k[1])]

        def chain(m):
            some, sign = [], "+"
            for ch in re.findall(rf"{num}|{TAKE}|{ADD}", m[0]):
                if re.fullmatch(num, ch):
                    some += of(ch, sign)
                else:
                    sign = "-" if re.fullmatch(TAKE, ch) else "+"
            return fig(self.each(some))
        less = lambda a, b: lambda m: fig(self.each(of(m[a]) + of(m[b], "-")))
        self.sub(rf"{num}(?:\s*(?:{TAKE}|{ADD})\s*{num})+", chain)
        self.sub(rf"ผลต่าง\s*(?:ของ|ระหว่าง)?\s*({num})\s*(?:กับ|และ|จาก|-)\s*({num})", less(1, 2))
        self.sub(rf"({num})\s*(?:กับ|และ)\s*({num})\s*(?:ต่าง|ห่าง)(?:กัน)?(?:อยู่)?", less(1, 2))
        asked = r"\s*(?:อยู่|ไป)?\s*(?=เท่าไ|เท่าใด|กี่)"
        self.sub(rf"(?<!ที่)(?<!ที่ )({num})\s*(?:ต่างจาก|ห่างจาก|มากกว่า|สูงกว่า|เกิน)\s*({num}){asked}", less(1, 2))
        self.sub(rf"(?<!ที่)(?<!ที่ )({num})\s*(?:น้อยกว่า|ต่ำกว่า)\s*({num}){asked}", less(2, 1))

    def products(self):
        col = self.cls("col")

        def put(m):
            f, g = self.tok[m[1]][1], self.tok[m[2]][1]
            if f in self.s.number and g in self.s.number:
                return f" {self.mark('fig', (f, g))} "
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
        self.sub(rf"([{cols}]|{when})\s*(?:คน|ตัว|อัน|แห่ง|เจ้า|ราย)?(?:{WHICH})(?:บ้าง)?", lambda m: put(m[1], True))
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
        some = {}
        for g, which in found:  # แยกตามเดือนและปี: a month is said with its year
            k = (g["col"], g["part"])
            fine = ["", "year", "month", "day"]
            old = next((x for x in some if x[0] == k[0]), None)
            if old and fine.index(old[1]) >= fine.index(k[1]):
                some[old] = (some[old][0], some[old][1] or which)
                continue
            if old:
                which = some.pop(old)[1] or which
            some[k] = (g, which)
        if len(some) > 2:
            given = self.given.get("#by", {}).get("by")
            if not given:
                name = {"": "", "month": " รายเดือน", "year": " รายปี", "day": " รายวัน"}
                two = [(a, b) for i, a in enumerate(some) for b in list(some)[i + 1:]]
                raise Ask("#by", "แยกพร้อมกันได้สองอย่าง เอาคู่ไหน", [pick(" และ ".join(k[0] + name[k[1]] for k in x), by=[list(k) for k in x]) for x in two][:8])
            some = {k: v for k, v in some.items() if list(k) in given}
        if len(some) == 1:
            self.c["by"], self.which = next(iter(some.values()))
        elif some:
            (a, x), (b, y) = some.values()
            self.c["by"], self.c["by2"] = (b, a) if x and not y else (a, b)  # แต่ละเดือนสาขาไหน: within each month
            self.which = x or y
            if x and y:
                self.c["over"] = True

    which = False

    def ways(self):
        cols = self.cls("col")
        self.ops = []
        num = "[" + self.cls("fig")[1:-1] + "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] in self.s.number) + "]"
        text = "".join(ch for ch, k in self.tok.items() if k[0] == "col" and k[1] not in self.s.number) or "\uf8ff"
        guard = lambda p: rf"(?<!ไม่)(?<![a-z])(?:{p})(?![a-z])"
        self.sub(rf"(?<!ละ)(?<!ตาม)(?<!ราย)(?<!ไม่)(?:มี\s*)?([{text}])\s*(?:มี|ทั้งหมด|อยู่|\s)*กี่\s*(?:ชนิด|แบบ|ประเภท|อย่าง|คน|ราย(?!การ)|แห่ง|เจ้า)", r"กี่ \1 ")  # มีสินค้ากี่ชนิด: the thing first, then the word that counts its kinds
        every = [("D", rf"(?:จำนวน\s*|มี\s*)?กี่\s*[{text}]"), ("C", guard(COUNT)), ("max", guard(MOST)), ("min", guard(LEAST)), *((k, guard(v)) for k, v in HEAR.items()), ("M", num)]
        for m in re.finditer("|".join(f"(?P<{k}>{p})" for k, p in every), self.q):  # the figures and the ways to work them out, in the order of the words
            k = m.lastgroup
            x = self.tok[m[0][-1]][1] if k in "DM" else None
            self.seq.append((k, (x, None) if k == "M" and isinstance(x, str) else x, m.start(), m.end()))
        self.said = self.q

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
        spans = [x for w in self.c["where"] for x in w.get("spans", [])]
        if len(re.findall(val, self.q)) > 1 or spans:  # ตรังต่างจากกระบี่
            was = self.q
            self.sub(rf"({val})\s*(?:{VERB})?\s*(?:{VERSUS}|{MORE[:-2]}|{LESS[:-2]}|vs\.?)\s*((?:ของ|{col}|\s)*{val})", r"\1 กับ \2")
            self.sub(VERSUS, " ")
            self.versus = was != self.q
        try:
            return self.values()
        finally:
            self.compare(spans)

    def compare(self, spans):
        """One against the other: each in a group of its own, and what lies between them."""
        c = self.c
        if not self.versus:
            return
        some = [w for w in c["where"] if w["how"] == "in" and len(w["values"]) > 1]
        by = None
        if len(some) == 1:
            by, two = {"col": some[0]["col"], "part": ""}, len(some[0]["values"]) == 2
        elif not some and spans and all(a and b for a, b in spans):
            months = {(y, m) for a, b in spans for y in range(int(a[:4]), int(b[:4]) + 1) for m in range(1, 13) if a[:7] <= f"{y}-{m:02}" <= b[:7]}
            years = {y for y, _ in months}
            part, two = ("month", len(months) == 2) if len(months) < 12 else ("year", len(years) == 2)
            by = {"col": next(w["col"] for w in c["where"] if "spans" in w), "part": part}
        if not by:
            raise Ask("#say", "เทียบอะไรกับอะไร พิมพ์ชื่อสองอย่างที่มีในคอลัมน์เดียวกัน เช่น เทียบยอดของสองสาขา", [])
        if not c["by"]:
            c["by"], c["gap"] = by, two
        elif c["by"]["col"] != by["col"] and not c.get("by2"):
            c["by2"] = by

    def values(self):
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
            if k[0] == "fig":
                self.measures.append(k[1])
            elif k[0] == "col":
                (self.measures.append((k[1], None)) if k[1] in s.number + s.order else self.texts.append(k[1]))
        self.q = re.sub(TOK, " ", self.q)
        self.money = bool(re.search(WORTH, self.q))  # no price of one piece is taken for it
        if self.money:
            pairs = self.paid(re.search(WORTH, self.q)[0])
            held = [m for m in self.measures if any(m[0] == f for f, _ in pairs)]
            keys = {p: re.sub(r"ราคา|ต้น|ต่อ.*|\(.*|\s", "", plain(p[0])) for p in pairs}  # ต้นทุน is asked for as ตามทุน
            said = [p for p, k in keys.items() if len(k) > 1 and re.search(rf"(?:ตาม|จาก|ด้วย|เป็น)\s*(?:ราคา|ต้น)*{re.escape(k)}", self.q)]
            if len(said) == 1 and not held:
                held = [said[0]]
                self.q = re.sub(rf"(?:คิด)?(?:ตาม|จาก|ด้วย|เป็น)\s*(?:ราคา|ต้น)*{re.escape(keys[said[0]])}", " ", self.q)
            given = self.given.get("#worth", {}).get("pair")
            if given or len(pairs) == 1 or held:
                f = given or next((p for p in pairs if held and p[0] == held[0][0]), pairs[0])
                if re.search(r"กี่\s*(?!บาท|เปอร์เซ็น)[ก-๎]{1,8}", self.q) and "#col" not in self.given:  # ยอดขายกี่ชิ้น
                    raise Ask("#col", "ถามเป็นยอดเงินหรือจำนวน", [pick(f"{f[0]} × {f[1]}", col=f[0], times=f[1]), pick(f[1], col=f[1])])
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
            some = [f for f in s.number if m and m[0] in plain(f) and f not in money(s.t) and not self.single(f)]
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

    def single(self, f):
        """Money is asked for, and this column is only the price of one piece, or only how many."""
        return self.money and bool(re.search(r"ราคา|ทุน|\b(?:price|cost)|^(?:จำนวน|ปริมาณ)(?!\s*เงิน)|ชิ้น|\b(?:qty|quantity)\b", plain(f))) and not re.search("รวม|total", plain(f))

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
            if len(live) < 2 or name in chosen or any(b and b["col"] == f for b in (self.c["by"], self.c.get("by2"))) or any(set(live) <= d for d in done):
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
        if c.get("by2") and not rank:
            c.pop("over", None)
        many = self.several(rank)
        if many:
            return many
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
            measures = [(col["col"], col.get("times"), tuple(tuple(x) for x in col.get("plus") or ()))]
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
            if len(some) == 1 and op and not self.single(some[0]):
                measures = [(some[0], None)]
            else:
                pairs = [(f, x.rsplit(" * ", 1)[1]) for f, x in money(s.t).items() if x] if op != "median" else []
                raise Ask("#col", "เอาตัวเลขจากคอลัมน์ไหน", [pick(f"{f} × {g}", col=f, times=g) for f, g in pairs][:2] + [pick(f, col=f) for f in some][:8] + ([pick("นับจำนวนแถว", count=True)] if op in (None, "sum") else []))
        if len(measures) > 1:
            raise Ask("#col", "คำนวณได้ทีละคอลัมน์ เอาคอลัมน์ไหน", [pick(label(parts_of(m)), col=m[0], times=m[1], plus=[list(x) for x in (m[2] if len(m) > 2 else ())]) for m in measures])
        f, times, plus = (*measures[0], ())[:3]
        price = f in self.prices() and not times and not plus
        if f in s.order and op not in ("max", "min"):
            if rank:
                op = rank
            else:
                raise Ask("#op", f"{f} เป็นปีหรือลำดับ เอาแบบไหน", [pick("ค่าสูงสุด", op="max"), pick("ค่าต่ำสุด", op="min")])
        if not op:
            if rank:
                op = rank if price else "sum"
            elif price or re.search(r"%|ร้อยละ|อัตรา|ราคา", f) and not times and not plus:
                raise Ask("#op", f"เอา {f} แบบไหน", [pick(f"{NAMES[o]} {f}", op=o) for o in ("mean", "max", "min", "sum")])
            else:
                op = "sum"
        if op == "mean" and c["by"] and c["by"]["part"] and "#mean" not in self.given and not self.which:
            raise Ask("#mean", "เฉลี่ยแบบไหน", [pick("ค่าเฉลี่ยต่อแถว ของแต่ละช่วงเวลา", ok=True)])
        return {"c": {**c, "op": op, "col": f, "times": times, "rank": rank, **({"plus": [list(x) for x in plus]} if plus else {})}}

    def several(self, rank):
        """More than one figure in one question, each with its own way; None when there is one."""
        c, given = self.c, self.given
        seq = [x for x in self.seq if x[0] != rank]
        m, o = [x for x in seq if x[0] == "M"], [x[0] for x in seq if x[0] not in "CDM"]
        beside = lambda a, b: bool(re.search(LINK, self.said[min(a[3], b[3]):max(a[2], b[2])]))
        alone = [x for x in seq if x[0] in "CD" and m and any(beside(x, y) for y in m)]
        parts = lambda x: {g for _, f, g_ in parts_of(x[1]) for g in (f, g_)}
        m = [x for x in m if not any(len(parts(x) - {None}) == 1 and parts(x) < parts(y) and not beside(x, y) for y in m)]  # มูลค่าสต็อก (ราคาส่ง x สต็อก) is one figure
        kinds = list(dict.fromkeys(x[1] for x in m))
        if self.money and len(set(self.measures)) == 1:
            return None
        if not m or len(kinds) < 2 and len(set(o)) < 2 and not alone or "col" in given.get("#col", {}) or "count" in given.get("#col", {}):
            return None
        if "op" in given.get("#op", {}):
            o = [given["#op"]["op"]]
        if len(kinds) > 1:
            way = given.get("#col", {})
            together = re.search("รวมกัน|บวกกัน", self.said)
            if not way and (together or not beside(m[-2], m[-1]) or any(not re.search(rf"{LINK}|\s", self.said[a[3]:b[2]]) for a, b in zip(m, m[1:]))):
                name = [label(parts_of(k)) for k in kinds]
                raise Ask("#col", "พูดถึงหลายคอลัมน์ เอาแบบไหน", [pick("แยกเป็นคนละยอด: " + ", ".join(name), every=True)] + ([pick("บวกกันเป็นยอดเดียว: " + " + ".join(name), sum=True)] if together else []) + [pick(f"แค่ {n}", col=k[0], times=k[1], plus=[list(x) for x in (k[2] if len(k) > 2 else ())]) for n, k in zip(name, kinds)][:6])
            if way.get("sum"):
                f, g, plus = self.each([(("+" if i else s), f, g) if s == "+" else (s, f, g) for k in kinds for i, (s, f, g) in enumerate(parts_of(k))])
                return {"c": {**c, "op": "sum", "col": f, "times": g, "plus": [list(x) for x in plus], "rank": rank}}
        row = "".join("M" if x[0] == "M" else "O" for x in seq if x[0] not in "CD")
        if len(set(o)) < 2:
            out = [(o[0] if o else None, k) for k in kinds]
        elif re.fullmatch("(?:OM)+|(?:MO)+", row):
            out = list(zip(o, [x[1] for x in m]))
        elif len(kinds) == 1:
            out = [(x, kinds[0]) for x in o]
        else:
            raise Ask("#op", "มีหลายยอดและหลายวิธีคิด ใช้วิธีไหนกับทุกยอด", [pick(NAMES[x], op=x) for x in dict.fromkeys(o)])
        some = []
        for op, k in dict.fromkeys(out):
            f, g, plus = (*k, ())[:3]
            if not op and not g and not plus and (f in self.prices() or re.search(SHARE + "|ราคา", f)):
                op = given.get(f"#how{f}", {}).get("op")
                if not op:
                    raise Ask(f"#how{f}", f"เอา {f} แบบไหน", ([pick(f"ผลรวม {f} × {self.prices()[f]}", op="sum", times=self.prices()[f])] if self.prices().get(f) else []) + [pick(f"{NAMES[x]} {f}", op=x) for x in ("mean", "max", "min", "sum")])
                g = given[f"#how{f}"].get("times")
            some.append({"op": op or "sum", "col": f, "times": g, "plus": [list(x) for x in plus]})
        for x in alone:
            some.insert(0 if x[2] < m[0][2] else len(some), {"op": "count", "col": None, "times": None, "plus": []} if x[0] == "C" else {"op": "distinct", "col": x[1], "times": None, "plus": []})
        if any(x["op"] == "mean" for x in some) and c["by"] and c["by"]["part"] and "#mean" not in given and not self.which:
            raise Ask("#mean", "เฉลี่ยแบบไหน", [pick("ค่าเฉลี่ยต่อแถว ของแต่ละช่วงเวลา", ok=True)])
        if c["where"]:
            self.told.append("ทุกยอดในคำตอบนี้ใช้เงื่อนไขเดียวกัน")
        return {"c": {**c, **some[0], "rank": rank, "more": some[1:]}}


NAMES = {"sum": "ผลรวม", "mean": "ค่าเฉลี่ย", "median": "มัธยฐาน", "max": "ค่าสูงสุด", "min": "ค่าต่ำสุด", "count": "จำนวนแถว", "distinct": "จำนวนที่ไม่ซ้ำ"}
KEPT = {}


def read(tables, q, given, more=None, why=list):
    """The question for the table it fits best; two that fit alike are asked about."""
    if not plain(q):
        return {"ask": "#say", "say": "พิมพ์สิ่งที่อยากรู้จากไฟล์นี้", "options": []}
    if KEPT.get("of") != [id(t) for t in tables]:
        KEPT.clear()
        KEPT.update(of=[id(t) for t in tables], sheets=[Sheet(t) for t in tables], tables=list(tables))
    best = tried(list(enumerate(KEPT["sheets"])), q, given)
    far = lambda x: x["ask"] in ("#say", "#unit") or x["ask"][:1] != "#" if "ask" in x else any(w.startswith("อ่าน '") for w in x.get("told", ()))  # no table alone holds it all, or only with another spelling
    one = best[0][2] if best else {"ask": "#say"}
    own = re.search(f"{SALE}|กำไร|เงิน|มูลค่า|ยอด|รวม", plain((one.get("c") or {}).get("col") or "").replace("ราคาขาย", ""))
    coin = re.search(f"{WORTH}|{PROFIT}", plain(q)) and (one.get("ask") == "#col" or "c" in one and not one["c"].get("times") and not own)  # money is asked for, and no table alone has both the price and how many
    if more and len(tables) > 1 and ("#table" not in given or given["#table"]["table"] >= len(tables)) and (coin or far(one)):
        if "linked" not in KEPT:
            KEPT["linked"] = [(i, Sheet(t)) for i, t in more()]
        both = [x for x in tried(KEPT["linked"], q, given) if not far(x[2]) and (not coin or "ask" in x[2] or (x[2].get("c") or {}).get("times"))]
        if both:
            return both[0][2]
        if "ask" in best[0][2] and why():
            best[0][2]["say"] += f" (เชื่อมกับอีกตารางไม่ได้: {why()[0]})"
    same = [x for x in best if x[0] == best[0][0]]
    if len(same) > 1:
        name = lambda i: tables[i].name or f"ตารางที่ {i + 1}"
        return {"ask": "#table", "say": "เอาจากตารางไหน", "options": [pick(f"{name(i)} ({len(tables[i].rows):,} แถว)", table=i) for _, i, _ in same[:8]]}
    return best[0][2]


def tried(sheets, q, given):
    """[(how well it fits, place, the question or what to ask back)], the best first."""
    best = []
    for i, s in sheets:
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
        except Split as a:
            best.append(((0, -len(r.tok)), i, {"split": a.args[0]}))
        except Ask as a:
            best.append((({"#": 1}.get(a.key[:1], 2), -len(r.tok)), i, {"ask": a.key, "say": a.say, "options": a.options}))
    return sorted(best, key=lambda x: x[:2])
