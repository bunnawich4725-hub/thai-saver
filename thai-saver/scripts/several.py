# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""One question over two to five files: which files are meant, and all their writing as one document whose places begin with the mark of the file, [E1 · ข้อ 3].

As one document they are searched exactly as one file is, so that nothing is lost by the text standing in two files, and a file with much to say
gets much room. A file that says something of its own is never crowded out: see `heard`. Tables stay tables, each asked by itself.
"""
import copy, datetime, os, re

from build import Paper, Part, short
from dates import atoms
from figures import DIGITS, norm
from files import MADE, files_here
from reader import FILES
from table import Table, load

MOST = 5  # files for one question
SOME = re.compile(r"ทุก\s*(?:ๆ\s*)?(?:ไฟล์|เอกสาร|ฉบับ)|แต่ละ\s*(?:ไฟล์|เอกสาร|ฉบับ)|(?:ทั้ง|หลาย)\s*(?:สอง|สาม|สี่|ห้า|[2-5๒-๕])?\s*(?:ไฟล์|เอกสาร|ฉบับ)(?=ที่|นี้|ใน|ด้วยกัน|พร้อม|\s|$)|(?:ทั้ง|หลาย)\s*(?:สอง|สาม|สี่|ห้า|[2-5๒-๕])\s*(?:ไฟล์|เอกสาร|ฉบับ)|ไฟล์(?:ไหน|ใด)|ใน(?:โฟลเดอร์|แฟ้ม)|ระหว่างไฟล์|ไฟล์ทั้งหมด|เอกสารทั้งหมด|ข้ามไฟล์")
WHOLE_ONE = re.compile(r"ทั้ง\s*(?:ไฟล์|เอกสาร|ฉบับ)")  # สรุปทั้งไฟล์ is about one
COMMANDS = ("table", "get", "top", "where", "sum", "big", "rows")


def typed(words):
    """(files and folders that stand in the words, the other words)."""
    found, rest, i = [], [], 0
    while i < len(words):
        for j in range(len(words), i, -1):
            p = os.path.expanduser(" ".join(words[i:j]).strip("\"'“”,").lstrip("@"))
            if p.lower().endswith(FILES) and os.path.isfile(p) or os.path.isdir(p) and re.search(r"[^\W_]", p) and here(p):
                found.append(p)
                i = j
                break
        else:
            rest.append(words[i])
            i += 1
    return found, rest


def here(folder="."):
    return [p for p in files_here(folder) if not re.search(MADE, os.path.basename(p))]


JOINS = r"(?:กับ|และ|หรือ|เทียบ(?:กับ)?|ระหว่าง|รวมถึง|,)"


def said_by_name(path, text, beside):
    """Whether a question names a file: ของ.csv is not named by ราคาของน้ำปลา. beside: another file was given by its path, so that a second one has to be joined to it by a word."""
    name = os.path.basename(path)
    if norm(name) in norm(text):
        return True
    stem = r"[\s_\-]*".join(re.escape(w) for w in re.split(r"[\s_\-]+", os.path.splitext(name)[0]) if w)
    if len(norm(os.path.splitext(name)[0])) < 4:
        return False
    before = rf"(?:{JOINS}|ไฟล์|ใน|จาก|ตาม)" if beside else rf"(?:^|\s|{JOINS}|ไฟล์|ใน|จาก|ตาม|ของ)"
    return bool(re.search(rf"{before}\s*{stem}(?=$|\s|[,?]|{JOINS}|ว่า|ไหน|อัน|มี|บอก|ต่าง|ใช้)", text, re.I))


def meant(words):
    """(paths, the other words, how they were chosen) when a question is about several files; None for one file, which goes its own way."""
    if not words or words[0].lower() in COMMANDS or any(w.startswith("--") for w in words):
        return None
    found, rest = typed(words)
    text, how = " ".join(rest), ""
    paths = [p for x in found for p in (here(x) if os.path.isdir(x) else [x])]
    if any(os.path.isdir(x) for x in found):
        how = "all in the folder"
    if len(paths) < 2:
        stem = lambda p: norm(os.path.splitext(os.path.basename(p))[0])
        near = here()
        named = [p for p in near if said_by_name(p, text, bool(paths))]
        named = [p for p in named if not any(stem(p) != stem(o) and stem(p) in stem(o) for o in named)]
        every = list(dict.fromkeys(map(os.path.normpath, paths + named)))
        if len(every) > 1 and (paths or re.search(JOINS + "|ทั้ง|แต่ละ", text)):
            paths, how = every, "from their names"
        elif not paths and not named and SOME.search(text) and not WHOLE_ONE.search(re.sub(r"ทั้ง\s*(?:สอง|สาม|สี่|ห้า|[2-5๒-๕])", "", text)) and len(near) > 1:
            paths, how = near, "all in this folder"
    paths = list(dict.fromkeys(map(os.path.normpath, paths)))
    return (paths, rest, how) if len(paths) > 1 else None


def closest(paths, q):
    """The five files that share most with a question, by their names and what is in them, in the order given; and the rest."""
    if len(paths) <= MOST:
        return paths, []
    asked = {norm(q)[i:i + 3] for i in range(len(norm(q)) - 2)}
    def weight(p):
        try:
            text = norm(os.path.basename(p) + " " + " ".join(" ".join(map(str, d.rows)) + " ".join(d.fields) if isinstance(d, Table) else " ".join(t for _, t in d) for _, d in load(p)))
        except (ValueError, OSError, KeyError, IndexError):
            return -1
        return sum(g in text for g in asked)
    best = sorted(paths, key=lambda p: -weight(p))[:MOST]
    return [p for p in paths if p in best], [p for p in paths if p not in best]


# ---------------------------------------------------------------- how a file stands

STATED = r"(?:มีผล(?:ใช้)?(?:บังคับ)?(?:ใช้)?|ใช้บังคับ|เริ่มใช้|ประกาศ|สั่ง|ให้ไว้|ลงนาม|ลงชื่อ|ลงวันที่|ทำขึ้น|ทำสัญญา|ปรับปรุง|แก้ไข|ฉบับ|จัดทำ|พิมพ์|ข้อมูล|ราคา|อัปเดต|อัพเดต|updated?|effective|signed)"
DRAFT = re.compile(r"(?:^|[\s(_\-\[])ร่าง(?=[\s)_\-\].]|$)|ฉบับร่าง|^\(?ร่าง|\bdraft\b", re.I)
GONE = re.compile(r"ยกเลิก(?:การใช้|ใช้)?แล้ว|\(ยกเลิก\)|ฉบับ(?:ที่)?(?:ถูก)?ยกเลิก|(?:เอกสาร|ประกาศ|ระเบียบ|ฉบับ|สัญญา)(?:ฉบับ)?นี้(?:ถูก|ได้)?(?:ยกเลิก|สิ้นผล)|เลิกใช้แล้ว|(?:^|[_\-])ยกเลิก(?:$|[_\-.])|\bcancell?ed\b|\bobsolete\b", re.I)
SIGNED = re.compile("ลงนามแล้ว|ลงนาม(?:เมื่อ)?วันที่|ลงชื่อแล้ว|ฉบับลงนาม|ฉบับจริง")
REPLACES = re.compile("(?:ให้)?ยกเลิก(?:ประกาศ|ระเบียบ|คำสั่ง|ฉบับ|ข้อบังคับ|เอกสาร)|ใช้แทน|แทนฉบับ|แทนที่")
EDITION = re.compile(r"(?:ฉบับ|ครั้ง|รุ่น|แก้ไข|เวอร์ชัน|version|rev\.?|v)\s*(?:ที่\s*)?(\d{1,2})(?![\d./])", re.I)


class Standing:
    """What a file says of itself: its day, draft, cancelled, signed, which edition, whether it replaces another."""
    def __init__(self, name, texts):
        stem = os.path.splitext(name)[0]
        texts = [l for t in texts[:12] + texts[12:][-4:] for l in t.split("\n") if l.strip()]
        top, ends = [t.translate(DIGITS) for t in texts[:12]], [t.translate(DIGITS) for t in texts[-4:]]
        first = " \n".join([stem] + top[:3])
        self.title = next((t for t in top if t.strip()), stem)[:90]
        self.draft, self.gone, self.signed = bool(DRAFT.search(stem) or any(DRAFT.search(t[:80]) for t in top[:3])), bool(GONE.search(stem) or any(GONE.search(t[:120]) for t in top[:3])), any(SIGNED.search(t) for t in top + ends)
        self.replaces = any(REPLACES.search(t) for t in top + ends) and not self.gone
        self.edition = max([int(m) for m in EDITION.findall(first)], default=0)
        self.day, self.exact = self.dated(stem, top, ends)

    @staticmethod
    def dated(stem, top, ends):
        now = datetime.date.today()
        for t in top + ends:
            for m in re.finditer(STATED + r"[^\d\n]{0,30}(?=\d)", t, re.I):
                if re.search("ยกเลิก|แทน", t[max(0, m.start() - 40):m.end()]):
                    continue  # the day of the one it replaces
                for a, _, year, of in atoms(t[m.end():m.end() + 40], now):
                    if a == 0 and year:
                        return of(year)[0], True
        for t in [stem.translate(DIGITS).replace("_", " ").replace("-", " ")] + top[:3]:
            m = re.search(r"(?<!\d)(25[5-9]\d|20[1-4]\d)(?!\d)", t)
            if m:
                y = int(m[1])
                return datetime.date(y - 543 if y > 2400 else y, 1, 1), False
        return None, False

    def said(self):
        """In words for the line that names the file."""
        day = "" if not self.day else f"dated {self.day.day}/{self.day.month}/{self.day.year + 543}" if self.exact else f"of the year {self.day.year + 543}"
        return ", ".join(filter(None, [day, "a DRAFT" * self.draft, "CANCELLED" * self.gone, "signed" * self.signed]))


# ---------------------------------------------------------------- one document of several

class Source:
    """A file that was read: its mark, name, the parts of its writing, its tables, how it stands."""
    def __init__(self, mark, path):
        self.mark, self.path, self.name = mark, path, os.path.basename(path)
        data = load(path)
        if not data:
            raise ValueError("it has no readable data")
        self.tables = [(n, d) for n, d in data if isinstance(d, Table)]
        self.paper = data[0][1] if isinstance(data[0][1], Paper) else None
        texts = [t for _, d in data if not isinstance(d, Table) for _, t in d]
        if not self.paper and texts:
            parts = [Part([] if re.fullmatch(r"(?:part |ส่วนที่ )?\d*", str(n)) else [str(n)], t) for _, d in data if not isinstance(d, Table) for n, t in d]
            self.paper = Paper(self.name, parts, [], [], 0)
        self.warn = [w for _, d in self.tables for w in d.warn] + (self.paper.warn if self.paper else [])
        texts = [h for h in (self.paper.parts[0].heads if self.paper and self.paper.parts else ()) if h not in (texts[0].split("\n") if texts else ())] + texts
        self.standing = Standing(self.name, texts or [x for _, d in self.tables for x in d.titles] or [os.path.splitext(self.name)[0]])

    def line(self):
        said = self.standing.said()
        return f"[{self.mark}] {self.name}" + (f" ({said})" if said else "")


class Several(Paper):
    """The writing of several files as one document. Every part knows its file, and its place begins with the mark of it."""
    def __init__(self, sources):
        self.of, parts, outline = {}, [], []
        for s in sources:
            for p in s.paper.parts if s.paper else ():
                one = copy.copy(p)
                one.heads = (short(os.path.splitext(s.name)[0], 40),) + tuple(p.heads)
                self.of[id(one)] = s
                parts.append(one)
            outline += [(0, short(os.path.splitext(s.name)[0], 40), 1)] + list(s.paper.outline) if s.paper else []
        super().__init__("", parts, outline, [], max([s.paper.count for s in sources if s.paper] + [0]))

    def place(self, p):
        s, heads = self.of[id(p)], p.heads
        p.heads = heads[1:]
        own = s.paper.place(p)
        p.heads = heads
        return s.mark + ("" if own == "ต้นเอกสาร" else f" · {own}")


PERIOD = re.compile("รายงาน|ยอดขาย|รายได้|สถิติ|ผลการ|งบการเงิน|ผลประกอบการ|สรุปยอด|สรุปผล|รายรับ")  # one for each year: the older holds as well as the newer


def alike(a, b):
    """Whether two files are editions of one document: nearly the same title or name, or one says that it replaces another."""
    bare = lambda s: re.sub(r"ร่าง|ฉบับ|แก้ไข|เพิ่มเติม|ที่|ใหม่|เก่า|เดิม|ยกเลิก|แล้ว|ล่าสุด|ปี|ครั้ง|draft|final|copy|[\d\s._()\-]", "", norm(s))
    for x, y in ((a.standing.title, b.standing.title), (os.path.splitext(a.name)[0], os.path.splitext(b.name)[0])):
        x, y = bare(x), bare(y)
        g, h = ({w[i:i + 3] for i in range(len(w) - 2)} for w in (x, y))
        if g and h and len(g & h) >= 0.7 * min(len(g), len(h)):
            return True
    return a.standing.replaces or b.standing.replaces


def outdated(a, b):
    """(the file that no longer holds, why), or (None, "")."""
    x, y = a.standing, b.standing
    for one, s, other in ((a, x, y), (b, y, x)):
        if s.gone and not other.gone:
            return one, "is cancelled"
        if s.draft and not other.draft:
            return one, "is only a draft"
    if not alike(a, b) or PERIOD.search(x.title + a.name) and PERIOD.search(y.title + b.name):
        return None, ""
    if x.day and y.day and x.day != y.day and (x.day.year != y.day.year or x.exact and y.exact):
        return (a, f"is older ({x.said()}; the other {y.said()})") if x.day < y.day else (b, f"is older ({y.said()}; the other {x.said()})")
    if x.edition != y.edition:
        return (a, "is an earlier edition") if x.edition < y.edition else (b, "is an earlier edition")
    return None, ""


def read(paths):
    """([Source], [(name, why)] of the files that can't be read)."""
    good, bad = [], []
    for p in paths:
        try:
            good.append(Source(f"E{len(good) + 1}", p))
        except (ValueError, OSError, KeyError, IndexError) as e:
            bad.append((os.path.basename(p), str(e)[:160]))
    return good, bad


def heard(paper, ranked, lines, sources):
    """[part]: the closest passage of a file that has something to say of the question, but has no line among those that were chosen."""
    best, out = ranked[0][0] if ranked else 0, []
    for s in sources:
        if s.paper and not any(re.match(rf"\[{s.mark}\b", l) for l in lines):
            top = [(n, p) for n, p in ranked if paper.of[id(p)] is s][:2]
            out += [p for n, p in top if n >= max(0.3 * best, 0.01) and p.rows is None]
    return out


def statements(sources, paper, ranked, q):
    """({mark: [(statement, place)]}, {mark: title}): what each file says that is closest to the question, the closest first, to be held against the other files."""
    asked = {norm(q)[i:i + 3] for i in range(len(norm(q)) - 2)}
    share = lambda s: sum(g in norm(s) for g in asked)
    out = {}
    for s in sources:
        some = []
        mine = [(n, p) for n, p in ranked if paper.of[id(p)] is s]
        for n, p in mine[:6]:
            if n < 0.35 * mine[0][0]:
                break
            place = paper.place(p)
            if p.rows:
                some += [(x, place) for x in as_statements(p.rows[0], p.rows[1:], q)]
            else:
                some += [(x, place) for l in p.text.split("\n") for x in cut_long(l)]
        for name, t in s.tables:
            head = ["ชื่อ"] + list(t.raw)
            rows = [[n] + [t.raw[f].get(n, "") for f in t.raw] for n in t.rows]
            some += [(x, s.mark) for x in as_statements(head, rows, q)]
        out[s.mark] = sorted(some, key=lambda x: -share(x[0]))[:12]
    return out, {s.mark: s.standing.title + " " + os.path.splitext(s.name)[0] for s in sources}


def cut_long(l, most=220):
    """A long paragraph in pieces of whole phrases."""
    out, now = [], ""
    for w in l.split(" "):
        if len(now) + len(w) > most and now:
            out.append(now)
            now = ""
        now += (" " if now else "") + w
    return out + [now] if now.strip() else out


def as_statements(head, rows, q):
    """Rows as sentences, แชมพู ราคา 120 บาท: of those that the question names, or of all when they are few."""
    asked, out = norm(q), []
    named = [r for r in rows if any(len(norm(c)) > 2 and norm(c) in asked for c in r if not re.search(r"\d", str(c)))]
    for r in named or (rows if len(rows) <= 30 else []):
        name = next((c for c in r if c and not re.fullmatch(r"[\d,.\s%-]+", c)), "")
        for h, c in zip(head, r):
            if c != name and str(c).strip():
                unit = re.search(r"\((.+?)\)", h)
                column = re.sub(r"\(.*?\)", "", h).strip()
                out.append(f"{name} {column} = {str(c).strip()}" + (f" {unit[1]}" if unit and re.fullmatch(r"[\d,๐-๙.\s]+", str(c)) else ""))
    return out


def shown(paper, parts):
    return [f"[{paper.place(p)}] {paper.words(p)}" for p in parts]
