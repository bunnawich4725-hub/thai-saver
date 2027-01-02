# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Reads .csv .tsv .xlsx .xlsm .xlsb .ods .xls .txt .md .json .jsonl with the standard library only."""
import csv, datetime, functools, io, json, os, re, statistics, struct, zipfile, zlib
import xml.etree.ElementTree as ET
from collections import Counter

import heads, office
from figures import SCALE, few, grouped, norm

EXCEL = (".xlsx", ".xlsm", ".xlsb", ".ods", ".xls")
FILES = (".md", ".csv", ".tsv", ".txt") + EXCEL + (".docx", ".pdf", ".pptx", ".jsonl", ".json")
# the whole of a cell that names a total row: รวม, ยอดรวมสุทธิ, รวมทั้งสิ้น (บาท), Grand total
TOTAL = re.compile("(?:ยอด|ผล|จำนวน|มูลค่า|ราคา)?รวม(?:ยอด|เงิน|จำนวน|มูลค่า|ราคา|ทั้งหมด|ทั้งสิ้น|ทั้งปี|ทั้งเดือน|ทุกรายการ|สุทธิ|เป็น|บาท|ชิ้น|รายการ|สินค้า)*|(?:ยอด)?สุทธิ|(?:grand|sub|net|overall)*(?:total|sum)s?(?:amount|baht|thb)*")
csv.field_size_limit(10 ** 9)  # a long note in one cell is no reason to stop
SHEET = "ชีต"


def decode(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp874", "replace")  # Thai CSV saved by Excel on Windows


def read_text(path):
    with open(path, "rb") as f:
        return decode(f.read())


# ---------------------------------------------------------------- Excel

def tag(e):
    return e.tag.rsplit("}", 1)[-1]


def attr(e, name):
    return next((v for k, v in e.attrib.items() if k.rsplit("}", 1)[-1] == name), None)


def col(ref):
    n = 0
    for c in re.match(r"[A-Za-z]*", ref)[0].upper():
        n = n * 26 + ord(c) - 64
    return n - 1


def is_date(code):
    code = re.sub(r'"[^"]*"|\\.|\[(?!h+\]|m+\]|s+\])[^\]]*\]|_.|\*.', "", code.lower().split(";")[0])
    return bool(re.search(r"[ymdhs]", code)) and "general" not in code


def date_text(x, base):
    try:
        d = base + datetime.timedelta(seconds=round(x * 86400))
    except OverflowError:
        return None
    if x < 1:
        return f"{d:%H:%M}"
    return f"{d:%Y-%m-%d}" if (d.hour, d.minute, d.second) == (0, 0, 0) else f"{d:%Y-%m-%d %H:%M}"


def number(x, style, dates, base):
    """A cell's number as text; a date or a time when its style says so."""
    if x != x or abs(x) == float("inf"):
        return "#NUM!"
    if style in dates and x >= 0:
        return date_text(x, base) or format(x, ".15g")
    return str(int(x)) if x == int(x) and abs(x) < 1e15 else format(x, ".15g")


def date_style(k, codes):
    return 14 <= k <= 22 or 45 <= k <= 47 or k in codes and is_date(codes[k])


def workbook(path):
    """[(sheet name, hidden, rows, what the user has to be told of it)]"""
    broken = f"{os.path.basename(path)} is not a readable Excel file (locked with a password or damaged); save it again as .xlsx or .csv"
    try:
        with open(path, "rb") as f:
            start = f.read(8)
        if start == office.OLE or not zipfile.is_zipfile(path):  # the start tells: an old .xls may hold a package somewhere inside
            with open(path, "rb") as f:
                found = other(f.read()) if start == office.OLE or path.lower().endswith((".xls", ".xlsx")) else None
        else:
            with zipfile.ZipFile(path) as z:
                parts = {n.lower(): n for n in z.namelist()}
                found = office.ods(z) if "content.xml" in parts else (binary if "xl/workbook.bin" in parts else plain)(z, parts)
        if not found:
            raise ValueError(broken)
        out = []
        for name, hidden, grid, merges, empty, units, dark in found:
            with_units(grid, units)
            out.append((name, hidden, table(grid, merges), told(name, grid, empty, dark)))
        return out
    except (zipfile.BadZipFile, KeyError, IndexError, struct.error, ET.ParseError, RuntimeError, StopIteration, UnicodeError, zlib.error, MemoryError):
        raise ValueError(broken)


BASES = datetime.datetime(1899, 12, 30), datetime.datetime(1904, 1, 1)


def other(raw):
    """A file called .xls that is no package: the old Excel itself, or a web page, XML or plain columns under its name."""
    if raw[:8] == office.OLE:
        return office.xls(raw, number, date_style, unit_of, rk, ERRORS, BASES)
    text = decode(raw)
    m = re.search(r"charset\s*=\s*[\"']?(?:windows-874|tis-?620|iso-8859-11)", text[:3000], re.I)
    if m:
        text = raw.decode("cp874", "replace")
    if "urn:schemas-microsoft-com:office:spreadsheet" in text[:3000] and re.search(r"<(?:\w+:)?Workbook", text[:3000]):
        return office.xml2003(raw.lstrip())
    if re.search("<table", text, re.I):
        return office.web(text)
    lines = text.splitlines()
    if "\0" in text or not any("\t" in l for l in lines[:20]):
        return None
    return [("", False, {i: dict(enumerate(r)) for i, r in enumerate(csv.reader(io.StringIO(text), delimiter="\t"))}, [], 0, {}, set())]


def unit_of(code):
    """The unit or the currency that a number format writes beside the number: กล่อง in 0 "กล่อง", $ in [$$-409]#,##0."""
    code = code.split(";")[0]
    if re.search(r"%|[eE][+-]", code):
        return ""
    words = re.findall(r'"([^"]*)"|\[\$([^\]-]*)[^\]]*\]|\\(.)|([$€£¥฿])', code)
    return " ".join("".join(" ".join(filter(None, w)) for w in words).strip(" -–()/.,:").split())


def with_units(grid, units):
    """Writes the units that the number formats hide behind the figures of a column that has more than one of them: 12 กล่อง and 5 ชิ้น are then not added up. With one unit all along nothing changes."""
    by = {}
    for (r, c), u in units.items():
        by.setdefault(c, {})[r] = "บาท" if u.lower() in ("฿", "baht", "thb", "บาท", "บ.") else u
    for c, some in by.items():
        kinds = set(some.values())
        bare = any(c in l and r not in some and figure(l[c]) is not None for r, l in grid.items())
        if len(kinds) > 1 or bare and re.search(SCALE, min(kinds).lower()):
            for r, u in some.items():
                if c in grid.get(r, {}):
                    grid[r][c] = f"{u}{grid[r][c]}" if u in "$€£¥" else f"{grid[r][c]} {u}"


def told(name, grid, empty, dark):
    """Lines for the user about one sheet."""
    dark = [r + 1 for r in sorted(dark) if any(grid.get(r, {}).values())]
    return ([f"WARNING: sheet '{name}' has {empty} formula cells with no saved result; those figures are missing here. Tell the user to open the file in Excel, save it, and ask again before trusting figures from them."] if empty > 0 else [
        f"WARNING: all {-empty} formulas of sheet '{name}' hold 0, so the program that made the file may never have worked them out. Tell the user to open the file in Excel, save it, and ask again before trusting figures from them."] if empty else []) + (
        [f"CHECK: {len(dark)} rows of sheet '{name}' are hidden in the file (by a filter or by hand) and are counted here like the others: rows {few(map(str, dark), 8)}. Tell the user"] if dark else [])


def targets(z, parts, rels):
    """Relation id: the part of the package it points to, in small letters."""
    out = {}
    for r in ET.fromstring(z.read(parts[rels])):
        t = (attr(r, "Target") or "").replace("\\", "/")
        out[attr(r, "Id")] = (t.lstrip("/") if t.startswith("/") else "xl/" + t).lower()
    return out


class Row(list):
    """The cells of a row that knows its number in the sheet, as Excel shows it."""
    def __init__(self, at, cells):
        super().__init__(cells)
        self.at, self.over = at, {}  # over: {column: the column its cell is merged with}


def table(grid, merges):
    """{row: {column: text}} as rows of equal length."""
    last = max(grid, default=0)
    for top, end, left, right in merges:  # a cell merged downwards belongs to every row it covers
        if left == right:
            for k in range(top + 1, min(end, last) + 1):
                if k in grid:
                    grid[k][left] = grid.get(top, {}).get(left, "")
    width = max((max(l, default=-1) + 1 for l in grid.values()), default=0)
    out = [Row(k + 1, (l.get(i, "") for i in range(width))) for k, l in sorted(grid.items())]
    for top, end, left, right in merges:
        for row in out if left < right else ():
            if top + 1 <= row.at <= end + 1:
                row.over.update({i: left for i in range(left + 1, min(right + 1, width))})
    return out


def plain(z, parts):
    """The sheets of an .xlsx or .xlsm file."""
    xml = lambda n: ET.fromstring(z.read(parts[n.lower()]))
    book, rels = xml("xl/workbook.xml"), targets(z, parts, "xl/_rels/workbook.xml.rels")
    strings, dates, units = [], set(), {}
    if "xl/sharedstrings.xml" in parts:
        for si in xml("xl/sharedStrings.xml"):
            strings.append("".join(t.text or "" for k in si if tag(k) != "rPh" for t in k.iter() if tag(t) == "t"))
    if "xl/styles.xml" in parts:
        st = xml("xl/styles.xml")
        codes = {int(attr(f, "numFmtId")): attr(f, "formatCode") or "" for f in st.iter() if tag(f) == "numFmt"}
        xfs = next((x for x in st if tag(x) == "cellXfs"), [])
        dates = {i for i, x in enumerate(xfs) if date_style(int(attr(x, "numFmtId") or 0), codes)}
        units = {i: u for i, x in enumerate(xfs) for u in [unit_of(codes.get(int(attr(x, "numFmtId") or 0), ""))] if u and i not in dates}
    old = any(attr(p, "date1904") in ("1", "true") for p in book if tag(p) == "workbookPr")
    base = BASES[old]

    def value(c):
        kind, v = c.get("t"), next((k for k in c if tag(k) == "v"), None)
        formula = any(tag(k) == "f" for k in c)
        if kind == "inlineStr":
            return "".join(t.text or "" for t in c.iter() if tag(t) == "t"), False
        text = v.text if v is not None else None
        if not text:
            return "", formula and kind != "str"
        if kind == "s":
            return strings[int(text)], False
        if kind == "b":
            return ("TRUE" if text == "1" else "FALSE"), False
        if kind in ("str", "e", "d"):
            return text, False
        return number(float(text), int(c.get("s") or 0), dates, base), False

    out = []
    for s in next(x for x in book if tag(x) == "sheets"):
        name = rels.get(attr(s, "id")) or ""
        if name not in parts or "chartsheet" in name:
            continue
        grid, empty, merges, held, dark = {}, 0, [], {}, set()
        r = -1
        with z.open(parts[name]) as f:
            for _, e in ET.iterparse(f):
                if tag(e) == "row":
                    r = int(e.get("r")) - 1 if e.get("r") else r + 1
                    line, i = {}, -1
                    for c in e:
                        if tag(c) == "c":
                            i = col(c.get("r")) if c.get("r") else i + 1
                            line[i], blank = value(c)
                            empty += blank
                            if units and line[i] and c.get("t", "n") == "n" and int(c.get("s") or 0) in units:
                                held[r, i] = units[int(c.get("s"))]
                    grid[r] = line
                    if e.get("hidden") in ("1", "true"):
                        dark.add(r)
                    e.clear()
                elif tag(e) == "mergeCell":
                    a, _, b = (e.get("ref") or "").partition(":")
                    if b:
                        top, end = (int(re.sub(r"\D", "", x)) - 1 for x in (a, b))
                        merges.append((top, end, col(a), col(b)))
        out.append((attr(s, "name"), (attr(s, "state") or "visible") != "visible", grid, merges, empty, held, dark))
    return out


# .xlsb holds the same parts as .xlsx, each one a run of records: number, length, content (Microsoft's MS-XLSB document)
ERRORS = {0: "#NULL!", 7: "#DIV/0!", 15: "#VALUE!", 23: "#REF!", 29: "#NAME?", 36: "#NUM!", 42: "#N/A", 43: "#GETTING_DATA"}


def bits(data):
    """The records of one part as (number, content)."""
    i, end = 0, len(data)
    while i < end:
        kind = data[i]
        i += 1
        if kind & 0x80:
            kind = kind & 0x7F | (data[i] & 0x7F) << 7
            i += 1
        size = 0
        for k in range(4):
            b = data[i]
            i += 1
            size |= (b & 0x7F) << 7 * k
            if not b & 0x80:
                break
        yield kind, data[i:i + size]
        i += size


def wide(b, i=0):
    """The text at place i and the place after it."""
    n = struct.unpack_from("<I", b, i)[0]
    if n == 0xFFFFFFFF:
        return "", i + 4
    return b[i + 4:i + 4 + 2 * n].decode("utf-16-le", "replace"), i + 4 + 2 * n


def rk(b, i):
    """A number packed in four bytes."""
    n = struct.unpack_from("<i", b, i)[0]
    x = float(n >> 2) if n & 2 else struct.unpack("<d", b"\0\0\0\0" + struct.pack("<i", n & ~3))[0]
    return x / 100 if n & 1 else x


def binary(z, parts):
    """The sheets of an .xlsb file."""
    rels, strings, codes, dates, units = targets(z, parts, "xl/_rels/workbook.bin.rels"), [], {}, set(), {}
    if "xl/sharedstrings.bin" in parts:
        strings = [wide(b, 1)[0] for k, b in bits(z.read(parts["xl/sharedstrings.bin"])) if k == 19]
    if "xl/styles.bin" in parts:
        inside, i = False, 0
        for k, b in bits(z.read(parts["xl/styles.bin"])):
            if k == 44:
                codes[struct.unpack_from("<H", b)[0]] = wide(b, 2)[0]
            elif k in (617, 618):  # the start and end of the cell styles
                inside = k == 617
            elif k == 47 and inside:
                if date_style(struct.unpack_from("<H", b, 2)[0], codes):
                    dates.add(i)
                elif unit_of(codes.get(struct.unpack_from("<H", b, 2)[0], "")):
                    units[i] = unit_of(codes[struct.unpack_from("<H", b, 2)[0]])
                i += 1
    base, sheets = datetime.datetime(1899, 12, 30), []
    for k, b in bits(z.read(parts["xl/workbook.bin"])):
        if k == 153 and b[0] & 1:
            base = datetime.datetime(1904, 1, 1)
        elif k == 156:
            rel, i = wide(b, 8)
            if rel not in rels:  # files from the first Excel 2007 versions have one more number here
                rel, i = wide(b, 12)
            sheets.append((wide(b, i)[0], struct.unpack_from("<I", b)[0] != 0, rels.get(rel, "")))
    out = []
    for name, hidden, part in sheets:
        if part not in parts or "chartsheet" in part:
            continue
        grid, merges, held, dark, line, c = {}, [], {}, set(), {}, -1
        for k, b in bits(z.read(parts[part])):
            if k == 0:
                r, c = struct.unpack_from("<I", b)[0], -1
                line = grid.setdefault(r, {})
                if len(b) > 11 and b[11] & 0x10:
                    dark.add(r)
            elif 1 <= k <= 18 or k == 62:
                if 12 <= k <= 18:  # short cells leave out the column: it is the next one
                    c, i, k = c + 1, 4, k - 11
                else:
                    c, i = struct.unpack_from("<I", b)[0], 8
                style = int.from_bytes(b[i - 4:i - 1], "little")
                if k == 1:
                    v = ""
                elif k == 2:
                    v = number(rk(b, i), style, dates, base)
                elif k in (3, 11):
                    v = ERRORS.get(b[i], "#ERROR!")
                elif k in (4, 10):
                    v = "TRUE" if b[i] else "FALSE"
                elif k in (5, 9):
                    v = number(struct.unpack_from("<d", b, i)[0], style, dates, base)
                elif k in (6, 8):
                    v = wide(b, i)[0]
                elif k == 7:
                    v = strings[struct.unpack_from("<I", b, i)[0]]
                else:
                    v = wide(b, i + 1)[0]
                line[c] = v
                if style in units and k in (2, 5, 9):
                    held[r, c] = units[style]
            elif k == 176:
                merges.append(struct.unpack_from("<4I", b))
        out.append((name, hidden, grid, merges, 0, held, dark))
    return out


# ---------------------------------------------------------------- tables

class Sheet:
    """One table: name, titles (text above the headings), head, rows, totals (the file's own total rows), warn."""
    def __init__(self, name, titles, head, rows, totals=(), warn=()):
        self.name, self.titles, self.head, self.rows, self.totals, self.warn = name, titles, head, rows, list(totals), list(warn)
        self.parts = [name] if name else []
        self.at = []  # the number of each row in the file
        self.unread = ""  # why its columns could not be named: then head is empty and rows are as they stand
        self.across = False  # do days stand side by side as columns?
        self.among = False  # is it one of several tables in one sheet?


def clean(rows, name="", warn=(), one=False):
    """Raw rows as a Sheet: finds the rows of headings, drops empty rows and columns. one: the first row is the heading for certain, as the keys of JSON are."""
    at = [getattr(r, "at", i) for i, r in enumerate(rows, 1)]
    over = [getattr(r, "over", {}) for r in rows]
    rows = [[str(c).strip() if c is not None else "" for c in r] for r in rows]
    full = [i for i, r in enumerate(rows) if any(r)]
    rows, at, over = [rows[i] for i in full], [at[i] for i in full], [over[i] for i in full]
    if not rows:
        return None
    filled = [sum(map(bool, r)) for r in rows]
    need, k = max(2, statistics.median(filled[:60]) * 0.5), 0
    while k < min(8, len(rows) - 1) and filled[k] < need:
        k += 1
    if filled[k] < need:
        k = 0
    width = max(map(len, rows))
    rows = [r + [""] * (width - len(r)) for r in rows]
    first, last = (k, k) if one else heads.found(rows, over, k)
    titles, end = [" ".join(c for c in r if c) for r in rows[:first]], last + 1
    used = [i for i in range(width) if any(r[i] for r in rows[first:])]
    place = {i: j for j, i in enumerate(used)}
    over = [{place[i]: place[j] for i, j in o.items() if i in place and j in place} for o in over[first:end]]
    rows = [[r[i] for i in used] for r in rows[first:]]
    top, rows = rows[:end - first], rows[end - first:]
    named = heads.names(top, over) if len(top) > 1 else [re.sub(r"\s+", " ", h) for h in top[0]]
    why = "" if one else heads.unsure(named, rows, len(top) > 1)
    if why:
        s = Sheet(name, titles, [], top + rows, warn=warn)
        s.at, s.unread, s.top = at[first:], why, len(top) + 1
        return s
    head, seen = [], Counter()
    for i, h in enumerate(named):
        h = h or f"col{i + 1}"
        seen[h] += 1
        head.append(h if seen[h] == 1 else f"{h} ({seen[h]})")
    s = Sheet(name, titles, head, rows, warn=warn)
    s.at, s.across = at[end:], any(heads.days(r) for r in top)
    return s


def sheets_in(rows, name=""):
    """The tables of one sheet: most often one, or several one below the other."""
    at = [getattr(r, "at", i) for i, r in enumerate(rows, 1)]
    full = [i for i, r in enumerate(rows) if any(c is not None and str(c).strip() for c in r)]
    width = max((len(rows[i]) for i in full), default=0)
    text = [[str(c).strip() if c is not None else "" for c in rows[i]] + [""] * (width - len(rows[i])) for i in full]
    cuts = heads.blocks(text, [at[i] for i in full]) if full else []
    out = []
    for n, (a, b) in enumerate(cuts, 1):
        some = [rows[i] if hasattr(rows[i], "at") else Row(at[i], rows[i]) for i in full[a:b]]
        s = clean(some, name if n == 1 else f"{name} ตาราง {n}".strip())
        if s:
            s.among = len(cuts) > 1
            out.append(s)
    return out


def separator(text, path):
    """The mark between columns, or None for ordinary writing."""
    lines = [l for l in text.splitlines() if l.strip()]
    if path.lower().endswith((".csv", ".tsv")):
        best = (0, None)
        for sep in "\t" if path.lower().endswith(".tsv") else ",;\t|":
            n = [len(r) for _, r in zip(range(60), csv.reader(io.StringIO(text), delimiter=sep)) if any(r)]
            if n:
                w, c = Counter(n).most_common(1)[0]
                best = max(best, ((c / len(n)) * (w > 1) + w / 1000 * (w > 1), sep), key=lambda x: x[0])
        return best[1]
    if len(lines) > 2:
        for sep in "\t", "|", ",", ";":
            n = lines[0].count(sep)
            if n and sum(l.count(sep) >= n for l in lines[:50]) >= min(len(lines), 50) * 0.9 and not inside(lines[:50], sep):
                return sep
    return None


def inside(lines, sep):
    """Do the marks stand inside brackets, as in 'แถว 1: [ไตรมาส 1 | ไตรมาส 2]'? Then they part a list in a sentence, not the columns of a table."""
    held = [l for l in lines if sep in l]
    return sum(any(c.count("[") != c.count("]") or c.count("(") != c.count(")") for c in l.split(sep)) for l in held) > len(held) / 2


class Json:
    """What a JSON text holds: groups {name: records}, beside (what stands next to them, as {name: value}), warn. Broken lines are named in warn."""
    def __init__(self, groups, beside=None, warn=()):
        self.groups, self.beside, self.warn = groups, beside or {}, list(warn)

    def said(self):
        """What stands beside the records, short values as lines; the rest is named as left out."""
        flat = {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for k, v in self.beside.items()}
        long = [k for k, v in flat.items() if len(v) > 300]
        return [f"{k}: {v}" for k, v in flat.items() if k not in long], [f"LEFT OUT: the file also holds {', '.join(repr(k) for k in long[:8])}, which is no part of its records and is not shown here. Tell the user if the question is about it"] if long else []


def json_of(text):
    """A Json for a list of records, one record, records under a name ({"items": [...]}), one record a line or one after another; None for anything else. Whole first, then line by line."""
    text = text.strip().lstrip("\ufeff").strip()
    if text[:1] not in ("[", "{"):
        return None
    good = lambda x: isinstance(x, list) and bool(x) and all(isinstance(r, dict) for r in x)
    try:
        x, beside = json.loads(text), {}
        for _ in range(4):  # {"data": {"items": [...]}}
            if good(x):
                return Json({"": x}, beside)
            if not isinstance(x, dict):
                return None
            groups = {k: v for k, v in x.items() if good(v)}
            inner = [k for k, v in x.items() if isinstance(v, dict)]
            if len(groups) == 1 and list(groups) != ["messages"] and list(groups) != ["conversations"]:
                k = next(iter(groups))
                return Json({"": groups[k]}, {**beside, **{n: v for n, v in x.items() if n != k}})
            if len(groups) > 1:
                return Json(groups, {**beside, **{n: v for n, v in x.items() if n not in groups}})
            if len(inner) != 1 or not any(good(v) for v in [*x[inner[0]].values(), *(w for v in x[inner[0]].values() if isinstance(v, dict) for w in v.values())]):
                break
            beside.update({n: v for n, v in x.items() if n != inner[0]})
            x = x[inner[0]]
        x = json.loads(text)
        return Json({"": [x]}) if isinstance(x, dict) and x else None
    except RecursionError:
        return None
    except ValueError:
        pass
    rows, bad = [], []
    for i, l in enumerate(text.splitlines(), 1):
        if l.strip():
            try:
                x = json.loads(l)
            except (ValueError, RecursionError):
                x = None
            rows, bad = (rows + [x], bad) if isinstance(x, dict) else (rows, bad + [(i, l.strip())])
    if rows and len(rows) >= 2 * len(bad):
        return Json({"": rows}, warn=[f"WARNING: line {', '.join(str(i) for i, _ in bad[:10])}{f' and {len(bad) - 10} more' if len(bad) > 10 else ''} of the file is not a whole JSON record and is left out of everything here: {'; '.join(l[:80] for _, l in bad[:3])}. Tell the user"] if bad else ())
    rows, at, read = [], 0, json.JSONDecoder()
    try:
        while at < len(text):  # objects of several lines, one after another
            x, at = read.raw_decode(text, at)
            at += len(text[at:]) - len(text[at:].lstrip(" \t\r\n,"))
            rows.append(x)
    except (ValueError, RecursionError):
        return None
    return Json({"": rows}) if good(rows) else None


def records(text):
    """All records of a JSON text, in order; None for anything else."""
    x = json_of(text)
    return [r for g in x.groups.values() for r in g] if x else None


def broken_json(path, text):
    """A warning when a .json or .jsonl file can't be read as JSON, so that its lines are only text."""
    text = text.strip().lstrip("\ufeff").strip()
    if not path.lower().endswith((".json", ".jsonl")) or text[:1] not in ("[", "{"):
        return []
    try:
        json.loads(text)
    except RecursionError:
        pass
    except ValueError as e:
        return [f"WARNING: this file is not valid JSON (line {getattr(e, 'lineno', 1)}), so it is read as plain text and nothing can be worked out from it. Tell the user; the program that made it can write it again"]
    return []


def readable(x):
    """One record as plain lines: chats become 'user: ...', the JSON marks go."""
    chat = x.get("messages") or x.get("conversations")
    if isinstance(chat, list) and all(isinstance(m, dict) for m in chat):
        return "\n".join(f"{m.get('role') or m.get('from')}: {m.get('content') or m.get('value')}" for m in chat)
    return "\n".join(f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in x.items())


def tables(path, sheet=None):
    """Every table in the file as Sheets, sheets with the same headings joined into one; None when it is not a table."""
    if path.lower().endswith(EXCEL):
        found = workbook(path)
        if sheet:
            pick = [x for x in found if norm(x[0]) == norm(sheet)] or [x for x in found if norm(sheet) in norm(x[0])]
            if not pick:
                raise ValueError(f"no sheet '{sheet}'. Sheets: " + ", ".join(x[0] for x in found))
        else:
            pick = [x for x in found if not x[1]] or found
        out = []
        for name, _, rows, warn in pick:
            for n, s in enumerate(sheets_in(rows, name)):
                s.warn += warn if not n else []
                out.append(s)
        hidden = [x[0] for x in found if x not in pick and x[1] and any(map(any, x[2]))]
        if out and hidden and not sheet:
            out[0].warn.append("hidden sheets not read: " + ", ".join(hidden) + " (add --sheet NAME to read one)")
        return join(out)
    text = read_text(path)
    found = json_of(text)
    if found:
        said, warn = found.said()
        out = []
        for name, rows in found.groups.items():
            keys = list(dict.fromkeys(k for x in rows for k in x))
            if len(keys) < 2 or any(isinstance(v, (dict, list)) for x in rows for v in x.values()):
                return None
            out.append(clean([keys] + [[x.get(k) for k in keys] for x in rows], name, one=True))
        if not all(out):
            return None
        out[0].titles += said
        out[0].warn += found.warn + warn
        return join(out)
    if broken_json(path, text):
        return None
    sep = separator(text, path)
    if not sep:
        return None
    if sep == "|":
        lines = [l.strip() for l in text.splitlines()]
        lines = [l for l in lines if not l or not re.fullmatch(r"[\s|:-]+", l)]
        framed = all(l.startswith("|") for l in lines if l)  # | a | b |: the first mark opens the row; else it follows an empty cell
        body = [(l[1:] if framed else l).rstrip("|").split("|") if l else [] for l in lines]
    else:
        body = list(csv.reader(io.StringIO(text), delimiter=sep))
    out = [s for s in sheets_in(body) if s.unread or len(s.head) > 1 and s.rows]
    return join(out) if out else None


def join(sheets):
    """Sheets with the same headings (one a month, one a branch) become one table with a column for the sheet."""
    groups = {}
    for s in sheets:
        groups.setdefault(tuple(map(norm, s.head)) if len(s.head) > 1 and s.rows and not s.across else (s.name, s.unread), []).append(s)
    out = []
    for g in groups.values():
        if len(g) == 1:
            out += g
            continue
        name = SHEET if SHEET not in g[0].head else "sheet"
        one = Sheet(" + ".join(s.name for s in g), [f"[{s.name}] {t}" for s in g for t in s.titles], g[0].head + [name], [r + [s.name] for s in g for r in s.rows], warn=[w for s in g for w in s.warn])
        one.parts, one.sheetcol, one.across = [s.name for s in g], name, g[0].across
        out.append(one)
    return out


@functools.lru_cache(1 << 16)
def figure(c):
    if not grouped(c):
        return None
    c = c.replace(",", "").strip("฿ ")
    return float(c) if re.fullmatch(r"-?\d+(?:\.\d+)?", c) else None


def figures_of(rows, width):
    """Every cell as figure() reads it; a text that stands in many cells is read once."""
    read = {}
    return [[read[c] if c in read else read.setdefault(c, figure(c)) for c in r[:width]] for r in rows]


def summed(rows, width, value):
    """(rows that equal the sum of the rows above them in two columns of figures or more and differ in none, rows that do so with less to tell it by).

    Told by arithmetic and by no word (as in AggreCol, EDBT 2022): ตรัง รวม below the rows of ตรัง, ยอดยกไป, ยอดยกมา. The sum runs from the last such row or from the top.
    Two columns that keep one ratio, as 1, 2, 3 pieces at one price do, count as one; below two rows only, the row has to leave empty what both of them fill."""
    cols = [i for i in range(1, width) if sum(v[i] is not None for v in value) >= 0.6 * len(value)]
    sure, maybe, start = set(), set(), 0
    fresh = lambda: [[0.0, 0] for _ in cols]
    since, every = fresh(), fresh()
    for k, v in enumerate(value):
        if not any(v[i] and abs(run[j][0] - v[i]) < 0.011 for j, i in enumerate(cols) for run in (since, every)):  # nearly every row: no sum of anything
            for j, i in enumerate(cols):
                x = v[i]
                if x:
                    since[j][0] += x; since[j][1] += 1; every[j][0] += x; every[j][1] += 1
            continue
        for a, run in ((start, since), (0, every)):
            hit = [i for i, (total, n) in zip(cols, run) if v[i] and n > 1 and abs(total - v[i]) < 0.011]
            if hit and not any((v[i] or total) and v[i] is not None for i, (total, _) in zip(cols, run) if i not in hit):
                above = [j for j in range(a, k) if j not in sure]
                apart = any(abs(value[j][i] * v[hit[0]] - value[j][hit[0]] * v[i]) > 1e-6 * abs(v[i] * v[hit[0]]) for i in hit[1:] for j in above if value[j][i] is not None and value[j][hit[0]] is not None)
                empty = any(not rows[k][i] and all(rows[j][i] for j in above) for i in range(width))
                if apart and (empty or len(above) > 2):
                    sure.add(k)
                    start, since = k + 1, fresh()
                elif empty or len(above) > 2 and (len(hit) > 1 or len(cols) == 1 and abs(v[hit[0]]) >= 10):  # a smaller sum is often chance
                    maybe.add(k)
                break
        if k not in sure:
            for run in since, every:
                for x, i in zip(run, cols):
                    if v[i]:
                        x[0], x[1] = x[0] + v[i], x[1] + 1
    return sure, maybe


def split_totals(s):
    """Takes the file's own total rows out, so that they are not counted as items."""
    value = figures_of(s.rows, len(s.head))
    width, sums, maybe = range(len(s.head)), *summed(s.rows, len(s.head), value)
    told = []
    group, every, seen, rows, totals = [0.0] * len(s.head), [0.0] * len(s.head), 0, [], []

    def adds_up(v):  # a column that equals the sum of the rows above it, of all or since the last total
        near = lambda x, y: x and abs(x - y) <= max(0.011, abs(y) * 1e-6)
        return seen > 1 and any(near(v[i], x[i]) for i in width if v[i] for x in (group, every))
    called, starts = ({c for c in some if c and by(norm(c))} for some, by in (({c for r in s.rows for c in r[:3]}, TOTAL.fullmatch), ({next(filter(None, r), "") for r in s.rows}, re.compile("(?:ยอด)?รวม|total|subtotal").match)))
    for (k, r), v in zip(enumerate(s.rows), value):
        named = [i for i, c in enumerate(r[:3]) if c in called]
        first = next(filter(None, r), "")
        if named and not any(r[:named[0]]):
            total = True
        elif named or not r[0] or first in starts:
            total = adds_up(v)
            if named and not total:
                s.warn.append(f"CHECK: the row '{first}' has '{r[named[0]]}' in it and was counted as an item. Tell the user if it may be a total")
        else:
            total = k in sums
            told += [first] * total
        if total:
            totals.append(r)
            maybe.discard(k)
            group = [0.0] * len(s.head)
            continue
        rows.append(r)
        seen += 1
        for i in width:
            x = v[i]
            if x:
                group[i] += x
                every[i] += x
    if told and rows:
        s.warn.append(f"CHECK: {len(told)} rows equal the sum of the rows above them in every column of figures, so they were taken as totals and not as items: {few(told, 12)}. Tell the user")
    if maybe:
        s.warn.append(f"CHECK: {few([next(c for c in s.rows[k] if c) for k in sorted(maybe)], 6)} equals the sum of the rows above it and was counted as an item. Tell the user if it may be a total")
    if rows and totals:
        s.totals = [" | ".join(f"{h} {c}" if i else c for i, (h, c) in enumerate(zip(s.head, r)) if c) for r in totals]
        s.rows = rows
    return s
