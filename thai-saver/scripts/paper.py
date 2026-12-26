"""A Word or PDF document as passages and tables, each with the page or heading it stands under, and the few of them a question needs."""
import copy, math, os, re, statistics
from collections import Counter

import pdf, word
from figures import DIGITS, norm
from refs import first_place
from thai import cut
from worth import worth

DOCS = (".docx", ".pdf")
PAGE = "หน้า"
FIGURE = re.compile("สุด|กี่|รวม|ทั้งหมด|เฉลี่ย|total|average|how many|most|least")
UNSURE = 0.45  # a passage that holds less of the question than this may be the wrong one
ABSENT = "CHECK: '{}' is not in the document in these words. If the parts below do not answer the question, say that you did not find it and that the document may use another word for it; never say that the document does not have it"
NEAR = "The parts closest to the question. Say in the answer which page or heading, in [ ], it comes from; if they do not tell, say so."
ROOM = 6000  # tokens: a document up to here goes whole, whatever the question
LEFT = 10 ** 6  # what the AI that is asked has room for; set by wrap.py
LONG = 4000  # and of a longer one this much, the closest first
ALL = "The whole document is below. Say in the answer which page or heading, in [ ], it comes from. What is not below is not in the document."
SMALL = 3500  # tokens: up to here a document goes whole when the code is unsure
TITLE = re.compile(r"(?:หมวด|บท|บทที่|ส่วนที่|ส่วน|ตอนที่|ภาคผนวก|หัวข้อที่|chapter|section|part|appendix)\s*(?:[\d๐-๙]+|[ก-ฮ](?![ก-๙])|[A-Z]\b)", re.I)
STEPS = re.compile(r"((?![0๐])[\d๐-๙]{1,2}(?:\.(?![0๐])[\d๐-๙]{1,2})*)\.?\s+\S")
CLAUSE = re.compile(r"(?:ข้อ|มาตรา)\s*([\d๐-๙]+(?:[./][\d๐-๙]+)*)(?=[\s.:)]|$)|(?![0๐])[\d๐-๙]{1,2}(?:\.(?![0๐])[\d๐-๙]{1,2}){1,3}(?=\.?\s+[ก-๙A-Za-z(])")
CAPTION = re.compile(r"(?:ตาราง|table)", re.I)
ITEM = re.compile(r"(?:[(\[]?(?:\d{1,3}|[๐-๙]{1,3}|[ก-ฮa-z])[)\]]|[(\[]?(?:\d{1,2}|[๐-๙]{1,2})\.(?=\s)|(?:\d+|[๐-๙]+)(?:\.(?:\d+|[๐-๙]+))+\.?\s|[-–•●○▪◦·➢✓]\s*)")
CONTENTS = re.compile(r"(.+?)\s*(?:\.\s?){4,}\s*[\d๐-๙]+$|(.+?)\s*…{2,}\s*[\d๐-๙]+$")
# words that only make a question; they say nothing about where the answer stands
ASKING = re.compile("(?:เท่าไห?ร่?|เท่าใด|กี่|อะไรบ้าง|อะไร|อย่างไร|ยังไง|ไหนบ้าง|ไหน|ใดบ้าง|เมื่อไห?ร่|เมื่อใด|ทำไม|ใครบ้าง|ใคร|หรือไม่|หรือเปล่า|รึเปล่า|ได้ไหม|ไหม|มั้ย|บ้าง|ช่วย|ขอ(?=ดู|ทราบ|รายละเอียด)|หน่อย|ครับ|ค่ะ|คะ|นะ|จ๊ะ|ในไฟล์นี้|ไฟล์นี้|ในเอกสาร(?:นี้)?|เอกสารนี้|ในไฟล์|บอก|ตาม(?=เอกสาร)|what|when|where|which|who|how many|how much|how|does|is|are|the|\\?)")
WHOLE = re.compile("ทั้งไฟล์|ทั้งเอกสาร|ทั้งฉบับ|ทั้งเล่ม|ทุก(?:หน้า|หัวข้อ|หมวด|บท|ข้อ)|สรุป|ภาพรวม|summar")
OUTLINE = re.compile("สารบัญ|(?:มี|กี่|แบ่งเป็น)\\s*(?:กี่)?\\s*(?:หัวข้อ|หมวด|บท|ส่วน|ตอน)(?:\\s*(?:อะไร|ใด|ไหน|กี่|ทั้งหมด|หลัก)|\\s*$)|กี่\\s*(?:หัวข้อ|หมวด|บท)|หัวข้อ(?:ทั้งหมด|อะไรบ้าง)|table of contents|outline")


class Part:
    """A passage or a table: heads (the headings over it), clause (its ข้อ or มาตรา), first and last page."""
    def __init__(self, heads, text="", rows=None, first=None, last=None, clause="", title=""):
        self.heads, self.text, self.rows, self.first, self.last, self.clause, self.title = tuple(heads), text, rows, first, last or first, clause, title
        self.over = {}  # columns under a cell drawn over several: {column: what that cell says}
        self.on = [first] * len(rows) if rows else []  # the page of every row


class Paper(list):
    """What the other commands use as text parts [(place, text)], with the parts, the headings and the warnings."""
    def __init__(self, name, parts, outline, warn, count, printed=0):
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
        return " · ".join(filter(None, [self.pages(p.first, p.last), " > ".join(short(h) for h in heads), p.clause if not any(p.clause in h for h in heads) else ""])) or "ต้นเอกสาร"

    def words(self, p):
        if p.rows is None:
            return p.text
        return (p.title + "\n" if p.title else "") + "\n".join("|".join(c.replace("|", "¦") for c in r) for r in p.rows)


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
    paper = from_word(path) if path.lower().endswith(".docx") else from_pdf(path)
    if not paper.parts:
        raise ValueError(f"{os.path.basename(path)} holds no text" + (" but it holds pictures; if they are scans, tell the user that this skill can't read text in pictures yet" if paper.count == -1 else ""))
    return paper


EDGES = "หัวกระดาษ", "ท้ายกระดาษ"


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


# ---------------------------------------------------------------- PDF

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


# ---------------------------------------------------------------- the question

def grams(s):
    k = norm(s)
    return {k[i:i + n] for n in (3, 4) for i in range(len(k) - n + 1)}


def asked_place(paper, q):
    """The parts the question names by page, ข้อ, หมวด or number: (parts, what was named), or (None, what is not there)."""
    k = arabic(q)
    m = first_place(rf"(?:{PAGE}|page)\s*(?:ที่\s*)?(\d+)(?:\s*(?:-|ถึง)\s*(\d+))?", k, re.I)
    if m and paper.count:
        a, z = int(m[1]), int(m[2] or m[1])
        if a > paper.count:
            return None, f"{PAGE} {a}: the file has {paper.count} pages"
        return [p for p in paper.parts if p.first <= z and p.last >= a], m[0]
    m = first_place(r"(ข้อ|มาตรา)\s*(?:ที่\s*)?(\d+(?:[./]\d+)*)", k)
    if m:
        want = m[1] + m[2]
        hit = [p for p in paper.parts if arabic(p.clause).replace(" ", "") == want]
        if hit:
            return hit, m[0]
        hit = [p for p in paper.parts if "." in m[2] and (arabic(p.clause).rstrip(".") == m[2] or any(re.match(rf"{re.escape(m[2])}(?![\d.])", arabic(h)) for h in p.heads))]  # ข้อ 4.2 may be written without ข้อ, or be a heading
        if hit:
            return hit, m[0]
        if any(p.clause.startswith(m[1]) for p in paper.parts):
            return None, f"{m[0]}: the numbers there are {', '.join(dict.fromkeys(p.clause for p in paper.parts if p.clause.startswith(m[1])))[:200]}"
    m = re.search(r"(?:ข้อ|หัวข้อ|มาตรา)?\s*(?:ที่\s*)?(?<![\d.,])(\d{1,2}(?:\.\d{1,2}){1,3})(?![\d%])", k)
    if m:
        hit = [p for p in paper.parts if arabic(p.clause).rstrip(".") == m[1]]
        if hit:
            return hit, m[0]
    m = first_place(r"(หมวด|บทที่|บท|ส่วนที่|ส่วน|ตอนที่|ภาคผนวก)\s*(?:ที่\s*)?(\d+|[ก-ฮ](?![ก-๙]))", k) or first_place(r"(หัวข้อ|ข้อ|section)\s*(?:ที่\s*)?(\d+(?:\.\d+)*)", k, re.I)
    if m:
        num, kind = m[2], m[1]
        fits = lambda h: re.match(rf"(?:[^\d\s]{{0,12}}\s*)?{re.escape(num)}(?![\d]|\.\d)", arabic(h)) and (kind in ("หัวข้อ", "ข้อ", "section") or arabic(h).startswith(kind[:3]))
        hit = [p for p in paper.parts if any(fits(h) for h in p.heads)]
        if hit:
            return hit, m[0]
        if kind not in ("ข้อ", "ส่วน", "บท") and any(re.match(kind[:3], h) for _, h, _ in paper.outline):
            return None, f"{m[0]}: the headings there are {', '.join(short(h, 40) for _, h, _ in paper.outline if re.match(kind[:3], h))[:300]}"
    return None, ""


# everyday words, and what documents write for them: used only when the document has the second and not the first
FORMAL = [(re.compile(a), b.split()) for a, b in (x.rsplit("=", 1) for x in """มอเตอร์ไซ(?:ค์|ด์|ต์|ร์|)|มอไซ(?:ค์|ด์|ต์|)|รถเครื่อง=จักรยานยนต์
รถเก๋ง=รถยนต์
คุณหมอ|หมอ(?!น)=แพทย์
โรงบาล=โรงพยาบาล
เมีย|ผัว|สามี|ภรรยา=คู่สมรส
พ่อแม่|พ่อหรือแม่=บิดามารดา บิดา
ตาย=เสียชีวิต ถึงแก่กรรม ถึงแก่ความตาย
เมา(?!ส์)=มึนเมา สุรา แอลกอฮอล์
เหล้า|เบียร์=สุรา แอลกอฮอล์ เครื่องดื่มมึนเมา
ไล่ออก|โดนให้ออก=เลิกจ้าง ให้ออก
โอที=ล่วงเวลา
ท้อง(?!ถิ่น|ที่|ฟ้า|ตลาด|เสีย)=ตั้งครรภ์ มีครรภ์
ขโมย=ลักทรัพย์ โจรกรรม สูญหาย
มือถือ=โทรศัพท์
แอร์(?!พอร์ต)=เครื่องปรับอากาศ
ทีวี=โทรทัศน์
ไวไฟ|วายฟาย|เน็ต=อินเทอร์เน็ต อินเตอร์เน็ต Wi-Fi WiFi
พัง(?!งา)=ชำรุด เสียหาย
ห้องน้ำ=สุขา
ตึก=อาคาร
ใบขับขี่=ใบอนุญาตขับ
ตังค์|ตัง(?!ก|ค)=เงิน""".split("\n"))]
# looked for beside the question's own words and never put in their place: some of these mean other things too
MORE = [(re.compile(a), b.split()) for a, b in (x.rsplit("=", 1) for x in """หมา=สุนัข
แมว=สัตว์เลี้ยง
หมู(?!่)=สุกร
วัว|ควาย=โค กระบือ
ถ่ายรูป=ถ่ายภาพ บันทึกภาพ
คนแก่|คนชรา=ผู้สูงอายุ อายุ
เด็กเล็ก|ลูก(?!ค้า|จ้าง|บ้าน)=บุตร เด็ก
พ่อ(?!ค้า)|แม่(?!น้ำ|ค้า|บ้าน)=ผู้ปกครอง บิดา มารดา
(?<!ข)(?<!พ)ยาย|ตา(?=ไป|มา|รับ)|ปู่|ย่า|ญาติ|คนอื่น=ผู้อื่น บุคคลอื่น ผู้รับแทน ผู้มารับ
แม่บ้าน|คนงาน|คนสวน|(?<!พยา)(?<!ส)ยาม(?!า)=พนักงาน เจ้าหน้าที่
หัวหน้า|เจ้านาย|นาย(?=เซ็น|อนุมัติ)=ผู้บังคับบัญชา ผู้จัดการ
ตัวร้อน|เป็นไข้|มีไข้=อุณหภูมิ ไข้
ป่วย|ไม่สบาย=เจ็บป่วย อาการ
หาย(?!ใจ|ป่วย|ดี)=สูญหาย
ซ่อม=บำรุงรักษา ชำรุด
เสีย(?=แล้ว|บ่อย|ใคร|ต้อง)|แตก(?!ต่าง)=ชำรุด เสียหาย
โยนให้|จ้างต่อ|เจ้าอื่น|บริษัทอื่น=จ้างช่วง ผู้อื่น
เลิก(?=สัญญา|เช่า|จ้าง|ขาย|ทำ)|ลาออก=ยกเลิก บอกเลิก สิ้นสุด
แต่งงาน=สมรส
หย่า=สิ้นสุดการสมรส
จ่ายช้า|ค้างจ่าย|จ่ายไม่ตรง=ค้างชำระ ผิดนัด ล่าช้า
จ่าย(?!ช้า)=ชำระ
ค่าปรับ|โดนปรับ=ปรับ เบี้ยปรับ
ค่าที่|ค่าห้อง=ค่าเช่า
เงินคืน|คืนตังค์=คืนเงิน
ลดราคา|ลดให้=ส่วนลด ลด
ฟรี|ไม่เสียเงิน=ไม่เสียค่า ไม่คิดค่า ไม่มีค่าใช้จ่าย
เซ็น=ลงนาม ลงชื่อ
บอกก่อน|แจ้งก่อน=ล่วงหน้า
หยุดงาน=ลา วันหยุด
หยุด=ปิด วันหยุด
เงินเดือน=ค่าจ้าง ค่าตอบแทน
โบนัส=เงินรางวัล
ตำรวจ=เจ้าหน้าที่ แจ้งความ
รถเมล์=รถโดยสาร
รถตู้=รถรับส่ง
จอดรถ=ที่จอด จอด
ไฟไหม้=อัคคีภัย เพลิงไหม้
น้ำท่วม=อุทกภัย
ไฟดับ=ไฟฟ้าขัดข้อง
ก่อกองไฟ|จุดไฟ|ปิ้งย่าง=ก่อไฟ เตา
กินข้าว|ของกิน|กับข้าว=อาหาร
ดื่ม=เครื่องดื่ม
บุหรี่ไฟฟ้า|สูบบุหรี่=สูบ บุหรี่
เสียงดัง|เปิดเพลง=เครื่องเสียง ใช้เสียง ส่งเสียง
โทร(?!ทัศน์|ศัพท์|เลข)=โทรศัพท์ ติดต่อ
(?<!ไฟ)เบอร์=หมายเลขโทรศัพท์ โทร.
อีเมล|เมล์=ไปรษณีย์อิเล็กทรอนิกส์
รองเท้าแตะ|ใส่แตะ=รองเท้า
เสื้อผ้า|ใส่ชุด=แต่งกาย เครื่องแบบ
ตุ๊กตา=ของเล่น
ตู้เซฟ|กล่องเงิน=ตู้นิรภัย หีบ
โจร|ขโมยขึ้น=คนร้าย ผู้ร้าย
ครู=ผู้สอน อาจารย์
คนสมัคร=ผู้สมัคร
เช่าต่อ|ปล่อยเช่า=เช่าช่วง
พี่น้อง|ลูกสองคน|ลูกหลายคน=คนที่สอง พี่น้อง
โน้ตบุ๊ก|โน๊ตบุ๊ค|คอมฯ=คอมพิวเตอร์
แบงก์|แบงค์=ธนาคาร
ออกจากงาน|ออกงาน=ลาออก
กี่ครั้ง=รอบ
งานแต่ง=สมรส
งานศพ|ตาย=งานศพ ฌาปนกิจ เสียชีวิต
รอนาน|รอกี่|ใช้เวลากี่|กี่วัน(?:เสร็จ|ได้|รู้ผล)|เมื่อไหร่(?:เสร็จ|ได้)=ระยะเวลา ภายใน แล้วเสร็จ
เสีย(?:ตัง|เงิน)|คิดเงิน|เก็บเงิน|คิดตัง|เก็บตัง=ค่าธรรมเนียม ค่าบริการ ชำระ
เช็ก|เช็ค(?!เงิน|อิน|เอา)=ตรวจ ตรวจสอบ
อยู่(?:ตรง|ที่)?ไหน|อยู่แถว|ไปหา|(?:เดิน|ไป)(?:ไป)?ที่ไหน|ไปทางไหน=ตั้งอยู่ ที่ตั้ง สถานที่
ทำผิด|ผิดกฎ|ผิดระเบียบ|แหกกฎ=ฝ่าฝืน ค่าปรับ โทษ
ได้เงินมา|ได้งบ|ใช้งบ=งบประมาณ จัดสรร
บ่อยแค่ไหน|ถี่แค่ไหน=ทุก ครั้ง
คนงานรายวัน|รายวัน=ลูกจ้างชั่วคราว
เช้าสุด|เย็นสุด|ดึกสุด=เปิด เวลา""".split("\n"))]
# one thing, and the kind a rule may name in its place. Always looked for, at half the weight: whether the document has the thing itself can't be told by letters (หมา is in หมายเหตุ), and at half the weight the thing itself still comes first
KINDS = [(re.compile(a), b.split()) for a, b in (x.rsplit("=", 1) for x in """(?<!เ)หมา(?![ยกะ])|สุนัข|แมว|(?<![คผาแเอ])นก(?![าลิำร])|กระต่าย|หนู(?=แฮม|เลี้ยง)|ปลา(?=สวย|ทอง)=สัตว์เลี้ยง สัตว์
เหล้า|เบียร์|ไวน์|วิสกี้|โซจู=แอลกอฮอล์ สุรา มึนเมา
มีด(?!อก)|คัตเตอร์|กรรไกร=ของมีคม อาวุธ
ปืน|ดาบ|สนับมือ=อาวุธ
กัญชา|ยาบ้า|ยาไอซ์=ยาเสพติด สารเสพติด เสพติด
ไพ่|ไฮโล|หวย|พนัน=การพนัน
ไฟแช็ก|เบนซิน|แก๊ส|ประทัด|พลุ|ดอกไม้ไฟ=วัตถุไวไฟ ไวไฟ เชื้อเพลิง วัตถุอันตราย
พัดลม|เตารีด|กาต้มน้ำ|ไมโครเวฟ|หม้อหุงข้าว|หม้อทอด|กระทะไฟฟ้า|ไดร์|ตู้เย็น|ทีวี|โทรทัศน์|แอร์(?!พอร์ต)=เครื่องใช้ไฟฟ้า อุปกรณ์ไฟฟ้า
มือถือ|โทรศัพท์|แท็บเล็ต|ไอแพด|โน้ตบุ๊ก|โน๊ตบุ๊ค|คอมพิวเตอร์|หูฟัง|กล้อง=อุปกรณ์อิเล็กทรอนิกส์ อิเล็กทรอนิกส์ อุปกรณ์สื่อสาร
ทองคำ|สร้อย|แหวน|นาฬิกา|กระเป๋าตัง|กระเป๋าสตางค์=ของมีค่า สิ่งของมีค่า ทรัพย์สิน
โต๊ะ|เก้าอี้|เตียง|โซฟา|ตู้เสื้อผ้า=เฟอร์นิเจอร์ เครื่องเรือน ครุภัณฑ์
กีตาร์|กลอง(?!ทด)|เปียโน=เครื่องดนตรี
ปากกา|ดินสอ|สมุด=เครื่องเขียน วัสดุสำนักงาน
กางเกง|กระโปรง|เสื้อ|หมวก|รองเท้า=เครื่องแต่งกาย แต่งกาย เครื่องแบบ
จาน(?!วน)|ชาม|แก้วน้ำ|ช้อน=ภาชนะ
ขนม|มาม่า|ข้าวกล่อง|ผลไม้|ลูกอม=อาหาร
กาแฟ|ชาเย็น|น้ำอัดลม|น้ำหวาน=เครื่องดื่ม
มอเตอร์ไซค์|มอไซ|จักรยาน|รถเก๋ง|กระบะ|รถตู้|รถยนต์=ยานพาหนะ พาหนะ
แท็กซี่|รถทัวร์|รถไฟ|เครื่องบิน=พาหนะ ค่าเดินทาง ค่าโดยสาร
โรงแรม|รีสอร์ต=ที่พัก
ค่าน้ำ|ค่าไฟ=สาธารณูปโภค
บัตรประชาชน|พาสปอร์ต|ใบขับขี่=บัตรประจำตัว เอกสารประจำตัว เอกสารแสดงตน
แผ่นดินไหว|พายุ|น้ำท่วม|โรคระบาด=เหตุสุดวิสัย ภัยธรรมชาติ
(?<!จัง)หวัด|โควิด|อีสุกอีใส|ตาแดง|มือเท้าปาก=โรคติดต่อ
ฟุตบอล|เตะบอล|แบดมินตัน|บาสเกตบอล=กีฬา
ขวดพลาสติก|กระดาษเก่า|กระป๋อง=รีไซเคิล ขยะ""".split("\n"))]


MOST = re.compile(r"(?:มาก|น้อย|สูง|ต่ำ|แพง|ถูก|ใหญ่|เล็ก|นาน|เร็ว|ช้า|ยาว|สั้น|ไกล|ใกล้|เก่า|ใหม่|บ่อย|หนัก|เบา)\s*(?:ที่)?สุด|อันดับ|เรียงจาก|\bmost\b|\bleast\b|(?:high|low|larg|small)est")


def other_words(q, every):
    """Words the document has for what the question calls something else, to look for beside the question's own."""
    found = []
    for day, words in FORMAL + MORE:
        if day.search(q):
            found += [w for w in words if norm(w) in every and norm(w) not in norm(q)]
    return " ".join(dict.fromkeys(found))


def kinds(q, every):
    """The wider kinds a rule may name for the things in the question, as far as the document has them."""
    return " ".join(dict.fromkeys(w for thing, words in KINDS if thing.search(q) for w in words if norm(w) in every))


def formal(q, every):
    """The question in the document's words: มอเตอร์ไซค์ is จักรยานยนต์ there."""
    for day, words in FORMAL:
        m = day.search(q)
        if m and norm(m[0]) not in every:
            word = next((w for w in words if norm(w) in every), None)
            q = day.sub(word, q) if word else q
    return q


def unknown(paper, q, every):
    """Words of the question that the document does not have, not even in part."""
    out = []
    for w in re.split(r"[\s,/()\"“”]+", ASKING.sub(" ", q)):
        g = {norm(w)[i:i + 3] for i in range(len(norm(w)) - 2)}
        if len(g) >= 3 and sum(x in every for x in g) < len(g) * 0.5:
            out.append(w)
    return out


def table_of(paper, p, kit):
    """The table of a part, ready to calculate with."""
    s = kit.clean(p.rows, p.title)
    t = kit.grid(s) if s else None
    if not isinstance(t, kit.Table):
        return None
    t.titles = [x for x in t.titles if x != p.title]
    return t


def pages_of(p, t, lines):
    """Which page every shown row stands on, for a table that runs over several."""
    if p.first == p.last or not p.first:
        return []
    at = {}
    for r, on in zip(p.rows, p.on):
        for c in r:
            at.setdefault(c, on)
    text = "\n".join(lines)
    shown = [n for n in t.rows if re.search(rf"(?m)(?:^|: |; |, ){re.escape(n)}(?:\||: | \d|, |;|$)", text)]
    if not shown or len(shown) > 12:
        return []
    return ["rows on: " + "; ".join(f"{n} {PAGE} {at.get(t.base.get(n, n), p.first)}" for n in shown)]


# a question that may need a figure over the rows of a table, or a choice among them. Wide on purpose: a total sent for nothing costs a few tokens, one that is missing costs the answer
SUMS = re.compile(r"[\d๐-๙]|สุด|กี่|รวม|เท่าไ|เท่าใด|ทั้งหมด|ทั้งหลาย|เฉลี่ย|จำนวน|ปริมาณ|ยอด|กว่า|เกิน|ไม่ถึง|น้อย|มาก|เยอะ|ทุก|แต่ละ|บ้าง|ขาดทุน|กำไร|เหลือ|ร้อยละ|เปอร์เซ็น|%|แพง|ราคา|คุ้ม|พอ|ดีที่|ขายดี|แย่|ท็อป|นิยม|เด่น|เทียบ|ต่าง|อันดับ|สรุป|ภาพรวม|(?<!ที่)(?<!ตรง)(?<!แถว)(?<!ทาง)(?<!อยู่)ไหน|ใด|how|most|least|total|average|which|summar|compar|all")


def may_need(p, q):
    """Whether what code worked out from this table may matter for the question: it asks for a figure or a choice, or names a column or a row of it. The rows themselves are sent either way."""
    asked = norm(ASKING.sub(" ", q))
    runs = {asked[i:i + 5] for i in range(len(asked) - 4)}
    names = [norm(c) for c in [*p.rows[0], *(r[0] for r in p.rows[1:] if r)] if len(norm(c)) > 2]
    return bool(SUMS.search(q.lower())) or any(n in asked or any(x in n for x in runs) for n in names)


def card(paper, p, kit):
    """What code has worked out from every column of a table, for a question whose words do not say which column it means."""
    t = table_of(paper, p, kit) if len(p.rows) > 3 else None
    if not t or len(t.rows) < 3:
        return []
    out, goods = [], worth(t, "มูลค่ารวมเท่าไร")
    for f in t.raw:
        if f in t.numeric:
            r = t.ranked(f, list(t.rows))[0]
            v = [x for _, x in r]
            if len(v) < 3:
                continue
            show = lambda x: f"{x:,.2f}".rstrip("0").rstrip(".") if not float(x).is_integer() else f"{int(x):,}" if not re.search(r"ปี|พ\.ศ|ค\.ศ|year", f.lower()) else str(int(x))

            def ends(x):
                """The names that share the value: all of them up to eight, else how many there are, so that none is left out without a word."""
                same = [n for n, y in r if y == x]
                return (", ".join(same) if len(same) <= 8 else f"{', '.join(same[:3])} and {len(same) - 3} more rows, {len(same)} in all, with the same value:") + " " + show(x) + (f" ({len(same)} rows share it)" if 1 < len(same) <= 8 else "")
            add = not re.search(r"ปี|พ\.ศ|ค\.ศ|อายุ|ร้อยละ|%|อัตรา|เวลา|วันที่|year|age|rate|per |/|(?:บาท|ราคา|ค่า|จำนวน)[ก-๙]*\s*ต่อ|ต่อ(?:หน่วย|ชิ้น|คืน|วัน|เดือน|ปี|ชั่วโมง|คน|ครั้ง|ตัว|กิโล|ตาราง|ไร่)|(?:หน่วย|ชิ้น|คืน|วัน|เดือน|ชั่วโมง|คน|ครั้ง|ตัว)ละ|เฉลี่ย", f.lower())
            out.append(f"- {f}: " + (f"total {show(sum(v))}{' (one price for each row, not times how many)' if f in goods.hide else ''}, " if add and not (f in goods.hide and goods.sums) else "") + f"most {ends(v[0])}, least {ends(v[-1])}")
        else:
            said = [x.strip() for x in map(str, t.raw[f].values()) if x.strip()]
            kinds = sorted(set(said), key=lambda x: (-said.count(x), x))
            if 1 < len(kinds) <= 12 and len(said) > len(kinds) * 1.5:
                out.append(f"- {f}: " + ", ".join(f"{k} {said.count(k)}" for k in kinds) + " rows")
    for x in goods.sums if goods.hide and "*" in "".join(goods.sums) else []:
        v = t.ranked(x, list(t.rows))[0]
        out.append(f"- {x}: total {round(sum(y for _, y in v), 2):,.15g}" + (f"; {len(t.rows) - len(v)} rows lack a number" if len(v) < len(t.rows) else "")) if v else None
    come, go = ([f for f in t.raw if f in t.numeric and re.match(x, f)] for x in ("รายได้|รายรับ|ยอดขาย(?!.*ชิ้น)", "ค่าใช้จ่าย|รายจ่าย|ต้นทุน"))
    if len(come) == len(go) == 1 and re.findall(r"\(.*?\)", come[0]) == re.findall(r"\(.*?\)", go[0]) and not any(re.search("กำไร|ขาดทุน|คงเหลือ|ต่อหน่วย|ต่อชิ้น", f) for f in t.raw):
        a, b = (dict(t.ranked(f, list(t.rows))[0]) for f in (come[0], go[0]))
        if len(a) == len(t.rows) and set(a) == set(b):
            left = sorted(((n, a[n] - b[n]) for n in a), key=lambda x: -x[1])
            say = lambda x: f"{x:,.2f}".rstrip("0").rstrip(".") if not float(x).is_integer() else f"{int(x):,}"
            lost = [f"{n} {say(x)}" for n, x in left if x < 0]
            out.append(f"- กำไร: {come[0]} minus {go[0]}: total {say(sum(x for _, x in left))}, most {left[0][0]} {say(left[0][1])}, least {left[-1][0]} {say(left[-1][1])}" + (f"; below 0, a loss (ขาดทุน): {', '.join(lost)}" if 0 < len(lost) <= 8 else ""))
    return [f"WORKED OUT by code from all {len(t.rows)} rows of this table, use these for a total, the most, the least or how many:"] + out if out else []


def show_table(paper, p, q, kit):
    named = {c for c in p.over.values() if re.search(re.escape(re.sub(r"\s", "", c)) + r"(?!\d)", re.sub(r"\s", "", q))}
    if len(named) == 1:  # one of the wide headings is asked for: the columns under the others are not
        c = named.pop()
        keep, less = [i for i in range(len(p.rows[0])) if p.over.get(i, c) == c], copy.copy(p)
        short_ = {re.sub(rf"^{re.escape(c)}\s+", "", p.rows[0][i]): p.rows[0][i] for i in keep if p.over.get(i)}
        less.rows, less.over = [[re.sub(rf"^{re.escape(c)}\s+", "", p.rows[0][i]) for i in keep]] + [[r[i] for i in keep] for r in p.rows[1:]], {}
        q = re.sub(r"\s*".join(map(re.escape, re.sub(r"\s", "", c))), " ", q)
        for name in less.rows[0]:  # จำนวนชิ้นมากที่สุด and ชิ้นมากที่สุด are the column จำนวน (ชิ้น)
            m = re.fullmatch(r"(.+?)\s*\((.+?)\)", name)
            q = re.sub(rf"(?:ขายได้|ทำได้)?\s*(?:{re.escape(m[1])})?\s*{re.escape(m[2])}\s*(?=(?:มาก|น้อย|สูง|ต่ำ)(?:ที่)?สุด)", f" {name} ", q) if m else q
        full = re.compile("|".join(sorted(map(re.escape, short_), key=len, reverse=True)) or "$^")
        return [full.sub(lambda m: short_[m[0]], l) for l in show_table(paper, less, q, kit)]
    t = table_of(paper, p, kit)
    title = [f"[{paper.place(p)}] {p.title}".rstrip()]
    if not t:
        return title + [kit.quiet(paper.words(p))]
    t.file = os.path.splitext(paper.name)[0]
    size = kit.tokens(paper.words(p))
    figures = re.search(r"รวม|เฉลี่ย|ผลบวก|มูลค่า|สุด|กี่(?:รายการ|แห่ง|สาขา|คน|โครงการ|ราย)|เกิน|มากกว่า|น้อยกว่า|ต่ำกว่า|ไม่ถึง|แยกตาม|แต่ละ|total|average|sum|most|least", q.lower())
    if size <= 350 and not figures:
        out = [kit.quiet("\n".join("|".join(r) for r in p.rows))]
        return title + out + pages_of(p, t, out) + (card(paper, p, kit) if FIGURE.search(q) else [])
    unit = re.search(r"(?:ทั้งหมด|รวม).{0,12}กี่\s*([ก-ฮเ-ไ][ก-๙]*)|กี่\s*([ก-ฮเ-ไ][ก-๙]*?)(?:ทั้งหมด|รวม)", q)
    if unit and any(norm(m) == norm((unit[1] or unit[2])[:len(m)]) for f in t.numeric for m in re.findall(r"\((.+?)\)", f)):
        q += " รวมเท่าไร"  # how many people in all: the total of the column counted in people
    about = norm(p.title + " " + " ".join(p.heads))
    for m in re.findall(r"(?:ไตรมาส(?:ที่)?|ปี|พ\.ศ\.|เดือน|ครั้งที่|งวดที่|ภาค)\s*[^\s]{1,12}", q):
        if norm(m) in about:  # the whole table is about that period, so it chooses no rows
            q = q.replace(m, " ")
    about += norm(paper.outline[0][1] if paper.outline else "")
    for _ in range(3):  # words that name the document or this part of it (ทัวร์ไหนแพงสุด in a book of tours) choose no rows either
        m = re.search(r"matches '(.+?)'", t.scope(q).stop or "")
        words = [w for w in m[1].split(", ") if w in q and (len(norm(w)) > 2 and norm(w) in about or w == "ทั้ง")] if m else []  # ทั้งศูนย์: all of it, unless a name or value holds the word
        years = [f for f in t.raw if re.search(r"ปี|พ\.ศ|ค\.ศ|year", f.lower())]
        old = re.search(r"(เก่า(?:แก่)?|ใหม่)(?:ที่)?สุด", q)
        if m and not words and old and m[1] in old[0] and len(years) == 1 and years[0] in t.numeric and not any("อายุ" in f for f in t.raw):  # the oldest has the lowest year; with an age beside it, that is not for code to say
            q = q.replace(old[0], f" {years[0]} {'มากที่สุด' if old[1] == 'ใหม่' else 'น้อยที่สุด'}")
            continue
        if not words:
            break
        for w in words:
            q = q.replace(w, " ")
    out = kit.ask_table(t, q)
    out = [l for l in out if l not in ("# START", "# MIDDLE", "# END")]
    if any(l.startswith("NOT CALCULATED") for l in out) and size <= 350:
        out = [l for l in out if l.startswith("NOT CALCULATED")][:1] + [kit.quiet("\n".join("|".join(r) for r in p.rows))]
    if any(l.startswith("NOT CALCULATED") for l in out) and FIGURE.search(q):  # code can't tell which column is meant: the figures of each, by name
        brief = card(paper, p, kit)
        if brief:
            word = next(re.search(r"'(.+?)'", l) for l in out if l.startswith("NOT CALCULATED"))
            out = [f"CHECK: {word[0] if word else 'part of the question'} is in no name or value of this table, so it chose no rows. If it only means all of them, or how much of something, use the figure of the column that fits below and name that column; if it names a thing, say that the table does not have it"] + [l for l in out if not l.startswith("NOT CALCULATED")] + brief
    return title + first_of(out, q) + pages_of(p, t, out)


def first_of(lines, q):
    """The row that is the most or the least, said in full before a long ranking, of which only the head is kept."""
    if not MOST.search(q) or not re.search("ไหน|ใคร|ใด|อะไร|which|who", q.lower()) or re.search(r"\d|อันดับ|เรียง|ทุก|ทั้งหมด", q):
        return lines
    out = []
    for l in lines:
        m = re.fullmatch(r"(.+?): (count .+?); (high to low|low to high): (.+)", l)
        if m and re.search(r"ปี|พ\.ศ|ค\.ศ|year", m[1].lower()):  # a year is written without a comma, and adds up to nothing
            m = [l, m[1], m[2].split(",")[0], m[3], re.sub(r"(?<= \d),(?=\d{3}(?:;|$))", "", m[4])]
        rows = m[4].split("; ") if m else []
        value = lambda r: r.rsplit(" ", 1)[-1]
        if m and " more ... " in m[4]:  # only the ends of the ranking are listed; when the first place ends within them, it is said first
            rows = m[4].split(" ... ")[0].split("; ")
            top = [r for r in rows if value(r) == value(rows[0])]
            out += [f"{'the most' if m[3][0] == 'h' else 'the least'} in {m[1]}: {'; '.join(top)}"] if len(top) < len(rows) else []
        if len(rows) < 2 or " more ... " in m[4]:
            out.append(l)
            continue
        top = [r for r in rows if value(r) == value(rows[0])]
        out.append(f"{'the most' if m[3][0] == 'h' else 'the least'} in {m[1]}: {'; '.join(top)}")
        out.append(f"{m[1]}: {m[2]}" + (f"; {m[3]}: {'; '.join(rows[:5])}" + (" ..." if len(rows) > 5 else "") if len(top) < 5 else ""))
    return out


# short words whose letters also stand inside others (ยา in ยาง, ลา in เวลา, นม in ขนม), each as it stands alone. Letters are compared in threes and fours, so without this the longer word wins
SHORT = [re.compile(x) for x in r"""(?<![พขหทร])ยา(?![งวมกย])
(?<![ขพส])นม(?!ัส)
หมอ(?!น(?!ัด)|ก|บ)
(?<![วศมปกสคฉต])(?<!ศา)(?<!กา)ลา(?!ก(?!ิจ)|ย(?!ื่น)|[นดวม])
ปลา(?![ยบ])
(?<![าล])ขา(?![ยวดเ])
(?<!ห)มด(?!ลูก)
(?<!สามา)รถ
กา(?=น้ำ|ต้ม|แล|ใบ|หาย|ไฟ|\s|$)(?<![ก-ฮ]กา)
(?:มา|เข้า|ไป)สาย|สาย(?=เกิน|ไป(?!ทาง|ยัง)|กี่|\s*\d+\s*นาที)
(?:ดวง|เจ็บ|ปวด)ตา|ตา(?=แดง|เจ็บ|บอด|พร่า)
ทอง(?!เหลือง|แดง|หลาง)
สี(?![ย่ล])
(?<!พระ)แก้ว
หมู(?!่)
(?<!เ)หมา(?![ยกะ])
ไฟ(?!ล์)
จาน(?!วน)
(?<!เ)ดิน(?!ทาง|สอ)
เรือ(?!น)
มือ(?!ง|ถือ)
(?<!พ)(?<!ค)ยาม(?!า)
(?<![ะิารุี])ชา(?![ยนวมต])
(?<![คผาแ])นก(?![าลิำร])""".split("\n")]


def toned(s):
    """Letter groups that hold a tone mark, as written: เช่า is not เช้า."""
    k = re.sub(r"\s", "", s)
    return {k[i:i + 4] for i in range(len(k) - 3) if re.search("[่้๊๋]", k[i:i + 4])}


ABOVE = 0.6  # what a letter group is worth in a wider heading, against 1 in the passage and 0.8 in its own headings
NAMED = 1.5  # a passage below a heading that the question calls by its name
RUN = 5  # letters of that name at least


# what kind of thing answers, and how a sentence that holds one looks: (in the question, in the sentence). A nudge between passages that share as much with the question, never a filter
SPAN = r"(?:วินาที|นาที|ชั่วโมง|ชม\.|วัน|คืน|สัปดาห์|เดือน|ปี)"
COUNTED = r"(?:[\d๐-๙]|ครึ่ง|หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ)\s*(?:ถึง\s*[\d๐-๙]+\s*)?"
ANSWERS = [(re.compile(a), re.compile(b)) for a, b in (
    (r"นาน(?:แค่|เท่า|ไหม|มั้ย|กี่)|กี่\s*" + SPAN + r"|(?:อีก|ภายใน)กี่|เมื่อไห?ร่(?:เสร็จ|ได้)", COUNTED + SPAN),
    (r"บ่อย(?:แค่|เท่า|ไหม)|ถี่แค่|ทุกกี่", r"ทุก(?:ๆ)?\s*" + COUNTED + SPAN + r"|" + COUNTED + r"ครั้ง\s*(?:ต่อ|/)|(?:วัน|เดือน|ปี|สัปดาห์)ละ\s*(?:[\d๐-๙]|ครั้ง)"),
    (r"(?:เสีย|คิด|เก็บ|จ่าย|โดน|ได้)(?:เงิน|ตัง|ค่า)?\S{0,12}(?:กี่บาท|เท่าไห?ร่?)|กี่บาท|ตังค์|ราคา", r"[\d๐-๙][\d๐-๙,.]*\s*(?:บาท|สตางค์)|ร้อยละ|ไม่(?:เสีย|คิด)ค่า"),
    (r"(?<!มี)ใคร(?!บ้าง|ที่)|คนไหน|ชื่ออะไร", r"คุณ(?!ภาพ|สมบัติ|ลักษณะ|ค่า)[ก-๙]{2}|นาย(?!จ้าง)[ก-๙]{2}|นาง(?:สาว)?[ก-๙]{2}|ผู้จัดการ|หัวหน้า|ประธาน|เจ้าหน้าที่|ผู้(?:รับผิดชอบ|ดูแล|อำนวยการ)"),
    (r"ที่ไหน|ตรงไหน|ทางไหน|อยู่ไหน|แถวไหน", r"ตั้งอยู่|อยู่ที่|ณ |บริเวณ|ชั้น(?:ที่)?\s*[\d๐-๙ล]|ห้อง\s*[\d๐-๙]|อาคาร|ช่อง\s*[\d๐-๙]|ข้าง|ถนน"),
    (r"เบอร์|โทร(?!ม|ทัศน์|ศัพท์มือถือ)", r"[\d๐-๙]{2,}-[\d๐-๙]{3}|(?:โทร|ภายใน|หมายเลข|สายด่วน)\S{0,8}\s*[\d๐-๙]{3}"))]
FITS = 1.3


MANY = 60  # passages: a document with more is a long one


def called(paper, q):
    """{heading: letters} of the headings that the question calls by a name few other headings have: พิพิธภัณฑ์ for the register of a museum inside a long book. The longest run of letters both share."""
    texts, words = {h: norm(h) for p in paper.parts for h in p.heads if h}, [w for w in map(norm, ASKING.sub(" ", q).split()) if len(w) >= RUN]
    many = {h: sum(h in p.heads for p in paper.parts) for h in texts}
    out = {}
    for h, t in texts.items():
        best = max((k for w in words for i in range(len(w) - RUN + 1) for k in range(RUN, len(w) - i + 1) if w[i:i + k] in t), default=0)
        runs = {w[i:i + best] for w in words for i in range(len(w) - best + 1) if best and w[i:i + best] in t}
        if best and many[h] <= 0.5 * len(paper.parts) and min(sum(x in o for o in texts.values()) for x in runs) <= max(1, 0.05 * len(texts)):
            out[h] = best
    return out


# a number that names a thing (ห้องหมายเลข 17, แบบ 3) against one that counts, measures or dates it (3 วัน, ปี 2570, อายุ 17)
NUMBER = re.compile(r"(?<![A-Za-z\d.,/:-])\d+(?:[./-]\d+)*(?![A-Za-z\d%]|[.,/:-]\d)")
NAMES = r"(?:หมายเลข|เลขที่|เบอร์|รหัส|ห้อง|โต๊ะ|เครื่อง|อาคาร|ตึก|ประตู|ช่อง[ก-๙]*|แผง|โซน|ล็อก|ล็อค|แปลง|ซอย|สาย|รุ่น|คันที่|ครั้งที่|ลำดับ|แบบฟอร์ม|ฉบับที่|ข้อ|หมวด|บทที่|ส่วนที่|ตอนที่|มาตรา|no\.?|number|room|form)"
NAMED_BY = re.compile(r"(" + NAMES + r")\s*(?:ที่|เลขที่|หมายเลข|เบอร์)?\s*$", re.I)
AMOUNT = re.compile(r"\s*(?:วินาที|นาที|ชั่วโมง|ชม|วัน|คืน|สัปดาห์|อาทิตย์|เดือน|ปี|บาท|สตางค์|ตังค์?|คน|ราย|ท่าน|ครั้ง|รอบ|ชิ้น|อัน|ตัว|ใบ|เล่ม|แผ่น|หน้า|ชุด|กล่อง|ขวด|ถุง|ห้อง|หลัง|คัน|เครื่อง|ที่นั่ง|ข้อ|ชั้น|กม|กิโล|เมตร|ซม|มม|ตร|ไร่|งาน|วา|กก|กรัม|ลิตร|มล|ตัน|องศา|เปอร์|%|เท่า|ส่วน|ล้าน|แสน|หมื่น|พัน|ร้อย|โมง|ทุ่ม|น\.|นาฬิกา|ขวบ|มกรา|กุมภา|มีนา|เมษา|พฤษภา|มิถุนา|กรกฎา|สิงหา|กันยา|ตุลา|พฤศจิกา|ธันวา|[มกพสตธ]\.[คพยจ]\.|ฉบับ|รายการ|แห่ง|สาขา|ห่อ|แพ็ค|โหล|kg|km|cm|days?|hours?|baht|people|ถึง|-)")
BEFORE = re.compile(r"(?:ปี|พ\.ศ\.?|ค\.ศ\.?|วันที่|อายุ|ราคา|เกิน|กว่า|ถึง|ประมาณ|ราว|เกือบ|อย่างน้อย|อย่างมาก|เวลา|เพียง|แค่|อีก|ทุก|ร้อยละ|เหลือ|มี|ได้|จำนวน|รวม|ละ|เท่ากับ|฿)\s*$")


def label(front):
    """The word a number stands behind: ห้อง in ห้องที่ 17 and ห้องเบอร์ 17, หมายเลข in ห้องประชุมหมายเลข 17."""
    m = NAMED_BY.search(front)
    return norm(m[1] if m else (re.findall(r"[ก-๙A-Za-z]+", front[-40:]) or [""])[-1])[-6:]


def named_numbers(q):
    """[(number, the word in front of it, what the question calls it)] for the numbers that name a thing."""
    out, k = [], arabic(q)
    for m in NUMBER.finditer(k):
        front, sure = k[:m.start()], NAMED_BY.search(k[:m.start()])
        if BEFORE.search(front) and not sure or AMOUNT.match(k, m.end()) and not (sure and not re.match(r"แบบ|ข้อ", sure[0])):
            continue
        if not sure and re.fullmatch(r"(?:1[89]|2[0456])\d\d", m[0]):  # a year, most likely
            continue
        out.append((m[0], label(front), f"{sure[0].strip()} {m[0]}" if sure else ""))
    return out


def holds_number(text, n, word):
    """2 when the text has the number as the name of such a thing, 1 when it has it as a name of something, 0 when only as an amount or not at all. text: with Arabic digits."""
    best = 0
    for m in re.finditer(rf"(?<![A-Za-z\d.,/:-]){re.escape(n)}(?![A-Za-z\d%]|[.,/:-]\d)", text):
        front = text[max(0, m.start() - 40):m.start()]
        if len(word) > 1 and label(front).endswith(word[-4:]):
            return 2
        if NAMED_BY.search(front) or not (AMOUNT.match(text, m.end()) or BEFORE.search(front)):
            best = 1
    return best


def missing_number(paper, q):
    """What the question calls by a number that the document does not have, though it numbers such things: a line for the AI, or none."""
    text = arabic("\n".join(" ".join(p.heads) + " " + p.clause + "\n" + paper.words(p) for p in paper.parts))
    out = []
    for n, word, said in named_numbers(q):
        if not said or len(word) < 2 or re.search(rf"(?<![\d.,/]){re.escape(n)}(?![\d]|[.,/]\d)", text):
            continue
        others = [x[1] for x in re.finditer(rf"{re.escape(re.sub(r'[^ก-๙A-Za-z]', '', said))}\s*(\d+(?:[./-]\d+)*)", text)]
        others = sorted(set(others), key=lambda x: (len(x), x))
        if len(others) >= 3:
            out.append(f"CHECK: '{said}' is not in the document; the numbers it has there are {', '.join(others[:8])}{f' and {len(others) - 8} more, up to {others[-1]}' if len(others) > 8 else ''}. Tell the user, and answer with no other number in its place")
    return out


def choose(paper, q, pool, also=""):
    """[(score, part)] from the best down, by the rarest letter groups the question shares with it. also: words that count half."""
    clean = ASKING.sub(" ", q)
    qg = set().union(*(grams(w) for w in clean.split())) if clean.split() else grams(q)
    docs = {id(p): (norm(paper.words(p)), norm(" ".join(p.heads[-2:]) + p.clause)) for p in paper.parts}
    above = {id(p): norm(" ".join(p.heads[:-2])) for p in paper.parts}  # the wider headings: a chapter of a long book is often what the question names
    df = {g: sum(g in a or g in h or g in above[i] for i, (a, h) in docs.items()) for g in qg}
    w = {g: math.log((len(docs) + 1) / (c + 0.5)) for g, c in df.items() if c}
    for g in set().union(set(), *(grams(x) for x in also.split())) - qg:
        c = sum(g in a or g in h for a, h in docs.values())
        w.update({g: 0.5 * math.log((len(docs) + 1) / (c + 0.5))} if c else {})
    out, low, counts = [], q.lower(), set()
    raw = {id(p): re.sub(r"\s", "", " ".join(p.heads[-2:]) + paper.words(p)) for p in paper.parts}
    idf = lambda c: math.log((len(docs) + 1) / (c + 0.5)) if c else 0
    alone = {x: idf(sum(bool(x.search(t)) for t in raw.values())) for x in SHORT if x.search(q)}
    tones = {g: idf(sum(g in t for t in raw.values())) for w in clean.split() for g in toned(w)}
    clock = re.search(r"(?<!ชั่ว)โมง|กี่ทุ่ม|ตอนไหน|เวลาไหน|เวลาใด|เวลาอะไร", low)
    unit = re.search(r"กี่\s*([ก-ฮเ-ไ][ก-๙]*)", low)
    answers = [holds for asks, holds in ANSWERS if asks.search(low)]
    figure = re.search(r"รวม|เฉลี่ย|ทั้งหมด|ทุก|สุด|กี่|total|average", low)
    over = re.search(r"ไหนบ้าง|อะไรบ้าง|ใดบ้าง|ใครบ้าง|รายชื่อ|รวม\S{0,8}กี่|กี่\S{0,20}(?:ที่|ซึ่ง)|ทั้งหมด|ทุก|สุด(?!ท้าย)|เฉลี่ย|(?:กี่|ไหน|ใด|อะไร).*(?:เกิน|มากกว่า|น้อยกว่า|ต่ำกว่า|สูงกว่า|ไม่ถึง|ตั้งแต่)|(?:เกิน|มากกว่า|น้อยกว่า|ต่ำกว่า|สูงกว่า|ไม่ถึง|ตั้งแต่)\s*[\d๐-๙].*(?:กี่|ไหน|ใด|อะไร)|most|least|highest|lowest|average|total", low)  # over all rows: only a table can tell
    numbers = []
    for n, word, _ in named_numbers(q):
        has = {id(p): holds_number(arabic(" ".join(p.heads[-2:]) + "\n" + p.clause + "\n" + paper.words(p)), n, word) for p in paper.parts}
        top = max(has.values(), default=0)
        if top:  # the number as the name of the very thing asked for, wherever there is one; else as any name
            v = 10 * idf(sum(x == top for x in has.values()))
            numbers.append({i: v for i, x in has.items() if x == top})
    for p in pool:
        a, h = docs[id(p)]
        s = sum(x.get(id(p), 0) for x in numbers)
        s += sum(x * (1 if g in a else 0.8 if g in h else ABOVE) for g, x in w.items() if g in a or g in h or g in above[id(p)])
        s += sum(6 * v for x, v in alone.items() if x.search(p.text if p.rows is None else raw[id(p)])) + sum(0.5 * v for g, v in tones.items() if g in raw[id(p)])
        if unit and p.rows is None and any(re.search(rf"(?:[\d๐-๙]|หนึ่ง|สอง|สาม|ครึ่ง)\s*{re.escape(unit[1][:n])}", p.text) for n in range(len(unit[1]), min(len(unit[1]), 2) - 1, -1)):
            s *= 1.3  # "how many people": a passage that says a number of people
        if answers and p.rows is None and any(x.search(p.text) for x in answers):
            s *= FITS
        if clock and p.rows is None and re.search(r"[\d๐-๙]{1,2}[.:][\d๐-๙]{2}\s*(?:น\.|นาฬิกา)|[\d๐-๙]\s*(?:โมง|ทุ่ม)", p.text):
            s *= 1.5  # when: a passage that holds a time of day
        if figure and p.rows and any(len(k) > 2 and k in norm(q) for c in p.rows[0] for k in [norm(re.sub(r"\(.*?\)", "", c))]):
            s *= 1.4  # a figure over a column of this table
            if over:
                counts.add(id(p))
        if (figure or over) and p.rows and len(p.rows) > 3 and any(len(c) > 3 and c in norm(q) for r in p.rows[1:] for c in map(norm, r)):
            counts.add(id(p))  # a figure for the rows that hold this very word: ครุภัณฑ์ที่ชำรุดรวมกี่ชิ้น
            if unit and any(norm(m) == norm(unit[1][:len(m)]) for c in p.rows[0] for m in re.findall(r"\((.+?)\)", c)):
                counts.add(id(p))  # and the column counts what the question counts: พนักงาน (คน)
        out.append((s / (1 + min(len(a), 3000) / 4000), p))
    out = [(s * (0.7 if p.heads in ((EDGES[0],), (EDGES[1],)) else 1), p) for s, p in out]  # shown on every page, so its words tell little about where to look
    names = called(paper, q) if len(paper.parts) > MANY else {}
    if names:
        out = [(s * (NAMED if any(h in names for h in p.heads) else 1), p) for s, p in out]
        inside = {id(p) for p in paper.parts if any(h in names for h in p.heads)}
        counts = counts & inside if counts & inside or any(p.rows and len(p.rows) > 3 and id(p) in inside for p in pool) else counts
    most = max((s for s, _ in out), default=0)
    if over and not counts:  # no column is named in full: the table whose headings come closest
        ask_for = set().union(*(grams(w) for w in clean.split())) if clean.split() else set()
        money = re.search(r"แพง|ถูก|ราคา|เงิน|บาท|งบ|จ่าย", low)
        near, place = [], {id(p): i for i, p in enumerate(paper.parts)}
        for s, p in out:
            if p.rows and len(p.rows) > 3:
                heads = [norm(re.sub(r"\(.*?\)", "", c)) for c in p.rows[0]]
                same = sum(max((len(g) for g in ask_for if g in h), default=0) for h in heads) + 2 * bool(money and any(re.search(r"ราคา|บาท|เงิน|ค่า", c) for c in p.rows[0]))
                near.append((same, len(p.rows), s, -place[id(p)], id(p)))  # alike: the closest, then the first in the document
        if near and max(near)[0] >= 3:
            here = [x for x in near if names and x[4] in inside and x[0] >= 2]
            counts.add(max(here or near)[4])
    return sorted(((most if id(p) in counts else s, p) for s, p in out), key=lambda x: -x[0]), docs


def outline(paper, most=80):
    out = [f"{'  ' * min(l, 4)}{t}" + (f" ({PAGE} {p})" if p else "") for l, t, p in paper.outline]
    if len(out) > most:
        top = sorted({l for l, _, _ in paper.outline})[:2]
        out = [o for o, (l, _, _) in zip(out, paper.outline) if l in top][:most]
    return out


def order(paper, q, rest=None, pool=None, hint=""):
    """hint: words beside the question that the document may use. The question in the document's words, the letters of the document, [(score, part)] from the closest down, and the letters of each part."""
    every = "|".join(norm(paper.words(p)) + "|" + norm(" ".join(p.heads) + p.clause) for p in paper.parts)
    rest = formal(q if rest is None else rest, every)
    return (rest, every, *choose(paper, f"{rest} {other_words(q, every)}".strip(), pool or paper.parts, (kinds(q, every) + " " + hint).strip()))


def answer(paper, q, kit, room=1100, hint=""):
    out = lines_for(paper, q, kit, room, hint)
    gone = missing_number(paper, q) if len(out) > 1 and not out[0].startswith("NO DATA") else []
    return out[:1] + gone + out[1:]


def lines_for(paper, q, kit, room=1100, hint=""):
    """The lines a question needs, each passage with its place in front."""
    if not any(p.rows for p in paper.parts) and kit.tokens("\n".join(b for _, b in paper)) <= 600 and not asked_place(paper, q)[0]:
        return ["Say in the answer which page or heading, in [ ], it comes from."] + shown(paper, paper.parts, kit)
    note = [NEAR]
    if OUTLINE.search(q) and paper.outline:
        kind = re.search("หมวด|บท|ส่วน|ตอน", q)
        some = [f"{t}" + (f" ({PAGE} {p})" if p else "") for _, t, p in paper.outline if kind and re.match(rf"{kind[0]}(?:ที่)?\s*[\d๐-๙ก-ฮ]", t)]
        if some:
            return [f"{len(some)} headings that begin with {kind[0]}:"] + some
        return [f"headings of the document ({len(paper.outline)}):"] + outline(paper)
    pool, named = asked_place(paper, q)
    if pool is None and named:
        return [f"NO DATA: there is no {named}. Tell the user"]
    rest = q
    if pool:
        rest = arabic(q).replace(named, " ")
        size = kit.tokens("\n".join(paper.words(p) for p in pool))
        if size <= (min(LONG, LEFT) if ROOM else 1500) and not any(p.rows and len(p.rows) > 12 for p in pool):
            return note + shown(paper, pool, kit)
    rest, every, ranked, docs = order(paper, q, rest, pool or paper.parts, hint)
    lost = unknown(paper, rest, every)
    best = ranked[0][0]
    if pool and ROOM and not any(p.rows for p in pool):  # a long part that was named: what is closest, then from its beginning
        some, used, all_of = [], 0, not re.sub(r"(?:ว่า|พูด|เขียน|บอก|เกี่ยวกับ|เรื่อง|ถึง|ยังไง|อย่างไร|อะไร|บ้าง|มี|คือ|ไว้|[\s?])+", "", rest)  # it asks what the part says, not for one thing in it
        for p in [p for s, p in ranked if s >= best and s > 0 and not all_of] + pool[:1] + [p for s, p in ranked if s >= best * 0.45 and s > 0] + pool:
            cost = kit.tokens(paper.words(p))
            if p not in some and (not some or used + cost <= min(LONG, LEFT)):
                some, used = some + [p], used + cost
        out = [f"CHECK: {named} is longer than what is below ({len(some)} of its {len(pool)} passages). If they do not answer the question, say so"] if len(some) < len(pool) else []
        return note + out + shown(paper, sorted(some, key=paper.parts.index), kit)
    picked, used = [], 0
    for s, p in ranked:
        if s <= 0 or picked and s < best * (0.6 if used > 350 else 0.45):
            break
        cost = kit.tokens(paper.words(p)) if p.rows is None else min(500, kit.tokens(paper.words(p)))
        if picked and used + cost > room:
            continue
        used += cost
        picked.append(p)
        if len(picked) == 5:
            break
    if any(p.rows for p in picked) and any(s == best and p.rows for s, p in ranked) and MOST.search(q) and re.search("ไหน|ใคร|ใด", q):
        picked = [p for p in picked if p.rows]  # the table ranks all the rows; a passage about one of them only leads astray
    if not picked and not pool and ROOM:  # in quite other words than the document's: one that fits goes whole, and the AI reads it
        full = [ALL] + laid(paper, paper.parts, kit, q=q)
        if kit.tokens("\n".join(full)) <= min(ROOM, LEFT):
            return full
    if not picked:
        return [f"NO DATA: nothing in this document has words of the question. Tell the user. Its headings:"] + outline(paper, 30)
    if not pool and ROOM:
        out = generous(paper, rest, ranked, picked, kit, lost)
        if out:
            return out
    held = sure(rest, docs, picked[0], paper.outline[0][1] if paper.outline else "")
    if not pool and held < (UNSURE if picked[0].rows is None else 0.1):
        more = wider(paper, q, picked, held, kit)
        if more:
            return more
    if not lost and not pool and not any(p.rows for p in picked) and held < 0.3:
        lost = [ASKING.sub(" ", rest).strip()]
    out = list(note)
    out += [ABSENT.format(", ".join(lost))] if lost else []
    if MOST.search(q) and re.search("ไหน|ใคร|ใด|อะไร|which|who", q.lower()) and not any(p.rows for p in picked) and len(paper.parts) > len(picked):
        out.append(f"CHECK: only {len(picked)} of {len(paper.parts)} passages are below, so they can't tell which is the most or the least of all. Say so, and name none as the most or the least unless a passage itself says it")
    for p in sorted(picked, key=paper.parts.index):
        some = show_table(paper, p, rest, kit) if p.rows else [f"[{paper.place(p)}] {kit.quiet(p.text)}"]
        if p.rows and any(re.match("no name matches|no exact name", l) for l in some):  # names alone answer nothing
            some = [l for l in some if not re.match("no name matches|All names:", l) and l not in card(paper, p, kit)] + card(paper, p, kit)
        out += some
    if held < UNSURE and FIGURE.search(q):  # it asks for a figure of many rows and named no column: the tables that were not chosen, in brief
        for p in [p for p in paper.parts if p.rows and p not in picked][:3]:
            brief = card(paper, p, kit)
            if brief:
                out = [l for l in out if not l.startswith("CHECK: only ")] + [f"[{paper.place(p)}] {p.title}".rstrip()] + brief
    if lost and len(paper.outline) > 1:  # other words than the document's: its headings may tell where to look
        top = sorted({l for l, _, _ in paper.outline})
        level = next((x for x in reversed(top) if sum(l <= x for l, _, _ in paper.outline) <= 20), top[0])
        out.append("Headings, to ask once more with the right one if the parts above do not answer: " + "; ".join(short(t, 30) for l, t, _ in paper.outline if l <= level)[:700])
    return out


def under(paper, title):
    """The parts below one heading of the document."""
    return [p for p in paper.parts if title in p.heads or title == p.title]


def sure(q, docs, part, title=""):
    """How much of the question's rarer letter groups one passage holds, 0 to 1."""
    g = set().union(set(), *(grams(w) for w in ASKING.sub(" ", q).split()))
    g -= grams(title) if g - grams(title) else set()  # the name of the document tells nothing about which passage
    w = {x: math.log((len(docs) + 1) / (sum(x in a or x in h for a, h in docs.values()) + 0.5)) for x in g}
    return sum(v for x, v in w.items() if any(x in t for t in docs[id(part)])) / sum(w.values()) if g else 1


def laid(paper, parts, kit, told=(), q=""):
    """Passages in a row, small tables cell by cell. A place is written when it changes; under the same heading and page only the clause is. What code worked out from a table is left out when it was told already, and when the question (q) has no use for it."""
    out, last = [], (None, None)
    for p in parts:
        clause, p.clause = p.clause, ""
        over = paper.place(p)
        p.clause = clause
        head = "" if (over, clause) == last else f"[{paper.place(p)}] " if over != last[0] or not clause else f"[{clause}] "
        out.append(head + kit.quiet("\n".join([p.title] * bool(p.title) + ["|".join(r) for r in p.rows]) if p.rows else p.text))
        brief = card(paper, p, kit) if p.rows and (not q or may_need(p, q)) else []
        out += [] if set(brief) <= set(told) else brief
        last = over, clause
    return out


def wider(paper, q, picked, held, kit):
    """For a small document none of whose passages clearly answers: the whole sections of the closest ones, or all of it. None when it is not small."""
    full = [ALL] + (laid(paper, paper.parts, kit, q=q) if picked[0].rows is None else show_table(paper, picked[0], q, kit) + laid(paper, [p for p in paper.parts if p is not picked[0]], kit, q=q))
    size = kit.tokens("\n".join(full))
    if size > SMALL:
        return None
    if held >= 0.3 and not MOST.search(q):  # the most of all needs all of them
        near = {tuple(p.heads) for p in picked}
        some = laid(paper, [p for p in paper.parts if tuple(p.heads) in near], kit, q=q)
        if kit.tokens("\n".join(some)) < 0.7 * size:
            return [NEAR] + some
    return full


SAME = "The same words, written once here: "


def differing(lines, least, room=160):
    """{heading: its own words where headings of one kind mostly say the same}: runs of words that fewer than so many of them have, figures and names aside."""
    alike, have, out = lambda w: re.sub(r"[\d๐-๙][\d๐-๙,.]*", "#", w), {}, {}
    for head, _, _, words in lines:
        for w, _, _ in words:
            have.setdefault(alike(w), set()).add(head)
    for head, p, _, words in lines:
        odd = [i for i, (w, _, _) in enumerate(words) if len(have[alike(w)]) < least]
        while odd:
            n = next((n for n in range(1, len(odd)) if odd[n] - odd[n - 1] > 3), len(odd))  # two words between them that all have don't end a run
            if sum(len(words[i][0]) for i in odd[:n]) >= 8:
                a, b = odd[0], odd[n - 1]
                while b + 1 < len(words) and re.match(r"[\d๐-๙]", words[b + 1][0]):
                    b = min(b + 2, len(words) - 1)  # a figure stays with its unit
                while a and re.match(r"[\d๐-๙]", words[a - 1][0]):
                    a = max(a - 2, 0)
                a = 0 if words[a][1] - words[0][1] <= 30 else a  # what little is left of the paragraph may turn its meaning
                b = len(words) - 1 if words[-1][2] - words[b][2] <= 30 else b
                out.setdefault(head, []).append(" ".join(p.text[words[a][1]:words[b][2]].split()))
            odd = odd[n:]
    for head, runs in out.items():
        keep, left = [], room
        for i in sorted(range(len(runs)), key=lambda i: -len(runs[i])):  # the longest tell the most
            if left >= 20:
                cut = runs[i] if len(runs[i]) <= left else runs[i][:max(runs[i].rfind(" ", 20, left), 0) or left] + " …"
                keep.append((i, cut))
                left -= len(cut)
        out[head] = " ".join(x for _, x in sorted(keep))
    return out


def repeated(paper, q, own=True):
    """Sentences that stand again and again below headings of one kind (24 rooms, 30 machines), with only the name changed: ({id(part): its text without them}, [a line for each that says it once and names the headings that have it, or the few that do not, with what they say of their own]). Nothing is lost: what is left out of a passage is told with its headings, so that the lines in which one differs from the others find room."""
    below = {}
    for p in paper.parts:
        if p.rows is None and p.heads and not p.clause:
            below.setdefault(tuple(p.heads[:-1]), {}).setdefault(p.heads[-1], []).append(p)
    cut, told = {}, []
    for over, group in below.items():
        least = max(6, 0.5 * len(group))
        if len(group) < 8:
            continue
        lines, seen = [], {}  # [(heading, part, its name there, [(word, start, end)])]
        for head, parts in group.items():
            names = [w for w in (head, re.sub(r"^[\d๐-๙.() ]+", "", head)) if w]
            name = max(names, key=lambda w: sum(w in p.text for p in parts))
            for p in parts:
                at = 0
                for l in p.text.split("\n"):
                    lines.append((head, p, name, [(re.sub("\0+", "@", m[0]), at + m.start(), at + m.end()) for m in re.finditer(r"\S+", l.replace(name, "\0" * len(name)))]))
                    at += len(l) + 1
        size = lambda some: sum(len(w) for w, _, _ in some)
        for k, (head, _, _, words) in enumerate(lines):
            for i in range(len(words)):  # the shortest run of whole words from here that is long enough to be worth it
                j = next((j for j in range(i + 1, len(words) + 1) if size(words[i:j]) >= 40), None)
                if j:
                    seen.setdefault(tuple(w for w, _, _ in words[i:j]), []).append((head, k, i, j))
        marks = {}
        for places in seen.values():
            if len({h for h, *_ in places}) >= least:
                for _, k, i, j in places:
                    marks.setdefault(k, set()).update(range(i, j))
        texts, own_words, given = {}, differing(lines, least) if own else {}, set()
        for k, have in marks.items():
            head, p, name, words = lines[k]
            have, i = sorted(have), 0
            while i < len(have):
                j = i
                while j + 1 < len(have) and have[j + 1] == have[j] + 1:
                    j += 1
                a, b, i = have[i], have[j] + 1, j + 1
                while a < b and a and re.search(r"[\d๐-๙]$", words[a - 1][0]):
                    a += 1  # a unit stays with its figure
                while b > a and b < len(words) and re.match(r"[\d๐-๙]", words[b][0]):
                    b -= 1
                if a < b and size(words[a:b]) >= 30:
                    texts.setdefault(tuple(w for w, _, _ in words[a:b]), []).append((head, p, name, words[a][1], words[b - 1][2]))
        for places in texts.values():
            heads = list(dict.fromkeys(h for h, *_ in places))
            if len(heads) < least:
                continue
            without = [h for h in group if h not in heads]
            tell = {h: own_words[h] for h in without if h in own_words and h not in given} if len(without) <= 8 else {}
            given |= set(tell)
            others = ("; " if tell else ", ").join(f"{h}: {tell[h]}" if h in tell else h for h in without)
            who = f"all {len(group)} headings below" + (f" but {others}" if without else "") if len(without) <= 12 else "below " + ", ".join(heads)
            _, p, name, a, b = places[0]
            told.append(f"[{' > '.join(short(h) for h in over[-1:]) or paper.name}] {SAME}{p.text[a:b].replace(name, '(ชื่อ)')} ({who})")
            for h, p, _, a, b in places:
                if h not in q:  # the one asked about keeps its own words
                    cut.setdefault(id(p), []).append((a, b))
    texts = {}
    for p in paper.parts:
        if id(p) in cut:
            left, at = "", 0
            for a, b in sorted(cut[id(p)]):
                left, at = left + p.text[at:a], b
            texts[id(p)] = re.sub(r"\n{2,}", "\n", re.sub(r"[ \t]{2,}", " ", left + p.text[at:])).strip()
    return texts, told


def generous(paper, q, ranked, picked, kit, lost):
    """Right before short: all of a document that fits, with what code worked out from its tables in front; of a longer one the closest passages up to LONG, in the order of the document."""
    tables = [p for p in picked if p.rows]
    told = [(p, show_table(paper, p, q, kit)) for p in tables[:2]]
    first = [l for _, some in told for l in some]
    # with the whole table below, a listing of all its rows says nothing new; one of only some rows shows what the question chose
    new = []
    for p, some in told:
        lines = "\n".join(some[1:]).split("\n")
        if sum("|" in l for l in lines) >= len(p.rows):
            lines = [l for l in lines if "|" not in l and not re.match(r"ทุกรายการ |\d+ rows in the file", l)]
        new += some[:1] + lines if any(l.strip() for l in lines) else []
    full = new + laid(paper, paper.parts, kit, new, q)
    if kit.tokens("\n".join(full)) <= min(ROOM, LEFT):
        return [ALL] + full
    if FIGURE.search(q):  # the other tables in brief, so that the AI can see which column is meant
        for p in [p for p in paper.parts if p.rows and p not in tables[:2]][:4]:
            brief = card(paper, p, kit)
            first += [f"[{paper.place(p)}] {p.title}".rstrip()] + brief if brief else []
            tables += [p] if brief else []
    if MOST.search(q) and not tables:
        first = [f"CHECK: not all of the {len(paper.parts)} passages are below, so they can't tell which is the most or the least of all. Say so, and name none as the most or the least unless a passage itself says it"]
    left, once = repeated(paper, q)
    if kit.tokens("\n".join(once)) > 0.4 * min(LONG, LEFT):
        left, once = repeated(paper, q, own=False)
    if kit.tokens("\n".join(once)) > 0.4 * min(LONG, LEFT):  # little room: the closest passages in their own words come first
        left, once = {}, []
    words = lambda p: left.get(id(p), paper.words(p))
    first += once
    chosen, used = [], kit.tokens("\n".join(first))
    for _, p in ranked:
        cost = kit.tokens("\n".join(card(paper, p, kit))) if p.rows else kit.tokens(words(p)) + 15
        if not p.rows and not words(p):
            continue
        if p in tables or chosen and used + cost > min(LONG, LEFT):
            continue
        chosen.append(p)
        used += cost
    out = [NEAR] + [ABSENT.format(", ".join(lost))] * bool(lost) + first
    for p in sorted(chosen, key=paper.parts.index):
        out += [f"[{paper.place(p)}] {p.title}".rstrip()] + card(paper, p, kit) if p.rows else [f"[{paper.place(p)}] {kit.quiet(words(p) if id(p) in left else p.text)}"]
    return out


def shown(paper, parts, kit):
    """Whole parts in a row, each place written once."""
    out, last = [], None
    for p in parts:
        place = paper.place(p)
        out.append((f"[{place}] " if place != last else "") + kit.quiet(paper.words(p)))
        last = place
    return out
