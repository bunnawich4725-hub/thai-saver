# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Reads a Word file (.docx) with the standard library only: headings, paragraphs with their automatic numbers, and tables."""
import os, re, zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

PAGES = re.compile(r"\s*(?:PAGE|NUMPAGES|SECTIONPAGES)\b", re.I)
THAI_LETTERS = "กขคงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬอฮ"


def tag(e):
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def attr(e, name, other=None):
    return next((v for k, v in e.attrib.items() if k.rsplit("}", 1)[-1] == name), other) if e is not None else other


def kid(e, *names):
    for n in names:
        e = next((k for k in e if tag(k) == n), None) if e is not None else None
    return e


def on(e):
    return e is not None and attr(e, "val", "1") not in ("0", "false", "off", "none")


def roman(n):
    out = ""
    for v, r in zip((1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1), "M CM D CD C XC L XL X IX V IV I".split()):
        out, n = out + r * (n // v), n % v
    return out


def counted(n, kind):
    """The number n as Word writes it in this kind of list."""
    if kind in ("lowerLetter", "upperLetter"):
        t = chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1)
        return t if kind == "lowerLetter" else t.upper()
    if kind in ("lowerRoman", "upperRoman"):
        return roman(n).lower() if kind == "lowerRoman" else roman(n)
    if kind == "thaiLetters":
        return THAI_LETTERS[(n - 1) % len(THAI_LETTERS)]
    if kind == "thaiNumbers":
        return "".join(chr(0xE50 + int(c)) for c in str(n))
    return f"{n:02d}" if kind == "decimalZero" else "" if kind == "none" else str(n)


class Styles:
    def __init__(self, root):
        self.at = {attr(s, "styleId"): s for s in root if tag(s) == "style"} if root is not None else {}
        self.plain = next((k for k, s in self.at.items() if attr(s, "type") == "paragraph" and attr(s, "default") in ("1", "true")), None)

    def chain(self, name):
        seen = []
        while name in self.at and name not in seen:
            seen.append(name)
            name = attr(kid(self.at[name], "basedOn"), "val")
        return [self.at[n] for n in seen]

    def level(self, name):
        """1 to 9 for a heading, 0 for the title, None for writing."""
        for s in self.chain(name):
            said = (attr(kid(s, "name"), "val") or "").lower()
            if re.fullmatch(r"title|ชื่อเรื่อง", said):
                return 0
            m = re.fullmatch(r"(?:heading|หัวเรื่อง)\s*(\d)", said)
            if m:
                return int(m[1])
            x = attr(kid(s, "pPr", "outlineLvl"), "val")
            if x and x.isdigit():
                return int(x) + 1 if int(x) < 9 else None
        return None

    def first(self, name, *path):
        return next((x for s in self.chain(name) for x in [kid(s, *path)] if x is not None), None)


class Numbers:
    """The numbers Word shows in front of paragraphs; they are not written in the text."""
    def __init__(self, root):
        self.kinds, self.lists, self.start, self.now = {}, {}, {}, defaultdict(dict)
        for e in root if root is not None else ():
            if tag(e) == "abstractNum":
                self.kinds[attr(e, "abstractNumId")] = {attr(l, "ilvl"): l for l in e if tag(l) == "lvl"}
            elif tag(e) == "num":
                n = attr(e, "numId")
                self.lists[n] = attr(kid(e, "abstractNumId"), "val")
                for o in e:
                    if tag(o) == "lvlOverride":
                        x = attr(kid(o, "startOverride"), "val")
                        if x:
                            self.start[n, attr(o, "ilvl")] = int(x)

    def next(self, num, level):
        kind = self.lists.get(num)
        levels = self.kinds.get(kind, {})
        l = levels.get(level)
        if l is None:
            return ""
        first = lambda k: self.start.get((num, k)) or int(attr(kid(levels.get(k), "start"), "val", "1") or 1) if levels.get(k) is not None else 1
        now = self.now[num if any((num, k) in self.start for k in levels) else ("shared", kind)]
        now[level] = now[level] + 1 if level in now else first(level)
        for k in list(now):
            if int(k) > int(level):
                del now[k]
        how = attr(kid(l, "numFmt"), "val", "decimal")
        if how == "bullet":
            return "•"
        legal = kid(l, "isLgl") is not None

        def one(m):
            k = str(int(m[1]) - 1)
            v = now.setdefault(k, first(k))
            return counted(v, "decimal" if legal else attr(kid(levels.get(k), "numFmt"), "val", "decimal"))
        return re.sub(r"%(\d)", one, attr(kid(l, "lvlText"), "val", "") or "")


PAGE = "\ue000"  # stands for a page number while the head and foot of the pages are read


def unpaged(line):
    """A line at the edge of the page without its page number: หน้า 3 จาก 9, 3/9 or - 3 -."""
    n = rf"(?:{PAGE}|[\d๐-๙]+)"
    if re.fullmatch(rf"\W*(?:(?:หน้า|page|p\.?)\s*(?:ที่)?\s*)?[-–—\s(\[]*{n}(?:\s*(?:/|จาก|ของ|of)\s*(?:ทั้งหมด\s*)?{n})?(?:\s*หน้า)?\W*", line, re.I):
        return ""
    line = re.sub(rf"(?:(?:หน้า|page)\s*(?:ที่)?\s*)?{PAGE}(?:\s*(?:/|จาก|ของ|of)\s*(?:ทั้งหมด\s*)?{n})?(?:\s*หน้า)?", "", line, flags=re.I)
    return re.sub(r"\s{2,}", "  ", line).strip(" |-–—\t")


class Reader:
    def __init__(self, z):
        parts = {n.lower(): n for n in z.namelist()}
        xml = lambda n: ET.fromstring(z.read(parts[n])) if n in parts else None
        main = next((parts[n] for n in ("word/document.xml", "word/document2.xml") if n in parts), None)
        rels = xml("_rels/.rels")
        for r in rels if rels is not None else ():
            if (attr(r, "Type") or "").endswith("/officeDocument"):
                main = parts.get((attr(r, "Target") or "").lstrip("/").lower(), main)
        if not main:
            raise KeyError("word/document.xml")
        self.styles, self.numbers = Styles(xml("word/styles.xml")), Numbers(xml("word/numbering.xml"))
        self.foot, self.fields = {}, None
        for n in "footnote", "endnote":
            for e in xml(f"word/{n}s.xml") or ():
                if attr(e, "type") is None:
                    self.foot[n, attr(e, "id")] = " ".join(filter(None, (self.text(p)[0].strip() for p in e.iter() if tag(p) == "p")))
        self.changed, self.out, self.notes, self.pictures = 0, [], [], 0
        self.edges, self.unshown = [], []
        body = kid(ET.fromstring(z.read(main)), "body")
        self.walk(body)
        folder, _, name = main.rpartition("/")
        self.margins(body, xml, folder.lower() + "/", xml(f"{folder}/_rels/{name}.rels".lower()))

    def margins(self, body, xml, folder, rels):
        """The writing at the head and the foot of the pages, each text once: self.edges, and self.unshown for what no page shows."""
        at = {attr(r, "Id"): (attr(r, "Target") or "") for r in rels if attr(r, "TargetMode") != "External"} if rels is not None else {}
        evens = on(kid(xml(folder + "settings.xml"), "evenAndOddHeaders"))
        keep, seen = (self.out, self.pictures), {}
        for sect in [e for e in body.iter() if tag(e) == "sectPr"] if body is not None else ():
            for ref in sect:
                if tag(ref) not in ("headerReference", "footerReference"):
                    continue
                target = at.get(attr(ref, "id"), "").lower()
                root = xml(target.lstrip("/") if target.startswith("/") else folder + target)
                if root is None:
                    continue
                when, side = attr(ref, "type", "default"), "หัวกระดาษ" if tag(ref) == "headerReference" else "ท้ายกระดาษ"
                shown = evens if when == "even" else on(kid(sect, "titlePg")) if when == "first" else True
                self.out, self.fields = [], []
                self.walk(root)
                for kind, _, x in self.out:
                    for line in ([" | ".join(dict.fromkeys(filter(None, r))) for r in x] if kind == "t" else x.split("\n")):
                        line = line.strip()
                        if re.search(r"[A-Za-z\u0E01-\u0E2E\d\u0E50-\u0E59]", unpaged(line)):
                            seen[side, unpaged(line)] = seen.get((side, unpaged(line)), False) or shown
        self.out, self.pictures = keep
        self.fields = None
        for (side, line), shown in seen.items():
            (self.edges if shown else self.unshown).append((side, line))

    def text(self, p, boxes=None):
        """The words of a paragraph, and whether all of them are bold."""
        out, bold = [], []

        def go(e, hide=False):
            for k in e:
                t = tag(k)
                if self.fields is not None and t in ("fldSimple", "fldChar", "instrText"):  # page numbers are fields: what they showed when the file was saved is not kept
                    if t == "fldSimple":
                        if PAGES.match(attr(k, "instr") or ""):
                            out.append(PAGE)
                        else:
                            go(k)
                    elif t == "instrText":
                        if self.fields:
                            self.fields[-1][0] += k.text or ""
                    elif attr(k, "fldCharType") == "begin":
                        self.fields.append(["", len(out)])
                    elif attr(k, "fldCharType") == "end" and self.fields:
                        how, start = self.fields.pop()
                        if PAGES.match(how):
                            out[start:] = [PAGE]
                    continue
                if t in ("del", "moveFrom"):
                    self.changed = getattr(self, "changed", 0) + 1
                elif t in ("pPr", "rPr", "Fallback", "instrText", "sdtPr"):
                    continue
                elif t == "ins":
                    self.changed = getattr(self, "changed", 0) + 1
                    go(k)
                elif t == "r":
                    pr = kid(k, "rPr")
                    style = attr(kid(pr, "rStyle"), "val")
                    if on(kid(pr, "vanish")):
                        continue
                    n = len(out)
                    go(k)
                    if "".join(out[n:]).strip():
                        b = [x for x in (kid(pr, "b"), kid(pr, "bCs")) if x is not None]
                        bold.append(any(map(on, b)) if b else on(self.styles.first(style, "rPr", "b")))
                elif t == "t":
                    out.append(k.text or "")
                elif t in ("tab", "ptab"):
                    out.append("\t")
                elif t in ("br", "cr"):
                    out.append("\n" if attr(k, "type") in (None, "textWrapping") else "")
                elif t == "noBreakHyphen":
                    out.append("-")
                elif t in ("footnoteReference", "endnoteReference"):
                    note = self.foot.get((t[:-9], attr(k, "id")))
                    if note:
                        out.append(f" (เชิงอรรถ: {note}) ")
                elif t == "txbxContent":
                    if boxes is not None:
                        boxes.append(k)
                elif t in ("blip", "imagedata"):
                    self.pictures = getattr(self, "pictures", 0) + 1
                else:
                    go(k)
        go(p)
        return "".join(out), bool(bold) and all(bold)

    def walk(self, box):
        for e in box if box is not None else ():
            t = tag(e)
            if t == "p":
                self.paragraph(e)
            elif t == "tbl":
                self.table(e)
            elif t in ("sdt", "sdtContent", "customXml", "ins", "smartTag", "moveTo"):
                gallery = kid(e, "sdtPr", "docPartObj", "docPartGallery")
                if attr(gallery, "val") != "Table of Contents":
                    self.walk(e)

    def number(self, pr, style):
        n = kid(pr, "numPr")
        num, level = attr(kid(n, "numId"), "val"), attr(kid(n, "ilvl"), "val")
        if num is None:
            num = attr(self.styles.first(style, "pPr", "numPr", "numId"), "val")
        if level is None:
            level = attr(self.styles.first(style, "pPr", "numPr", "ilvl"), "val") or next((k for k, l in self.numbers.kinds.get(self.numbers.lists.get(num), {}).items() if attr(kid(l, "pStyle"), "val") == style), "0")
        return self.numbers.next(num, level) if num and num != "0" else ""

    def paragraph(self, p):
        boxes = []
        pr = kid(p, "pPr")
        style = attr(kid(pr, "pStyle"), "val") or self.styles.plain
        if on(kid(pr, "rPr", "del")) and not self.text(p)[0].strip():
            return
        said = " ".join((attr(kid(s, "name"), "val") or "").lower() for s in self.styles.chain(style)[:1])
        text, bold = self.text(p, boxes)
        text = re.sub(r"[ \xa0]+", " ", text.replace("\u200b", "").replace("\xad", "")).strip()
        if text and not re.match(r"toc \d|table of figures", said):
            mark = self.number(pr, style)
            level = self.styles.level(style)
            own = attr(kid(pr, "outlineLvl"), "val")
            if own and own.isdigit() and int(own) < 9:
                level = int(own) + 1
            text = f"{mark} {text}".strip()
            if level is not None:
                self.out.append(("h", level, text.replace("\n", " ").replace("\t", " ")))
            elif bold and len(text) < 90 and "\n" not in text and mark != "•" and not re.search(r"[.:;]$", text):
                self.out.append(("b", 0, text.replace("\t", " ")))  # bold on a line of its own: a heading made by hand
            else:
                self.out.append(("p", 0, re.sub(r"\s*\t\s*", "  ", text)))
        for b in boxes:
            self.walk(b)

    def cell(self, c):
        """The text of a cell; a table inside it is written out line by line."""
        out = []
        for e in c:
            if tag(e) == "p":
                pr = kid(e, "pPr")
                boxes = []
                t = self.text(e, boxes)[0].strip()
                if t:
                    out.append(f"{self.number(pr, attr(kid(pr, 'pStyle'), 'val') or self.styles.plain)} {t}".strip())
                out += map(self.cell, boxes)  # a text box that stands in the cell
            elif tag(e) == "tbl":
                out += [" / ".join(filter(None, map(self.cell, (x for x in r if tag(x) == "tc")))) for r in e if tag(r) == "tr"]
            elif tag(e) in ("sdt", "sdtContent"):
                out.append(self.cell(e))
        return re.sub(r"\s+", " ", " ".join(filter(None, out)))

    def table(self, t):
        rows, held = [], {}

        def lines(e):
            for r in e:
                if tag(r) == "tr":
                    yield r
                elif tag(r) in ("sdt", "sdtContent", "ins"):
                    yield from lines(r)
        for r in lines(t):
            if kid(r, "trPr", "del") is not None:
                self.changed += 1
                continue
            row = [""] * int(attr(kid(r, "trPr", "gridBefore"), "val", "0"))
            for c in [x for y in r for x in ([y] if tag(y) == "tc" else kid(y, "sdtContent") or () if tag(y) == "sdt" else ()) if tag(x) == "tc"]:
                pr, k = kid(c, "tcPr"), len(row)
                wide = int(attr(kid(pr, "gridSpan"), "val", "1") or 1)
                down = kid(pr, "vMerge")
                if down is not None and attr(down, "val", "continue") != "restart":
                    text = held.get(k, "")
                else:
                    text = self.cell(c)
                    held[k] = text
                row += [text] + [""] * (wide - 1)
            rows.append(row)
        wide = max(map(len, rows), default=0)
        rows = [r + [""] * (wide - len(r)) for r in rows if any(r)]
        if len(rows) == 1 or wide == 1:  # a frame around writing
            self.out += [("p", 0, c) for r in rows for c in r if c]
        elif rows:
            self.out.append(("t", 0, rows))


def blocks(path):
    """The file from top to bottom as ("h", level, text), ("b", 0, text), ("p", 0, text) and ("t", 0, rows); then warnings."""
    name = os.path.basename(path)
    broken = f"{name} is not a readable Word file (locked with a password, damaged, or an old .doc). Tell the user to open it in Word and save it as .docx again"
    try:
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist() if i.filename.lower().endswith(".xml")) > 200_000_000:
                raise ValueError(f"{name} unpacks to more than this skill reads")
            r = Reader(z)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, RuntimeError):
        raise ValueError(broken)
    warn = []
    if r.changed:
        warn.append(f"WARNING: this Word file has {r.changed} tracked changes that nobody accepted yet. The text below takes them as accepted (new words in, deleted words out). Tell the user")
    if r.unshown:
        warn.append("WARNING: writing at the head or foot of the pages is in this file but not shown on any page, so it is not used here: " + "; ".join(f"'{x[:80]}'" for _, x in r.unshown[:5]) + (f" and {len(r.unshown) - 5} more" if len(r.unshown) > 5 else "") + ". Tell the user if the question is about it")
    return r.out + [("e", side, x) for side, x in r.edges], warn, r.pictures
