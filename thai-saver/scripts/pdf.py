# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Reads the text of a PDF with the standard library only: every letter with its place on the page, then lines, tables and paragraphs."""
import base64, binascii, math, os, re, statistics, struct, unicodedata, zlib
from collections import Counter

SPACE = b"\0\t\n\f\r "
GAP = re.compile(rb"(?:[\0\t\n\f\r ]|%[^\r\n]*)*")
WORD = re.compile(rb"[^\0\t\n\f\r ()<>\[\]{}/%]+")
NUMBER = re.compile(rb"[+-]*\d*\.?\d*(?:-\d*)?$")
PLAIN = re.compile(rb"[\0\t\n\f\r ]*([+-]?\d+(\.\d*)?)(?=[\0\t\n\f\r ])")  # nearly all there is in a drawing: read at once
MARKS = "ัิีึืฺุู็่้๊๋์ํ๎"  # Thai letters drawn above or below another letter
MANY = 40_000_000  # bytes one stream may unpack to: a small file must not fill the memory


class Name(str):
    pass


class Op(str):
    pass


class Ref(int):
    pass


class Stream:
    def __init__(self, info, raw):
        self.info, self.raw = info, raw


class Broken(ValueError):
    pass


def value(b, i, deep=0):
    """One PDF value at place i and the place after it."""
    m = PLAIN.match(b, i)
    if m:
        return (float(m[1]) if m[2] else int(m[1])), m.end()
    i = GAP.match(b, i).end()
    if i >= len(b) or deep > 60:
        raise EOFError
    c = b[i:i + 1]
    if c == b"/":
        m = WORD.match(b, i + 1)
        if not m:
            return Name(""), i + 1
        return Name(re.sub(rb"#([0-9A-Fa-f]{2})", lambda x: bytes([int(x[1], 16)]), m[0]).decode("latin-1")), m.end()
    if c == b"(":
        out, level, i = bytearray(), 1, i + 1
        while i < len(b):
            c = b[i]
            if c == 92:
                i += 1
                m = re.compile(rb"[0-7]{1,3}").match(b, i)
                if m:
                    out.append(int(m[0], 8) & 255)
                    i = m.end()
                    continue
                e = b[i:i + 1]
                if e in b"\r\n":
                    i += 2 if b[i:i + 2] == b"\r\n" else 1
                    continue
                out += {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}.get(e, e)
            elif c == 41 and level == 1:
                return bytes(out), i + 1
            else:
                level += (c == 40) - (c == 41)
                out.append(c)
            i += 1
        raise EOFError
    if b[i:i + 2] == b"<<" or c == b"[":
        end, items = (b">>", []) if c == b"<" else (b"]", [])
        i += len(end)
        while True:
            i = GAP.match(b, i).end()
            if b[i:i + len(end)] == end:
                break
            x, i = value(b, i, deep + 1)
            if isinstance(x, Op):
                if x == "R" and len(items) > 1 and isinstance(items[-2], (int, float)):
                    items[-2:] = [Ref(items[-2])]
                elif x in ("endobj", "stream", "obj"):
                    raise EOFError
                continue
            items.append(x)
        if end == b"]":
            return items, i + 1
        return {k: v for k, v in zip(items[::2], items[1::2]) if isinstance(k, Name)}, i + 2
    if c == b"<":
        end = b.find(b">", i)
        if end < 0:
            raise EOFError
        h = re.sub(rb"[^0-9A-Fa-f]", b"", b[i + 1:end])
        return binascii.unhexlify(h + b"0" * (len(h) % 2)), end + 1
    m = WORD.match(b, i)
    if not m:
        return Op(c.decode("latin-1")), i + 1
    w = m[0]
    if NUMBER.match(w) and re.search(rb"\d", w):
        w = re.sub(rb"(?<=\d)-.*", b"", w)
        try:
            return (float(w) if b"." in w else int(w)), m.end()
        except ValueError:
            return float(re.search(rb"\d*\.?\d*", w.lstrip(b"+-"))[0] or 0), m.end()
    return {b"true": True, b"false": False, b"null": None}.get(w, Op(w.decode("latin-1"))), m.end()


def lzw(data, early=1):
    out, table, size, bits, have, last = bytearray(), [bytes([i]) for i in range(256)] + [b"", b""], 9, 0, 0, b""
    for byte in data:
        bits, have = bits << 8 | byte, have + 8
        while have >= size:
            code = bits >> have - size
            bits, have = bits & (1 << have - size) - 1, have - size
            if code == 256:
                table, size, last = table[:258], 9, b""
                continue
            if code == 257:
                return bytes(out)
            if code > len(table) or code == len(table) and not last:
                raise Broken
            one = table[code] if code < len(table) else last + last[:1]
            out += one
            if last:
                table.append(last + one[:1])
            last = one
            size = min(12, max(9, (len(table) + early).bit_length()))
    return bytes(out)


def predicted(data, p):
    """Undoes the PNG or TIFF step some makers put before packing."""
    kind, width = p.get("Predictor", 1), max(1, p.get("Colors", 1) * p.get("BitsPerComponent", 8) // 8)
    if kind < 2:
        return data
    row = (p.get("Columns", 1) * p.get("Colors", 1) * p.get("BitsPerComponent", 8) + 7) // 8
    out, up = bytearray(), bytearray(row)
    if kind == 2:
        for i in range(0, len(data), row):
            r = bytearray(data[i:i + row])
            for k in range(width, len(r)):
                r[k] = r[k] + r[k - width] & 255
            out += r
        return bytes(out)
    for i in range(0, len(data), row + 1):
        how, r = data[i], bytearray(data[i + 1:i + 1 + row])
        for k in range(len(r)):
            a, b, c = r[k - width] if k >= width else 0, up[k], up[k - width] if k >= width else 0
            if how == 4:
                q = a + b - c
                add = min((abs(q - a), 0, a), (abs(q - b), 1, b), (abs(q - c), 2, c))[2]
            else:
                add = (0, a, b, (a + b) // 2)[how] if how < 4 else 0
            r[k] = r[k] + add & 255
        out += r
        up = r + bytearray(row - len(r))
    return bytes(out)


class File:
    """The objects of a PDF."""
    def __init__(self, data):
        self.data, self.at, self.trailer, self.kept, self.scanned = data, {}, {}, {}, False
        try:
            self.places()
            if not isinstance(self.get(self.get(self.trailer.get("Root"), {}).get("Pages")), dict):
                raise Broken
        except (Broken, EOFError, ValueError, IndexError, KeyError, TypeError, AttributeError, zlib.error, RecursionError):
            self.scan()

    def places(self):
        m = re.findall(rb"startxref\s+(\d+)", self.data[-2048:])
        if not m:
            raise Broken
        todo, seen = [int(m[-1])], set()
        while todo:
            at = todo.pop(0)
            if at in seen:
                continue
            seen.add(at)
            i = GAP.match(self.data, at).end()
            if self.data[i:i + 4] == b"xref":
                i += 4
                while True:
                    m = re.compile(rb"\s*(\d+)\s+(\d+)[ \t]*[\r\n]+").match(self.data, i)
                    if not m:
                        break
                    i, first = m.end(), int(m[1])
                    for k in range(int(m[2])):
                        e = re.compile(rb"\s*(\d{1,10})\s+(\d{1,5})\s+([nf])").match(self.data, i)
                        if not e:
                            raise Broken
                        i = e.end()
                        if e[3] == b"n":
                            self.at.setdefault(first + k, int(e[1]))
                        else:
                            self.at.setdefault(first + k, None)
                i = self.data.index(b"trailer", i) + 7
                info, _ = value(self.data, i)
                if "XRefStm" in info:
                    todo.insert(0, info["XRefStm"])
            else:
                s = self.read(at)
                info, b = s.info, self.unpack(s)
                w, size = info["W"], sum(info["W"])
                index = info.get("Index") or [0, info["Size"]]
                k = 0
                for first, n in zip(index[::2], index[1::2]):
                    for num in range(first, first + n):
                        e = b[k:k + size]
                        k += size
                        if len(e) < size:
                            break
                        x = [int.from_bytes(e[sum(w[:j]):sum(w[:j + 1])], "big") for j in range(3)]
                        kind = x[0] if w[0] else 1
                        self.at.setdefault(num, x[1] if kind == 1 else (x[1], x[2]) if kind == 2 else None)
            for a, v in info.items():
                self.trailer.setdefault(a, v)
            if isinstance(info.get("Prev"), int):
                todo.append(info["Prev"])

    def scan(self):
        """A damaged list of objects: finds them one by one; the last of the same number counts."""
        self.scanned, self.kept, self.at = True, {}, {}
        for m in re.finditer(rb"(?<!\d)(\d{1,8})\s+\d{1,5}\s+obj\b", self.data):
            self.at[int(m[1])] = m.start()
        for m in re.finditer(rb"trailer\s*(?=<<)", self.data):
            try:
                self.trailer.update(value(self.data, m.end())[0])
            except (EOFError, ValueError):
                pass
        for n in list(self.at):
            o = self.get(Ref(n))
            if isinstance(o, Stream):
                if o.info.get("Type") == "ObjStm":
                    try:
                        b, count = self.unpack(o), self.get(o.info.get("N"), 0)
                        x = [int(v) for v in b[:self.get(o.info.get("First"), 0)].split()]
                        for k in range(count):
                            self.at.setdefault(x[2 * k], (n, k))
                    except (ValueError, IndexError, TypeError, zlib.error):
                        pass
                elif o.info.get("Type") == "XRef":
                    self.trailer.update({k: v for k, v in o.info.items() if k in ("Root", "Encrypt", "ID")})
        root = self.get(self.trailer.get("Root"))
        if not isinstance(root, dict) or "Pages" not in root:
            for n in self.at:
                o = self.get(Ref(n))
                if isinstance(o, dict) and o.get("Type") == "Catalog":
                    self.trailer["Root"] = Ref(n)

    def read(self, at):
        m = re.compile(rb"\s*(\d+)\s+(\d+)\s+obj\b").match(self.data, at)
        if not m:
            raise Broken
        v, i = value(self.data, m.end())
        m = re.compile(rb"\s*stream(\r\n|\n|\r)").match(self.data, i)
        if not isinstance(v, dict) or not m:
            return v
        n, i = self.get(v.get("Length")), m.end()
        if not isinstance(n, int) or not re.match(rb"\s*endstream", self.data[i + n:i + n + 20]):
            end = self.data.find(b"endstream", i)
            n = (end if end >= 0 else len(self.data)) - i
        return Stream(v, self.data[i:i + n])

    def get(self, x, other=None):
        for _ in range(20):
            if not isinstance(x, Ref):
                return other if x is None else x
            n = int(x)
            if n not in self.kept:
                self.kept[n] = None  # an object that points to itself ends here
                at = self.at.get(n)
                try:
                    if isinstance(at, tuple):
                        s = self.get(Ref(at[0]))
                        b, first = self.unpack(s), self.get(s.info["First"])
                        if not hasattr(s, "nums"):
                            s.nums = [int(v) for v in b[:first].split()]
                        nums = s.nums
                        k = at[1] if nums[2 * at[1]] == n else nums[::2].index(n)
                        self.kept[n] = value(b, first + nums[2 * k + 1])[0]
                    elif at is not None:
                        m = re.compile(rb"\s*(\d+)\s+\d+\s+obj\b").match(self.data, at)
                        if not m or int(m[1]) != n:
                            if not self.scanned:
                                raise Broken
                        self.kept[n] = self.read(at)
                except (EOFError, IndexError, KeyError, AttributeError, TypeError, zlib.error):
                    pass
            x = self.kept[n]
        return other

    def unpack(self, s):
        """The bytes of a stream; b"" for a picture format."""
        if hasattr(s, "done"):
            return s.done
        b = s.raw
        many = lambda x: x if isinstance(x, list) else [] if x is None else [x]
        names = [self.get(f) for f in many(self.get(s.info.get("Filter", s.info.get("F"))))]
        more = [self.get(p, {}) for p in many(self.get(s.info.get("DecodeParms", s.info.get("DP"))))]
        for k, f in enumerate(names):
            p = {a: self.get(v) for a, v in (more[k] if k < len(more) and isinstance(more[k], dict) else {}).items()}
            if f in ("FlateDecode", "Fl"):
                d = zlib.decompressobj()
                try:
                    b = d.decompress(b, MANY)
                except zlib.error:
                    out, d = b"", zlib.decompressobj()  # a damaged end: keep what comes before it
                    try:
                        for i in range(0, len(b), 256):
                            out += d.decompress(b[i:i + 256])
                    except zlib.error:
                        pass
                    b, s.cut = out, True
                if d.unconsumed_tail:
                    raise ValueError("this PDF unpacks to more than this skill reads")
                b = predicted(b, p)
            elif f in ("LZWDecode", "LZW"):
                b = predicted(lzw(b, p.get("EarlyChange", 1)), p)
            elif f in ("ASCII85Decode", "A85"):
                b = base64.a85decode(re.sub(rb"\s", b"", b).split(b"~>")[0].replace(b"<~", b""))
            elif f in ("ASCIIHexDecode", "AHx"):
                h = re.sub(rb"[^0-9A-Fa-f]", b"", b.split(b">")[0])
                b = binascii.unhexlify(h + b"0" * (len(h) % 2))
            elif f in ("RunLengthDecode", "RL"):
                out, i = bytearray(), 0
                while i < len(b) and b[i] != 128:
                    n = b[i]
                    out += b[i + 1:i + 2 + n] if n < 128 else b[i + 1:i + 2] * (257 - n)
                    i += 2 + n if n < 128 else 2
                b = bytes(out)
            else:
                b = b""
        s.done = b
        return b

    def pages(self):
        """[(page, what it inherits)] in reading order."""
        out, seen = [], set()

        def walk(node, up):
            if isinstance(node, Ref):
                if node in seen:
                    return
                seen.add(int(node))
            n = self.get(node)
            if not isinstance(n, dict) or len(out) > 5000:
                return
            up = {**up, **{k: n[k] for k in ("Resources", "MediaBox", "CropBox", "Rotate") if k in n}}
            kids = self.get(n.get("Kids"))
            if isinstance(kids, list) and n.get("Type") != "Page":
                for k in kids:
                    walk(k, up)
            else:
                out.append((n, up))
        walk(self.get(self.trailer.get("Root"), {}).get("Pages"), {})
        return out


# ---------------------------------------------------------------- letters

THAI = "kokai khokhai khokhuat khokhwai khokhon khorakhang ngongu chochan choching chochang soso chochoe yoying dochada topatak thothan thonangmontho thophuthao nonen dodek totao thothung thothahan thothong nonu bobaimai poplaa phophung fofa phophan fofan phosamphao moma yoyak rorua ru loling lu wowaen sosala sorusi sosua hohip lochula oang honokhuk paiyannoi saraa maihanakat saraaa saraam sarai saraii saraue sarauee sarau sarauu phinthu".split()
SIGNS = dict(space=" ", exclam="!", quotedbl='"', numbersign="#", dollar="$", percent="%", ampersand="&", quotesingle="'", parenleft="(", parenright=")", asterisk="*", plus="+", comma=",", hyphen="-", minus="-", period=".", slash="/", zero="0", one="1", two="2", three="3", four="4", five="5", six="6", seven="7", eight="8", nine="9", colon=":", semicolon=";", less="<", equal="=", greater=">", question="?", at="@", bracketleft="[", backslash="\\", bracketright="]", underscore="_", quoteleft="‘", quoteright="’", quotedblleft="“", quotedblright="”", bullet="•", endash="–", emdash="—", ellipsis="…", fi="fi", fl="fl", ff="ff", ffi="ffi", degree="°", multiply="×", divide="÷", plusminus="±", bar="|", nbspace=" ", baht="฿", bahtthai="฿")
SIGNS.update({f"{n}thai": chr(0xE01 + i) for i, n in enumerate(THAI)})
SIGNS.update({f"{n}thai": chr(0xE40 + i) for i, n in enumerate("sarae saraae sarao saraaimaimuan saraaimaimalai lakkhangyao maiyamok maitaikhu maiek maitho maitri maichattawa thanthakhat nikhahit yamakkan".split())})
SIGNS.update({f"{n}thai": chr(0xE50 + i) for i, n in enumerate("zero one two three four five six seven eight nine".split())})
SIGNS.update(asteriskmath="\u2217", braceleft="{", braceright="}", copyright="©", registered="®", trademark="™", section="§", paragraph="¶", dagger="†", daggerdbl="‡", periodcentered="·", asciitilde="~", asciicircum="^", quotesinglbase="‚", quotedblbase="„", guillemotleft="«", guillemotright="»", guilsinglleft="‹", guilsinglright="›", exclamdown="¡", questiondown="¿", sterling="£", yen="¥", Euro="€", cent="¢", mu="µ", onesuperior="¹", twosuperior="²", threesuperior="³", onehalf="½", onequarter="¼", threequarters="¾", perthousand="‰", ffl="ffl", dotlessi="ı", germandbls="ß", ae="æ", AE="Æ", oe="œ", OE="Œ", oslash="ø", Oslash="Ø", lslash="ł", Lslash="Ł", eth="ð", Eth="Ð", thorn="þ", Thorn="Þ", arrowright="→", arrowleft="←", lessequal="≤", greaterequal="≥", notequal="≠", approxequal="≈", infinity="∞", element="∈", summation="∑", radical="√", partialdiff="∂", minus="-")
ACCENTS = dict(grave="\u0300", acute="\u0301", circumflex="\u0302", tilde="\u0303", macron="\u0304", dieresis="\u0308", ring="\u030a", caron="\u030c", cedilla="\u0327", ogonek="\u0328")
GREEK = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma1 sigma tau upsilon phi chi psi omega".split()
SIGNS.update({n: chr(0x3B1 + i) for i, n in enumerate(GREEK) if n != "mu"})
SIGNS.update({n.capitalize(): chr(0x391 + i) for i, n in enumerate(GREEK) if n != "sigma1"})
# places Microsoft's Thai fonts keep for letters moved aside
SYMBOL = {0xF000 + k: "•" for k in range(0x20, 0x100)}  # Symbol and Wingdings: a mark in front of a line
MOVED = str.maketrans({**SYMBOL, **{0xF700 + i: c for i, c in enumerate("ฐิีึื่้๊๋์่้๊๋์ญัํ็่้๊๋์ฺุู")}})


def sign(name):
    if name in SIGNS or len(name) == 1:
        return SIGNS.get(name, name)
    if name[1:] in ACCENTS and name[0].isalpha():
        return unicodedata.normalize("NFC", name[0] + ACCENTS[name[1:]])
    m = re.match(r"(?:uni([0-9A-F]{4})|u([0-9A-F]{4,6}))", name)
    return chr(int(m[1] or m[2], 16)) if m and int(m[1] or m[2], 16) < 0x110000 else sign(name.split(".")[0]) if "." in name[1:] else ""


def utf16(b):
    return b.decode("utf-16-be", "replace") if len(b) > 1 else b.decode("latin-1")


def cmap(b):
    """A table from codes to letters, and how many bytes a code has."""
    out, sizes = {}, set()
    for m in re.finditer(rb"begincodespacerange(.*?)endcodespacerange", b, re.S):
        sizes |= {len(re.sub(rb"\s", b"", x)) // 2 for x in re.findall(rb"<([0-9A-Fa-f\s]+)>", m[1])}
    for m in re.finditer(rb"begin(bfchar|bfrange)(.*?)end\1", b, re.S):
        i, got = 0, []
        while True:
            try:
                x, i = value(m[2], i)
            except EOFError:
                break
            got.append(x)
        if m[1] == b"bfchar":
            for a, t in zip(got[::2], got[1::2]):
                if isinstance(a, bytes) and isinstance(t, bytes):
                    out[int.from_bytes(a, "big")] = utf16(t)
        else:
            for a, z, t in zip(got[::3], got[1::3], got[2::3]):
                if not isinstance(a, bytes) or not isinstance(z, bytes):
                    continue
                a, z = int.from_bytes(a, "big"), int.from_bytes(z, "big")
                for k in range(min(z - a + 1, 65536)):
                    if isinstance(t, list):
                        if k < len(t) and isinstance(t[k], bytes):
                            out[a + k] = utf16(t[k])
                    elif isinstance(t, bytes) and t:
                        s = utf16(t)
                        if ord(s[-1]) + k < 0x110000:
                            out[a + k] = s[:-1] + chr(ord(s[-1]) + k)
    return out, sizes


class Font:
    def __init__(self, f, info):
        self.map, self.width, self.other, self.size, self.wide16 = {}, {}, 500, 1, False
        self.name = base = str(f.get(info.get("BaseFont"), ""))
        kind = f.get(info.get("Subtype"))
        self.scale = 0.001
        tu = f.get(info.get("ToUnicode"))
        sizes = set()
        if isinstance(tu, Stream):
            self.map, sizes = cmap(f.unpack(tu))
        desc = f.get(info.get("FontDescriptor"), {})
        if kind == "Type0":
            self.size = 2
            kid = f.get((f.get(info.get("DescendantFonts")) or [{}])[0], {})
            desc = f.get(kid.get("FontDescriptor"), {})
            enc = f.get(info.get("Encoding"))
            if isinstance(enc, Stream):
                own = cmap(f.unpack(enc))[1]
                if own == {1}:
                    self.size = 1
            elif isinstance(enc, str) and re.search("UCS2|UTF16", enc) and not self.map:
                self.wide16 = True
            self.other = f.get(kid.get("DW"), 1000)
            w, i = f.get(kid.get("W"), []), 0
            while i < len(w) - 1:
                a, b = f.get(w[i]), f.get(w[i + 1])
                if isinstance(b, list):
                    self.width.update({a + k: f.get(x) for k, x in enumerate(b)})
                    i += 2
                elif i + 2 < len(w):
                    self.width.update(dict.fromkeys(range(a, min(b, a + 65535) + 1), f.get(w[i + 2])))
                    i += 3
                else:
                    break
        else:
            first, w = f.get(info.get("FirstChar"), 0), f.get(info.get("Widths"), [])
            self.width = {first + k: f.get(x) for k, x in enumerate(w)}
            self.other = f.get(desc.get("MissingWidth"), 0) or (600 if "Courier" in base else 500)
            if kind == "Type3":
                m = f.get(info.get("FontMatrix"), [0.001])
                self.scale = abs(f.get(m[0]) or 0.001)
            enc = f.get(info.get("Encoding"))
            how, diff = (enc.get("BaseEncoding"), f.get(enc.get("Differences"), [])) if isinstance(enc, dict) else (enc, [])
            codec = "mac_roman" if how == "MacRomanEncoding" else "cp1252"
            named = []
            plain = {k: bytes([k]).decode(codec, "replace").replace("\ufffd", "") for k in range(32, 256)}
            at = 0
            for x in diff:
                x = f.get(x)
                if isinstance(x, (int, float)):
                    at = int(x)
                else:
                    plain[at] = sign(str(x))
                    named += [at] if x != ".notdef" else []
                    at += 1
            if len(named) > 9 and sum(not plain[k] for k in named) > 0.9 * len(named):  # names that only the maker knows
                plain = {k: t for k, t in plain.items() if t or k not in named}
            old = not self.map and not diff and re.search(r"UPC|DSE|PSL|TH|Thai|Sarabun|Cordia|Angsana|Browallia", base)
            if old:  # Thai fonts from before Unicode keep the letters at their places in the Thai Windows set
                plain.update({k: bytes([k]).decode("cp874", "ignore") for k in range(0xA1, 0xFC)})
            self.map = {**plain, **self.map}
        flags = f.get(desc.get("Flags"), 0) if isinstance(desc, dict) else 0
        self.bold = bool(re.search(r"bold|black|heavy|semibold", base, re.I) or isinstance(flags, int) and flags & 1 << 18)
        self.slant = bool(re.search(r"ital|obli|CMTI|slant", base, re.I) or isinstance(flags, int) and flags & 1 << 6)

    def codes(self, s):
        return s if self.size == 1 else [s[i] << 8 | s[i + 1] for i in range(0, len(s) - 1, 2)]

    def text(self, code):
        """The letters of one code; U+FFFD when the file does not say which."""
        t = chr(code) if self.wide16 else self.map.get(code)
        return "\ufffd" if t is None else "ํ" if t == "" and code in self.map and not self.width.get(code, 1) else t.translate(MOVED).replace("\0", "").replace("\xa0", " ").replace("\u200b", "").replace("\xad", "")


def times(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
            a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])


class Letter:
    """One letter with the marks on it: left, right, foot, height, text."""
    __slots__ = "x", "end", "y", "size", "text", "bold", "turn", "ghost", "drawn"  # drawn: how the file draws it, for paged.py

    def __init__(self, x, end, y, size, text, bold, turn, ghost):
        self.drawn = ()
        self.x, self.end, self.y, self.size, self.text, self.bold, self.turn, self.ghost = x, end, y, size, text, bold, turn, ghost


class Glyph:
    """One letter as the file draws it: which command, font, code, place and colour. paged.py takes it out or draws it elsewhere."""
    __slots__ = "show", "font", "ref", "code", "size", "m", "ink", "mode"

    def __init__(self, *all_):
        self.show, self.font, self.ref, self.code, self.size, self.m, self.ink, self.mode = all_


def ink(f, space, n, deep=0):
    """A colour as the command that sets it, b"0 0 1 rg"; None for a pattern or a space this does not know."""
    space, line = f.get(space), lambda v, op: b" ".join(b"%.4f" % x for x in v) + b" " + op
    kind = f.get(space[0]) if isinstance(space, list) and space else space
    if deep > 3 or not all(isinstance(x, (int, float)) for x in n):
        return None
    if kind in ("DeviceGray", "CalGray", "G", "DeviceRGB", "CalRGB", "RGB", "DeviceCMYK", "CMYK", "ICCBased"):
        return line(n, {1: b"g", 3: b"rg", 4: b"k"}[len(n)]) if len(n) in (1, 3, 4) else None
    if kind == "Separation" and len(n) == 1:
        how = f.get(space[3])
        how = how.info if isinstance(how, Stream) else how
        if f.get(how.get("FunctionType")) == 2:
            a, z = (list(map(f.get, f.get(how.get(k), [0 if k == "C0" else 1]))) for k in ("C0", "C1"))
            return ink(f, space[2], [x + n[0] ** f.get(how.get("N"), 1) * (y - x) for x, y in zip(a, z)], deep + 1)
        if f.get(space[1]) in ("Black", "All"):
            return line([1 - n[0]], b"g")
    return None


class Page:
    def __init__(self, f, page, up, keep=False):
        """keep: also how every letter and line is drawn, so that paged.py can change the page."""
        self.keep, self.shows, self.raw, self.shapes, self.grids, self.streams, self.spare = keep, [], [], [], [], {}, []
        self.open = 0  # states that the page leaves open
        self.f, self.letters, self.lines, self.pictures, self.fonts, self.steps = f, [], [], 0, {}, 0
        box = [f.get(x) for x in f.get(up.get("CropBox"), None) or f.get(up.get("MediaBox"), None) or []]
        if len(box) != 4 or not all(isinstance(x, (int, float)) for x in box):
            box = [0, 0, 612, 792]
        x0, y0, x1, y1 = min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])
        turn = f.get(up.get("Rotate"), 0)
        turn = int(turn) % 360 if isinstance(turn, (int, float)) else 0
        start = {90: (0, -1, 1, 0, -y0, x1), 180: (-1, 0, 0, -1, x1, y1), 270: (0, 1, -1, 0, y1, -x0)}.get(turn, (1, 0, 0, 1, -x0, -y0))
        self.wide, self.high = (y1 - y0, x1 - x0) if turn in (90, 270) else (x1 - x0, y1 - y0)
        c = f.get(page.get("Contents"))
        data = b"\n".join(f.unpack(s) for s in map(f.get, c if isinstance(c, list) else [c]) if isinstance(s, Stream))
        self.cut = any(getattr(f.get(s), "cut", False) for s in (c if isinstance(c, list) else [c]))
        self.base = start
        self.draw(data, f.get(up.get("Resources"), {}), start, 0)
        self.straighten()

    def draw(self, b, res, base, deep, key=None):
        f, stack, args, i = self.f, [], [], 0
        g = dict(m=base, font=None, size=1.0, tc=0.0, tw=0.0, th=1.0, tl=0.0, rise=0.0, mode=0, ink=b"0 g", space="DeviceGray")
        tm = lm = (1, 0, 0, 1, 0, 0)
        path, at, spans, here, past, begun, clip = [], (0, 0), [], None, 0, 0, False
        if self.keep:
            self.streams.setdefault(key, []).append(b)
        part = lambda k: f.get(res.get(k), {}) if isinstance(res, dict) else {}
        point = lambda x, y: (x * g["m"][0] + y * g["m"][2] + g["m"][4], x * g["m"][1] + y * g["m"][3] + g["m"][5])

        def show(s):
            nonlocal tm
            font = g["font"]
            if not font or not isinstance(s, bytes):
                return
            for code in font.codes(s):
                w = font.width.get(code, font.other)
                w = (w if isinstance(w, (int, float)) else font.other) * font.scale * g["size"]
                m = times((1, 0, 0, 1, 0, g["rise"]), times(tm, g["m"]))
                self.letter(font.text(code), m, w * g["th"], g["size"], font.bold, g["mode"] == 3)
                if self.keep:
                    one = Glyph(len(self.shows), font, g["ref"], bytes([code]) if font.size == 1 else code.to_bytes(2, "big"), g["size"], times((g["th"], 0, 0, 1, 0, 0), m), g["ink"], g["mode"])
                    last = self.letters[-1] if self.letters else None
                    if self.fresh or last and last.drawn and last.drawn[-1].font is font and len(last.drawn) < 5 and abs(last.y - m[5]) < last.size and abs(last.end - m[4]) < last.size:
                        last.drawn += (one,)  # a sign without a letter of its own belongs to the one before it
                    elif code != 32 and not font.text(code):  # one of another font that no one can name
                        self.letter("\ufffd", m, w * g["th"], g["size"], font.bold, g["mode"] == 3)
                        if self.fresh:
                            self.letters[-1].drawn = (one,)
                    self.fresh = False
                go = (w + g["tc"] + (g["tw"] if code == 32 and font.size == 1 else 0)) * g["th"]
                tm = (tm[0], tm[1], tm[2], tm[3], tm[4] + go * tm[0], tm[5] + go * tm[1])
                if here:
                    here[0] += go

        def shape():
            """What was just painted: where it stands, and the bytes that draw it."""
            if self.keep and path and len(self.shapes) < 20000:
                xs, ys = [x for l in path for x in l[::2]], [y for l in path for y in l[1::2]]
                self.shapes.append((min(xs), min(ys), max(xs), max(ys), key, begun, i, clip))
        while True:
            past = i if not args else past
            try:
                x, i = value(b, i)
            except EOFError:
                break
            except (ValueError, binascii.Error):
                i += 1
                continue
            if not deep:
                self.open = len(stack)
            if not isinstance(x, Op):
                args.append(x)
                if len(args) > 200:
                    del args[:100]
                continue
            a, args, self.steps = args, [], self.steps + 1
            here = [0.0] if self.keep else None
            if self.steps > 3_000_000:
                self.cut = True
                return
            try:
                if x == "q":
                    stack.append(dict(g))
                elif x == "Q":
                    if not stack and self.keep and not deep:
                        self.spare.append((past, i))  # it closes what was never opened
                    g = stack.pop() if stack else g
                elif x == "cm":
                    g["m"] = times(a[-6:], g["m"])
                elif x == "BT":
                    tm = lm = (1, 0, 0, 1, 0, 0)
                elif x == "Tf":
                    name = (id(res), a[0])
                    if name not in self.fonts:
                        d = part("Font").get(a[0])
                        k = ("font", int(d)) if isinstance(d, Ref) else None
                        got = f.kept.get(k) if k else None
                        if got is None and isinstance(f.get(d), dict):
                            got = Font(f, f.get(d))
                            if k:
                                f.kept[k] = got
                        self.fonts[name] = got
                    g["font"], g["size"], g["ref"] = self.fonts[name], a[1], part("Font").get(a[0])
                elif x in ("Td", "TD"):
                    if x == "TD":
                        g["tl"] = -a[1]
                    tm = lm = times((1, 0, 0, 1, a[0], a[1]), lm)
                elif x == "Tm":
                    tm = lm = tuple(a[-6:]) if len(a) >= 6 else tm
                elif x == "T*":
                    tm = lm = times((1, 0, 0, 1, 0, -g["tl"]), lm)
                elif x == "Tj":
                    show(a[0])
                elif x == "TJ":
                    for s in a[0]:
                        if isinstance(s, bytes):
                            show(s)
                        else:
                            go = -s / 1000 * g["size"] * g["th"]
                            tm = (tm[0], tm[1], tm[2], tm[3], tm[4] + go * tm[0], tm[5] + go * tm[1])
                            if here:
                                here[0] += go
                elif x in ("'", '"'):
                    if x == '"':
                        g["tw"], g["tc"] = a[0], a[1]
                    tm = lm = times((1, 0, 0, 1, 0, -g["tl"]), lm)
                    show(a[-1])
                elif x in ("Tc", "Tw", "TL", "Ts", "Tr"):
                    g[{"Tc": "tc", "Tw": "tw", "TL": "tl", "Ts": "rise", "Tr": "mode"}[x]] = a[0]
                elif x == "Tz":
                    g["th"] = a[0] / 100
                elif x == "gs":
                    d = f.get(part("ExtGState").get(a[0]), {})
                    if isinstance(f.get(d.get("Font")), list):
                        r, s = f.get(d["Font"])
                        g["font"], g["size"], g["ref"] = Font(f, f.get(r)), s, d["Font"][0]
                elif x in ("g", "rg", "k"):
                    g["ink"] = ink(f, "DeviceGray", a[-{"g": 1, "rg": 3, "k": 4}[x]:])
                elif x == "cs":
                    d = part("ColorSpace").get(a[0], a[0])
                    g["space"], g["ink"] = d, b"0 g"
                elif x in ("sc", "scn"):
                    g["ink"] = ink(f, g["space"], a)
                elif x == "sh":
                    self.shapes.append((0, 0, 0, 0, key, past, i, True))
                elif x == "BDC" or x == "BMC":
                    p = a[-1] if x == "BDC" and a else {}
                    p = f.get(part("Properties").get(p), {}) if isinstance(p, Name) else p
                    t = f.get(p.get("ActualText")) if isinstance(p, dict) else None
                    if isinstance(t, bytes):
                        t = t[2:].decode("utf-16-be", "replace") if t[:2] == b"\xfe\xff" else t.decode("utf-8", "replace") if t[:3] == b"\xef\xbb\xbf" else t.decode("latin-1")
                    spans.append((len(self.letters), t if isinstance(t, str) else None))
                elif x == "EMC" and spans:
                    n, t = spans.pop()
                    self.said(n, t)
                elif x == "Do":
                    o = f.get(part("XObject").get(a[0]))
                    if isinstance(o, Stream) and o.info.get("Subtype") == "Form" and deep < 8:
                        m = [f.get(v) for v in f.get(o.info.get("Matrix"), [1, 0, 0, 1, 0, 0])]
                        d = part("XObject").get(a[0])
                        self.draw(f.unpack(o), f.get(o.info.get("Resources"), None) or res, times(m, g["m"]), deep + 1, int(d) if isinstance(d, Ref) else -1)
                    elif isinstance(o, Stream):
                        m = g["m"]
                        w, h = abs(m[0]) + abs(m[2]), abs(m[1]) + abs(m[3])
                        self.pictures = max(self.pictures, w * h / (self.wide * self.high or 1))
                        if self.keep:
                            some = [point(*p) for p in ((0, 0), (1, 0), (0, 1), (1, 1))]
                            self.shapes.append((min(p[0] for p in some), min(p[1] for p in some), max(p[0] for p in some), max(p[1] for p in some), key, past, i, True))
                elif x == "BI":  # a picture inside the page
                    m = re.compile(rb"[\s]EI(?=[\s]|$)").search(b, i)
                    i = m.end() if m else len(b)
                elif x == "m":
                    begun = begun if path else past
                    at = point(*a[-2:])
                elif x == "l":
                    to = point(*a[-2:])
                    path.append((*at, *to))
                    at = to
                elif x in ("c", "v", "y"):
                    to = point(*a[-2:])
                    if self.keep:
                        clip = True  # a curve: no underline
                        path.append((*at, *to))
                    at = to
                elif x in ("W", "W*"):
                    clip = True
                elif x == "re":
                    begun = begun if path else past
                    (x0, y0), (x1, y1) = point(a[0], a[1]), point(a[0] + a[2], a[1] + a[3])
                    path += [(x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)]
                elif x in ("S", "s", "f", "F", "f*", "B", "B*", "b", "b*"):
                    shape()
                    self.lines += [l for l in path[:20000 - len(self.lines)] if not (self.keep and clip)]
                    path, clip = [], False
                elif x == "n":
                    path, clip = [], False
                if here and x in ("Tj", "TJ", "'", '"'):
                    self.shows.append((key, past, i, str(x), here[0] / (g["size"] * g["th"] or 1), a))
            except (IndexError, TypeError, KeyError, AttributeError, ValueError, OverflowError):
                continue  # one odd step: the rest of the page still counts

    fresh = False  # a letter was just added

    def letter(self, t, m, w, size, bold, ghost):
        high = math.hypot(m[2], m[3]) * abs(size)
        if not t or high < 0.5:
            return
        turn = round(math.degrees(math.atan2(m[1], m[0])) / 90) * 90 % 360 if abs((math.degrees(math.atan2(m[1], m[0])) + 45) % 90 - 45) < 8 else -1
        self.letters.append(Letter(m[4], m[4] + w * m[0], m[5], high, t, bold, turn, ghost) if turn != 90 and turn != 270 else Letter(m[4], m[5] + w * m[1], m[5], high, t, bold, turn, ghost))
        self.fresh = True

    def said(self, n, t):
        """The maker of the file wrote down what these letters say."""
        if t is None or len(self.letters) <= n:
            return
        got = self.letters[n:]
        one = got[0]
        if max(l.y for l in got) - min(l.y for l in got) > one.size:
            return  # it covers more than one line: the letters themselves are clearer
        one.y = statistics.median(l.y for l in got)
        one.drawn = sum((l.drawn for l in got), ())
        one.text, one.end = t.replace("\xad", "").translate(MOVED), max(l.end for l in got)
        self.letters[n:] = [one] if one.text else []

    def straighten(self):
        """Turns a page whose text runs sideways, and leaves out text at a slant, such as a watermark."""
        n = Counter(l.turn for l in self.letters)
        self.slanted = n.get(-1, 0)
        most = max((t for t in n if t >= 0), key=n.get, default=0)
        self.turned = {90: (0, -1, 1, 0, 0, 0), 180: (-1, 0, 0, -1, 0, 0), 270: (0, 1, -1, 0, 0, 0)}.get(most, (1, 0, 0, 1, 0, 0))
        if self.keep:
            self.raw = [(l, l.x, l.y) for l in self.letters]
        out = []
        for l in self.letters:
            if l.turn != most:
                continue
            if most == 90:
                l.x, l.end, l.y = l.y, l.end, -l.x
            elif most == 270:
                l.x, l.end, l.y = -l.y, -l.end, l.x
            elif most == 180:
                l.x, l.end, l.y = -l.x, -l.end, -l.y
            out.append(l)
        if most == 90:
            self.lines = [(b, -a, d, -c) for a, b, c, d in self.lines]
        elif most == 270:
            self.lines = [(-b, a, -d, c) for a, b, c, d in self.lines]
        elif most == 180:
            self.lines = [(-a, -b, -c, -d) for a, b, c, d in self.lines]
        self.letters = joined_marks(out)


def joined_marks(letters):
    """Letters with their marks on them, each written once: some makers draw a letter twice to make it bold."""
    out, seen, loose = [], {}, []
    for l in letters:
        p = out[-1] if out else None
        if l.text == "\ufffd" and p and len(p.text) > 1 and p.text[-1] in MARKS and l.x < p.end + 0.1 * l.size and abs(l.y - p.y) < p.size:
            p.drawn += l.drawn
            continue  # the letter before it already says this mark
        if len(l.text) == 1 and l.text in MARKS:
            if p and abs(l.y - p.y) < p.size and p.x - 0.1 * p.size < l.x < p.end + 0.6 * p.size and not p.text.isspace():
                if l.text not in p.text[1:]:
                    p.text += l.text
                p.drawn += l.drawn
            else:
                loose.append(l)
            continue
        key = l.text[:1], round(l.y / (l.size * 0.25)), round(l.x / (l.size * 0.15))
        if l.text.strip() and any((key[0], key[1], key[2] + d) in seen for d in (-1, 0, 1)) and abs(seen_at(seen, key) - l.x) < l.size * 0.12:
            continue
        seen[key] = l.x
        out.append(l)
    for l in loose:  # drawn apart from its letter: goes to the one it stands over
        near = [p for p in out if abs(p.y - l.y) < p.size and p.x - 0.2 * p.size <= l.x <= p.end + 0.5 * p.size and p.text.strip()]
        if near:
            p = min(near, key=lambda p: abs(p.end - l.x))
            if l.text not in p.text:
                p.text += l.text
            p.drawn += l.drawn
    return out


def seen_at(seen, key):
    return next(seen[key[0], key[1], key[2] + d] for d in (0, -1, 1) if (key[0], key[1], key[2] + d) in seen)


def tidy(t):
    """Thai letters in the one order they are typed in."""
    t = re.sub("([่้๊๋]?)ํ([่้๊๋]?)\\s?า", lambda m: (m[1] or m[2]) + "ำ", t)
    t = re.sub("([่้๊๋์])([ัิีึืฺุู็])", r"\2\1", t)
    t = re.sub(f"([{MARKS}])\\1+", r"\1", t)
    t = re.sub(f"\\s+(?=[{MARKS}])", "", t)
    return re.sub("เเ", "แ", t).replace("ํ", "")


# ---------------------------------------------------------------- lines and tables

class Bit:
    """Letters that stand together on one line."""
    def __init__(self, letters):
        self.x, self.end, self.y = min(l.x for l in letters), max(l.end for l in letters), statistics.median(l.y for l in letters)
        self.size = statistics.median(l.size for l in letters)
        self.bold = sum(l.bold for l in letters if l.text.strip()) * 2 > sum(1 for l in letters if l.text.strip())
        gaps = [b.x - a.end for a, b in zip(letters, letters[1:]) if a.text.strip() and b.text.strip()]
        usual = max(0, statistics.median(gaps)) if len(gaps) > 5 else 0  # spread letters are not words apart
        out = letters[0].text
        for a, b in zip(letters, letters[1:]):
            if b.x - a.end > max(0.17 * self.size, 2.5 * usual) and out[-1:].strip() and b.text.strip():
                out += " "
            out += b.text
        self.text = re.sub(r"\s+", " ", tidy(out)).strip()
        self.tail = not letters[-1].text.strip()  # a space before the line broke


def rows_of(letters):
    """Letters by line, top first; each line from left to right."""
    rows = []
    for l in sorted(letters, key=lambda l: -l.y):
        r = next((r for r in rows[-3:] if abs(r[0] - l.y) < 0.32 * min(l.size, r[1])), None)
        if r:
            r[2].append(l)
        else:
            rows.append([l.y, l.size, [l]])
    for r in rows:
        r[2].sort(key=lambda l: l.x)
    # small raised or lowered letters belong to the line they stand in
    return rows


def bits_of(letters, wide=0.75, rows=None, make=Bit):
    """[[Bit, ...] of one line]: a wide gap ends a bit."""
    out = []
    for _, _, row in rows or rows_of(letters):
        group, all_ = [row[0]], []
        for l in row[1:]:
            solid = next((g for g in reversed(group) if g.text.strip()), group[-1])
            blank = sum(g.end - g.x for g in group[group.index(solid) + 1:])
            gap = l.x - solid.end
            if l.text.strip() and gap > max(wide * l.size, 0) and gap - blank > 0.45 * l.size or gap > 3 * l.size and l.text.strip():
                all_.append(group)
                group = [l]
            else:
                group.append(l)
        all_.append(group)
        got = [make(g) for g in all_ if any(l.text.strip() for l in g)]
        if got:
            out.append(got)
    return out


def near_values(v, tol=2.5):
    out = []
    for x in sorted(v):
        if out and x - out[-1][-1] <= tol:
            out[-1].append(x)
        else:
            out.append([x])
    return [sum(g) / len(g) for g in out]


def ruled(page):
    """Tables drawn with lines: [(left, foot, right, top, rows of cell texts)] and the letters outside them."""
    across, down = [], []
    for a, b, c, d in page.lines:
        if abs(b - d) < 1 and abs(a - c) > 4:
            across.append((min(a, c), max(a, c), (b + d) / 2))
        elif abs(a - c) < 1 and abs(b - d) > 4:
            down.append((min(b, d), max(b, d), (a + c) / 2))
    across, down = list(dict.fromkeys(tuple(round(x, 1) for x in l) for l in across))[:6000], list(dict.fromkeys(tuple(round(x, 1) for x in l) for l in down))[:6000]
    if len(across) < 2 or len(down) < 3:
        return [], page.letters
    # lines that touch make one table
    up = list(range(len(across) + len(down)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for i, (a, b, y) in enumerate(across):
        for j, (c, d, x) in enumerate(down):
            if a - 3 <= x <= b + 3 and c - 3 <= y <= d + 3:
                up[root(i)] = root(len(across) + j)
    groups = {}
    for i in range(len(up)):
        groups.setdefault(root(i), []).append(i)
    out, letters = [], page.letters
    for g in groups.values():
        h, v = [across[i] for i in g if i < len(across)], [down[i - len(across)] for i in g if i >= len(across)]
        xs, ys = near_values(x for _, _, x in v), near_values((y for _, _, y in h))[::-1]
        if len(xs) < 3 or len(ys) < 2 or len(ys) == 2 and len(xs) < 4 or len(xs) > 60:  # one row of three cells or more may be the end of a table from the page before
            continue
        inside = [l for l in letters if xs[0] - 1 < (l.x + l.end) / 2 < xs[-1] + 1 and ys[-1] - 1 < l.y + 0.25 * l.size < ys[0] + 1]
        if not inside:
            continue
        n, m = len(ys) - 1, len(xs) - 1
        wall = lambda r, c: any(abs(x - xs[c]) < 3 and lo - 1 <= (ys[r] + ys[r + 1]) / 2 <= hi + 1 for lo, hi, x in v)  # left of column c
        floor = lambda r, c: any(abs(y - ys[r]) < 3 and lo - 1 <= (xs[c] + xs[c + 1]) / 2 <= hi + 1 for lo, hi, y in h)  # above row r
        home = {}
        for r in range(n):
            for c in range(m):
                if c and not wall(r, c):
                    home[r, c] = home[r, c - 1]
                elif r and not floor(r, c):
                    home[r, c] = home[r - 1, c]
                else:
                    home[r, c] = (r, c)
        held = {}
        for l in inside:
            r = next((k for k in range(n) if l.y + 0.25 * l.size >= ys[k + 1]), n - 1)
            c = next((k for k in range(m) if (l.x + l.end) / 2 < xs[k + 1]), m - 1)
            held.setdefault(home[r, c], []).append(l)
        text = {k: joined([b for row in bits_of(ls) for b in row]) for k, ls in held.items()}
        rows = [[text.get(home[r, c], "") if home[r, c][1] == c else "" for c in range(m)] for r in range(n)]
        rows = [r for r in rows if any(r)]
        full = [c for c in range(m) if any(r[c] for r in rows)]
        rows = [[r[c] for c in full] for r in rows]
        if len(full) < 2 or len(rows) < 2 and len(full) < 3:
            continue
        out.append((xs[0], ys[-1], xs[-1], ys[0], rows))
        if page.keep:
            page.grids.append((home, held, xs, ys))
        gone = set(map(id, inside))
        letters = [l for l in letters if id(l) not in gone]
    return out, letters


def joined(bits):
    """Lines of one cell or paragraph put together: Thai has no space between words, so a new line is no space there."""
    out = bits[0].text
    for a, b in zip(bits, bits[1:]):
        thai = re.search(r"[\u0E00-\u0E7F]$", out) and re.match(r"[\u0E00-\u0E7F]", b.text)
        out += ("" if thai and not a.tail and b.y < a.y - 1 else " ") + b.text
    return out


LIST = re.compile(r"(?:[(\[]?(?:\d{1,3}|[๐-๙]{1,3}|[ก-ฮa-zA-Z])[.)\]]|\d+(?:\.\d+)+\.?|[๐-๙]+(?:\.[๐-๙]+)+\.?|[-–•●○▪◦*·➢✓]|ข้อ\s*[\d๐-๙]+\.?)$")


def spaced(lines):
    """Tables set out with white space alone, among lines of bits: [("table", rows, top, foot, x) or ("line", bits)]."""
    out, i = [], 0
    while i < len(lines):
        j = i
        while j < len(lines) and (len(lines[j]) > 1 and not (len(lines[j]) == 2 and LIST.match(lines[j][0].text)) or j > i and len(lines[j]) == 1 and j + 1 < len(lines) and len(lines[j + 1]) > 1 and lines[j][0].x > lines[i][0].x + 5):
            j += 1
        block = lines[i:j]
        rows = columns(block) if j - i >= 3 else None
        if rows:
            out.append(("table", rows, block[0][0].y + block[0][0].size, block[-1][0].y, min(b.x for r in block for b in r), block))
            i = j
        else:
            out.append(("line", lines[i]))
            i += 1
    return out


def writing(bits):
    """Is this a column of running text: long lines, most of them filling the column?"""
    wide = max(b.end - b.x for b in bits)
    return sum(len(b.text) for b in bits) > 22 * len(bits) and sum(b.end - b.x > 0.8 * wide for b in bits) >= 0.5 * len(bits)


def columns(block):
    """The block as rows of cells when its bits stand in columns, else None."""
    spans = sorted((b.x, b.end) for r in block for b in r)
    cols = []
    for a, z in spans:
        if cols and a <= cols[-1][1] + 2:
            cols[-1][1] = max(cols[-1][1], z)
        else:
            cols.append([a, z])
    if len(cols) < 2 or len(cols) == 2 and all(writing([b for r in block for b in r if a <= b.x + 0.1 and b.end <= z + 0.1]) for a, z in cols):
        return None
    rows = []
    for r in block:
        cells = [""] * len(cols)
        for b in r:
            k = next(k for k, (a, z) in enumerate(cols) if a <= b.x + 0.1 and b.end <= z + 0.1)
            cells[k] = (cells[k] + " " + b.text).strip()
        if rows and not cells[0] and sum(map(bool, cells)) < len(cols) / 2 + 0.5 and not any(re.search(r"\d", c) for c in cells):
            rows[-1] = [(a + " " + c).strip() for a, c in zip(rows[-1], cells)]  # the rest of a long cell
        else:
            rows.append(cells)
    long = sum(len(c) > 45 for r in rows for c in r)
    if len(rows) < 3 or long > len(rows) * 0.6 or sum(sum(map(bool, r)) > 1 for r in rows) < len(rows) * 0.7:
        return None
    return rows


def gutter(lines, wide):
    """Where the page is set in two columns of writing: the x between them, or None."""
    best = Counter()
    for r in lines:
        for a, b in zip(r, r[1:]):
            if b.x - a.end > 8 and 0.3 * wide < (a.end + b.x) / 2 < 0.7 * wide and len(a.text) > 12 and len(b.text) > 12:
                for x in range(int(a.end) + 2, int(b.x) - 1, 3):
                    best[x // 3 * 3] += 1
    if not best:
        return None
    x, n = best.most_common(1)[0]
    ok = [k for k, c in best.items() if c == n]
    x = sorted(ok)[len(ok) // 2]
    left, right = [b for r in lines for b in r if b.end <= x + 1], [b for r in lines for b in r if b.x >= x - 1]
    return x if n >= 5 and n > len(lines) * 0.25 and left and right and writing(left) and writing(right) else None


def in_order(lines, x):
    """Lines of a page in two columns: the left column first, between lines that run across both."""
    out, left, right = [], [], []
    for r in lines:
        if any(b.x < x - 1 and b.end > x + 1 for b in r):
            out += left + right + [r]
            left, right = [], []
        else:
            a, b = [k for k in r if k.end <= x + 1], [k for k in r if k.x >= x - 1]
            left, right = left + ([a] if a else []), right + ([b] if b else [])
    return out + left + right


class Read:
    """One page as blocks from top to bottom: ("line", bits) and ("table", rows, top, foot, x)."""
    def __init__(self, page):
        self.pictures, self.high, self.wide = page.pictures, page.high, page.wide
        text = [l for l in page.letters if l.text.strip()]
        self.count, self.unread = len(text), sum("\ufffd" in l.text or "\ue000" <= l.text[0] <= "\uf8ff" for l in text)
        self.ghost, self.cut = sum(l.ghost for l in text), page.cut
        found, rest = ruled(page)
        lines = bits_of(rest)
        x = gutter(lines, page.wide)
        if x:
            out = [("line", r) for r in in_order(lines, x)]
        else:
            out = spaced(lines)
        for a, foot, b, top, rows in sorted(found, key=lambda t: -t[3]):
            k = next((k for k, o in enumerate(out) if (o[1][0].y if o[0] == "line" else o[2]) < top), len(out))
            out.insert(k, ("table", rows, top, foot, a))
        self.blocks = out


def pages(path):
    """Every page of the file as a Read."""
    with open(path, "rb") as fh:
        data = fh.read()
    name = os.path.basename(path)
    if b"%PDF" not in data[:1024]:
        raise ValueError(f"{name} is not a PDF or is damaged. Tell the user to open it and save it as PDF again")
    f = File(data)
    if "Encrypt" in f.trailer:
        raise ValueError(f"{name} is locked (encrypted), so its text can't be read here. Tell the user: open it, print it to a new PDF or save it without protection if they may, and ask again")
    found = f.pages()
    if not found:
        raise ValueError(f"{name} has no pages that can be read; it may be damaged. Tell the user to open it and save it as PDF again")
    return [Read(Page(f, *p)) for p in found]
