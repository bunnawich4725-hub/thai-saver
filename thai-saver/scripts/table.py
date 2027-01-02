# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A table as the code holds it: its rows, what each column is, its figures, groups and formulas; and how a file becomes one."""
import difflib, functools, json, math, re
from collections import Counter
import kept
import places
import units as measures
from build import DOCS, read as read_paper
from dates import cell_date, column, today
from figures import BEHIND, DIGITS, NUM, ONE, SCALE, UNSURE, cell, few, fmt, norm, num, quiet, tokens
from marks import DASH
from query import of_columns
from reader import EXCEL, Sheet, broken_json, json_of, read_text, readable, split_totals, tables
from thai import Alone, cut, scope
from words import OVER_UNDER
from worth import STOCK, counts, known, money, worth


def difference(kinds, values, dated):
    """The line below two groups: how far apart they are."""
    (a, x), (b, y) = zip(kinds, values)
    if None in (x, y):
        return []
    share = f" ({(y - x) / x * 100:+.1f}% of {a})" if x > 0 else ""
    return [f"from {a} to {b}: {y - x:+,.15g}{share}" if dated else f"{b if y > x else a} is more by {abs(y - x):,.15g}" if x != y else "both are the same"]


COMMON, CHANGES = ("ใช้บ่อย", "ข้อมูลร้าน", "เงื่อนไข"), "เปลี่ยนล่าสุด"
MADE = "it was made from the dates"  # why a column of months is not added up
FIGURE = r"รวม|ยอด|มูลค่า|เฉลี่ย|กี่|นับ|จำนวน|sum|total|average|how many|count"  # asks for figures per group
# a figure per group does not answer these: a condition on the rows, or one item of the group
PICKED = (r"ใกล้หมด|ของหมด|หมดสต|หมดแล้ว|" + OVER_UNDER + r"|เกิน|ไม่ถึง|ขึ้นไป|ลงมา|ต้องสั่ง|ต้องเติม|ที่ไม่(?!ใช่)|แพง|ถูก|[<>≤≥]|below|above|under |over |less than|more than"
          r"|(?:สินค้า|ตัว|อัน|รุ่น|ของ|รายการ|ชิ้น)(?:ไหน|ใด|อะไร)|อะไรบ้าง")
SELL = r"(?<!ที่)ขาย.{0,60}?หมด(?!แล้ว|อายุ).{0,20}?ได้"  # "if all of it sells, how much money": the value of the stock, not what is sold out
KINDS = r"สาขา|หมวด|กลุ่ม|ประเภท|ชั้น|โซน|branch|group|category|zone"  # fields whose numbers are names
EVERY = re.compile(r"ทุก(?:ๆ)?\s*(?:กอง|สาขา|แผนก|ฝ่าย|สำนัก|หน่วยงาน|หน่วย|ร้าน|คลัง|โกดัง|อาคาร|ตึก|ชั้น|ห้อง|จังหวัด|อำเภอ|เขต|โซน|ภาค|หมวดหมู่|หมวด|ประเภท|ชนิด|กลุ่ม|ยี่ห้อ|แบรนด์|รุ่น|ขนาด|สี|ทีม|โรงเรียน|หมู่บ้าน)(?=\s|$|รวม|มี|กี่|เท่า|ใช้|ได้|เป็น|แล้ว|คิด|เหลือ|เดือน|ปี|วัน|ต่อ|ละ|ตก|อยู่|จ่าย|ขาย|ซื้อ)")


@functools.lru_cache(1 << 16)
def around(v):
    """A cell with one number in it: (all, in front, the number, behind)."""
    m = re.fullmatch(rf"(\D*?)({NUM})(?:\s*(\D*))?", v)
    return m and (m[0], *m.groups())


EACH = r"(?:แยก|แบ่ง|จัดกลุ่ม|แต่ละ|ทุก|ราย|\bper|\bby|\beach)\s*(?:ออก)?\s*(?:ตาม|เป็น)?\s*(?:ราย|แต่ละ|กลุ่ม)?\s*(?:ชื่อ)?{}"  # what figures are wanted for
AND = r"และ|กับ|,|\band\b"
SIGNS = [(r"คูณ(?:ด้วย|กับ)?|[x×*]", "*"), (r"ลบ(?:ด้วย|ออกด้วย)?|−|(?<=\s)-(?=\s)", "-")]  # not หาร: a total of quotients, row by row, is not what is asked; both totals are shown
TIMES = "|".join(words for words, _ in SIGNS)


class Table:
    def __init__(self, fields, rows, common, changes):
        self.common, self.changes, self.warn = common, changes, []
        self.name, self.titles, self.totals, self.base, self.sheetcol, self.first = "", [], [], {}, None, ""
        self.matched = None, None
        self.parts, self.file, self.asked, self.valued, self.single = [], "", (None, None), (None, None), (None, None)
        self.across, self.among = False, False  # do days stand side by side as columns, is it one of several tables in a sheet: see heads.py
        self.cells = []  # the heading and the rows as the file writes them, see as_written()
        self.slots = ()  # what the calling AI wrote behind เฉพาะ= and the like, when heard.py reads the question beside it
        self.late = False  # does the question leave something out at its end, see thai.scope
        self.two = False  # are two groups compared, see said.compared
        self.given = None  # a formula that the words of the question stand for, see worth.pieces
        # move what every row repeats (units, prefixes, identical text) out of the rows
        self.shared, self.fields, self.label, self.rows = [], [], {}, {n: {} for n, _ in rows}
        self.num = {n: {} for n, _ in rows}
        self.raw, self.zero, self.units, self.why, self.mixed = {}, {}, {}, {}, {}
        self.odd = set()  # fields of figures that can't be read for certain, or that words stand among: no other field answers for them
        self.coins, self.apart, self.cause = None, False, {}  # columns of currencies, see coins.py; do sheets hold the same rows, see copies.py; why a column is not added up, see units.kinds
        self.linked = {}  # columns that came from another table and stand on many rows: {column: that table}, see links.py
        self.minus = {}  # by column: how figures with a - behind them were read
        self.again = {}  # by column: kinds of rows that tell the same things twice, see again.py
        self.measured = None  # the column of units and the columns counted in them, see units.py
        self.order = None  # columns whose numbers can be compared and not added up, see places.py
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
            parted = {v: around(v) for v in set(vals.values())}
            m = {n: parted[v] for n, v in vals.items()}
            pre = {(x[1], x[3] or "") for x in parted.values() if x}
            if all(parted.values()) and len(pre) == 1:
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

    def behind(self, f, vals, got):
        """Settles what 200- is: baht where every figure or another one of the column is written as a price; else 1,250.00- is minus, as programs write it, and 200- is not read."""
        some = [n for n, x in got.items() if x[0] == "number" and x[2] == BEHIND]
        nums = [x for x in got.values() if x[0] == "number"]
        minus = [n for n in some if re.search(r"\.\d\d\s*-$", vals[n].translate(DIGITS))]
        if not some or len(some) == len(nums) or any(x[2] not in ("", BEHIND) for x in nums):
            if len(minus) == len(some) > 0:
                self.minus[f] = f"READ AS: every figure of {f} has a - behind it ({vals[some[0]]}), read as baht and not as minus. Say so"
            return {**got, **{n: ("number", got[n][1], "บาท") for n in some}}
        if minus:
            self.minus[f] = f"READ AS: {len(minus)} figures of {f} with a - behind them ({vals[minus[0]]}) as minus. Say so"
        return {**got, **{n: ("words",) for n in some}, **{n: ("number", -got[n][1], "") for n in minus}}

    def figures(self, f, vals):
        """Reads the numbers of one field, or notes why it has none to calculate with."""
        stock = bool(re.search(STOCK, f.lower()))
        read = {v: cell(v, stock) for v in set(vals.values())}
        if any(x[0] == "number" and x[2] == BEHIND for x in read.values()):
            got = self.behind(f, vals, {n: read[v] for n, v in vals.items()})
        else:
            got = {n: read[v] for n, v in vals.items()}
        if all(x[0] == "words" for x in read.values()) and not any(UNSURE.fullmatch(v) for v in read):  # a column of names
            if vals:
                self.why[f] = "it holds words, not numbers"
                return
        nums, words = {n: x for n, x in got.items() if x[0] == "number"}, [n for n, x in got.items() if x[0] == "words"]
        zero, units = {n for n, x in got.items() if x[0] == "zero"}, Counter(x[2] for x in nums.values())
        if not nums or len(words) >= len(nums) + len(zero):
            self.why[f] = "it holds words, not numbers" if words else "it has no numbers"
            odd = [vals[n] for n in words if UNSURE.fullmatch(vals[n])]
            if 2 * (len(odd) + len(nums)) >= len(vals):
                self.odd.add(f)
            if 2 * len(odd) >= len(vals):
                self.why[f] = f"its figures are written in a way that can't be read for certain ({few(odd, 2)}): the comma or the space may part thousands or decimals"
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
        for n, x in nums.items():
            self.num[n][f] = x[1]
        for n in zero:
            self.num[n][f] = 0.0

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

    def drop_sheets(self, gone):
        """Leaves out whole sheets, as if the file did not have them."""
        self.cells = [r for r in self.cells if r[-1] not in gone]
        self.cut({n for n in self.rows if self.raw[self.sheetcol].get(n) not in gone})
        self.part, self.parts = False, [p for p in self.parts if p not in gone]
        self.totals = [x for x in self.totals if not any(x.endswith(f"{self.sheetcol} {p}") for p in gone)]
        self.titles = [x for x in self.titles if not any(x.startswith(f"[{p}]") for p in gone)]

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
            if f in self.minus:
                out.append(self.minus[f])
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
        cells = self.raw.get(f) or self.base
        kinds = Counter(cells.get(x) or ("blank" if f in self.raw else x) for x in gone)
        odd = next((k for k in kinds if re.fullmatch(r"[\d,.]+\s*-", k)), "")
        return f"LEFT OUT: {len(gone)} of {len(names)} rows have no number in {f} ({few((f'{k}: {c}' for k, c in kinds.most_common()), 5)}){f'. {odd} may be minus or a price' if odd else ''}. They are not in the figures and were not taken as 0. Tell the user this and which: {few(gone, n)}"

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

    def as_written(self):
        """The whole table as the file writes it, in as few words as that takes: what every row repeats stands once above it."""
        if not self.cells:
            return []
        head, rows = self.cells[0], self.cells[1:]
        same = [i for i in range(1, len(head)) if len(rows) > 3 and rows[0][i].strip() and len({r[i] for r in rows}) == 1]
        line = lambda r: "|".join(re.sub(r"\s*[\r\n]+\s*", " ", c).strip().replace("|", "¦") for i, c in enumerate(r) if i not in same).rstrip("|")
        return [f"above the table: {x}" for x in self.titles] + ([quiet("every row: " + "; ".join(f"{head[i]} = {rows[0][i]}" for i in same))] if same else []) + [quiet(line(r)) for r in (head, *rows)]

    def about(self):
        """What stands around the table: the text above it and the file's own total rows."""
        return [f"above the table: {t}" for t in self.titles] + [f"total row written in the file (not counted as an item): {t}" for t in self.totals[:12]]

    def within(self, text):
        k = norm(text)
        out = [n for n in self.rows if k in norm(n)]
        return out or [n for n, r in self.rows.items() if any(k in norm(v) for v in r.values())]

    def places(self):
        """The columns of places.py, whose numbers stand beside the others from here on."""
        if self.order is None:
            self.order = places.columns(self)
            for f, some in self.order.items():
                for n, x in some.items():
                    self.num[n][f] = x
        return self.order

    def only_order(self, expr):
        """Why a figure of this expression can't be added up, when it is made of such a column; else ""."""
        some = [f for f in self.value(expr)[1] if f in self.order] if expr else []
        return f"{', '.join(some)} says which one and not how much: it has a highest and a lowest and can be compared, and no total or average. Nothing was calculated" if some else ""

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

        if self.first in self.places():
            names.setdefault(self.first.lower(), self.first)

        def field(m):
            f = names[m[0].lower()]
            if f in self.why and f not in self.order:
                raise ValueError(f"cannot calculate '{expr}': {f} can't be used because {self.why[f]}. Nothing was calculated; tell the user why")
            if f not in used:
                used.append(f)
            return f" v[{used.index(f)}] "
        edge = lambda k: (r"(?<![A-Za-z0-9_])" if re.match(r"\w", k, re.A) else "") + re.escape(k) + (r"(?![A-Za-z0-9_])" if re.search(r"\w$", k, re.A) else "")
        code = re.sub("|".join(edge(k) for k in sorted(names, key=len, reverse=True)) or "$^", field, text, flags=re.I)
        known = r"v\[\d+\]|(?<![\w.])\d(?:[\d,]*\d)?(?:\.\d+)?(?![\w.])|<=|>=|==|!=|[-+*/()<>]|\band\b|\bor\b"
        odd = [x.strip() for x in re.sub(known, "\n", code).split("\n") if x.strip()]
        if re.search(r"\*\s*\*|/\s*/", code):
            raise ValueError(f"cannot calculate '{expr}': only + - * / and comparisons are worked out")
        if "," in odd:  # a pair in Python, which is true for every row
            raise ValueError(f"cannot calculate '{expr}': write 'and' or 'or' between two conditions, not a comma. Nothing was calculated")
        if odd or not used:
            near = [f for x in odd for f in self.raw if len(norm(x)) > 1 and (norm(x) in norm(f) or difflib.SequenceMatcher(None, norm(x), norm(f)).ratio() > 0.6)]
            raise ValueError(f"cannot calculate '{expr}': " + (f"no field is called {', '.join(repr(x) for x in odd)}" if odd else "it names no field") + ". Nothing was calculated. "
                             + (f"Did you mean {', '.join(dict.fromkeys(near))}? " if near else "") + "Number fields: " + ", ".join(self.calc))
        if set(used) & set(self.order) and not re.search("[<>]|[=!]=", code) and not re.fullmatch(r"\s*v\[0\]\s*", code):
            raise ValueError(f"cannot calculate '{expr}': {', '.join(f for f in used if f in self.order)} says which one and not how much, so it can be compared and not calculated with. Nothing was calculated")
        plain = re.fullmatch(r"\s*v\[0\]\s*", code)
        code = compile(re.sub(r"(\d),(?=\d{3})", r"\1", code).strip(), "expr", "eval")

        if plain:
            return (lambda n: self.num[n].get(used[0])), used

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

    def grouped(self, by, exprs, names, mean=False, most=60, among=None):
        """Count and totals for every value of a field, largest first. Exact: every group is worked out here."""
        of = money(self)
        exprs = [y for x in exprs for y in ([of[x]] if of.get(x) and of[x] not in exprs else []) + [x]]  # money beside a bare price
        got = [self.value(x) for x in exprs]
        val = {n: [get(n) for get, _ in got] for n in names}
        units = [measures.kinds(self, x, among or names) for x in exprs]  # by column: {unit: rows} when they differ
        own = bool(exprs and units[0]) and [by] == [f for _, f, _ in self.cause[exprs[0]]]  # the groups are the units

        def cells(rows, last=False):
            out = [str(len(rows))]
            for i in range(len(exprs)):
                v = [val[n][i] for n in rows if val[n][i] is not None]
                if units[i] and own and last:
                    out += ["not added, " + ({"coins": "currencies differ", "units": "units differ"}.get(self.cause[exprs[i]][0][0], "counted twice"))] * (1 + mean)
                    continue
                if units[i] and not (own and len({u for u, r in units[i].items() if not set(r).isdisjoint(rows)}) < 2):
                    v = [(u, [val[n][i] for n in r if n in of and val[n][i] is not None]) for of in [set(rows)] for u, r in units[i].items()]
                    say = lambda y: "; ".join(f"{fmt(y(w))} {u or '(no unit)'}" for u, w in v if w) or "no number"
                    out += [say(sum)] + ([say(lambda w: sum(w) / len(w))] if mean else [])
                    continue
                some = f" ({len(v)} of {len(rows)} rows)" if v and len(v) < len(rows) else ""
                out += [(fmt(sum(v)) if v else "no number") + some] + ([fmt(sum(v) / len(v)) if v else "-"] if mean else [])
            return "|".join(out)
        size = lambda rows: sum(val[n][0] or 0 for n in rows) if exprs and (own or not units[0]) else len(rows)
        kinds = sorted(self.kinds(by, names).items(), key=lambda x: -size(x[1]))
        out = [f"GROUPS by {by}: {len(kinds)}, over {len(names)} rows, {'most rows' if exprs and units[0] and not own else 'largest'} first",
               f"{by}|rows" + "".join(f"|total {x}" + (f"|average {x}" if mean else "") for x in exprs)]
        out += [f"{k}|{cells(rows)}" for k, rows in kinds[:most]]
        if len(kinds) > most:
            out.append(f"({len(kinds) - most} more groups together)|" + cells([n for _, rows in kinds[most:] for n in rows]))
        if self.two and len(kinds) == 2 and len(exprs) == 1:
            when = lambda rows: min(filter(None, (cell_date(self.base.get(n, n) if f == self.first else self.raw[f].get(n, ""), today()) for n in rows for f in [self.first, *self.raw] if f)), default=None)
            order = sorted(kinds, key=lambda x: when(x[1])) if by in ("ช่วง", "เดือน") else kinds
            for u, r in (units[0] or {"": names}).items():
                every = set(r)
                out += difference([k + f" ({u})" * bool(units[0]) for k, _ in order], [sum(val[n][0] or 0 for n in rows if n in every) for _, rows in order], order is not kinds)
        bare = [x for x in exprs if x in of]
        note = [f"CHECK: total {', '.join(bare)} adds up prices of one, not money" + ("" if of[bare[0]] else ". It is not certain which column tells how many")] if bare else []
        note += [measures.note(self, x) for x, u in zip(exprs, units) if u]
        return out + ["(all)|" + cells(names, True)] + note + self.unsaid([f for _, used in got for f in used], names, 12)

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
        low, plain = q.lower(), lambda f: re.escape(re.sub(r"\s*\(.*?\)", "", f).strip().lower())
        every = [f for f in sorted(filter(None, [self.first, *self.raw]), key=len, reverse=True) if len(plain(f)) > 1]
        for f in every:
            m = None if f in self.numeric else re.search(EACH.format(plain(f)) + rf"|{plain(f)}(?:เจ้า|ราย|คน)?(?:ไหน|ใด|แต่ละ).*(?:สุด|รวม)", low)
            if m and 1 < len(self.kinds(f, self.rows)) <= len(self.rows) * 0.6:
                break
        else:
            return None, ""
        a, b, by = *m.span(), [(m.start(), f)]
        if not re.match(EACH.format(plain(f)), m[0]):
            return f, m[0]
        for g in every:  # แยกตามสาขาและหมวด, แต่ละสาขาแต่ละหมวด: every pair by itself
            if g == f or g in self.numeric and g not in self.places() or any(norm(g) in norm(h) for _, h in by):
                continue
            n = re.match(rf"\s*(?:(?:{AND})\s*(?:แยก|แบ่ง)?\s*(?:ตาม)?\s*(?:แต่ละ|ราย)?|แต่ละ|ราย(?!การ)|แยกตาม|ตาม)\s*{plain(g)}", low[b:])
            if n:
                b += n.end()
                by.append((b, g))
                continue
            n = re.search(EACH.format(plain(g)) + rf"|{plain(g)}(?:ไหน|ใด)", low)
            if n and not n[0].startswith("ทุก") and not (a < n.end() and n.start() < b):
                a, b = min(a, n.start()), max(b, n.end())
                by.append((n.start(), g))
        if len(by) == 2 and m[0].startswith("ทุก"):  # ยอดรวมทุกสาขาแต่ละหมวด: all branches together
            by = [(0, g) for _, g in by if g != f]
        if len(by) == 1:
            return by[0][1], q[a:b]
        by = [g for _, g in sorted(by)]
        name = ", ".join(by)
        self.raw[name] = {n: ", ".join((self.base.get(n, n) if g == self.first else self.raw[g].get(n)) or "(blank)" for g in by) for n in self.rows}
        return name, q[a:b]

    def other_group(self, q, words):
        """The word beside the column grouped by, when the file has no such column: แยกตามสาขาและสี."""
        m = re.search(re.escape(words) + rf"\s*(?:{AND})\s*(?:แยก|แบ่ง)?\s*(?:ตาม)?\s*(?:แต่ละ)?\s*([^\s\d]{{2,15}})\s*$", q, re.I)
        return m[1] if m and not re.search(r"รวม|ไหน|ใด|สุด|เท่า|กี่|ไร|บอก|ขอ|สรุป|ดู|ยอด|เฉลี่ย|เงิน|บาท|ด้วย|ให้|มี|เรียง|เทียบ", m[1]) and not any(norm(f) in norm(m[1]) for f in self.fields) else ""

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
        out = out or self.written(q)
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

    def written(self, q):
        """ยอดเงินคูณจำนวน without brackets: a formula when a column stands on both sides of the word."""
        plain = {re.sub(r"\s*\(.*?\)", "", f).strip().lower(): f for f in self.calc if f not in self.places()}
        some = "|".join(re.escape(k) for k in sorted(plain, key=len, reverse=True) if len(k) > 1)
        m = re.search(rf"({some})((?:\s*(?:{TIMES})\s*(?:{some}))+)", q.lower()) if some else None
        if not m:
            return []
        parts = re.findall(rf"({TIMES})\s*({some})", m[2])
        x = plain[m[1]] + "".join(f" {next(sign for words, sign in SIGNS if re.fullmatch(words, w))} {plain[k]}" for w, k in parts)
        try:
            self.value(x)
        except (ValueError, SyntaxError):
            return []
        return [x]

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
        key = q, self.slots, len(self.rows), len(self.raw)
        if self.matched[0] != key:
            self.matched = key, self.match_(of_columns(self, q, self.slots))
        exact, near, best = self.matched[1]
        return list(exact), list(near), best

    def match_(self, q):
        k, names = norm(q), list(self.rows)
        alone = self.alone(q)
        if self.by_date():
            said = {b for b in {self.base.get(n, n) for n in names} if norm(b) in k and alone.at(norm(b))}
            exact = [n for n in names if self.base.get(n, n) in said] if said else []
            return exact, [], 1.0 if exact else 0
        if len(names) > 5000 and self.base:  # a name on many rows is looked at once
            rows = {}
            for n in names:
                rows.setdefault(self.base.get(n, n), []).append(n)
            if len(rows) < len(names) / 2:
                exact, near, best = self.near(k, list(rows), alone)
                return [n for b in exact for n in rows[b]], [n for b in near for n in rows[b][:8]][:8], best
        exact, near, best = self.near(k, names, alone)
        if self.base:  # the same name on several rows: every one of them counts
            exact += [n for n in names if self.base.get(n) in exact and n not in exact]
            near = [n for n in near if n not in exact]
        return exact, near[:8], best

    def near(self, k, names, alone):
        """(the names that stand in k, those that come close, how close the best one is)."""
        grams = {n: {norm(n)[i:i + 3] for i in range(max(1, len(norm(n)) - 2))} for n in names}
        df = Counter(g for s in grams.values() for g in s)
        w = {g: math.log((len(names) + 1) / c) + 0.1 for g, c in df.items()}
        best = sorted(((sum(w[g] for g in s if g in k) / sum(w[g] for g in s), n) for n, s in grams.items()), reverse=True)
        exact = [n for n in names if norm(n) in k and alone.at(norm(n))]
        best = [(s, n) for s, n in best if len(norm(n)) > 3 or n in exact or norm(n) not in k]  # ก of กก. is no near name either
        exact = [n for n in exact if not any(n != m and norm(n) in norm(m) for m in exact)]
        near = [n for s, n in best if s >= max(0.45, best[0][0] * 0.6) and n not in exact] if best else []
        return exact, near, best[0][0] if best else 0

    def alone(self, q):
        """Which of its names stand in a question as words of their own, see thai.py."""
        fields = [self.first or "", *self.raw]
        key = q, len(self.rows), len(fields)
        if self.single[0] != key:
            self.single = key, Alone(q, fields + [re.sub(r"\(.*?\)", "", f) for f in fields], {self.base.get(n, n) for n in self.rows})
        return self.single[1]

    def scope(self, q):
        """The rows the question means, see thai.py."""
        if self.asked[0] != q:
            whole, q = q, EVERY.sub("ทั้งหมด", of_columns(self, q, self.slots))  # ทุกกอง leaves no row out, though some names hold the word กอง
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


def grid(s, move=True):
    """A Sheet as a Table, or as text parts when it is one column of writing. move: may the column of names go first?"""
    if s.unread:
        return Raw(s)
    cells = [s.head, *s.rows]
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
    if move and (re.match(r"(?:ลำดับ|ที่$|no\.?$|#$|รหัส|sku|code|barcode|บาร์โค้ด|(?:item |product )?(?:id|code)$)", head[0].lower()) and named or named and len({r[0] for r in rows}) < len(rows) * 0.6):
        order = [named] + [i for i in range(len(head)) if i != named]
        head, rows = [head[i] for i in order], [[r[i] for i in order] for r in rows]
    seen, out, base = Counter(), [], {}
    for r in rows:
        if any("\n" in c or "\r" in c or "|" in c for c in r):
            r = [re.sub(r"\s*[\r\n]+\s*", " ", c).replace("|", "¦") for c in r]  # one row, one line
        n = r[0] or "(no name)"
        seen[n] += 1
        if seen[n] > 1:
            base[f"{n} #{seen[n]}"] = n
        out.append((n if seen[n] == 1 else f"{n} #{seen[n]}", dict(zip(head[1:], r[1:]))))
    t = Table(head[1:], out, [], [])
    t.name, t.titles, t.totals, t.base, t.warn, t.sheetcol, t.parts, t.first = s.name, s.titles, s.totals, base, s.warn, getattr(s, "sheetcol", None), s.parts, head[0]
    t.across, t.among, t.cells = s.across, s.among, cells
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


class Raw(Parts):
    """A table whose columns could not be named for certain: its rows as they stand in the file. Nothing is worked out of it."""
    def __init__(self, s):
        lines = ["|".join(re.sub(r"\s*[\r\n]+\s*", " ", c).replace("|", "¦") for c in r).rstrip("|") for r in s.rows]
        super().__init__(("", l) for l in lines)
        self.titles, self.top, self.why, self.warn = s.titles, s.top, s.unread, s.warn

    def text(self):
        return "\n".join(self.titles + [l for _, l in self])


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


def size_of(data):
    return tokens("\n".join(text_of(d) for _, d in data))


def text_of(d):
    return d.text() if isinstance(d, Raw) else joined(d) if isinstance(d, list) else "\n".join(d.pack())
