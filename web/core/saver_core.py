"""The shared centre: a file and a question go in; the answer, where it comes from and its warnings come out, as plain data.

It knows nothing of a browser or of LINE. The phone page calls it through a worker; a LINE OA server can import it as it is.
Nothing here asks an AI or opens a network connection.

    from saver_core import look, ask
    look("สต็อก.xlsx")                         what is in the file, and cells to beware of
    ask("สต็อก.xlsx", "เหลือนมกี่ถุง")            {"kind": "clarify", "options": [{"label": "นมสด", "pick": {...}}, ...]}
    ask("สต็อก.xlsx", "เหลือนมกี่ถุง", pick)      the same question with the option that the user touched

Every answer has: kind, title, figures, scope, used, missing, notes, options. README.md beside this tells what is in them."""
import csv, io, os, re
from collections import Counter

os.environ.setdefault("THAI_SAVER_CACHE", "0")  # nothing of the user's file is kept on the disk
import ask as saver
import figures, job, lookup, paper, reader, table, thai, units, worth, wrap
from api import Nobody
from figures import fmt, norm

import helper, notes
from watch import Watch

TABLES = (".xlsx", ".xlsm", ".xlsb", ".csv", ".tsv", ".json", ".jsonl", ".txt", ".md")
READABLE = ".xlsx .xlsm .xlsb .csv .tsv .docx .pdf .txt .md .json .jsonl"
LOW = re.compile(r"(?:น้อย|ต่ำ|ถูก|สั้น|เบา|เล็ก)\s*(?:ที่)?สุด|least|lowest|cheapest|fewest")
HIGH = re.compile(r"(?:มาก|เยอะ|สูง|แพง|ใหญ่|ยาว|หนัก|ดี)\s*(?:ที่)?สุด|most|highest|largest|best")
MANY = re.compile(r"กี่\s*(?:รายการ|อย่าง|แถว|ชนิด|แบบ|ประเภท|คน|ท่าน)|(?:จำนวน|นับ)\s*(?:รายการ|แถว)|how many (?:items|rows)")
MEAN = re.compile(r"เฉลี่ย|average|mean")
ADD = re.compile(r"รวม|ทั้งหมด|ทั้งสิ้น|บวก|total|sum")
LINE = re.compile(r"(?P<x>.+?): count (?P<n>[\d,]+), total (?P<sum>-?[\d,.]+), average(?P<per> per row)? (?P<mean>-?[\d,.]+)(?P<more>.*)$", re.S)
HITS = re.compile(r"(?P<x>.+?)(?P<above> above 0)?: (?P<n>\d+)(?: of \d+)? rows(?P<more>.*)$", re.S)


class Refused(Exception):
    """A file that can't be read: what it is, and what to do about it."""
    def __init__(self, title, text, help=""):
        super().__init__(title)
        self.title, self.text, self.help = title, text, help


def _ready():
    job.API = Nobody("thai saver asks no AI from this page")
    lookup.WHOLE = wrap.WHOLE = 0  # a small table is worked out too, and not handed over whole for an AI to read


def _run(path, question, pick=None):
    """The lines of 2.0 for a question, and what was seen while it worked."""
    _ready()
    w = Watch(pick)
    paper.LEFT = 6000
    with w.on():
        # the path and the question as two words: nothing in a question is taken for an option or another file
        lines = saver.answer([path, re.sub(r"/{2,}", "/", question).strip() + " "], several=False).split("\n")
    return lines, w


def _formula(x):
    return re.sub(r"\s*\*\s*", " × ", re.sub(r"\s*/\s*", " ÷ ", x))


def _plain(x):
    return re.sub(r"\s*\(.*?\)", "", x).strip()


def _problem(path, message):
    name, low = os.path.basename(path), path.lower()
    if low.endswith((".xls", ".doc", ".ppt")):
        new = {"xls": ".xlsx", "doc": ".docx", "ppt": ".pdf"}[low.rsplit(".", 1)[1]]
        return Refused("เปิดไฟล์นี้ไม่ได้", f"{name} เป็นไฟล์ Office รุ่นเก่า", f"เปิดใน Excel, Word หรือ Google แล้วบันทึกเป็น {new} จากนั้นเลือกใหม่")
    if not low.endswith(tuple(READABLE.split())):
        return Refused("เปิดไฟล์นี้ไม่ได้", f"{name} ไม่ใช่ชนิดไฟล์ที่อ่านได้", "")
    if low.endswith(".pdf") and re.search(r"scan|picture|image|no text|no readable", message):
        return Refused("ไฟล์นี้เป็นภาพสแกน", f"{name} ไม่มีตัวหนังสือให้อ่าน จึงตอบจากไฟล์นี้ไม่ได้", "ใช้ไฟล์ต้นฉบับที่เลือกตัวหนังสือได้ แล้วเลือกใหม่")
    if open(path, "rb").read(8) == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" or re.search(r"password|encrypt|protected", message) and low.endswith(".pdf"):
        return Refused("ไฟล์นี้มีรหัสผ่าน", f"{name} ถูกล็อกไว้", "เอารหัสผ่านออก บันทึกใหม่ แล้วเลือกอีกครั้ง")
    if re.search(r"no readable data", message):
        return Refused("ไม่พบข้อมูลในไฟล์", f"{name} ว่างเปล่า หรือไม่มีส่วนที่อ่านได้", "")
    return Refused("เปิดไฟล์นี้ไม่ได้", f"{name} อาจเสียหายหรือบันทึกไม่ครบ", "เปิดไฟล์ในแอปเดิม บันทึกใหม่ แล้วเลือกอีกครั้ง")


def _deep(path):
    """Brackets within brackets past any real file: Python in a browser dies of it, and can't say why."""
    depth = 0
    for m in re.finditer(rb"[\[{]+|[\]}]+", open(path, "rb").read()):
        depth = depth + len(m[0]) if m[0][0] in b"[{" else 0 if depth < len(m[0]) else depth - len(m[0])
        if depth > 400:
            return True
    return False


def _check(path):
    low = path.lower()
    if not low.endswith(tuple(READABLE.split())):
        raise _problem(path, "")
    if low.endswith((".json", ".jsonl")) and _deep(path):
        raise _problem(path, "too deep")


_kept = {}  # the last file, read: {path, time, size: its tables}


def _load(path):
    _ready()
    _check(path)
    key = path, os.stat(path).st_mtime_ns, os.path.getsize(path), os.environ.get("ASK_TODAY")
    if key not in _kept:
        got = _read(path)
        _kept.clear()
        _kept[key] = got
    return _kept[key]


def _read(path):
    w = Watch()
    try:
        with w.on():
            data = saver.load(path)
    except (ValueError, OSError, KeyError, IndexError) as e:
        raise _problem(path, str(e))
    if not data:
        raise _problem(path, "no readable data")
    return data, w


def _row_word(path):
    return "รายการที่" if path.lower().endswith((".json", ".jsonl")) else "แถว"


def _at(path, place):
    """(sheet, number as the user finds it)."""
    return {"sheet": place[0], "row": place[1] - (path.lower().endswith((".json", ".jsonl")))}


def _cell(seen, n, f):
    """A cell of the file as it is written there."""
    r, head = seen.lines.get(n), seen.head
    return r[head.index(f)] if r and f in head else seen.t.raw.get(f, {}).get(n, "")


def rows(path, sheet="", row=None, start=0, size=200):
    """A part of a table as it stands in the file, for the screen with the marked rows.

    Gives the table that holds the row (or the first one of that sheet), from `start`, or from just above `row`."""
    _, w = _load(path)
    best = None
    for s in w.tables:
        at = [_at(path, p) for p in s.src]
        near = next((i for i, a in enumerate(at) if (not sheet or a["sheet"] == sheet) and a["row"] == row), None)
        if near is not None or best is None and (not sheet or any(a["sheet"] == sheet for a in at)):
            best = s, at, near
            if near is not None:
                break
    if not best:
        return {"head": [], "rows": [], "start": 0, "count": 0, "tables": []}
    s, at, near = best
    if near is not None:
        start = 0 if near < size - 20 else near - 5
    start = max(0, min(start, max(0, len(s.rows) - 1)))
    skip, several = set(s.totals), len({a["sheet"] for a in at}) > 1
    return {"name": s.name, "head": s.head, "numeric": [f in s.t.calc for f in s.head], "start": start, "count": len(s.rows), "several": several,
            "rows": [{**a, "cells": r, "total": p in skip} for r, a, p in zip(s.rows[start:start + size], at[start:], s.src[start:])],
            "tables": [{"name": x.name, "sheet": _at(path, x.src[0])["sheet"] if x.src else "", "rows": len(x.rows)} for x in w.tables]}


def brief(path, result, table=False):
    """The text that an AI may be given about an answer of ask(), for the user to see first. table: the rows of the file go along (see helper.MOST).

    Gives {text, rows}: rows is how many rows the table holds, and `can` whether they may go along."""
    at = (result["used"] or result["missing"] or [{"sheet": ""}])[0]
    t = rows(path, sheet=at["sheet"], size=helper.MOST) if result["kind"] != "passage" else {"count": 0, "head": []}
    can = 0 < t["count"] <= helper.MOST
    return {"text": helper.brief(result, t if table and can else None), "rows": t["count"], "can": can}


def unseen(sent, answer):
    """Numbers in an AI's answer that were not in the text it was sent."""
    return helper.unseen(sent, answer)


def _odd_cells(path, w):
    """Cells in a column of numbers that hold something else, so that the user knows before the first question."""
    out = []
    for s in w.tables:
        t = s.t
        for f in t.calc:
            have = sum(f in t.num[n] for n in t.rows)
            if have < len(t.rows) * 0.5:
                continue
            for n in t.rows:
                if f not in t.num[n]:
                    out.append({"name": t.base.get(n, n), "column": f, "text": _cell(s, n, f), **(_at(path, s.place[n]) if n in s.place else {"sheet": s.name, "row": None})})
    return out


def _suggest(t):
    """Questions that this table can answer, by its own headings."""
    some, out = [f for f in t.numeric], []
    cost, sale, left, sold = t.money()
    group = next((f for f in t.fields if f not in t.calc and 1 < len(set(t.raw[f].values())) <= max(2, len(t.rows) * 0.6) and len(f) < 20 and not re.search("วัน|เดือน|เวลา|date|หน่วย|หมายเหตุ", f.lower())), None)
    left = left if left and re.search(r"เหลือ|สต็อก|สต๊อก|คลัง|stock|left|on hand", left.lower()) else None
    if left and (cost or sale):
        out.append("มูลค่าสต็อกรวมเท่าไหร่")
        if group:
            out.append(f"แยกมูลค่าตาม{_plain(group)}")
    if left:
        out.append("ตัวไหนเหลือน้อยสุด")
    adds = [f for f in some if not worth.MONEY.search(f) or worth.LINE.search(f)]
    for f in adds[:2]:
        if f != left and len(out) < 3:
            out.append(f"{_plain(f)}รวมเท่าไหร่")
    return (out + ["มีกี่รายการ"])[:4]


def look(path):
    """What is in a file: {"ok": True, "kind": "table" or "document", "rows", "columns", "odd", "suggest", "notes"} or {"ok": False, "title", "text", "help"}."""
    name = os.path.basename(path)
    try:
        data, w = _load(path)
    except Refused as e:
        return {"ok": False, "name": name, "title": e.title, "text": e.text, "help": e.help, "readable": READABLE}
    told = [x for _, d in data for l in getattr(d, "warn", ()) for x in [notes.thai(l)] if x]
    out = {"ok": True, "name": name, "notes": [{"kind": k, "text": x} for k, x in dict.fromkeys(told)]}
    if w.tables:
        odd = _odd_cells(path, w)
        main = max(w.tables, key=lambda s: len(s.t.rows)).t
        return {**out, "kind": "table", "rows": sum(len(s.t.rows) for s in w.tables), "row_word": "รายการ" if path.lower().endswith((".json", ".jsonl")) else "แถว",
                "tables": [{"name": s.name, "rows": len(s.t.rows), "columns": s.head} for s in w.tables], "odd": odd[:50], "odd_count": len(odd), "suggest": _suggest(main)}
    pages = getattr(data[0][1], "count", 0)
    pages = pages if isinstance(pages, int) else 0
    unread = any(isinstance(d, table.Raw) for _, d in data)
    return {**out, "kind": "raw" if unread else "document", "pages": max(0, pages), "suggest": [] if unread else ["สรุปหัวข้อในไฟล์นี้"]}


# ---- a word of the question that 2.0 passes over in silence

_known = re.compile(rf"(?:{thai.WORD.pattern})|(?:{thai.NOT.pattern})|(?:{thai.ALSO.pattern})|(?:{thai.LONG.pattern})|(?:{thai.either(thai.TALK)})")


# 2.0 passes over these as talk or as a unit; in a shop they may just as well be the thing asked about (รถ, บ้าน, กล่อง)
_hollow = set("ไม่ กับ ใคร เลย ค่า อา อะ สิ ซิ คง จำ ตก ไว จบ มัน นี่ เคย อาจ พูด ราว สัก ซัก ข้อ ครั้ง ถาม ตอบ ลอง แถว เลข ตรง รอบ บวก ช่อง ไฟล์ ฮะ น่า แน่ จัง ลืม นึก ไง ส่วน ด้าน เดียว hi ok my we do it i can you all our now this that file data just want need know tell does here".split())
_things = [w for w in thai.TALK if len(w) > 1 and w not in _hollow] + "กล่อง กระป๋อง แผ่น ม้วน ชุด เล่ม ก้อน เส้น แพ็ค".split()


def _maybe_names(t, q):
    """Words of talk, or of units, that a name in the file begins with."""
    k, out = norm(q), []
    names = {norm(t.base.get(n, n)) for n in t.rows}
    heads = {norm(f) for f in [t.first or "", *t.raw]}
    for w in _things:
        for m in re.finditer(re.escape(w), k):
            before = k[:m.start()]
            if re.search(r"(?:กี่|ต่อ|ละ|\d)$", before) or any(w in h and h in k for h in heads) or any(len(x) > len(w) and x in k and w in x for x in _things):
                continue
            if any(x.startswith(w) for x in names) and not all(x.startswith(w) for x in names):
                out.append(w)
                break
    return out


def _run_on(t, q, said):
    """ข้าวเหลือ read as ข้าวเห(นียว): a name's beginning that ran on into the next word of the question. The word that was meant, or ""."""
    k = norm(q)
    names = {n: norm(t.base.get(n, n)) for n in t.rows}
    for w in re.split(r", |without ", said or ""):
        w = norm(w)
        if len(w) < 4 or w in names.values():
            continue
        for m in re.finditer(re.escape(w), k):
            for cut in range(len(w) - 2, 1, -1):
                over = _known.match(k, m.start() + cut)
                if over and over.end() > m.end() and sum(x.startswith(w[:cut]) for x in names.values()) > sum(w in x for x in names.values()):
                    return w[:cut]
    return ""


def _left_over(t, q, said):
    """The pieces of a question that are no name, heading, number or common word, of two letters or more.

    2.0 tells of a word it does not know from three letters on; a word of two (นม, ผง, ชา) it may drop."""
    k, cuts = thai.squeeze(q)
    free = [True] * len(k)

    def take(a, b):
        free[a:b] = [False] * (b - a)
    heads = {norm(x) for f in [t.first or "", *t.raw] for x in (f, _plain(f), *re.split(r"[\s()/]+", f))} - {""}
    told = {norm(x) for x in re.split(r", |without ", said or "")} - {""}
    for w in sorted({h for h in heads if len(h) > 1} | told, key=len, reverse=True):
        for m in re.finditer(re.escape(w), k):
            take(*m.span())
    at = 0
    while at < len(k):  # the longest known word at each place
        if not free[at]:
            at += 1
            continue
        m = _known.match(k, at)
        if m and m.end() > at and all(free[at:m.end()]):
            take(at, m.end())
            at = m.end()
            continue
        at += 1
    out, i = [], 0
    while i < len(k):
        if not free[i]:
            i += 1
            continue
        j = i + 1
        while j < len(k) and free[j] and j not in cuts:
            j += 1
        if k[i:j] != "กี่" and re.search(r"[ก-ฮa-z]", k[i:j]) and (j - i >= 2 or re.search(rf"(?<![A-Za-z0-9]){re.escape(k[i])}(?![A-Za-z0-9])", q, re.I) and k[i].isascii()) and not re.match(r"[ะ-ฺ็-๎]", k[i:]):
            out.append(k[i:j])
        i = j
    return [x for x in out if not any(x in h for h in heads)]


def _meant(t, word):
    """What of the file a word may be the beginning of: [(column or "", value, rows)]; names first, then other columns."""
    def hits(cells, test):
        by = {}
        for n, v in cells.items():
            if v and test(v):
                by.setdefault(v, []).append(n)
        return by
    parts = lambda v: [norm(x) for x in re.split(r"[^\w\u0E00-\u0E7F.]+", v)]
    names = {n: t.base.get(n, n) for n in t.rows}
    texts = {f: v for f, v in t.raw.items() if f not in t.calc}
    for test in (lambda v: any(p.startswith(word) for p in parts(v)), lambda v: len(word) > 1 and word in norm(v)):
        for f, cells in [("", names), *texts.items()]:
            by = hits(cells, test)
            if by and sum(map(len, by.values())) < len(t.rows):
                return [(f, v, rows) for v, rows in by.items()]
    return []


def _spelled(word, q):
    """A word as the user typed it, where norm() has changed it."""
    m = re.search(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, word)), q, re.I)
    return m[0] if m else word


def _ask_back(t, word, q, hits, title=""):
    f = hits[0][0]
    values = [v for _, v, _ in hits]
    shown = values[:8]
    pick = lambda some: {"word": word, "by": f, "values": some}
    options = [{"label": v, "pick": pick([v])} for v in shown]
    if 1 < len(values) <= 60:
        every = {"label": "ทั้งสองอย่าง" if len(values) == 2 else f"ทั้ง {len(values)} อย่าง", "pick": pick(values)}
        options.insert(0 if len(values) > 4 else len(options), every)
    rows, typed = sum(len(r) for _, _, r in hits), _spelled(word, q)
    begins = all(norm(v).startswith(word) for v in values)
    where = f"ช่อง{f}" if f else "ชื่อ"
    text = f"ในไฟล์มี {rows} แถวที่{where}{'ขึ้นต้นด้วย' if begins else 'มี'}คำนี้ จึงยังไม่ตอบเป็นตัวเลข" + (f" (แสดง {len(shown)} จาก {len(values)} ชื่อ)" if len(values) > len(shown) else "")
    return {"title": title or (f"หมายถึง “{values[0]}” ใช่ไหม" if len(values) == 1 else f"“{typed}” หมายถึงตัวไหน"), "text": text, "options": options}


# ---- from the lines of 2.0 and the rows that were seen to an answer

def _label(t, said):
    """The words that chose the rows, each with the column it stands in."""
    out = []
    drop = ""
    for w in re.split(r", ", said):
        if w.startswith("without ") or " without " in w:
            a, _, w = w.partition("without ")
            if a.strip():
                out.append(_label(t, a.strip()))
            drop = "ไม่รวม "
        hit = ""
        for f, cells in t.raw.items():
            v = next((v for v in cells.values() if norm(v) == w), None) if f not in t.calc else None
            if v:
                hit = f"{f} {v}"
                break
        if not hit:
            name = next((t.base.get(n, n) for n in t.rows if norm(t.base.get(n, n)) == w), None)
            part = name or next((m[0] for n in t.rows for m in [re.search(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, w)), t.base.get(n, n), re.I)] if m), w)
            names = list(dict.fromkeys(t.base.get(n, n) for n in t.rows if w in norm(t.base.get(n, n))))
            hit = part if name else f"ที่มีคำว่า {part}" + (f" ({', '.join(names)})" if 0 < len(names) <= 3 else "")
        out.append(drop + hit)
    return ", ".join(dict.fromkeys(out))


def _condition(text):
    """วันที่ 1/3/2569 to 31/3/2569 ('เดือนมีนาคม 2569') in Thai."""
    return re.sub(r"\s*\(“.*?”\)$", "", notes.words(text))


class Answer:
    def __init__(self, path, q, lines, w, pick):
        self.path, self.q, self.low, self.lines, self.w, self.pick = path, q, q.lower(), lines, w, pick
        self.figures, self.notes, self.used, self.missing, self.tables = [], [], {}, [], []
        self.pools, self.fits = {}, []

    def place(self, t, n):
        s = self.w.of(t)
        return _at(self.path, s.place[n]) if s and n in s.place else None

    def name(self, t, n):
        return t.base.get(n, n)

    def add_used(self, t, rows):
        for n in rows:
            self.used[id(t), n] = self.place(t, n)
        self.pools.setdefault(id(t), (t, set()))[1].update(rows)

    def gone(self, t, x, pool, have):
        """Rows that were asked about and have no number for this figure: every one of them, with what the cell says."""
        fields, s, have = t.value(x)[1], self.w.of(t), set(have)
        for n in pool:
            if n in have:
                continue
            f = next((f for f in fields if f not in t.num[n]), None)
            text = (_cell(s, n, f) if s else t.raw.get(f, {}).get(n, "")) if f else ""
            one = {"name": self.name(t, n), "column": f or _formula(x), "text": text, "why": "" if f else "หารด้วย 0 ไม่ได้", **(self.place(t, n) or {"sheet": "", "row": None})}
            if one not in self.missing:
                self.missing.append(one)
            self.pools.setdefault(id(t), (t, set()))[1].add(n)

    def unit(self, t, x, rows):
        """ถุง, when every row of a quantity is counted in it."""
        if x not in t.calc:
            return ""
        f, some = units.column(t)
        if f and x in some:
            v = {" ".join(units.told(t, f).get(n, "").split()) for n in rows}
            return v.pop() if len(v) == 1 else ""
        m = re.search(r"\(([^()]{1,12})\)$", x)
        return m[1] if m and not re.search(r"\d", m[1]) else ""

    def metric(self, t, x):
        if x in t.raw:
            return _plain(x)
        fields = t.value(x)[1]
        if "กำไร" in self.q and "-" in x:
            return "กำไร"
        if any(worth.MONEY.search(f) for f in fields) and "*" in x and "-" not in x and "+" not in x:
            return "ยอดขาย" if re.search(r"ยอดขาย|ขายได้|รายได้", self.q) else "มูลค่า"
        return _formula(x)

    def pool_of(self, t, x, rows):
        """The rows a figure was asked of: those it has and those that lack the number."""
        rows = set(rows)
        for e in reversed(self.w.facts):
            if e.t is t and rows <= set(e.pool):
                return e.pool
        return list(rows)

    def figure(self, line):
        m = LINE.match(line)
        if not m:
            return False
        for e in self.w.sums:
            if any(line.startswith(l) for l in e.lines if not l.startswith(("UNITS", "NOT "))) or any(l.startswith(f"{m['x']}: count {m['n']}, total {m['sum']}") for l in e.lines):
                break
        else:
            return False
        t, got = e.t, dict(e.v)
        u = next((u for u in e.by if units.named(e.x, u) == m["x"]), None) if e.by else None
        rows = [n for n in e.by[u] if n in got] if u is not None else list(got)
        pool = self.pool_of(t, e.x, got) if not e.by else [*got, *(n for n in self.pool_of(t, e.x, got) if n not in got)]
        single = bool(e.x in t.raw and worth.MONEY.search(e.x) and not worth.LINE.search(e.x))  # the price of one
        one = {"metric": self.metric(t, e.x), "formula": _formula(e.x) if e.x not in t.raw else "", "sum": got and sum(got[n] for n in rows), "count": len(rows), "price": single and len(rows) > 1,
               "unit": u if u and not e.twice else "" if e.by else self.unit(t, e.x, rows), "kind": u if e.twice else "", "t": t, "x": e.x, "rows": rows, "got": got, "pool": pool}
        per = re.search(r"; average per (.+?) \(total / (.*?)\) = (-?[\d,.]+)", m["more"])
        size = per and re.search(r"[\d,]+", per[2])
        one["per"] = (per[1], per[3], f"{m['sum']} ÷ {size[0]} {per[1]}" if size else "") if per else None
        gone = re.search(r"; (\d+) rows have no (.+?): tell", m["more"])
        if gone:
            self.notes.append({"kind": "warn", "text": f"มี {gone[1]} แถวที่ไม่รู้{gone[2]} ยอดของแถวนั้นรวมอยู่แล้ว แต่ตัวหารไม่ได้นับ ค่าเฉลี่ยจึงอาจสูงเกินจริง"})
        more = m["more"]
        one["ranked"] = bool(re.search(r"; (?:highest|lowest|high to low|low to high):", more))
        if not any(f["t"] is t and f["x"] == e.x and f["rows"] == rows for f in self.figures):
            self.figures.append(one)
            self.gone(t, e.x, pool, got)
            self.add_used(t, rows)
        return True

    def hits(self, line):
        """คงเหลือ < จุดสั่งซื้อ: 3 rows ... the rows that a condition leaves, worked out once more from the formula itself."""
        m = HITS.match(line)
        if not m:
            return False
        for e in self.w.facts:
            if line in e.lines:
                t, x = e.t, m["x"] + (" > 0" if m["above"] else "")
                x = re.sub(r"(?<![<>=!])=(?!=)", "==", x)
                every = list(e.pool) if not self.w.asked else next((a.rows for a in self.w.asked if a.t is t), e.pool)
                if self.w.asked and (a := next((a for a in self.w.asked if a.t is t), None)) and a.chosen is not None:
                    every = [n for n in every if n in a.chosen]
                try:
                    get, used = t.value(x)
                except (ValueError, SyntaxError):
                    return False
                hit = [n for n in every if get(n)]
                if len(hit) != int(m["n"]):
                    return False
                title = f"{_formula(m['x'])}{' มากกว่า 0' if m['above'] else ''}"
                self.tables.append(self.listed(t, hit, title, used))
                self.gone(t, x, every, [n for n in every if get(n) is not None])
                self.add_used(t, hit)
                self.fits.append((t, hit, title))
                return True
        return False

    def told_rows(self, line):
        """Lines of said.py: the highest of a column with its rows, or the rows where one column is below another."""
        m = re.match(r"(.+?), highest of (\d+): (-?[\d,.]+): (\d+) rows: (.*)", line) or re.match(r"(.+? [<>] .+?): (\d+) rows(?:: (.*))?$", line)
        if not m:
            return False
        for s in self.w.tables:
            t = s.t
            a = next((a for a in self.w.asked if a.t is t), None)
            pool = list(t.rows) if a is None else a.rows
            sc = t.asked[1]
            if sc is not None and sc.rows is not None:
                pool = [n for n in pool if n in sc.rows]
            x = m[1]
            try:
                get, used = t.value(x)
            except (ValueError, SyntaxError):
                continue
            if "highest of" in line:
                v = {n: get(n) for n in pool if get(n) is not None}
                hit = [n for n in v if v[n] == max(v.values())] if v else []
                if len(hit) != int(m[4]):
                    continue
            else:
                v = {n: get(n) for n in pool if get(n) is not None}
                hit = [n for n in v if v[n]]
                if len(hit) != int(m[2]):
                    continue
            self.tables.append(self.listed(t, hit, f"{x} มากสุด" if "highest of" in line else _formula(x), used))
            self.gone(t, x, pool, v)
            self.add_used(t, hit)
            self.fits.append((t, hit, self.tables[-1]["title"]))
            return True
        return False

    def listed(self, t, rows, title, fields=()):
        s = self.w.of(t)
        head = [t.first or "ชื่อ", *(fields or t.fields)]
        cells = lambda n: [self.name(t, n), *((_cell(s, n, f) if s else t.raw[f].get(n, "")) for f in head[1:])]
        return {"title": title, "count": len(rows), "head": head, "rows": [cells(n) for n in rows[:100]], "more": max(0, len(rows) - 100), "numeric": [False] + [f in t.calc for f in head[1:]]}

    def grouped(self):
        seen = set()
        for e in self.w.groups:
            key = id(e.t), e.by, tuple(e.x), tuple(e.names)
            if key in seen or not any(l in self.lines for l in e.lines[:1]):
                continue
            seen.add(key)
            t = e.t
            got = [t.value(x)[0] for x in e.x]
            split = [units.kinds(t, x, e.names) for x in e.x]
            if not e.x:
                table_ = {"title": f"แยกตาม{_plain(e.by)}", "count": len(e.kinds), "head": [e.by, "จำนวนแถว"], "rows": [[k, str(len(r))] for k, r in sorted(e.kinds.items(), key=lambda x: -len(x[1]))[:100]], "more": max(0, len(e.kinds) - 100), "numeric": [False, True]}
                self.tables.append(table_)
                self.add_used(t, e.names)
                continue
            mean = bool(MEAN.search(self.low))
            val = {n: [g(n) for g in got] for n in e.names}

            def cell(rows, i):
                each = [(u, [val[n][i] for n in r if n in some and val[n][i] is not None]) for some in [set(rows)] for u, r in split[i].items()] if split[i] else [("", [val[n][i] for n in rows if val[n][i] is not None])]
                each = [(u, v) for u, v in each if v]
                text = "; ".join(f"{fmt(sum(v) / len(v) if mean else sum(v))} {u}".strip() for u, v in each) or "ไม่มีตัวเลข"
                have = sum(len(v) for _, v in each)
                return text + (f" (ขาด {len(rows) - have} แถว)" if have < len(rows) else "")
            size = lambda rows: sum(val[n][0] or 0 for n in rows) if not split[0] else len(rows)
            if mean and not split[0]:
                size = lambda rows: (lambda v: sum(v) / len(v) if v else float("-inf"))([val[n][0] for n in rows if val[n][0] is not None])
            kinds = sorted(e.kinds.items(), key=lambda x: -size(x[1]))
            if LOW.search(self.low) and not HIGH.search(self.low):
                kinds.reverse()
            self.tables.append({"title": f"{self.metric(t, e.x[0])}{'เฉลี่ย' if mean else ''} แยกตาม{_plain(e.by)}", "formula": _formula(e.x[0]) if e.x[0] not in t.raw else "", "count": len(kinds), "head": [e.by, "แถว", *(self.metric(t, x) for x in e.x)],
                                "rows": [[k, str(len(r)), *(cell(r, i) for i in range(len(e.x)))] for k, r in kinds[:100]], "more": max(0, len(kinds) - 100), "numeric": [False, True] + [True] * len(e.x)})
            if not any(split):
                self.tables[-1]["sum"] = ["รวม", str(len(e.names)), *(fmt((sum(v) / len(v) if mean else sum(v)) if v else 0) for i in range(len(e.x)) for v in [[val[n][i] for n in e.names if val[n][i] is not None]])]
                self.tables[-1]["sum"][0] = "เฉลี่ยทั้งหมด" if mean else "รวม"
            for i, x in enumerate(e.x):
                self.gone(t, x, e.names, [n for n in e.names if val[n][i] is not None])
            self.add_used(t, [n for n in e.names if val[n][0] is not None])

    def told_groups(self):
        """A table of groups that said.py makes by itself (ฟาร์มเอหรือฟาร์มบีเหลือมากกว่ากัน): its lines as they are."""
        for i, l in enumerate(self.lines):
            m = re.match(r"GROUPS by (.+?): (\d+), over (\d+) rows", l)
            if not m or i + 1 >= len(self.lines) or "|" not in self.lines[i + 1]:
                continue
            by = next((f for s in self.w.tables for f in s.t.raw if f == m[1]), None)
            if not by or any(t["head"][0] == by and "แยกตาม" in t["title"] for t in self.tables):
                continue
            t = next(s.t for s in self.w.tables if by in s.t.raw)
            head, rows, total, more = self.lines[i + 1].split("|"), [], None, ""
            for x in self.lines[i + 2:]:
                if x.count("|") == len(head) - 1:
                    c = x.split("|")
                    total = ["รวม", *c[1:]] if c[0] == "(all)" else total
                    rows += [c] if c[0] != "(all)" else []
                elif (d := re.match(r"(.+) is more by (.+)", x)):
                    more = f"{d[1]} มากกว่าอยู่ {d[2]}"
                elif x.startswith(("Another", "GROUPS")):
                    break
            names = [re.sub(r"^(?:total|average) ", "", h) for h in head[2:]]
            self.tables.append({"title": f"{', '.join(map(_plain, names))} แยกตาม{_plain(by)}", "count": len(rows), "head": [by, "แถว", *names], "rows": rows[:100], "more": max(0, len(rows) - 100), "numeric": [False] + [True] * (len(head) - 1), **({"sum": total} if total else {}), "said": more})
            kinds = {r[0] for r in rows}
            some = [n for n in t.rows if t.raw[by].get(n) in kinds]
            a = next((a for a in self.w.asked if a.t is t and a.chosen), None)
            some = [n for n in some if not a or n in a.chosen]
            if str(len(some)) != m[3]:
                self.notes.append({"kind": "warn", "text": "ระบุแถวที่ใช้ของตารางนี้ได้ไม่ครบ"})
            self.add_used(t, some)
            for f in names:
                if f in t.calc:
                    self.gone(t, f, some, [n for n in some if f in t.num[n]])

    def scope(self):
        """Which rows the answer is about: all of the file, or those with such a name or condition."""
        if not self.pools:
            return None
        used = sum(len(rows) for _, rows in self.pools.values())
        seen = [self.w.of(t) for t, _ in self.pools.values()]
        if None in seen:
            return {"all": False, "label": "ตารางในเอกสาร", "asked": used, "of": None, "counted": len(self.used)}
        every = sum(len(s.names) for s in seen)
        said = []
        if self.pick:
            v = self.pick.get("values") or []
            said.append((f"{self.pick['by']} " if self.pick.get("by") else "") + ", ".join(v[:4]) + (f" และอีก {len(v) - 4}" if len(v) > 4 else "") if v else "")
        said += [_condition(c) for c in self.w.conditions]
        said += [title for _, _, title in self.fits]
        for l in self.lines:
            m = re.match(r"only the \d+ of \d+ rows where (.+?)\. Every figure", l) or re.match(r"from here on only the \d+ rows where (.+):$", l)
            if m:
                said.append(notes.words(m[1]))
            m = re.match(r"only the sheets named in the question: (.+?) \(of", l)
            if m:
                said.append(f"แผ่น {m[1]}")
        for t, rows in self.pools.values():
            a = next((a for a in self.w.asked if a.t is t), None)
            sc = t.asked[1]
            text = a.said if a and a.said else sc.said if sc is not None and sc.rows is not None else ""
            if text and not (self.pick and self.pick.get("values")):
                said.append(_label(t, text))
            elif a and a.exact and len(rows) < len(a.rows) and not text and not (self.pick and self.pick.get("values")):
                said.append(", ".join(dict.fromkeys(self.name(t, n) for n in a.exact[:5])))
        whole = used == every and len(self.w.tables) == len(seen)
        part = used < every
        names = ", ".join(s.name for s in seen if s.name) if len(self.w.tables) > len(seen) else ""
        label = ", ".join(x for x in dict.fromkeys(said) if x)
        if part and not label:  # rows were left out, and nothing above tells why: say their names
            some = [self.name(t, n) for t, rows in self.pools.values() for n in rows]
            label = ", ".join(dict.fromkeys(some[:4])) + (f" และอีก {len(some) - 4}" if len(some) > 4 else "")
        return {"all": whole, "label": ("" if whole else label) or ("ทั้งไฟล์" if whole else f"ตาราง {names}".strip()), "table": names, "asked": used, "of": every, "counted": len(self.used)}

    def read_notes(self, counted=False):
        skip_price = any(f["price"] and not f.get("show_sum") for f in self.figures)
        for l in self.lines:
            x = notes.thai(l)
            if not x:
                continue
            kind, text = x
            if (skip_price or counted) and "ราคาต่อหน่วย บวกกันแล้ว" in text:
                continue  # no such sum is shown
            if text and {"kind": kind, "text": text} not in self.notes:
                self.notes.append({"kind": kind, "text": text, **({"raw": True} if notes.is_english(text) else {})})


def _value(a, f):
    """How one figure is shown: a sum, an average, a count of rows, the first rows of an order, or each price by itself."""
    low, got, t = a.low, f["got"], f["t"]
    v = [(n, got[n]) for n in f["rows"]]
    title = f["metric"] + (f" ({f['kind']})" if f["kind"] else "")
    if re.search(r"สุด|อันดับ|เรียง|ไหน|ใกล้หมด", low) and f["ranked"] or re.search(r"สุด|อันดับ|ใกล้หมด", low) and len(v) > 1:
        down = not (LOW.search(low) and not HIGH.search(low)) and "ใกล้หมด" not in low and "จากน้อย" not in low
        v = sorted(v, key=lambda x: x[1], reverse=down)
        m = re.search(r"(\d+)\s*(?:อันดับ|ตัว|รายการ|ชิ้น|อย่าง)|(?:อันดับ|top)\s*(\d+)", low)
        k = min(max(int(m[1] or m[2]) if m else 5, 1), 50)
        tied = [n for n, y in v if y == v[0][1]]
        k = max(k, min(len(tied), 50))
        return {"kind": "order", "title": f"{title}{'มากสุด' if down else 'น้อยสุด'}", "value": a.name(t, tied[0]) if len(tied) == 1 else f"{len(tied)} รายการเท่ากัน", "small": f"{fmt(v[0][1])} {f['unit']}".strip(),
                "rows": [[a.name(t, n), f"{fmt(y)} {f['unit']}".strip()] for n, y in v[:k]], "more": len(v) - min(k, len(v))}
    if f["price"] and not MEAN.search(low) and not (ADD.search(low) and norm(_plain(f["x"])) in norm(a.q)):
        v = sorted(v, key=lambda x: -x[1])
        return {"kind": "each", "title": f"{title} ของแต่ละแถว", "value": "", "small": "เป็นราคาต่อหน่วย จึงไม่บวกรวมกัน", "rows": [[a.name(t, n), fmt(y)] for n, y in v[:50]], "more": max(0, len(v) - 50)}
    f["show_sum"] = f["price"] and not MEAN.search(low)
    if MEAN.search(low):
        if f["per"]:
            return {"kind": "mean", "title": f"{title}เฉลี่ยต่อ{f['per'][0]}", "value": f["per"][1], "small": f["unit"], "how": f["per"][2]}
        return {"kind": "mean", "title": f"{title}เฉลี่ยต่อแถว", "value": fmt(f["sum"] / f["count"]), "small": f["unit"]}
    return {"kind": "sum", "title": title + ("รวม" if f["count"] > 1 and "รวม" not in title else ""), "value": fmt(f["sum"]), "small": f["unit"]}


def _document(a):
    """A passage of a document, as it stands in the file."""
    out, head = [], ""
    for l in a.lines[1:]:
        if not l.strip() or notes.thai(l) or re.match(r"(?:The (?:parts|whole|same|items)|Headings,|CHECK|Say in|INCOMPLETE|\d+ (?:parts|records); best)", l):
            continue
        out.append(l)
    return out


def ask(path, question, pick=None):
    """One question. pick: the "pick" of an option that the user chose after a "clarify" answer; {"word": "", "all": True} means the whole file."""
    q = re.sub(r"\s+", " ", str(question).translate(figures.DIGITS)).strip()
    base = {"question": str(question).strip(), "kind": "none", "title": "", "text": "", "figures": [], "tables": [], "passages": [], "scope": None, "used": [], "missing": [], "unsure": [], "notes": [], "options": [], "row_word": _row_word(path), "complete": True}
    if not q:
        return {**base, "title": "พิมพ์คำถามก่อน"}
    if not os.path.isfile(path):
        return {**base, "title": "ไม่พบไฟล์", "text": "เลือกไฟล์ใหม่อีกครั้ง"}
    try:
        _check(path)
    except Refused as e:
        return {**base, "title": e.title, "text": e.text, "notes": [{"kind": "stop", "text": e.help}] if e.help else []}
    asked, chosen, pick = q, None, pick or {}
    word, values = pick.get("word", ""), pick.get("values") or []
    if word and (values or pick.get("all")):
        q = re.sub(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, word)), f" {values[0]} " if len(values) == 1 and not pick.get("by") else " ", q, count=1, flags=re.I).strip()
        q = q or "มีกี่รายการ"
    if values:
        chosen = pick.get("by", ""), set(values)
    lines, w = _run(path, q, chosen)
    a = Answer(path, q, lines, w, pick)
    first = lines[1] if len(lines) > 1 else lines[0]
    if lines[0].startswith("NO DATA") and not w.tables:
        try:
            _load(path)
        except Refused as e:
            return {**base, "title": e.title, "text": e.text, "notes": [{"kind": "stop", "text": e.help}] if e.help else []}
        return {**base, "title": "ตอบคำถามนี้จากไฟล์ไม่ได้", "text": notes.words(lines[0].split(":", 1)[-1])}

    # 1. a word that no row was chosen by
    for e in w.asked:
        if e.exact and not e.said:
            e.left = _left_over(e.t, e.q, ", ".join(norm(e.t.base.get(n, n)) for n in e.exact))
        else:
            e.left = _left_over(e.t, e.q, e.said)
    silent = [] if pick.get("all") else [(e, x) for e in w.asked for x in e.left if x not in e.odd]
    if not pick:
        silent += [(e, x) for e in w.asked if not e.said and not e.exact for x in [*_maybe_names(e.t, e.q), *(m.lower() for m in re.findall(r"(?<![A-Za-z0-9])[AI](?![A-Za-z0-9])", asked))] if x not in e.left]
        silent = [(e, x) for e in w.asked for x in [_run_on(e.t, e.q, e.said)] if x] + silent
    exact = []
    for e, x in silent:  # a word that is a whole cell of one column (สีดำ, ไซซ์ M) is not in doubt
        full = e.t if not w.of(e.t) else _load(path)[1].tables[w.tables.index(w.of(e.t))].t
        for f, cells in full.raw.items():
            v = {c for c in cells.values() if norm(c) == x} if f not in full.calc else set()
            if v:
                exact.append((x, f, v))
                break
        else:
            break
    for e, x in silent[:1]:  # ขาวหรือดำ: the other colour was chosen already, so both are meant
        for part in map(norm, re.split(", ", e.said)) if exact else []:
            v = {c for c in full.raw.get(exact[0][1], {}).values() if norm(c) == part}
            if v:
                exact.append((part, exact[0][1], v))
                silent.append((e, part))
    if exact and len(exact) == len(silent) and len({f for _, f, _ in exact}) == 1 and not pick:
        rest = asked
        for x, _, _ in exact[1:]:
            rest = re.sub(r"(?:กับ|และ|หรือ)?\s*" + re.escape(_spelled(x, asked)), " ", rest, count=1, flags=re.I)
        out = ask(path, rest, {"word": exact[0][0], "by": exact[0][1], "values": sorted(set().union(*(v for _, _, v in exact)))})
        out["question"] = asked
        return out
    for e, x in silent:
        seen = w.of(e.t)
        full = _load(path)[1].tables[w.tables.index(seen)].t if seen else e.t
        hits = _meant(full, x)
        if hits and not e.said and not e.exact and not values and (re.search(r"ทุก\s*" + re.escape(x), e.q) or re.search(re.escape(x) + r"\s*(?:ทุก|ทั้งหมด)", e.q)):
            every = ask(path, asked, {"word": x, "by": hits[0][0], "values": [v for _, v, _ in hits]})  # นมทั้งหมด: every one of them
            every["notes"].insert(0, {"kind": "info", "text": f"นับทุกชื่อที่มีคำว่า “{_spelled(x, asked)}”"})
            return every
        picked = set(e.chosen or ()) if e.said and not _run_on(e.t, e.q, e.said) else set()
        if hits and picked and picked <= {n for _, _, rows in hits for n in rows}:
            continue  # ยาแก้แพ้: each row chosen by แก้แพ้ has ยา too
        if hits:
            back = _ask_back(full, x, asked, hits)
            whole = ask(path, asked, {"word": x, "all": True}) if not values else None
            out = {**base, "kind": "clarify", **back, "options": [*back["options"], {"label": f"ไม่ใช้คำว่า “{_spelled(x, asked)}” เลือกแถว" if e.said or e.exact or w.conditions else "ทั้งไฟล์", "pick": {"word": x, "all": True}}]}
            if whole and whole["kind"] == "figure" and len(whole["figures"]) == 1:
                out["whole"] = {k: whole[k] for k in ("figures", "scope", "missing", "complete")}
                out["whole"]["pick"] = {"word": x, "all": True}
            return out

    # 2. figures, conditions and groups, each with its rows
    for l in lines[1:]:
        a.figure(l) or a.hits(l) or a.told_rows(l)
    a.grouped()
    a.told_groups()
    _narrow(a)
    for s in w.tables:  # the condition left rows whose cell can't be read: they may belong
        for e in [e for e in w.unsure if e.t is s.t]:
            base["unsure"].append({"name": a.name(e.t, e.row), "column": e.field, "text": _cell(s, e.row, e.field), **(a.place(e.t, e.row) or {"sheet": "", "row": None})})

    stopped = [x for l in lines for x in [notes.thai(l)] if x and x[0] == "stop"]
    if stopped and not a.figures and not a.tables:
        return _refused(path, asked, base, lines, w, stopped, pick)

    counted = MANY.search(a.low)
    shown = []
    kinds = _kinds(a, w)
    if counted and re.search(r"กี่\s*(?:คน|ท่าน)", a.low) and any("คน" in f for s in w.tables for f in s.t.calc):
        counted = None  # a column says how many people
    if kinds:
        a.tables = []
    plain = {id(e.t): e for e in w.asked if not (e.said or e.exact)}
    if kinds:
        shown = kinds
    elif counted and len(plain) > 1 and len(plain) == len({id(e.t) for e in w.asked}) and not a.tables and not w.conditions:
        a.figures, a.missing, a.used, a.pools = [], [], {}, {}
        for e in plain.values():  # several tables, and none of them named
            a.add_used(e.t, e.rows)
            shown.append({"kind": "count", "title": f"จำนวนรายการ ตาราง {w.of(e.t).name if w.of(e.t) else ''}".strip(), "value": f"{len(e.rows):,}", "small": "รายการ"})
    elif counted and len(a.fits) == 1:
        a.figures = []
        shown = [{"kind": "count", "title": "จำนวนรายการ", "value": f"{len(a.fits[0][1]):,}", "small": "รายการ"}]
    elif counted and w.asked and not a.tables:
        e = w.asked[-1]
        pool = next((f.pool for f in reversed(w.facts) if f.t is e.t), None) or (sorted(e.chosen, key=e.rows.index) if e.chosen else e.rows)
        a.figures, a.missing, a.used, a.pools = [], [], {}, {}
        a.add_used(e.t, pool)
        shown = [{"kind": "count", "title": "จำนวนรายการ", "value": f"{len(pool):,}", "small": "รายการ"}]
        if re.search(r"กี่\s*(?:ชนิด|แบบ|ประเภท)", a.low):
            a.notes.append({"kind": "warn", "text": "ไม่มีช่องชื่อนี้ในไฟล์ จึงนับตามแถว ไม่ได้นับตามชนิด"})
        different = len({a.name(e.t, n) for n in pool})
        if different < len(pool):
            a.notes.append({"kind": "info", "text": f"บางชื่อมีหลายแถว นับชื่อไม่ซ้ำได้ {different:,} ชื่อ"})
    elif a.figures:
        some = a.figures
        named = [f for f in some if norm(_plain(f["x"])) in norm(asked)] if len(some) > 1 and not any(f["formula"] for f in some) else []
        if named and len(named) < len(some) and not re.search(r"ราคา|ทุน", asked):
            keep = {id(f) for f in named}
            a.figures = [f for f in some if id(f) in keep]
            a.missing, a.used, a.pools = [], {}, {}
            for f in a.figures:
                a.gone(f["t"], f["x"], f["pool"], f["got"])
                a.add_used(f["t"], f["rows"])
        for f in a.figures:
            s = _value(a, f)
            s["formula"] = f["formula"]
            shown.append(s)
        if re.search(r"อะไรบ้าง|ตัวไหนบ้าง|รายการไหน|อันไหนบ้าง|มีอะไร|ใครบ้าง", a.low) and len(a.figures) == 1 and shown[0]["kind"] == "sum" and len(a.figures[0]["rows"]) > 1:
            f = a.figures[0]  # which ones, and not how much: the rows come first
            a.tables.append(a.listed(f["t"], f["rows"], "แถวที่ตรงกับคำถาม", f["t"].value(f["x"])[1]))
    elif not a.tables:
        shown = _cells(a, w) or ([] if a.tables else _whole(a, w))

    options = _ranked(a, w, shown)
    a.read_notes(bool(counted or kinds))
    base.update(figures=shown, tables=a.tables, scope=a.scope(), used=sorted((x for x in a.used.values() if x), key=lambda x: (x["sheet"], x["row"])), missing=a.missing, notes=a.notes)
    base["complete"] = not (a.missing or base["unsure"]) 
    base["options"] = options
    if shown or a.tables:
        _other_column(a, w, asked, base["notes"])
        _no_money(a, shown, base["notes"])
        if base["scope"] and base["scope"].get("table") and len(a.pools) < len(w.tables) and norm(base["scope"]["table"]) not in norm(asked) and not any("แผ่นอื่น" in n["text"] for n in base["notes"]):
            base["notes"].append({"kind": "info", "text": f"ไฟล์นี้มี {len(w.tables)} ตาราง คำตอบนี้มาจากตาราง {base['scope']['table']} เท่านั้น"})
        loose = [x for e in w.asked for x in e.left] if not pick.get("all") else []
        if loose:
            base["notes"].insert(0, {"kind": "warn", "text": f"ไม่พบ “{'”, “'.join(_spelled(x, asked) for x in dict.fromkeys(loose))}” ในไฟล์ จึงไม่ได้ใช้คำนี้เลือกแถว"})
        return {**base, "kind": "figure" if shown else "table", "title": shown[0]["title"] if shown else a.tables[0]["title"]}

    # 3. writing: a document, or rows with nothing worked out
    if not w.tables:
        said = _document(a)
        if said:
            return {**base, "kind": "passage", "title": "ส่วนของไฟล์ที่ใกล้คำถามที่สุด", "passages": said[:60], "notes": [{"kind": "info", "text": "ข้อความนี้ยกมาจากไฟล์ตรงๆ ยังไม่มี AI ช่วยสรุปหรือเช็คว่าตอบคำถามหรือเปล่า"}] + a.notes}
    names = list(dict.fromkeys(s.t.base.get(n, n) for s in w.tables for n in s.names))
    return {**base, "title": "ยังไม่เข้าใจคำถามนี้", "text": "ลองบอกชื่อสินค้า ชื่อช่อง หรือสิ่งที่อยากรู้ เช่น รวมเท่าไหร่ เหลือกี่ชิ้น", "options": [{"label": x, "ask": x} for s in w.tables[:1] for x in _suggest(s.t)], "notes": a.notes, "names": names[:12]}


def _kinds(a, w):
    """มีกี่สาขา: how many different values a column has."""
    k = norm(a.q)
    for s in w.tables:
        t = s.t
        for f in [*(f for f in t.raw if f not in t.calc), t.first]:
            h = norm(_plain(f or ""))
            if len(h) < 2 or h in ("รายการ", "ชื่อ") or not (re.search("กี่" + re.escape(h), k) or re.search(re.escape(h) + "(?:มี)?(?:ทั้งหมด)?กี่(?:ชนิด|แบบ|ประเภท|อย่าง)", k)):
                continue
            e = next((e for e in w.asked if e.t is t), None)
            rows = (sorted(e.chosen, key=e.rows.index) if e.chosen else e.rows) if e else list(t.rows)
            pool = next((x.pool for x in reversed(w.facts) if x.t is t), None) or rows
            cells = {n: " ".join((_cell(s, n, f) or "").split()) for n in pool}
            by = Counter(v for v in cells.values() if v)
            a.figures, a.missing, a.used, a.pools = [], [], {}, {}
            a.add_used(t, [n for n in pool if cells[n]])
            a.pools[id(t)][1].update(pool)
            a.missing = [{"name": a.name(t, n), "column": f, "text": "", "why": "", **(a.place(t, n) or {"sheet": "", "row": None})} for n in pool if not cells[n]]
            return [{"kind": "kinds", "title": f"{_plain(f)}ที่ไม่ซ้ำกัน", "value": f"{len(by):,}", "small": "", "rows": [[v, f"{c} แถว"] for v, c in by.most_common(50)], "more": max(0, len(by) - 50), "formula": ""}]
    return []


def _ranked(a, w, shown):
    """ขายดีสุด in a list of sales: 2.0 orders single rows. Say so, and offer the question that adds the same things up first."""
    if not re.search(r"สุด|อันดับ", a.low) or any("แยกตาม" in t["title"] for t in a.tables) or any(f["kind"] == "count" for f in shown):
        return []
    for s in w.tables:
        t = s.t
        if id(t) not in a.pools:
            continue
        rows = a.pools[id(t)][1]
        texts = [f for f in t.raw if f not in t.calc and not re.search("วัน|เดือน|เวลา|หน่วย|date", f.lower())]
        twice = [f for f in texts if 1 < len({t.raw[f].get(n) for n in rows}) < len(rows)]
        again = len({a.name(t, n) for n in rows}) < len(rows)
        asks = [f for f in twice if re.search(re.escape(norm(_plain(f))) + "(?:อะไร|ไหน|ใด|ตัวไหน)", norm(a.q))]
        if not again and not asks:
            if not shown:
                a.notes.append({"kind": "warn", "text": "ยังจัดอันดับตามคำถามนี้ไม่ได้ ด้านล่างเป็นแถวที่ตรงกับคำถามเท่านั้น"})
            return []
        x = next((f["x"] for f in a.figures if f["x"] in t.raw), None) or next((f for f in t.numeric if worth.LINE.search(f)), None) or next((f for f in t.numeric if not worth.MONEY.search(f)), None)
        by = (asks + [t.first] * bool(again and t.first and not re.search("วัน|date", t.first.lower())) + twice)[:3]
        what = f"{_plain(by[0])}เดียวกัน" if by else "ชื่อเดียวกัน"
        a.notes.append({"kind": "warn", "text": ("นี่คือการเรียงทีละแถว" if shown else "ด้านล่างเป็นแถวที่ตรงกับคำถาม ยังไม่ได้จัดอันดับ") + f" ยังไม่ได้รวมยอดของ{what}หลายแถวเข้าด้วยกัน" + (" กดคำถามด้านล่างเพื่อรวมก่อน" if x and by else "")})
        for f in shown:
            f["title"] += " (ทีละแถว)"
        said = next((e.said for e in w.asked if e.t is t and e.said), "")
        return [{"label": y, "ask": y} for f in dict.fromkeys(by) if x for y in [f"แยก{_plain(x)}ตาม{_plain(f)}{' ' + said if said and 'without' not in said else ''}"]]
    return []


def _no_money(a, shown, told):
    if re.search(r"เป็นเงิน|มูลค่า|คิดเป็นเงิน", a.low) and not a.figures and (shown or a.tables) and not any(t.get("formula") for t in a.tables):
        told.append({"kind": "warn", "text": "ยังไม่ได้คูณราคากับจำนวนให้ ตัวเลขที่แสดงเป็นค่าในช่องตามไฟล์ ลองถามว่า “มูลค่าสต็อก” แล้วตามด้วยชื่อ"})
    if re.search(r"รวม.*อันดับ|อันดับ.*รวม", a.low) and any(f["kind"] == "order" for f in shown):
        told.append({"kind": "warn", "text": "แสดงอันดับให้ แต่ยังไม่ได้บวกเฉพาะอันดับที่ถามเข้าด้วยกัน"})


def _other_column(a, w, asked, told):
    """A column that the question names in full, and a figure that comes from another one."""
    k = norm(asked)
    for s in w.tables:
        t = s.t
        mine = [f for f in a.figures if f["t"] is t]
        if not mine:
            continue
        used = {c for f in mine for c in t.value(f["x"])[1]}
        full = [f for f in t.calc if len(norm(_plain(f))) > 3 and norm(_plain(f)) in k]
        full = [f for f in full if not any(f != g and norm(_plain(f)) in norm(_plain(g)) for g in full)]
        if full and not used & set(full) and not any(norm(_plain(f)) in norm(_plain(u)) for f in full for u in used):
            told.append({"kind": "warn", "text": f"คำถามพูดถึงช่อง “{full[0]}” แต่ตัวเลขนี้มาจากช่อง {' และ '.join(sorted(used))}"})


def _narrow(a):
    """A condition chose some rows, and the sum under it is of more rows than those: the sum is made again, of the chosen rows."""
    if len(a.fits) != 1:
        if len(a.fits) > 1 and a.figures:
            a.notes.append({"kind": "warn", "text": "คำถามมีหลายเงื่อนไข ยอดรวมที่แสดงอาจนับแถวที่ไม่ตรงทุกเงื่อนไข"})
        return
    t, hit, _ = a.fits[0]
    for f in a.figures:
        if f["t"] is t and set(f["rows"]) - set(hit):
            f["rows"] = [n for n in f["rows"] if n in set(hit)]
            f["pool"] = [n for n in f["pool"] if n in set(hit)]
            f["count"], f["sum"] = len(f["rows"]), sum(f["got"][n] for n in f["rows"])
    a.figures = [f for f in a.figures if f["count"]]
    a.pools, a.used = {}, {}
    a.add_used(t, hit)
    a.pools[id(t)][1].update(hit)


def _amounts(t):
    """The columns that may be added up: not prices of one."""
    return [f for f in t.calc if not (worth.MONEY.search(f) and not worth.LINE.search(f))]


def _amount(a, t):
    """The one column that กี่ชิ้น or เท่าไหร่ can mean when the question names none."""
    some = _amounts(t)
    count = [f for f in some if re.search(r"จำนวน(?!เงิน)|เหลือ|สต็อก|สต๊อก|qty|quantity|stock", f.lower())]
    if re.search(r"กี่(?!\s*(?:บาท|วัน|เดือน|ปี|คน|ครั้ง|โมง))|เหลือ|จำนวน(?!เงิน)", a.low):
        return count[0] if len(count) == 1 else None
    if re.search(r"ราคา|ทุน|ใคร|ที่ไหน|เมื่อ|อะไร|ไหม|price|cost", a.low):
        return None
    return some[0] if len(some) == 1 else None


_bare = re.compile(r"(?:ตอนนี้|ของ|สินค้า|คงเหลือ|เหลือ|รวม|ทั้งหมด|ทั้งไฟล์|เท่าไหร่|เท่าไร|กี่(?:ชิ้น|ตัว|อัน|บาท)|ยอด|จำนวน|มี|จ่าย|ขาย|ได้|ไป|อยู่|ใช้|เงิน|ขอ|หน่อย|ครับ|คับ|ค่ะ|คะ|นะ|แล้ว|ๆ|\s|\?)+")


def _whole(a, w):
    """A date or a condition chose the rows and the question names no column, or there is but one thing to add up: that one."""
    e = w.asked[-1] if w.asked else None
    if not e or e.left or e.odd or len(w.tables) > 1 or not (w.conditions or _bare.fullmatch(a.low.strip())):
        return []
    f = _amount(a, e.t)
    if not f or re.search(r"สุด|อันดับ|เฉลี่ย|กว่ากัน|ต่าง|ไม่|ยกเว้น|เปอร์เซ็นต์|%", a.low):
        return []
    a.notes.append({"kind": "warn", "text": f"คำถามไม่ได้บอกชื่อช่อง คำตอบนี้บวกจากช่อง {f}"})
    return _sum_of(a, e.t, e.rows, [f], 1)


def _sum_of(a, t, rows, fields, least=2):
    """Several rows were found for one word, and 2.0 left the adding up to an AI: one column of amounts is added here."""
    sums = [f for f in fields if f in t.calc and not (worth.MONEY.search(f) and not worth.LINE.search(f))]
    if len(rows) < least or len(sums) != 1:
        return []
    if re.search(r"กว่ากัน|ต่างกัน|ต่างจาก|เทียบ|กว่า.+เท่า|สุด|อันดับ", a.low):
        a.notes.append({"kind": "warn", "text": "ยังเทียบหรือจัดอันดับตามคำถามนี้ไม่ได้ ด้านล่างเป็นแถวที่ตรงกับคำถามเท่านั้น"})
        return []
    f, out = sums[0], []
    have = [n for n in rows if f in t.num[n]]
    mean = MEAN.search(a.low)
    for u, some in (units.kinds(t, f, rows) or {a.unit(t, f, rows): rows}).items():
        v = [t.num[n][f] for n in some if f in t.num[n]]
        if v:
            out.append({"kind": "mean" if mean else "sum", "title": _plain(f) + ("เฉลี่ยต่อแถว" if mean else "รวม"), "value": fmt(sum(v) / len(v) if mean else sum(v)), "small": u or "", "formula": ""})
    a.used, a.pools = {}, {}
    a.add_used(t, have)
    a.gone(t, f, rows, have)
    return out


def _cells(a, w):
    """A row by its name: the cells asked for, as they are written."""
    out = []
    for e in w.asked:
        rows = [n for s in w.shown if s.t is e.t for n in s.names]
        sure = list(dict.fromkeys(e.exact or (sorted(e.chosen, key=e.rows.index) if e.chosen else [])))
        if not rows or not sure:
            continue
        t, seen = e.t, w.of(e.t)
        want = next((x.fields for x in w.wanted if x.t is t), [])
        k = norm(a.q)
        said = [f for f in t.fields if len(norm(_plain(f))) > 1 and norm(_plain(f)) in k]
        # wanted() gives every number when it finds no column in the question: then the whole row is shown
        fields = said or (want if want and want != t.numeric[:4] else [])
        if not any(f in _amounts(t) for f in fields) and (f := _amount(a, t)) and not (said and not re.search("กี่|เหลือ", a.low)):
            a.notes += [] if said else [{"kind": "info", "text": f"อ่านคำถามเป็นช่อง {f}"}]
            fields = [f]
        a.add_used(t, sure)
        if len(sure) == 1 and len(fields) == 1:
            f, n = fields[0], sure[0]
            text = _cell(seen, n, f) if seen else t.raw[f].get(n, "")
            if f in t.num[n] or f not in t.calc:
                out.append({"kind": "cell", "title": f"{_plain(f)} ของ {a.name(t, n)}", "value": fmt(t.num[n][f]) if f in t.num[n] else text or "ว่าง", "small": a.unit(t, f, [n]), "formula": ""})
            else:
                a.gone(t, f, [n], [])
                del a.used[id(t), n]
                out.append({"kind": "cell", "title": f"{_plain(f)} ของ {a.name(t, n)}", "value": "ไม่มีตัวเลข", "small": "", "formula": ""})
            continue
        out += _sum_of(a, t, sure, fields)
        a.tables.append(a.listed(t, sure, "แถวที่ตรงกับคำถาม", fields))
    return out


def _refused(path, asked, base, lines, w, stopped, pick):
    """No figure, and why; with names of the file to choose from when a name was not found."""
    text = "\n".join(lines)
    out = {**base, "kind": "stop", "title": "ยังไม่ตอบเป็นตัวเลข", "text": " ".join(dict.fromkeys(x for _, x in stopped)), "notes": [{"kind": k, "text": x} for l in lines for y in [notes.thai(l)] if y and y[0] != "stop" for k, x in [y]]}
    near = re.search(r"CHECK: '(.+?)' is not in the file\. The nearest name there is (.+?), which", text)
    gone = re.search(r"no name or value in the file matches '(.+?)'", text)
    word = near[1] if near else gone[1].split(", ")[0] if gone else ""
    if not word or not w.tables:
        return out
    found, loose = [], _load(path)[1].tables
    if near:
        for s in loose:
            for v in near[2].split(" or "):
                found += [h for h in _meant(s.t, norm(v)) if h not in found]
            if found:
                break
    else:
        for s in loose:
            for size in range(len(word), 1, -1):  # the longest beginning of the word that the file has
                found = _meant(s.t, word[:size])
                if found:
                    break
            if found:
                break
    same = [v for _, v, _ in found if norm(v) == word]
    if same and not pick:
        return ask(path, asked, {"word": word, "by": found[0][0], "values": same})
    typed = _spelled(word, asked)
    out.update(kind="clarify", title=f"ไม่พบ “{typed}” ในไฟล์", text="จึงยังไม่ตอบเป็นตัวเลข" + (" หมายถึงชื่อใกล้เคียงนี้หรือเปล่า" if found else " ตรวจตัวสะกด หรือลองใช้ชื่อตามที่เขียนในไฟล์"))
    if found:
        out["options"] = [{"label": v, "pick": {"word": word, "by": f, "values": [v]}} for f, v, _ in found[:6]]
    else:
        out["names"] = list(dict.fromkeys(s.t.base.get(n, n) for s in loose for n in s.names))[:12]
    return out
