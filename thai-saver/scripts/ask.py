#!/usr/bin/env python3
"""thai saver Demo: picks the few lines of a data file that a question needs, so no model has to read the file.

ask.py FILE "question"            the matching rows, figures or paragraphs
ask.py FILE table                 the whole file, compact (for several questions in one chat)
ask.py FILE get NAME [NAME ...]   rows by name
ask.py FILE top EXPR [--low] [-n 5] [--in TEXT]    highest or lowest
ask.py FILE where "COND" [--in TEXT]               rows where COND is true, with a count
ask.py FILE sum EXPR [--in TEXT]                   count, total, average
ask.py big FILE "request"         summarise or translate a very long file in pieces (other models)
ask.py rows FILE "TASK" ...       one simple job on every row (other models), see rows.py
With no arguments, the same words are read from stdin. FILE may be left out when it is clear which file is meant.
EXPR and COND use field names: (ราคาขาย - ต้นทุน) * ขายต่อเดือน, คงเหลือ < จุดสั่งซื้อ
--in keeps only rows that contain TEXT, such as a kind of item, a group or a supplier. --sheet NAME reads one Excel sheet. --haiku summarises with the cheapest model.
"""
import datetime, difflib, json, math, os, re, shlex, subprocess, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reader import EXCEL, FILES, Sheet, norm, read_text, readable, records, split_totals, tables

NUM = r"-?\d[\d,]*(?:\.\d+)?"
COMMON, CHANGES = ("ใช้บ่อย", "ข้อมูลร้าน", "เงื่อนไข"), "เปลี่ยนล่าสุด"
WORDS = {  # question word: words to look for in field names
    "ราคา|บาท|แพง|ถูก|เท่าไ": "ราคา|price", "เหลือ|สต็?๊?[อ็]?[กค]|ใกล้หมด|มีของ|ของหมด": "คงเหลือ|เหลือ|สต|stock|qty",
    "ทุน|กำไร|margin|profit": "ทุน|cost|ส่ง", "กำไร|margin|profit": "ราคาขาย|ราคาปลีก|price",
    "ขายดี|ขายได้|ขายออก|ยอดขาย": "ขายต่อ|ยอดขาย|sold|sales", "สั่ง|เติมของ|ใกล้หมด|ของหมด": "จุดสั่ง|reorder|คงเหลือ|สต|stock"}
RANK = (r"สุด|เรียง|อันดับ|รวม|ทั้งหมด|ทุก|เฉลี่ย|กี่รายการ|กี่อย่าง|กี่ตัว|อะไรบ้าง|ไหนบ้าง|ตัวไหน|อันไหน|แบบไหน|รุ่นไหน|สินค้าไหน|อะไรที่|มีอะไร"
        r"|ต่ำกว่า|น้อยกว่า|มากกว่า|สูงกว่า|เกิน|ไม่ถึง|ใกล้หมด|ขายดี|บ้าง|most|least|highest|lowest|cheapest|total|average|all |which|under|over|below|above")
WHOLE = int(os.environ.get("ASK_WHOLE", 4500))  # a file this small (tokens) is sent whole
BULK = r"ทุกแถว|ทีละแถว|ทุกข้อความ|ทุกรีวิว|แยกหมวด|จัดหมวด|แยกรีวิว|แยกความเห็น|ติดป้าย|แปลทุก|แปลทีละ|แต่ละแถว|classify|label|each row|every row"
TRANSLATE = r"แปล|translate"
ALL = r"สรุป|ไหนบ้าง|ทั้งไฟล์|ทั้งหมด|ทุก(?:ข้อ|ชุด|หัวข้อ|เรื่อง|บท|ส่วน|หน้า)|กี่(?:ข้อ|ครั้ง|คน|เรื่อง)|เรียบเรียง|summar"
OTHER = (".xls", ".pdf", ".docx", ".doc", ".pptx", ".numbers", ".ods")  # known, but not readable here


def tokens(s):  # fitted to measured counts; Thai letters cost about three times Latin ones
    th = len(re.findall(r"[\u0E00-\u0E7F]", s))
    return round(th * 1.19 + (len(s) - th) * 0.37)


def num(s):
    return float(s.replace(",", ""))


STOCK = r"เหลือ|สต็?๊?[อ็]?[กค]|stock|on.?hand|balance"  # fields where "sold out" means 0
GONE = {"หมด", "ของหมด", "สินค้าหมด", "หมดแล้ว", "หมดสต็อก", "หมดสต๊อก", "soldout", "outofstock"}
NONE = {"", "na", "nan", "null", "none", "nil", "ไม่มี", "ไม่มีข้อมูล", "ไม่ระบุ", "ไม่ทราบ", "ยังไม่ระบุ"}  # norm() turns - and ? into ""
BAHT, MONEY = {"฿", "บาท", "บ.", "บ", "thb", "baht", ".-", "-"}, "฿$€£¥"
# next to a bare number these change what it means, so "24" and "2 โหล" are never added up
SCALE = r"โหล|คู่|กุรุส|ลัง|กล่อง|แพ็?[คก]|ห่อ|มัด|พาเลท|กระสอบ|ร้อย|พัน|หมื่น|แสน|ล้าน|%|เปอร์เซ็นต์|^k$|^m$|dozen|pair|box|pack|case|carton|percent|thousand|million"


def cell(text, sold_out=False):
    """What one cell holds: ("number", value, unit), ("zero",), ("none",) when nothing was filled in, or ("words",)."""
    k = norm(text)
    if k in GONE:
        return ("zero",) if sold_out else ("none",)
    if k in NONE or text.startswith("#"):
        return ("none",)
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


def fmt(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


class Table:
    def __init__(self, fields, rows, common, changes):
        self.common, self.changes, self.warn = common, changes, []
        self.name, self.titles, self.totals, self.base, self.sheetcol = "", [], [], {}, None
        # move what every row repeats (units, prefixes, identical text) out of the rows
        self.shared, self.fields, self.label, self.rows = [], [], {}, {n: {} for n, _ in rows}
        self.num = {n: {} for n, _ in rows}
        self.raw, self.zero, self.units, self.why = {}, {}, {}, {}  # by field: cells as written, rows sold out, rows with a unit where others have none, why it can't be calculated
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
        if len(named) > 1 or named and units[""] and re.search(SCALE, named[0]):
            say = [f"{c} rows '{u}'" if u else f"{c} rows with no unit" for u, c in units.most_common(6)]
            self.why[f] = "its rows use different units (" + ", ".join(say) + (", ..." if len(units) > 6 else "") + "), which can't be added or compared as they stand"
            return
        if named and units[""]:
            self.units[f] = (named[0], {n for n, x in nums.items() if x[2]})
        self.zero[f] = zero
        for n in vals:
            if n in nums or n in zero:
                self.num[n][f] = nums[n][1] if n in nums else 0.0

    def unsaid(self, used, names, n=30):
        """What the reader has to know about figures from these fields: rows left out, rows taken as 0, units missing."""
        names, out = list(names), []
        for f in dict.fromkeys(used):
            gone = [x for x in names if f not in self.num[x]]
            zero = [x for x in names if x in self.zero.get(f, ())]
            unit, some = self.units.get(f, ("", ()))
            some = [x for x in names if x in some]
            if gone:
                kinds = Counter(self.raw[f].get(x) or "blank" for x in gone)
                out.append(f"LEFT OUT: {len(gone)} of {len(names)} rows have no number in {f} ({few((f'{k}: {c}' for k, c in kinds.most_common()), 5)}). They are not in the figures and were not taken as 0. Tell the user this and which: {few(gone, n)}")
            if zero:
                out.append(f"COUNTED AS 0: {len(zero)} rows where {f} says sold out (หมด): {few(zero, n)}")
            if 0 < len(some) < len([x for x in names if f in self.num[x]]) - len(zero):
                out.append(f"UNIT: {f} is written with '{unit}' in {len(some)} rows and with no unit in the others; all were read as the same unit. Say so: {few(some, n)}")
        return out

    def head(self):
        return "ชื่อ|" + "|".join(self.label[f] for f in self.fields)

    def row(self, n):
        return n + "|" + "|".join(self.rows[n].get(f, "-") for f in self.fields)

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
        text, used = expr, []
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
        return get, used

    def ranked(self, expr, names, low=False):
        get, used = self.value(expr)
        v = [(n, get(n)) for n in names]
        return sorted([x for x in v if x[1] is not None], key=lambda x: x[1], reverse=not low), used

    def match(self, q):
        """Names the question mentions, best first; letters shared by many names count little."""
        k, names = norm(q), list(self.rows)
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

    def group(self, q):
        """Rows of every kind, group or maker the question names, such as each 'ลวด' and each 'กาว'."""
        k, names, kinds = norm(q), list(self.rows), {}
        for n in names:
            m = norm(n)
            stem = next((m[:i] for i in range(len(m), 2, -1) if m[:i] in k), "").rstrip("เแโใไ")
            if len(stem) > 2 and stem not in kinds:
                kinds[stem] = [x for x in names if norm(x).startswith(stem)]
        kinds = {s: x for s, x in kinds.items() if len(x) > 1}
        kinds = {s: x for s, x in kinds.items() if not any(len(o) > len(s) + 2 and s in o for o in kinds)}
        dims, said = [{n for x in kinds.values() for n in x}], list(kinds)
        for f in self.fields:  # a maker and a kind together mean rows with both
            if f not in self.numeric:
                vals = {v for v in (r.get(f, "") for r in self.rows.values()) if len(norm(v)) > 3 and norm(v) in k}
                dims.append({n for n in names if self.rows[n].get(f) in vals})
                said += [v for v in sorted(vals) if v not in said]
        dims = [x for x in dims if x]
        hit = (set.intersection(*dims) or set.union(*dims)) if dims else set()
        return ", ".join(said), [n for n in names if n in hit] if len(hit) < len(names) else []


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
    if re.match(r"(?:ลำดับ|ที่$|no\.?$|#$|รหัส|sku|code|barcode|บาร์โค้ด|(?:item |product )?(?:id|code)$)", head[0].lower()) and named or named and len({r[0] for r in rows}) < len(rows) * 0.6:
        order = [named] + [i for i in range(len(head)) if i != named]
        head, rows = [head[i] for i in order], [[r[i] for i in order] for r in rows]
    seen, out, base = Counter(), [], {}
    for r in rows:
        n = r[0] or "(no name)"
        seen[n] += 1
        if seen[n] > 1:
            base[f"{n} #{seen[n]}"] = n
        out.append((n if seen[n] == 1 else f"{n} #{seen[n]}", dict(zip(head[1:], r[1:]))))
    t = Table(head[1:], out, [], [])
    t.name, t.titles, t.totals, t.base, t.warn, t.sheetcol, t.parts = s.name, s.titles, s.totals, base, s.warn, getattr(s, "sheetcol", None), s.parts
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
    found = tables(path, sheet)
    if found:
        out = [(s.name, grid(s)) for s in found]
        return [(n, d) for n, d in out if d]
    if path.lower().endswith(EXCEL):
        return []
    data = load_text(read_text(path))
    return [("", data)] if data else []


def load_text(text):
    rows = records(text)
    if rows:
        return [(f"record {i + 1}", t[j:j + 1200]) for i, t in enumerate(map(readable, rows)) for j in range(0, len(t), 1200)]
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
            head, block = m[1].strip(), block[m.end():].strip()
        for i in range(0, len(block), 1200):
            out.append((head, block[i:i + 1200]))
    return out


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
        out.append((i, f"[part {i + 1}{' ' + h if h else ''}] {b}"))
        if len(out) == 6:
            break
    kind = f"{len({h for h, _ in parts})} records" if parts[0][0] == "record 1" else f"{len(parts)} parts"
    return [f"{kind}; best {len(out)} for this question:"] + [t for _, t in sorted(out)]


def ask_table(t, q):
    if len(t.rows) > 30 and re.search(BULK, q.lower()):
        return [f"{len(t.rows)} rows, fields: " + ", ".join(["(first column)"] + t.fields), "ROW JOB: this is one job on every row; use the rows command, don't read the rows. Samples:"] + [t.row(n)[:200] for n in list(t.rows)[:3]]
    if tokens("\n".join(t.pack())) <= WHOLE:
        return t.pack()
    exact, near, score = t.match(q)
    rank, k = re.search(RANK, q.lower()), norm(q)
    kind, members = t.group(q)
    out = [f"{len(t.rows)} rows in the file; only what matches the question is below."] + t.common + t.about() + [f"every row: {s}" for s in t.shared]
    said = lambda f: norm(f) in k or norm(re.sub(r"\(.*", "", f)) in k
    want = [f for f in t.fields if f in t.calc and said(f)]
    cannot = [f for f in t.why if said(f) and "units" in t.why[f]]
    named = list(want)
    for a, b in WORDS.items():
        if re.search(a, q.lower()) and not any(re.search(b, f.lower()) for f in named):
            want += [f for f in t.numeric if re.search(b, f.lower()) and f not in want]
            cannot += [f for f in t.why if re.search(b, f.lower()) and "units" in t.why[f] and f not in cannot]
    want = (want or ([] if cannot else t.numeric))[:4]
    shown = []
    if members:  # the kind is certain even when the rest is spelled another way
        close = [n for n in near if n in members]
        near = [n for n in members if n not in exact] if len(members) <= 12 else close or near
    told = any(norm(c)[i:i + 5] in k for c in t.common for i in range(max(0, len(norm(c)) - 4)))
    if rank and members and len(members) <= 40 and len(exact) < 2:
        shown = members
        out += [f"all {len(members)} rows for '{kind}':"] + t.table(members)
    elif exact or near:
        shown = exact + near
        out += ["exact names first, then closest:" if exact and near else "" if exact else "no exact name; the file may spell it differently. Closest:"] + t.table(shown)
    if rank and shown is not members and len(exact) < 2:
        pool = members or t.rows
        if members:
            out.append(f"figures for the {len(members)} rows of '{kind}' only:")
        less = []
        if re.search("สั่ง|ใกล้หมด|ต่ำกว่า|น้อยกว่า|below|reorder|หมด", q.lower()):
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
            out.append(f"{f}: count {len(v)}, total {fmt(sum(v))}, average {fmt(sum(v) / len(v))}; high to low: " + (line(r) if len(r) <= (150 if full else 24) else line(r[:8]) + f" ... {len(r) - 16} more ... " + line(r[-8:])))
        out += less + t.unsaid(want, pool, 12)
        out += t.notes([n for n in t.note if n not in shown][:20])
    elif not exact and not told and (score < 0.75 and not members or not shown):
        listed = ", ".join(members or t.rows)
        out.append(("" if shown else f"no name matches the whole question; names of kind '{kind}': " if members else "no name matches. ") + (f"All names: {listed}" if tokens(listed) <= 1500 else "Fields: " + ", ".join(t.fields)))
    out += [f"NOT CALCULATED: {f}, because {t.why[f]}. Tell the user" for f in cannot]
    return [l for l in out if l] + t.warn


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
        return [joined(d)] if tokens(joined(d)) <= 1500 else ask_text(d, q)
    d, note = named_part(d, q)
    return note + ask_table(d, q)


def ask_many(data, q):
    """Several different tables in one file: all of them when small, else those the question touches; the rest are named."""
    if re.search(BULK, q.lower()):
        return ["ROW JOB on a file with several different sheets. Pick one with --sheet NAME (ask the user if unclear), then use the rows command:"] + [f"{n}: {len(d.rows) if isinstance(d, Table) else len(d)} rows, fields: " + (", ".join(d.fields) if isinstance(d, Table) else "one column") for n, d in data]
    if size_of(data) <= WHOLE:
        return [l for n, d in data for l in titled(n, d.pack() if isinstance(d, Table) else [joined(d)], True)]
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
            raise ValueError(f"cannot read {os.path.splitext(typed[0])[1]} files. Readable: {' '.join(FILES)}. An old .xls: save it as .xlsx in Excel first")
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


def listing(files):
    return "; ".join(os.path.relpath(p) for p in files[:20]) + (f"; and {len(files) - 20} more" if len(files) > 20 else "") if files else "there are no data files here"


HELP = """HELP: show this to the user as it is.
thai saver Demo: ถามเรื่องในไฟล์ โดยไม่ต้องให้ Claude อ่านทั้งไฟล์
พิมพ์ /thai-saver ตามด้วยสิ่งที่อยากรู้ เช่น
- /thai-saver ผ้าเบรกวีออสเหลือกี่ชุด
- /thai-saver stock.xlsx ตัวไหนใกล้หมด
- /thai-saver คู่มือ.txt สรุปทั้งไฟล์
- /thai-saver คู่มือ.txt สรุปทั้งไฟล์ --haiku  (ใช้รุ่นที่ถูกที่สุด)
- /thai-saver review.csv แยกหมวดทุกแถว สินค้า ราคา จัดส่ง
ไม่ต้องพิมพ์ชื่อไฟล์ ถ้าในโฟลเดอร์มีไฟล์เดียวหรือชื่อสินค้าอยู่แค่ในไฟล์เดียว"""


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
    n, only, low = int(flag(rest, "-n", 5)), flag(rest, "--in"), "--low" in rest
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
    r, used = t.ranked(expr, names, low)
    more = t.unsaid(used, names)
    lost = [x for x in names if all(f in t.num[x] for f in used) and x not in dict(r)]
    if lost:
        more.append(f"LEFT OUT: {len(lost)} rows divide by 0: {few(lost)}")
    v = [x[1] for x in r]
    if not v:
        raise ValueError("no numbers there. " + " ".join(more))
    if cmd == "sum":
        return [f"{expr}: count {len(v)}, total {fmt(sum(v))}, average {fmt(sum(v) / len(v))}"] + more
    cut = v[min(n, len(v)) - 1]
    hit = [x for x in r if (x[1] <= cut if low else x[1] >= cut)]
    return [f"{expr}, {'lowest' if low else 'highest'} of {len(names)}:"] + [f"{x}: {fmt(y)}" for x, y in hit] + more + t.notes([x for x, _ in hit])


def log(**x):
    """Off unless THAI_SAVER_LOG=1: one line per question in thai-saver-log.jsonl in the current folder."""
    if os.environ.get("THAI_SAVER_LOG") == "1":
        with open("thai-saver-log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), **x}, ensure_ascii=False) + "\n")


def run(words):
    big = words[0].lower() == "big"
    sheet, cheap = flag(words, "--sheet"), "--haiku" in words
    words = [w for w in words if w != "--haiku"]
    path, words, how = find(words[1:] if big else words)
    first = f"FILE {os.path.relpath(path) if os.path.splitdrive(os.path.abspath(path))[0] == os.path.splitdrive(os.getcwd())[0] else path}" + (f" ({how})" if how else "")
    cmd = words[0] if words and words[0] in ("table", "get", "top", "where", "sum") else "ask"
    data = load(path, sheet)
    if not data:
        raise ValueError(f"{path} has no readable data")
    rest = words[1:] if cmd != "ask" else words
    q, warn = " ".join(rest), [w for _, d in data if isinstance(d, Table) for w in d.warn]
    text, many = all(isinstance(d, list) for _, d in data), len(data) > 1
    if cmd == "ask" and not q.strip():
        raise ValueError(f"the file is {os.path.basename(path)}, but there is no question. Ask the user what they want to know")
    if big:
        from job import job
        return [first] + job(path, data, q, cheap, ask_big=False)
    if cmd == "table":
        out = [l for n, d in data for l in titled(n, d.pack() if isinstance(d, Table) else [joined(d)], many)]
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
        every, why = change or bool(re.search(ALL, q.lower())), ""
        if every and size > (800 if change else WHOLE):  # needs every part: a cheaper model reads it, not this chat
            try:
                from job import job
                return [first] + job(path, data, q, cheap)
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                why = str(e)
        parts = [p for _, d in data for p in d]
        if size <= (WHOLE if every else 1500):
            out = [whole]
        else:
            out = ask_text(parts, q)
            if every:
                out.insert(0, f"INCOMPLETE: the request needs the whole file ({size:,} tokens), but the other model could not read it ({why[:200]}). Below are only {len(out) - 1} of {len(parts)} parts. "
                              "Begin the answer by telling the user that it covers only part of the file, and why. To read it all here, at that cost, run this command with: FILE table")
    else:
        out = ask_many(data, q) if many else ask_one(data[0][1], q)
    out += [w for w in warn if w not in out]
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
    try:
        print("\n".join(run(words)) if words else HELP + "\nไฟล์ในโฟลเดอร์นี้: " + listing([p for p in files_here() if not re.search(MADE, os.path.basename(p))]))
    except PermissionError as e:
        print(f"NO DATA: this computer does not let the file be read or written ({e.filename}). Tell the user to close it in Excel, check that it is not locked, and try again; on a Mac also allow Files and Folders for the terminal in System Settings, Privacy & Security")
    except (ValueError, OSError, SyntaxError, subprocess.SubprocessError) as e:
        print(f"NO DATA: {e}")  # exit 0: a failing command would stop the whole skill from loading
