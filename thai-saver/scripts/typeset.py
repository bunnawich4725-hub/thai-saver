# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Sets Thai and Latin writing in a given space, and writes a PDF, with the standard library only.

The font is Sarabun (SIL Open Font License, font/OFL.txt). Where the marks of a Thai letter stand is read from font/sarabun.json, made once by tests/font_table.py."""
import functools, json, os, re, zlib

import slips
from pdf import Name, Ref, Stream

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font")
CLUSTER = re.compile("([\u0E01-\u0E2E])([\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]*)(\u0E33?)")
STAY = "\u0E2F\u0E46\u0E30\u0E32\u0E45"  # ฯ ๆ ะ า ๅ never begin a line
SHUT, OPEN = re.compile(r"[.,:;!?%)\]}”’»›…]"), re.compile(r"[(\[{“‘«‹]$")
OBJECT = "\uFFFC"  # something drawn that stands among the words
LEADS = 1.4, 1.3, 1.25  # from line to line, times the size: Thai has marks over marks, so the last is for where there is no other way


class Face:
    """One weight of the font: which shapes stand for a text, and how wide they are."""
    def __init__(self, name, x):
        self.name, self.box = name, x["box"]
        self.glyph, self.wide = dict(zip(x["chars"], x["glyphs"])), dict(zip(x["chars"], x["widths"]))
        self.thai = {b: rows for bs, rows in x["thai"] for b in bs}
        self.used = {}  # glyph: (width, letters)

    def has(self, text):
        return all(c in self.glyph or c in "\u200b\xa0" for c in text)

    def shape(self, text):
        """[(glyphs as [glyph, x, y, width], letters)]: the marks go with the letter they stand on."""
        out, i = [], 0
        text = text.replace("\u200b", "").replace("\xa0", " ").replace("\u0E4D\u0E32", "\u0E33")
        while i < len(text):
            m = CLUSTER.match(text, i)
            row = self.thai[m[1]].get(m[2] + m[3]) if m and m[2] + m[3] else None
            if row is None:
                c = text[i]
                mark = "\u0E31" == c or "\u0E34" <= c <= "\u0E3A" or "\u0E47" <= c <= "\u0E4E"
                out.append(([[self.glyph[c], 0, 0, 0 if mark else self.wide[c]]], c))
                i += 1
            else:
                own = self.glyph[m[1]], self.wide[m[1]]
                out.append(([[g or own[0], x, y, w or (0 if k else own[1])] for k, (g, x, y, w) in enumerate(row)], m[0]))
                i = m.end()
        return out

    def width(self, text):
        return sum(g[3] for row, _ in self.shape(text) for g in row) / 1000

    def bytes(self):
        with open(os.path.join(FONTS, f"Sarabun-{self.name}.ttf"), "rb") as f:
            return f.read()


@functools.lru_cache(None)
def face(bold=False):
    """The font, or None where it was not installed with the skill."""
    try:
        with open(os.path.join(FONTS, "sarabun.json"), encoding="utf-8") as f:
            one = Face("Bold" if bold else "Regular", json.load(f)["Bold" if bold else "Regular"])
        return one if os.path.exists(os.path.join(FONTS, f"Sarabun-{one.name}.ttf")) else None
    except (OSError, ValueError, KeyError):
        return None


@functools.lru_cache(20000)
def thai_words(run):
    """Where a line may end inside Thai letters: between two words of the dictionary, never beside letters that are in none."""
    out = [""]
    before = False
    for part, known in slips.split(run, slips.words()):
        if out[-1] and not (known and before) or part[0] in STAY:
            out[-1] += part
        elif out[-1]:
            out.append(part)
        else:
            out[-1] = part
        before = known
    return out


def atoms(text):
    """[(piece that stays on one line, is there a space before it)]"""
    out = []
    for m in re.finditer(r"(\s*)(\S+)", text):
        pieces = []
        for run in re.findall("[\u0E01-\u0E4E]+|[^\u0E01-\u0E4E]+", m[2]):
            some = thai_words(run) if "\u0E01" <= run[0] <= "\u0E4E" else re.findall(r".+?(?:[-/–—](?=\w)|$)", run) if len(run) > 12 else [run]
            for p in some:
                if pieces and (SHUT.match(p) or OPEN.search(pieces[-1]) or p[0] in STAY or p[0] in "-/–—"):
                    pieces[-1] += p
                else:
                    pieces.append(p)
        out += [(p, k == 0 and bool(m[1])) for k, p in enumerate(pieces)]
    return out


class Look:
    """How words look: weight, slant and colour (the command that sets it)."""
    __slots__ = "bold", "slant", "ink"

    def __init__(self, bold, slant, ink):
        self.bold, self.slant, self.ink = bold, slant, ink

    def key(self):
        return self.bold, self.slant, self.ink


class Drawn:
    """Letters of the source that go along as they are: glyphs, their left end, foot line and the size of the writing around them."""
    def __init__(self, glyphs, x, end, y, size):
        self.glyphs, self.x, self.end, self.y, self.size, self.bars = glyphs, x, end, y, size, []  # bars: lines that belong to it, as over a root
        self.wide = (end - x) / size


def pieces(runs):
    """Runs of (words, Look) and (Drawn, None) as atoms: [(parts, width at size 1, width of the space before)], a part is one run's share of it."""
    text, owner = "", []
    for x, look in runs:
        t = OBJECT if isinstance(x, Drawn) else x
        text += t
        owner += [(x, look)] * len(t)
    out, at = [], 0
    for p, gap in atoms(text):
        at = text.index(p, at)
        parts, k = [], at
        while k < at + len(p):
            n = k
            while n < at + len(p) and owner[n] is owner[k] or n < at + len(p) and owner[n][1] is owner[k][1] is not None:
                n += 1
            x, look = owner[k]
            parts.append((x, None, x.wide) if look is None else (text[k:n], look, face(look.bold).width(text[k:n])))
            k = n
        look = owner[at - 1][1] if gap and at else None
        out.append((parts, sum(w for _, _, w in parts), (face(bool(look and look.bold)).wide[" "] / 1000) if gap else 0))
        at += len(p)
    return out


class Box:
    """Room for lines: left and right end, where its first line begins, foot line of the first line, and how low the last may hang."""
    def __init__(self, page, x0, x1, y, floor, first=None, side="left"):
        self.page, self.x0, self.x1, self.y, self.floor, self.side = page, x0, x1, y, floor, side
        self.first = x0 if first is None else first


def set_in(some, boxes, size, lead):
    """The atoms as lines: [(box, x, y, [(part, x), ...])], or None when they do not fit."""
    out, k = [], 0
    for b in boxes:
        y, n = b.y, 0
        while k < len(some) and y - 0.3 * size >= b.floor:
            x0 = b.first if n == 0 else b.x0
            row, wide = [], 0.0
            while k < len(some):
                parts, w, gap = some[k]
                gap = gap if row else 0
                if x0 + (wide + gap + w) * size > b.x1 + 0.01:
                    break
                at = wide + gap
                for p in parts:
                    row.append((p, at))
                    at += p[2]
                wide = at
                k += 1
            if not row:
                return None  # one piece is wider than the line
            x = x0 if b.side == "left" else b.x1 - wide * size if b.side == "right" else (b.x0 + b.x1 - wide * size) / 2
            out.append((b, x, y, row))
            y -= lead * size
            n += 1
    return out if k == len(some) else None


def fit(runs, boxes, size, lead, most=1.0):
    """(scale, lines): the largest letters, up to those of the source, with which the words have room; None when they would become too small to read."""
    some = pieces(runs)
    least = min(1, max(0.7, 6 / size))
    steps = [most - 0.02 * k for k in range(40) if most - 0.02 * k > least - 0.001] or [least]
    for some_steps, leads in ([s for s in steps if s > 0.84], (*([lead] if lead > LEADS[0] else []), *LEADS[:2])), (steps, LEADS[1:]):
        for scale in some_steps:
            for l in leads:
                got = set_in(some, boxes, size * scale, l)
                if got:
                    return scale, got
    return None


def number(x):
    return b"%d" % x if x == int(x) else (b"%.5f" % x).rstrip(b"0").rstrip(b".") or b"0"


def hexed(s):
    return b"<" + s.hex().encode() + b">"


class Ink:
    """The commands that draw lines on one page."""
    def __init__(self, alias):
        self.out, self.alias = [], alias  # alias(ref of a font of the source, or a Face): its name on this page

    def words(self, text, look, x, y, size):
        f, row, now = face(look.bold), [], []
        name = self.alias(f)
        self.out.append(b"BT /%s %s Tf %s 1 0 %s 1 %s %s Tm" % (name, number(size), look.ink, b"0.2" if look.slant else b"0", number(x), number(y)))

        def end():
            if now:
                self.out.append(b"[" + b" ".join(now) + b"] TJ")
                now.clear()
        for shapes, letters in f.shape(text):
            one = len(shapes) != len(letters) or "\u0E33" in letters and len(letters) > 1
            if one:  # drawn in another order than it is written: say what it reads
                end()
                self.out.append(b"/Span <</ActualText " + hexed(b"\xfe\xff" + letters.encode("utf-16-be")) + b">> BDC")
            for k, (g, dx, dy, w) in enumerate(shapes):
                f.used.setdefault(g, (w, letters[min(k, len(letters) - 1)].replace("\u0E33", "\u0E32")))
                if dy:
                    end()
                    self.out.append(number(dy * size / 1000) + b" Ts")
                now.append((number(-dx) if dx else b"") + b"<%04x> " % g + (number(dx + f.used[g][0] - w) if dx + f.used[g][0] - w else b""))
                if dy:
                    end()
                    self.out.append(b"0 Ts")
            if one:
                end()
                self.out.append(b"EMC")
        end()
        self.out.append(b"ET")

    def drawn(self, glyphs, x0, y0, x, y, scale, turned):
        """Letters of the source again, in their own font, moved from x0, y0 to x, y."""
        for g in glyphs:
            a, b, c, d, e, f = turned(g.m)
            self.out.append(b"BT /%s %s Tf %s %s Tr %s Tm %s Tj 0 Tr ET" % (self.alias(g.ref), number(g.size), g.ink, number(g.mode), b" ".join(map(number, (a * scale, b * scale, c * scale, d * scale, x + (e - x0) * scale, y + (f - y0) * scale))), hexed(g.code)))

    def line(self, x, y, row, size, turned):
        for (what, look, w), at in row:
            if look is None:
                s = size / what.size
                self.drawn(what.glyphs, what.x, what.y, x + at * size, y, s, turned)
                for a, f, z, t in what.bars:
                    self.out.append(b"%s %s re f" % (what.glyphs[0].ink, b" ".join(map(number, (x + at * size + (a - what.x) * s, y + (f - what.y) * s, (z - a) * s, max(t - f, 0.4) * s)))))
            else:
                self.words(what, look, x + at * size, y, size)


def written(x):
    """A value as a PDF writes it."""
    if x is None or x is True or x is False:
        return {None: b"null", True: b"true", False: b"false"}[x]
    if isinstance(x, Ref):
        return b"%d 0 R" % int(x)
    if isinstance(x, (int, float)):
        return number(x)
    if isinstance(x, bytes):
        return hexed(x)
    if isinstance(x, str):
        return b"/" + b"".join(bytes([c]) if 33 <= c <= 126 and c not in b"#/()<>[]{}%" else b"#%02X" % c for c in x.encode("latin-1", "replace"))
    if isinstance(x, list):
        return b"[" + b" ".join(map(written, x)) + b"]"
    return b"<<" + b"".join(written(Name(k)) + b" " + written(v) for k, v in x.items()) + b">>"


class Made:
    """A new file from the objects of an old one, some of them changed: only what the pages still need is written."""
    def __init__(self, file):
        self.file, self.new = file, {}
        self.top = max([0, *file.at]) + 1

    def add(self, x):
        self.top += 1
        self.new[self.top] = x
        return Ref(self.top)

    def stream(self, b, **info):
        return self.add(Stream({**info, "Filter": Name("FlateDecode")}, zlib.compress(b, 9)))

    def get(self, n):
        return self.new[n] if n in self.new else self.file.get(Ref(n))

    def font(self, f):
        """The font with the letters that were used, for self.new under the number `ref`."""
        b, k = f.bytes(), f.box
        name = Name(f"Sarabun-{f.name}")
        desc = self.add({"Type": Name("FontDescriptor"), "FontName": name, "Flags": 4 | (1 << 18 if f.name == "Bold" else 0), "FontBBox": k[:4], "ItalicAngle": 0, "Ascent": k[4], "Descent": k[5], "CapHeight": k[6], "StemV": 140 if f.name == "Bold" else 80,
                         "FontFile2": self.stream(b, Length1=len(b))})
        kid = self.add({"Type": Name("Font"), "Subtype": Name("CIDFontType2"), "BaseFont": name, "CIDSystemInfo": {"Registry": b"Adobe", "Ordering": b"Identity", "Supplement": 0}, "FontDescriptor": desc, "DW": 1000, "CIDToGIDMap": Name("Identity"),
                        "W": [x for g, (w, _) in sorted(f.used.items()) for x in (g, [w])]})
        some = [b"<%04x> <%s>" % (g, t.encode("utf-16-be").hex().encode()) for g, (_, t) in sorted(f.used.items())]
        cmap = (b"/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CIDSystemInfo <</Registry (Adobe) /Ordering (UCS) /Supplement 0>> def /CMapName /Adobe-Identity-UCS def /CMapType 2 def\n1 begincodespacerange <0000> <ffff> endcodespacerange\n"
                + b"".join(b"%d beginbfchar\n" % len(some[i:i + 100]) + b"\n".join(some[i:i + 100]) + b"\nendbfchar\n" for i in range(0, len(some), 100)) + b"endcmap CMapName currentdict /CMap defineresource pop end end")
        return {"Type": Name("Font"), "Subtype": Name("Type0"), "BaseFont": name, "Encoding": Name("Identity-H"), "DescendantFonts": [kid], "ToUnicode": self.stream(cmap)}

    def bytes(self):
        out, at, todo = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"), {}, []
        top = {k: self.file.trailer[k] for k in ("Root", "Info", "ID") if k in self.file.trailer}

        def look(x):
            if isinstance(x, Ref):
                if int(x) not in at:
                    at[int(x)] = None
                    todo.append(int(x))
            elif isinstance(x, list):
                for v in x:
                    look(v)
            elif isinstance(x, dict):
                for v in x.values():
                    look(v)
        look(top)
        while todo:
            n = todo.pop()
            x = self.get(n)
            look(x.info if isinstance(x, Stream) else x)
            at[n] = len(out)
            out += b"%d 0 obj\n" % n
            out += written({**x.info, "Length": len(x.raw)}) + b"\nstream\n" + x.raw + b"\nendstream" if isinstance(x, Stream) else written(x)
            out += b"\nendobj\n"
        size, start = max(at) + 1, len(out)
        out += b"xref\n0 %d\n" % size + b"".join(b"%010d 00000 n \n" % at[n] if n in at else b"0000000000 65535 f \n" for n in range(size))
        return bytes(out + b"trailer\n" + written({**top, "Size": size}) + b"\nstartxref\n%d\n%%%%EOF\n" % start)
