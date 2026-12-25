"""Reads .csv .tsv .xlsx .xlsm .txt .md .json .jsonl with the standard library only."""
import csv, datetime, io, json, os, re, statistics, unicodedata, zipfile
import xml.etree.ElementTree as ET
from collections import Counter

FILES = (".md", ".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".jsonl", ".json")
TOTAL = {"รวม", "รวมทั้งหมด", "รวมทั้งสิ้น", "ยอดรวม", "ยอดรวมทั้งหมด", "รวมเงิน", "total", "grandtotal", "sum", "subtotal"}
SHEET = "ชีต"


def norm(s):
    return re.sub(r"[^\w\u0E00-\u0E7F]+", "", unicodedata.normalize("NFC", s).lower().replace("ํา", "ำ"))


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


# ---------------------------------------------------------------- xlsx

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


def workbook(path):
    """[(sheet name, hidden, rows, number of formulas with no saved value)]"""
    try:
        z = zipfile.ZipFile(path)
        parts = {n.lower(): n for n in z.namelist()}
        xml = lambda n: ET.fromstring(z.read(parts[n.lower()]))
        book = xml("xl/workbook.xml")
        rels = {attr(r, "Id"): attr(r, "Target") for r in xml("xl/_rels/workbook.xml.rels")}
    except (zipfile.BadZipFile, KeyError, ET.ParseError, RuntimeError):
        raise ValueError(f"{os.path.basename(path)} is not a readable Excel file (locked with a password, damaged, or an old .xls); save it again as .xlsx or .csv")
    strings, dates = [], set()
    if "xl/sharedstrings.xml" in parts:
        for si in xml("xl/sharedStrings.xml"):
            strings.append("".join(t.text or "" for k in si if tag(k) != "rPh" for t in k.iter() if tag(t) == "t"))
    if "xl/styles.xml" in parts:
        st = xml("xl/styles.xml")
        codes = {int(attr(f, "numFmtId")): attr(f, "formatCode") or "" for f in st.iter() if tag(f) == "numFmt"}
        xfs = next((x for x in st if tag(x) == "cellXfs"), [])
        for i, x in enumerate(xfs):
            k = int(attr(x, "numFmtId") or 0)
            if 14 <= k <= 22 or 45 <= k <= 47 or k in codes and is_date(codes[k]):
                dates.add(i)
    old = any(attr(p, "date1904") in ("1", "true") for p in book if tag(p) == "workbookPr")
    base = datetime.datetime(1904, 1, 1) if old else datetime.datetime(1899, 12, 30)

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
        x = float(text)
        if int(c.get("s") or 0) in dates and x >= 0:
            return date_text(x, base) or text, False
        return (str(int(x)) if x == int(x) and abs(x) < 1e15 else format(x, ".15g")), False

    out = []
    for s in next(x for x in book if tag(x) == "sheets"):
        target = rels.get(attr(s, "id")) or ""
        name = target.lstrip("/") if target.startswith("/") else "xl/" + target
        if name.lower() not in parts or "chartsheet" in name.lower():
            continue
        grid, empty, merges = {}, 0, []
        r = -1
        for _, e in ET.iterparse(z.open(parts[name.lower()])):
            if tag(e) == "row":
                r = int(e.get("r")) - 1 if e.get("r") else r + 1
                line, i = {}, -1
                for c in e:
                    if tag(c) == "c":
                        i = col(c.get("r")) if c.get("r") else i + 1
                        line[i], blank = value(c)
                        empty += blank
                grid[r] = line
                e.clear()
            elif tag(e) == "mergeCell":
                merges.append(e.get("ref"))
        for m in merges:  # a cell merged downwards belongs to every row it covers
            a, _, b = (m or "").partition(":")
            if b and col(a) == col(b):
                top, end = (int(re.sub(r"\D", "", x)) - 1 for x in (a, b))
                for k in range(top + 1, min(end, max(grid, default=0)) + 1):
                    if k in grid:
                        grid[k][col(a)] = grid.get(top, {}).get(col(a), "")
        width = max((max(l, default=-1) + 1 for l in grid.values()), default=0)
        out.append((attr(s, "name"), (attr(s, "state") or "visible") != "visible", [[l.get(i, "") for i in range(width)] for _, l in sorted(grid.items())], empty))
    return out


# ---------------------------------------------------------------- tables

class Sheet:
    """One table: name, titles (text above the headings), head, rows, totals (the file's own total rows), warn."""
    def __init__(self, name, titles, head, rows, totals=(), warn=()):
        self.name, self.titles, self.head, self.rows, self.totals, self.warn = name, titles, head, rows, list(totals), list(warn)
        self.parts = [name] if name else []


def clean(rows, name="", warn=()):
    """Raw rows as a Sheet: finds the heading row, drops empty rows and columns."""
    rows = [[str(c).strip() if c is not None else "" for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return None
    filled = [sum(map(bool, r)) for r in rows]
    need, k = max(2, statistics.median(filled[:60]) * 0.5), 0
    while k < min(8, len(rows) - 1) and filled[k] < need:
        k += 1
    if filled[k] < need:
        k = 0
    titles, rows = [" ".join(c for c in r if c) for r in rows[:k]], rows[k:]
    width = max(map(len, rows))
    rows = [r + [""] * (width - len(r)) for r in rows]
    used = [i for i in range(width) if any(r[i] for r in rows)]
    rows = [[r[i] for i in used] for r in rows]
    head, seen = [], Counter()
    for i, h in enumerate(rows[0]):
        h = re.sub(r"\s+", " ", h) or f"col{i + 1}"
        seen[h] += 1
        head.append(h if seen[h] == 1 else f"{h} ({seen[h]})")
    return Sheet(name, titles, head, rows[1:], warn=warn)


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
            if n and sum(l.count(sep) >= n for l in lines[:50]) >= min(len(lines), 50) * 0.9:
                return sep
    return None


def records(text):
    """The records of a JSON list or a one-record-a-line JSON file, whatever its extension; None for anything else."""
    text = text.strip()
    if text[:1] not in "[{" or not text:
        return None
    try:
        rows = json.loads(text) if text[0] == "[" else [json.loads(l) for l in text.splitlines() if l.strip()]
    except ValueError:
        return None
    return rows if rows and all(isinstance(x, dict) for x in rows) else None


def readable(x):
    """One record as plain lines: chats become 'user: ...', the JSON marks go."""
    chat = x.get("messages") or x.get("conversations")
    if isinstance(chat, list) and all(isinstance(m, dict) for m in chat):
        return "\n".join(f"{m.get('role') or m.get('from')}: {m.get('content') or m.get('value')}" for m in chat)
    return "\n".join(f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in x.items())


def tables(path, sheet=None):
    """Every table in the file as Sheets, sheets with the same headings joined into one; None when it is not a table."""
    if path.lower().endswith((".xlsx", ".xlsm")):
        found = workbook(path)
        if sheet:
            pick = [x for x in found if norm(x[0]) == norm(sheet)] or [x for x in found if norm(sheet) in norm(x[0])]
            if not pick:
                raise ValueError(f"no sheet '{sheet}'. Sheets: " + ", ".join(x[0] for x in found))
        else:
            pick = [x for x in found if not x[1]] or found
        out = []
        for name, _, rows, empty in pick:
            s = clean(rows, name)
            if s:
                if empty:
                    s.warn.append(f"WARNING: sheet '{name}' has {empty} formula cells with no saved result; those figures are missing here. Tell the user to open the file in Excel, save it, and ask again before trusting figures from them.")
                out.append(s)
        hidden = [x[0] for x in found if x not in pick and x[1] and any(map(any, x[2]))]
        if out and hidden and not sheet:
            out[0].warn.append("hidden sheets not read: " + ", ".join(hidden) + " (add --sheet NAME to read one)")
        return join(out)
    text = read_text(path)
    rows = records(text)
    if rows:
        keys = list(dict.fromkeys(k for x in rows for k in x))
        if len(keys) > 1 and not any(isinstance(v, (dict, list)) for x in rows for v in x.values()):
            return [clean([keys] + [[x.get(k) for k in keys] for x in rows])]
        return None
    sep = separator(text, path)
    if not sep:
        return None
    if sep == "|":
        body = [l.strip().strip("|").split("|") for l in text.splitlines() if l.strip() and not re.fullmatch(r"[\s|:-]+", l)]
    else:
        body = list(csv.reader(io.StringIO(text), delimiter=sep))
    s = clean(body)
    return [s] if s and len(s.head) > 1 and s.rows else None


def join(sheets):
    """Sheets with the same headings (one a month, one a branch) become one table with a column for the sheet."""
    groups = {}
    for s in sheets:
        groups.setdefault(tuple(map(norm, s.head)) if len(s.head) > 1 and s.rows else s.name, []).append(s)
    out = []
    for g in groups.values():
        if len(g) == 1:
            out += g
            continue
        name = SHEET if SHEET not in g[0].head else "sheet"
        one = Sheet(" + ".join(s.name for s in g), [f"[{s.name}] {t}" for s in g for t in s.titles], g[0].head + [name], [r + [s.name] for s in g for r in s.rows], warn=[w for s in g for w in s.warn])
        one.parts, one.sheetcol = [s.name for s in g], name
        out.append(one)
    return out


def split_totals(s):
    """Takes the file's own total rows out, so that they are not counted as items."""
    is_total = lambda r: any(norm(c) in TOTAL for c in r[:3] if c)
    rows = [r for r in s.rows if not is_total(r)]
    if rows and len(rows) < len(s.rows):
        s.totals = [" | ".join(f"{h} {c}" if i else c for i, (h, c) in enumerate(zip(s.head, r)) if c) for r in s.rows if is_total(r)]
        s.rows = rows
    return s
