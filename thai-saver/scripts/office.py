# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Reads .ods, the old .xls, the web page or XML that many programs save under the name .xls, and the slides of .pptx, with the standard library only.

Every sheet comes back as reader.py's own: (name, hidden, {row: {column: text}}, merged cells, formulas with no saved result, {(row, column): unit of its number format}, hidden rows)."""
import html.parser, re, struct, zipfile
import xml.etree.ElementTree as ET

MOST = 1_048_576  # rows of a sheet
OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def tag(e):
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def attr(e, name, other=None):
    return next((v for k, v in e.attrib.items() if k.rsplit("}", 1)[-1] == name), other)


# ---------------------------------------------------------------- .ods

def said(p):
    """The text of a paragraph: runs of spaces, tabs and line ends are elements there; a comment beside the cell is no part of it."""
    out = [p.text or ""]
    for k in p:
        t = tag(k)
        out.append(" " * int(attr(k, "c", "1")) if t == "s" else "\t" if t == "tab" else "\n" if t == "line-break" else "" if t in ("annotation", "note") else said(k))
        out.append(k.tail or "")
    return "".join(out)


def ods_cell(c):
    """(text, unit that the cell shows beside its number)."""
    kind, shown = attr(c, "value-type"), "\n".join(said(p) for p in c if tag(p) in ("p", "h"))
    if kind in ("float", "currency", "percentage"):
        x = float(attr(c, "value", "0"))
        unit = re.sub(r"[\d\s.,()%+-]+", " ", shown).strip() if kind != "percentage" and not re.search(r"\dE[+-]?\d|#", shown) else ""
        return str(int(x)) if x == int(x) and abs(x) < 1e15 else format(x, ".15g"), unit
    if kind == "date":
        d, _, t = attr(c, "date-value", "").partition("T")
        return d + (f" {t[:5]}" if t and t[:8] != "00:00:00" else ""), ""
    if kind == "time":
        m = re.match(r"PT(\d+)H(\d+)M", attr(c, "time-value", ""))
        return f"{int(m[1]):02d}:{int(m[2]):02d}" if m else shown, ""
    if kind == "boolean":
        return ("TRUE" if attr(c, "boolean-value") == "true" else "FALSE"), ""
    return shown, ""


def ods(z):
    root = ET.fromstring(z.read("content.xml"))
    unseen = {attr(s, "name") for s in root.iter() if tag(s) == "style" and any(tag(p) == "table-properties" and attr(p, "display") == "false" for p in s)}
    out = []
    for t in [x for b in root.iter() if tag(b) == "spreadsheet" for x in b if tag(x) == "table"]:
        grid, merges, units, dark, r, empty = {}, [], {}, set(), 0, 0
        for row in [e for e in t.iter() if tag(e) == "table-row"]:
            many, line, i = int(attr(row, "number-rows-repeated", "1")), {}, 0
            for c in row:
                if tag(c) not in ("table-cell", "covered-table-cell"):
                    continue
                n, (v, unit) = int(attr(c, "number-columns-repeated", "1")), ods_cell(c)
                empty += attr(c, "formula") is not None and attr(c, "value-type") is None
                if v:
                    for k in range(i, i + min(n, 16384)):
                        line[k] = v
                        if unit:
                            units[r, k] = unit
                wide, high = int(attr(c, "number-columns-spanned", "1")), int(attr(c, "number-rows-spanned", "1"))
                if wide > 1 or high > 1:
                    merges.append((r, r + high - 1, i, i + wide - 1))
                i += n
            if line:
                for k in range(r, min(r + many, MOST)):
                    grid[k] = dict(line)
                    units.update({(k, i): u for (a, i), u in list(units.items()) if a == r} if k > r and any((r, i) in units for i in line) else {})
                if attr(row, "visibility") in ("collapse", "filter"):
                    dark |= set(range(r, min(r + many, MOST)))
            elif many < 1000:
                grid.update({k: {} for k in range(r, r + many)})
            r += many
        while grid and not grid[max(grid)]:
            del grid[max(grid)]
        out.append((attr(t, "name", ""), attr(t, "style-name") in unseen, grid, merges, empty, units, dark))
    return out


# ---------------------------------------------------------------- .xls: a small file system (MS-CFB) with one stream of records in it (MS-XLS)

def stream(raw, names):
    """The bytes of the first stream with one of these names."""
    big, small = 1 << struct.unpack_from("<H", raw, 30)[0], 1 << struct.unpack_from("<H", raw, 32)[0]
    first, _, cut, mini, _, more, count = struct.unpack_from("<7I", raw, 48)
    sector = lambda n: raw[(n + 1) * big:(n + 2) * big]
    table = list(struct.unpack_from("<109I", raw, 76))
    while more < 0xFFFFFFFC and count:
        part = struct.unpack(f"<{big // 4}I", sector(more))
        table, more, count = table + list(part[:-1]), part[-1], count - 1
    fat = [x for n in table if n < 0xFFFFFFFC for x in struct.unpack(f"<{big // 4}I", sector(n).ljust(big, b"\xff"))]

    def chain(n, step, of):
        out, seen = [], 0
        while n < 0xFFFFFFFC and seen <= len(step):
            out.append(of(n))
            n, seen = step[n], seen + 1
        return b"".join(out)
    folder = chain(first, fat, sector)
    found = {}
    for i in range(0, len(folder) - 127, 128):
        n = struct.unpack_from("<H", folder, i + 64)[0]
        if folder[i + 66]:
            found.setdefault(folder[i:i + max(n - 2, 0)].decode("utf-16-le", "replace").lower(), struct.unpack_from("<II", folder, i + 116) + (folder[i + 66],))
    at, size, _ = next(found[n] for n in names if n in found)
    if size >= cut:
        return chain(at, fat, sector)[:size]
    root = next(v for v in found.values() if v[2] == 5)
    tiny, short = chain(root[0], fat, sector), chain(mini, fat, sector)
    return chain(at, struct.unpack(f"<{len(short) // 4}I", short), lambda n: tiny[n * small:(n + 1) * small])[:size]


def records(data):
    """(kind, [content, and the contents of the CONTINUE records after it])"""
    i, last = 0, None
    while i + 4 <= len(data):
        kind, n = struct.unpack_from("<HH", data, i)
        body, i = data[i + 4:i + 4 + n], i + 4 + n
        if kind == 0x3C and last:
            last[1].append(body)
            continue
        if last:
            yield last
        last = (kind, [body])
    if last:
        yield last


def shared(parts):
    """The shared texts; one that runs over the end of a record goes on in the next, which says anew how wide its letters are."""
    out, k, b, i = [], 0, parts[0], 8

    def more():
        nonlocal k, b, i
        k, b, i = k + 1, parts[k + 1], 0
    for _ in range(struct.unpack_from("<I", b, 4)[0]):
        if i >= len(b):
            more()
        n, how = struct.unpack_from("<HB", b, i)
        i += 3
        runs = extra = 0
        if how & 8:
            runs, i = struct.unpack_from("<H", b, i)[0], i + 2
        if how & 4:
            extra, i = struct.unpack_from("<I", b, i)[0], i + 4
        text = ""
        while n:
            if i >= len(b):
                more()
                how, i = b[0], 1
            size = 2 if how & 1 else 1
            take = min(n, (len(b) - i) // size)
            if not take:
                raise ValueError("text")
            text += b[i:i + take * size].decode("utf-16-le" if size == 2 else "latin-1", "replace")
            i, n = i + take * size, n - take
        skip = runs * 4 + extra
        while skip > len(b) - i:
            skip -= len(b) - i
            more()
        i += skip
        out.append(text)
    return out


def xls(raw, number, date_style, unit_of, rk, errors, bases):
    """The sheets of an old Excel file (97 to 2003, and 5.0 or 95). The helpers are reader.py's."""
    data = stream(raw, ("workbook", "book"))
    new = struct.unpack_from("<H", data, 4)[0] >= 0x600
    strings, codes, styles, sheets, base, page = [], {}, [], [], bases[0], "cp874"

    def text(b, i, wide=2):
        n = b[i] if wide == 1 else struct.unpack_from("<H", b, i)[0]
        i += wide
        if not new:
            return b[i:i + n].decode(page, "replace")
        size, i = 2 if b[i] & 1 else 1, i + 1
        return b[i:i + n * size].decode("utf-16-le" if size == 2 else "latin-1", "replace")
    for kind, parts in records(data):
        b = parts[0]
        if kind == 0x2F:
            raise RuntimeError("password")
        elif kind == 0x42:
            n = struct.unpack_from("<H", b)[0]
            page = {1200: "cp874", 32768: "mac_roman", 32769: "cp1252", 10000: "mac_roman"}.get(n, f"cp{n}")
            try:
                b"".decode(page)
            except LookupError:
                page = "cp874"
        elif kind == 0x22 and b[0]:
            base = bases[1]
        elif kind == 0xFC:
            strings = shared(parts)
        elif kind == 0x41E:
            codes[struct.unpack_from("<H", b)[0]] = text(b, 2, 2 if new else 1)
        elif kind == 0xE0:
            styles.append(struct.unpack_from("<H", b, 2)[0])
        elif kind == 0x85:
            at, state, sort = struct.unpack_from("<IBB", b)
            if sort == 0:
                sheets.append((text(b, 6, 1), state != 0, at))
        elif kind == 0x0A:
            break
    dates, units = {i for i, k in enumerate(styles) if date_style(k, codes)}, {i: u for i, k in enumerate(styles) for u in [unit_of(codes.get(k, ""))] if u}
    out = []
    for name, hidden, at in sheets:
        grid, merges, held, dark, wait, formulas, zero, depth = {}, [], {}, set(), None, [], True, 0

        def put(r, c, style, v):
            if isinstance(v, float):
                if style in units and style not in dates:
                    held[r, c] = units[style]
                v = number(v, style, dates, base)
            if v != "":
                grid.setdefault(r, {})[c] = v
        for kind, parts in records(data[at:]):
            b = parts[0]
            if kind in (0x809, 0x0A):  # a chart on the sheet is a stream of its own inside it
                depth += 1 if kind == 0x809 else -1
                if not depth:
                    break
            elif depth != 1:
                continue
            elif kind == 0xFD:
                r, c, s, n = struct.unpack_from("<HHHI", b)
                put(r, c, s, strings[n])
            elif kind == 0x204 or kind == 0xD6:
                put(*struct.unpack_from("<HHH", b), text(b, 6))
            elif kind == 0x203:
                put(*struct.unpack_from("<HHHd", b))
            elif kind == 0x27E:
                put(*struct.unpack_from("<HHH", b), rk(b, 6))
            elif kind == 0xBD:
                r, c = struct.unpack_from("<HH", b)
                for k in range((len(b) - 6) // 6):
                    put(r, c + k, struct.unpack_from("<H", b, 4 + 6 * k)[0], rk(b, 6 + 6 * k))
            elif kind == 0x205:
                r, c, s, v, bad = struct.unpack_from("<HHHBB", b)
                put(r, c, s, errors.get(v, "#ERROR!") if bad else "TRUE" if v else "FALSE")
            elif kind in (0x06, 0x206, 0x406):
                r, c, s = struct.unpack_from("<HHH", b)
                if b[12:14] != b"\xff\xff":
                    v = struct.unpack_from("<d", b, 6)[0]
                    formulas.append((r, c))
                    zero = zero and v == 0
                    put(r, c, s, v)
                elif b[6] == 0:
                    wait = r, c, s
                else:
                    put(r, c, s, ("TRUE" if b[8] else "FALSE") if b[6] == 1 else errors.get(b[8], "#ERROR!") if b[6] == 2 else "")
            elif kind == 0x207 and wait:
                put(*wait, text(b, 0))
                wait = None
            elif kind == 0x208:
                if struct.unpack_from("<I", b, 12)[0] & 0x20:
                    dark.add(struct.unpack_from("<H", b)[0])
            elif kind == 0xE5:
                merges += [struct.unpack_from("<4H", b, 2 + 8 * k) for k in range(struct.unpack_from("<H", b)[0])]
        # a program that wrote the formulas and worked out none of them leaves 0 in every one
        out.append((name, hidden, grid, merges, -len(formulas) if zero and len(formulas) > 1 else 0, held, dark & set(grid)))
    return out


# ---------------------------------------------------------------- what is called .xls and is a web page or XML

class Page(html.parser.HTMLParser):
    """The tables of a web page as grids; a table inside a cell belongs to the cell."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.deep, self.cell, self.quiet = [], 0, None, 0

    def handle_starttag(self, name, attrs):
        a = dict(attrs)
        if name in ("style", "script"):
            self.quiet += 1
        elif name == "table":
            self.deep += 1
            if self.deep == 1:
                self.tables.append(({}, []))
                self.row = -1
        elif self.deep == 1 and name == "tr":
            self.close()
            self.row += 1
            self.tables[-1][0].setdefault(self.row, {})
        elif self.deep == 1 and name in ("td", "th"):
            self.close()
            self.row = max(self.row, 0)
            n = lambda k: int(a[k]) if (a.get(k) or "").isdigit() and 0 < int(a[k]) < 10_000 else 1
            self.cell = [n("rowspan"), n("colspan"), []]
        elif name in ("br", "p", "div") and self.cell:
            self.cell[2].append("\n")

    def handle_endtag(self, name):
        if name in ("style", "script"):
            self.quiet = max(0, self.quiet - 1)
        elif name == "table" and self.deep:
            if self.deep == 1:
                self.close()
            self.deep -= 1
        elif name in ("td", "th", "tr") and self.deep == 1:
            self.close()

    def handle_data(self, data):
        if self.cell and not self.quiet:
            self.cell[2].append(data)

    def close(self):
        if not self.cell:
            return
        (high, wide, some), self.cell, (grid, merges) = self.cell, None, self.tables[-1]
        line, c = grid.setdefault(self.row, {}), 0
        taken = {i for top, end, a, b in merges if top < self.row <= end for i in range(a, b + 1)}
        while c in line or c in taken:
            c += 1
        line.update({i: "" for i in range(c, c + wide)})
        line[c] = re.sub(r"[ \t\xa0]*\n\s*", "\n", re.sub(r"[ \t\r\xa0]+", " ", "".join(some))).strip()
        if high > 1 or wide > 1:
            merges.append((self.row, self.row + high - 1, c, c + wide - 1))


def web(text):
    page = Page()
    page.feed(text)
    page.close()
    some = [(g, m) for g, m in page.tables if any(any(l.values()) for l in g.values())]
    return [(f"ตาราง {i}" if len(some) > 1 else "", False, g, m, 0, {}, set()) for i, (g, m) in enumerate(some, 1)]


def xml2003(raw):
    """The XML that Excel 2003 and many shop programs write."""
    out = []
    for s in [e for e in ET.fromstring(raw).iter() if tag(e) == "Worksheet"]:
        grid, merges, dark, empty, r = {}, [], set(), 0, -1
        for row in [x for t in s if tag(t) == "Table" for x in t if tag(x) == "Row"]:
            r = int(attr(row, "Index", r + 2)) - 1
            line, c = grid.setdefault(r, {}), -1
            for x in [x for x in row if tag(x) == "Cell"]:
                c = int(attr(x, "Index", c + 2)) - 1
                d = next((k for k in x if tag(k) == "Data"), None)
                v = "".join(d.itertext()) if d is not None else ""
                empty += attr(x, "Formula") is not None and not v
                if d is not None and attr(d, "Type") == "DateTime":
                    v = v[:10] + (f" {v[11:16]}" if v[11:19] not in ("", "00:00:00") else "")
                line[c] = v
                wide, high = int(attr(x, "MergeAcross", "0")), int(attr(x, "MergeDown", "0"))
                if wide or high:
                    merges.append((r, r + high, c, c + wide))
                c += wide
            if attr(row, "Hidden") == "1":
                dark.add(r)
        hidden = any(tag(k) == "Visible" and "Hidden" in (k.text or "") for k in s.iter())
        out.append((attr(s, "Name", ""), hidden, grid, merges, empty, {}, dark))
    return out


# ---------------------------------------------------------------- .pptx

def slides(path):
    """[(title, [("p", text) or ("t", rows)], notes, hidden, pictures)] in the order they are shown."""
    with zipfile.ZipFile(path) as z:
        parts = {n.lower(): n for n in z.namelist()}

        def links(name):
            folder, _, last = name.rpartition("/")
            rel = parts.get(f"{folder}/_rels/{last}.rels".lower())
            out = {}
            for r in ET.fromstring(z.read(rel)) if rel else ():
                t = attr(r, "Target", "")
                if attr(r, "TargetMode") != "External":
                    bits = [] if t.startswith("/") else folder.split("/")
                    for x in t.strip("/").split("/"):
                        bits = bits[:-1] if x == ".." else bits + [x]
                    out[attr(r, "Id")] = (attr(r, "Type", "").rsplit("/", 1)[-1], "/".join(bits))
            return out
        main = parts["ppt/presentation.xml"]
        at, out = links(main), []
        for s in [e for e in ET.fromstring(z.read(main)).iter() if tag(e) == "sldId"]:
            link = next((v for k, v in s.attrib.items() if k.endswith("}id")), None)
            if link is None:  # the same slide once more, in the list of sections
                continue
            name = at[link][1]
            root = ET.fromstring(z.read(parts[name.lower()]))
            title, body, pictures = shapes(root)
            notes = [x for kind, to in links(parts[name.lower()]).values() if kind == "notesSlide" and to.lower() in parts for x in shapes(ET.fromstring(z.read(parts[to.lower()])), True)[1]]
            out.append((title, body, " ".join(x for k, x in notes if k == "p"), attr(root, "show") == "0", pictures))
    return out


def shapes(root, notes=False):
    """(title, what stands on a slide, how many pictures or charts)."""
    title, out, pictures = "", [], 0

    def lines(body):
        return [l for p in body if tag(p) == "p" for l in ["".join("\n" if tag(k) == "br" else k.text or "" for k in p.iter() if tag(k) in ("t", "br")).strip()] if l]

    def walk(box):
        nonlocal title, pictures
        for e in box:
            t = tag(e)
            if t in ("grpSp", "AlternateContent", "Choice"):
                walk(e)
            elif t == "pic":
                pictures += 1
            elif t == "sp":
                role = next((attr(k, "type", "body") for k in e.iter() if tag(k) == "ph"), "")
                text = [l for b in e if tag(b) == "txBody" for l in lines(b)]
                if role in ("sldNum", "dt", "ftr", "hdr") or notes and role != "body" or not text:
                    continue
                if role in ("title", "ctrTitle") and not title:
                    title = " ".join(" ".join(text).split())
                else:
                    out.extend(("p", l) for l in text)
            elif t == "graphicFrame":
                table = next((k for k in e.iter() if tag(k) == "tbl"), None)
                if table is None:
                    pictures += 1
                    continue
                rows = [["" if attr(c, "hMerge") in ("1", "true") else "\x00" if attr(c, "vMerge") in ("1", "true") else " ".join(l for b in c if tag(b) == "txBody" for l in lines(b)) for c in r if tag(c) == "tc"] for r in table if tag(r) == "tr"]
                for i, r in enumerate(rows):
                    rows[i] = [(rows[i - 1][j] if i and j < len(rows[i - 1]) else "") if c == "\x00" else c for j, c in enumerate(r)]
                rows = [r for r in rows if any(r)]
                if rows:
                    out.append(("t", rows))
    for tree in [e for e in root.iter() if tag(e) == "spTree"]:
        walk(tree)
    return title, out, pictures
