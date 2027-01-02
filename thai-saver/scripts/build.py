# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A Word or PDF file, a book or subtitles as a Paper: its passages and tables, each with its headings, clause and page."""
import os, re, statistics, zipfile
import xml.etree.ElementTree as ET
from collections import Counter
import markup, office, pdf
import word
from figures import DIGITS, norm
from thai import cut


SUBTITLES = (".srt", ".vtt")
DOCS = (".docx", ".pdf", ".pptx", ".epub") + SUBTITLES
PAGE = "หน้า"
TITLE = re.compile(r"(?:หมวด|บท|บทที่|ส่วนที่|ส่วน|ตอนที่|ภาคผนวก|หัวข้อที่|chapter|section|part|appendix)\s*(?:[\d๐-๙]+|[ก-ฮ](?![ก-๙])|[A-Z]\b)", re.I)
STEPS = re.compile(r"((?![0๐])[\d๐-๙]{1,2}(?:\.(?![0๐])[\d๐-๙]{1,2})*)\.?\s+\S")
CLAUSE = re.compile(r"(?:ข้อ|มาตรา)\s*([\d๐-๙]+(?:[./][\d๐-๙]+)*)(?=[\s.:)]|$)|(?![0๐])[\d๐-๙]{1,2}(?:\.(?![0๐])[\d๐-๙]{1,2}){1,3}(?=\.?\s+[ก-๙A-Za-z(])")
CAPTION = re.compile(r"(?:ตาราง|table)", re.I)
ITEM = re.compile(r"(?:[(\[]?(?:\d{1,3}|[๐-๙]{1,3}|[ก-ฮa-z])[)\]]|[(\[]?(?:\d{1,2}|[๐-๙]{1,2})\.(?=\s)|(?:\d+|[๐-๙]+)(?:\.(?:\d+|[๐-๙]+))+\.?\s|[-–•●○▪◦·➢✓]\s*)")
CONTENTS = re.compile(r"(.+?)\s*(?:\.\s?){4,}\s*[\d๐-๙]+$|(.+?)\s*…{2,}\s*[\d๐-๙]+$")


class Part:
    """A passage or a table: heads (the headings over it), clause (its ข้อ or มาตรา), first and last page."""
    def __init__(self, heads, text="", rows=None, first=None, last=None, clause="", title=""):
        self.heads, self.text, self.rows, self.first, self.last, self.clause, self.title = tuple(heads), text, rows, first, last or first, clause, title
        self.over = {}  # columns under a cell drawn over several: {column: what that cell says}
        self.on = [first] * len(rows) if rows else []  # the page of every row


class Paper(list):
    """What the other commands use as text parts [(place, text)], with the parts, the headings and the warnings."""
    def __init__(self, name, parts, outline, warn, count, printed=0, start="ต้นเอกสาร"):
        self.start = start  # what a passage without page, heading or clause is called
        self.name, self.parts, self.outline, self.warn, self.count, self.printed = name, parts, outline, warn, count, printed
        super().__init__((self.place(p), self.words(p)) for p in parts)

    def pages(self, a, b):
        if not a:
            return ""
        own = f" (เลขที่พิมพ์ {a - self.printed}{f'-{b - self.printed}' if b != a else ''})" if self.printed and a > self.printed else ""
        return f"{PAGE} {a}{f'-{b}' if b != a else ''}{own}"

    def place(self, p):
        heads = [h for h in p.heads if h]
        heads = heads[-2:]
        return " · ".join(filter(None, [self.pages(p.first, p.last), " > ".join(short(h) for h in heads), p.clause if not any(p.clause in h for h in heads) else ""])) or self.start

    def words(self, p):
        if p.rows is None:
            return p.text
        return (p.title + "\n" if p.title else "") + "\n".join("|".join(c.replace("|", "¦") for c in r) for r in p.rows)

    def running(self):
        """All of it as one text, to be translated: every heading once, where it stands, and none of the places that are only said here."""
        out, last, at = [], (), 0  # at: the headings that are written already
        sign = lambda o: ["#" * min(o[0] + 1, 4) + " " + o[1], ""]
        for p in self.parts:
            heads = tuple(h for h in p.heads if h)
            if heads and heads != last:
                k = next((k for k in range(at, len(self.outline)) if self.outline[k][1] == heads[-1]), None)
                if k is None:
                    out += sign((1, heads[-1]))
                else:
                    for o in self.outline[at:k + 1]:  # with those that have no words of their own under them
                        out += sign(o)
                    at = k + 1
            last = heads
            out += [self.words(p), ""]
        for o in self.outline[at:]:
            out += sign(o)
        return "\n".join(out)


def short(s, n=70):
    return s if len(s) <= n else s[:n].rstrip() + "…"


def arabic(s):
    return s.translate(DIGITS)


def deep(text):
    """How deep a numbered heading stands: 1 for หมวด 2, 2 for 2.1."""
    m = STEPS.match(text)
    return len(m[1].split(".")) if m else 1 if TITLE.match(text) else 5


HUGE = 3000  # letters of one paragraph


class Build:
    """Puts headings, paragraphs and tables together into parts."""
    def __init__(self, room=600):
        self.parts, self.stack, self.outline, self.clause, self.open, self.room, self.last = [], [], [], "", None, room, ""

    def head(self, text, level, page):
        self.open, self.clause, self.last = None, "", ""
        while self.stack and self.stack[-1][0] >= level:
            self.stack.pop()
        self.stack.append((level, text))
        self.outline.append((level, text, page))

    def heads(self):
        return [t for _, t in self.stack]

    def para(self, text, page, end=None):
        m = CLAUSE.match(text)
        if m:
            self.clause, self.open = re.sub(r"\s+", " ", m[0]), None
        if len(text) > HUGE:  # one paragraph as long as many pages: in passages, so that the closest can be sent without all the rest
            for x in cut(text, 800):
                self.parts.append(Part(self.heads(), x.strip(), None, page, end or page, self.clause))
            self.open, self.last = None, ""
            return
        p = self.open
        if p and len(p.text) + len(text) <= self.room and p.rows is None:
            p.text += "\n" + text
            p.last = end or page
        else:
            p = self.open = Part(self.heads(), text, None, page, end or page, self.clause)
            self.parts.append(p)
        self.last = text

    def table(self, rows, page, joined=False):
        over = {}
        rows = one_head(rows, over)
        prev = self.parts[-1] if self.parts else None
        if joined and prev is not None and prev.rows and len(prev.rows[0]) == len(rows[0]):
            same = lambda a, b: [norm(c) for c in a] == [norm(c) for c in b]
            more = rows[1:] if same(rows[0], prev.rows[0]) else rows
            few = more and sum(map(bool, more[0]))
            if more and len(more[0]) > 2 and all(prev.rows[-1]) and few < len(more[0]) and (not more[0][0] or few <= len(more[0]) / 2 and not any(re.search(r"\d", c) for c in more[0])):  # the rest of a row cut by the page
                prev.rows[-1] = [a + ("" if re.search(r"[ก-๙]$", a) and re.match(r"[ก-๙]", z) else " " if z else "") + z for a, z in zip(prev.rows[-1], more[0])]
                more = more[1:]
            prev.rows += more
            prev.on += [page] * len(more)
            prev.last = page
            return
        title = ""
        if self.open is not None and self.last and len(self.last) < 160 and (CAPTION.match(self.last) or self.last.endswith(":")):
            title = self.last
            self.open.text = self.open.text[:-len(title)].rstrip("\n") if self.open.text.endswith(title) else self.open.text
            if not self.open.text:
                self.parts.remove(self.open)
        elif self.last and CAPTION.match(self.last):
            title = self.last
        self.parts.append(Part(self.heads(), "", [list(r) for r in rows], page, page, self.clause, title))
        self.parts[-1].over = over
        self.open, self.last = None, ""


def one_head(rows, over=None):
    """A heading of two rows made into one: ไตรมาส 1 over จำนวน and ยอดขาย gives "ไตรมาส 1 จำนวน" and "ไตรมาส 1 ยอดขาย", so that every column says in full what it holds. over gets the wide cell above each such column."""
    if len(rows) < 3 or len(rows[0]) < 3 or not rows[0][0] or "" not in rows[0]:
        return rows
    top, low, wide = [], rows[1], []
    for i, c in enumerate(rows[0]):
        if not c:
            wide.append(i)
        top.append(c or top[-1])
    wide = sorted({*wide, *(i - 1 for i in wide)})  # the columns that stand under a cell drawn over several
    year = lambda c: re.fullmatch(r"(?:พ\.ศ\.|ค\.ศ\.|ปี)?\s*(?:2[45]|19|20)\d\d", arabic(c))
    number = lambda c: re.fullmatch(r"[\d.,%()\s-]*\d[\d.,%()\s-]*", arabic(c)) and not year(c)
    if not all(low[i] and not number(low[i]) for i in wide) or any(low[i] and norm(low[i]) != norm(top[i]) for i in range(len(top)) if i not in wide):
        return rows
    if not any(number(r[i]) for r in rows[2:5] for i in wide) or any(number(c) for c in rows[0]):
        return rows
    if over is not None:
        over.update({i: top[i] for i in wide})
    return [[f"{t} {low[i]}" if i in wide and norm(t) != norm(low[i]) else t for i, t in enumerate(top)]] + rows[2:]


def read(path):
    paper = (from_word if path.lower().endswith(".docx") else from_slides if path.lower().endswith(".pptx") else from_book if path.lower().endswith(".epub") else from_pdf)(path)
    if not paper.parts:
        raise ValueError(f"{os.path.basename(path)} holds no text" + (" but it holds pictures; if they are scans, tell the user that this skill can't read text in pictures yet" if paper.count == -1 else ""))
    return paper


EDGES = "หัวกระดาษ", "ท้ายกระดาษ"


def from_slides(path):
    """PowerPoint: a slide is a page, and its title the heading over what stands on it."""
    name = os.path.basename(path)
    try:
        found = office.slides(path)
    except (zipfile.BadZipFile, KeyError, StopIteration, ET.ParseError, RuntimeError):
        raise ValueError(f"{name} is not a readable PowerPoint file (locked with a password, damaged, or an old .ppt). Tell the user to save it as .pptx or .pdf again")
    b, pictures, hidden = Build(), [], []
    for n, (title, body, notes, dark, some) in enumerate(found, 1):
        b.open, b.last = None, ""
        b.head(title or f"สไลด์ {n}", 1, n)
        for kind, x in body:
            b.table(x, n) if kind == "t" and len(x) > 1 else b.para(x if kind == "p" else " | ".join(x[0]), n)
        if notes:
            b.open = None
            b.para(f"บันทึกผู้พูด: {notes}", n)
        if title and not body and not notes:
            b.para(title, n)
        pictures += [n] * bool(some)
        hidden += [n] * dark
    warn = [f"WARNING: slides {', '.join(map(str, pictures[:20]))} of {len(found)} hold pictures or charts, and what those say is missing here. Tell the user if the question is about it"] if pictures else []
    warn += [f"CHECK: slides {', '.join(map(str, hidden[:20]))} are hidden in the slide show. Say so when the answer comes from one of them"] if hidden else []
    return Paper(name, [p for p in b.parts if p.rows or p.text], b.outline, warn, len(found) if b.parts else -1 if pictures else 0)


def from_text(name, text):
    """Plain writing as a Paper: headings by their #, passages by the empty lines between them; a long one by its lines."""
    b = Build()
    for block in re.split(r"\n\s*\n|\n(?=#+ )", text.replace("\r\n", "\n")):
        block = block.strip()
        m = re.match(r"(#+) +(.+)", block)
        if m:
            b.head(m[2].strip(), len(m[1]), None)
            block = block[m.end():].strip()
        for x in [block] if len(block) <= b.room else block.split("\n"):
            if x.strip():
                b.para(x.strip(), None)
    return Paper(name, [p for p in b.parts if p.text], b.outline, [], 0, start="ต้นเอกสาร" if b.outline else "ในไฟล์")


def from_book(path):
    """An EPUB: its headings and what stands under them. It has no pages of its own."""
    found, warn, pictures = markup.book(path)
    b = Build()
    for kind, level, x in found:
        b.head(x, level, None) if kind == "h" else b.table(x, None) if kind == "t" else b.para(x, None)
    return Paper(os.path.basename(path), [p for p in b.parts if p.rows or p.text], b.outline, warn, 0 if b.parts or not pictures else -1)


def from_subtitles(path, text):
    """What is said in every minute, as one passage."""
    return Paper(os.path.basename(path), [Part([], text, clause=when) for _, when, text in markup.spoken(path, text)], [], [], 0)


def margin_parts(parts, edges):
    """What stands at the head and the foot of the pages, as one passage each after all the others; not what the text says anyway. A file of nothing else gets it only when it holds no pictures of pages."""
    text = norm("|".join([p.text if p.rows is None else p.title + "|".join(map("|".join, p.rows)) for p in parts] + [h for p in parts for h in p.heads]))
    found = [(side, [x for s, x in edges if s == side and norm(x) not in text]) for side in EDGES]
    return [Part([side], "\n".join(some)) for side, some in found if some]


def from_word(path):
    found, warn, pictures = word.blocks(path)
    b, body, edges = Build(), [x for x in found if x[0] in "hb"], []
    named = any(x[0] == "h" and x[1] for x in body)
    for kind, level, x in found:
        if kind == "h":
            b.head(x, level, None)
        elif kind == "b":
            if CAPTION.match(x):
                b.para(x, None)
            else:
                b.head(x, 10 + deep(x), None)
        elif kind == "t":
            b.table(x, None)
        elif kind == "e":
            edges.append((level, x))
        elif not named and TITLE.match(x) and len(x) < 80:
            b.head(x, 10 + deep(x), None)
        else:
            b.para(x, None)
    parts = [p for p in b.parts if p.rows or p.text]
    return Paper(os.path.basename(path), parts + margin_parts(parts, edges), b.outline, warn, -1 if pictures and not b.parts else 0)


class Line:
    def __init__(self, bits, page):
        self.bits, self.page = bits, page
        self.text = " ".join(b.text for b in bits)
        self.x, self.end, self.y = bits[0].x, bits[-1].end, bits[0].y
        self.size, self.bold = max(b.size for b in bits), all(b.bold for b in bits)


def margins(sheets):
    """Lines that stand at the head or foot of the pages: their texts with # for numbers, and how far printed page numbers are from the real ones."""
    seen, numbers = Counter(), Counter()
    edge = lambda s, l: l.y > s.high * 0.88 or l.y < s.high * 0.12
    for i, s in enumerate(sheets):
        lines = [Line(b[1], i + 1) for b in s.blocks if b[0] == "line"]
        for k in {re.sub(r"[\d๐-๙]+", "#", norm(l.text)) for l in lines if edge(s, l)}:
            seen[k] += 1
    said = {k for k, n in seen.items() if n >= 2 and n >= min(3, len(sheets) * 0.4)}
    for i, s in enumerate(sheets):
        for b in s.blocks:
            if b[0] == "line":
                l = Line(b[1], i + 1)
                k = re.sub(r"[\d๐-๙]+", "#", norm(l.text))
                if edge(s, l) and k in said:
                    m = re.findall(r"\d+", arabic(l.text))
                    if m and re.fullmatch(r"(?:หน้า|page|p)?#(?:(?:/|จาก|of)?#)?", k):
                        numbers[i + 1 - int(m[0])] += 1
    best = numbers.most_common(1)
    return said, best[0][0] if best and best[0][1] >= max(2, len(sheets) * 0.4) and 0 < best[0][0] < len(sheets) else 0


def same_line(some):
    """The texts one repeated line at the edge of the pages really has. some: [(page, text)]. A number that goes up with the pages is the page number and left out; other numbers are kept, each text once."""
    split = [(n, re.split(r"([\d๐-๙]+)", t)) for n, t in some]
    for k in range(1, len(split[0][1]), 2):
        away = Counter(int(arabic(t[k])) - n for n, t in split)
        if len(some) > 1 and away.most_common(1)[0][1] > len(some) / 2 or len(some) > 2 and [int(arabic(t[k])) for _, t in split] == list(range(int(arabic(split[0][1][k])), int(arabic(split[0][1][k])) + len(some))):
            for _, t in split:
                t[k] = word.PAGE
    return [t for t in dict.fromkeys(word.unpaged("".join(t)) for _, t in split) if re.search(r"[A-Za-z\u0E01-\u0E2E\d\u0E50-\u0E59]", t)]


def from_pdf(path):
    sheets, name = pdf.pages(path), os.path.basename(path)
    letters = sum(s.count for s in sheets)
    empty = [i + 1 for i, s in enumerate(sheets) if s.count < 20 and s.pictures > 0.3]
    if letters < 20 * max(1, len(sheets)) ** 0.5 and empty:
        raise ValueError(f"{name} is a scan: its {len(sheets)} pages are pictures with no text in them, and this skill can't read pictures yet. Nothing was read. Tell the user; a PDF exported from the program that made it, or the Word file, can be read")
    unread = sum(s.unread for s in sheets)
    if letters and unread > letters * 0.3:
        raise ValueError(f"the letters in {name} can't be read: the file does not say which Thai letter each shape is. Nothing was read. Tell the user; a PDF exported again from the program that made it, or the Word file, can be read")
    warn = []
    numbers = lambda v: ", ".join(map(str, v[:20])) + (f" and {len(v) - 20} more" if len(v) > 20 else "")
    if empty:
        warn.append(f"WARNING: pages {numbers(empty)} of {len(sheets)} are pictures or scans with no text, so what they say is missing here. Tell the user")
    bad = [i + 1 for i, s in enumerate(sheets) if s.unread > max(3, s.count * 0.01)]
    if bad:
        warn.append(f"WARNING: some letters on pages {numbers(bad)} could not be read (shown as \ufffd). Tell the user to check figures and names from there")
    ghost = [i + 1 for i, s in enumerate(sheets) if s.ghost > s.count * 0.5 and s.count]
    if ghost:
        warn.append(f"WARNING: the text of pages {numbers(ghost)} was made by a scanner's text recognition, which misreads Thai at times. Tell the user to check figures against the page")
    cut = [i + 1 for i, s in enumerate(sheets) if s.cut]
    if cut:
        warn.append(f"WARNING: pages {numbers(cut)} are damaged or too heavy, so part of their text may be missing. Tell the user")
    said, printed = margins(sheets)
    lines = [Line(b[1], i + 1) for i, s in enumerate(sheets) for b in s.blocks if b[0] == "line"]
    sizes = Counter()
    for l in lines:
        sizes[round(l.size * 2) / 2] += len(l.text)
    body = sizes.most_common(1)[0][0] if sizes else 10
    much_bold = sum(len(l.text) for l in lines if l.bold) > 0.4 * sum(len(l.text) for l in lines)
    steps = [a.y - z.y for a, z in zip(lines, lines[1:]) if a.page == z.page and 0 < a.y - z.y < 4 * body and round(a.size * 2) / 2 == round(z.size * 2) / 2 == body]
    step = statistics.median(steps) if steps else body * 1.5
    b, open_ = Build(), []

    def flush():
        if open_:
            text = open_[0].text
            for a, z in zip(open_, open_[1:]):
                text += ("" if re.search(r"[\u0E00-\u0E7F]$", text) and re.match(r"[\u0E00-\u0E7F]", z.text) and not a.bits[-1].tail else " ") + z.text
            b.para(text, open_[0].page, open_[-1].page)
            open_.clear()

    def is_head(l, right):
        t = l.text
        if len(t) > 110 or ITEM.match(t) and not STEPS.match(t) or CAPTION.match(t) and l.size <= body * 1.1 or CLAUSE.match(t) and len(t) > 60:
            return False
        if not re.search(r"[A-Za-z\u0E01-\u0E2E]", t):
            return False
        big = l.size > body * 1.1
        if STEPS.match(t) and "." in STEPS.match(t)[1] and len(t) < 60 and l.end < right - 6 * body and not re.search(r"[.,:;]$", t) and l.text in steps_only:
            return True
        return big or l.bold and not much_bold and len(t) < 90 and not t.endswith((":", ",")) and l.end < right - body or bool(TITLE.match(t)) and len(t) < 80 and l.end < right - 2 * body

    after_table = False
    numbers_seen, tail_rows = set(), []

    def follows(text, prev, right):
        """Does a number at the start of a line begin something new? In the middle of a paragraph only when it comes after the one before it: 1.80 เมตร and ตามข้อ 5 do not."""
        m = CLAUSE.match(text) or STEPS.match(text)
        if not m:
            return True
        kind, num = ("ข้อ", m[1]) if CLAUSE.match(text) and m[1] else ("", m[1] or m[0])
        parts = arabic(num).replace("/", ".").strip(".").split(".")
        if not all(x.isdigit() for x in parts):
            return True
        before = kind, (*map(int, parts[:-1]), int(parts[-1]) - 1)
        inside = prev is not None and prev.page == x.page and prev.end > right - 4 * body and 0 < prev.y - x.y < step * 1.35
        if inside and int(parts[-1]) != 1 and before not in numbers_seen:
            return False
        numbers_seen.add((kind, tuple(map(int, parts))))
        return True

    # "3.2 น้ำและไฟฟ้า" on a short line before a line without a number is a heading, also in plain letters
    steps_only = {a.text for a, z in zip(lines, lines[1:]) if STEPS.match(a.text) and not STEPS.match(z.text)}
    dotted = [l for l in lines if STEPS.match(l.text) and "." in STEPS.match(l.text)[1].strip(".")]
    if sum(len(l.text) >= 60 for l in dotted) > max(1, 0.15 * len(dotted)):  # some of the numbers begin whole sentences: they are clauses, and the short ones among them too
        steps_only = set()
    every, edges = [], {}
    for i, s in enumerate(sheets):
        here = [Line(x[1], i + 1) if x[0] == "line" else x for x in s.blocks]
        drop = [x for x in here if isinstance(x, Line) and (x.y > s.high * 0.88 or x.y < s.high * 0.12) and not (i == 0 and x.size > body * 1.1) and re.sub(r"[\d๐-๙]+", "#", norm(x.text)) in said]
        every.append([x for x in here if x not in drop])
        for x in drop:
            edges.setdefault((EDGES[x.y < s.high / 2], re.sub(r"[\d๐-๙]+", "#", norm(x.text))), []).append((i + 1, x.text))
    for here, then in zip(every, every[1:]):  # the first rows of a table without lines, left alone at the foot of the page before
        if then and not isinstance(then[0], Line):
            n, k = len(then[0][1][0]), len(here)
            while n > 2 and k and isinstance(here[k - 1], Line) and len(here[k - 1].bits) == n:
                k -= 1
            if k < len(here):
                here[k:] = [("table", [[b.text for b in l.bits] for l in here[k:]])]
    for i, here in enumerate(every):
        text = [x for x in here if isinstance(x, Line)]
        right = max((l.end for l in text), default=0)
        for x in here:
            if not isinstance(x, Line):
                flush()
                b.table(x[1], i + 1, after_table)
                after_table = True
                continue
            if CONTENTS.match(x.text):
                flush()
                continue
            whole = b.parts[-1] if after_table and b.parts and b.parts[-1].rows else None
            if whole and (whole.last < i + 1 or tail_rows and tail_rows[-1].page == i + 1):  # the page begins with what may be the last rows of the table
                if len(x.bits) == len(whole.rows[0]):
                    b.table([[k.text for k in x.bits]], i + 1, True)
                    tail_rows.append(x)
                    continue
                if len(x.bits) > 1 and not is_head(x, right):
                    warn.append(f"WARNING: page {i + 1} begins with a line that may belong to the table before it but does not fit its columns: '{x.text[:80]}'. It is not in the totals. Tell the user to check them")
            if after_table:
                after_table = False
            prev = open_[-1] if open_ else None
            goes_on = b.open is None and not open_ and b.outline and getattr(b, "headline", None) and b.headline.page == x.page and 0 < b.headline.y - x.y < 1.9 * x.size and round(b.headline.size) == round(x.size) and x.size > body * 1.1
            if goes_on and not is_head(x, right) and len(x.text) < 40 and re.match(r"[\d๐-๙]", x.text):
                b.stack[-1] = (b.stack[-1][0], f"{b.stack[-1][1]} {x.text}")
                b.outline[-1] = (b.outline[-1][0], b.stack[-1][1], b.outline[-1][2])
                continue
            new = follows(x.text, prev, right)
            if new and is_head(x, right):
                flush()
                size = round(x.size)
                last = b.outline[-1] if b.outline else None
                if goes_on and not TITLE.match(x.text) and not STEPS.match(x.text) and b.headline.end > right - 6 * x.size:
                    b.stack[-1] = (b.stack[-1][0], b.stack[-1][1] + x.text)  # a heading on two lines
                    b.outline[-1] = (last[0], b.stack[-1][1], last[2])
                else:
                    b.head(x.text, (-size * 10 if x.size > body * 1.1 else -round(body) * 10 + 5) + deep(x.text) / 10, i + 1)
                b.headline = x
                continue
            if prev:
                far = prev.page == x.page and not 0 < prev.y - x.y < step * 1.35
                full = prev.end > right - 4 * body
                if far and not (prev.page == x.page and x.y > prev.y) or not full or new and (ITEM.match(x.text) or CLAUSE.match(x.text)) or CAPTION.match(x.text) or CAPTION.match(prev.text) or abs(x.size - prev.size) > 1.5 or x.x > open_[0].x + 1.5 * body and len(open_) > 1:
                    flush()
            open_.append(x)
        # a paragraph may go on over the page
    flush()
    for p in b.parts:
        if p.rows and len(p.rows) == 1:  # one row alone is no table
            p.text, p.rows = " ".join(filter(None, p.rows[0])), None
    parts = [p for p in b.parts if p.rows or p.text]
    text = "\n".join(p.text if p.rows is None else "\n".join(map("|".join, p.rows)) for p in parts)
    wrong = len(re.findall("[่้๊๋]{2}|[ิีึืุู][่้๊๋]?า|[ะาำ][ิีึืุูั]|(?<![ก-ฮัิีึืฺุู็])[ัิีึืุู]", text))
    if wrong > 1:
        warn.append(f"WARNING: the program that made this PDF stored some Thai marks wrongly ({wrong} places), so some words may read oddly. Tell the user to check names against the page")
    rank = {v: i for i, v in enumerate(sorted({l for l, _, _ in b.outline}))}
    parts += margin_parts(parts, [(side, x) for (side, _), some in edges.items() for x in same_line(some)])
    return Paper(name, parts, [(rank[l], t, p) for l, t, p in b.outline], warn, len(sheets), printed)
