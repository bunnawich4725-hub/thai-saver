# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Between the web page and the scripts of the skill: what the person picked from buttons goes in, a figure, its rows and every warning in Thai come out.

Nothing is read out of a sentence here, so nothing is guessed: a column is the column that was picked, a value the whole cell. The files are read, and units,
currencies, copies and totals are told apart, by the same code as the skill. Every line for the AI that code makes has Thai words in SAYS; tests/web.py looks."""
import base64, json, math, os, re, statistics

import copies, dates, links, units
from figures import DIGITS
from heard import cells, headings
from marks import DASH
from slots import different
from table import Raw, Table, load
from worth import money
import papers
import plainer
import take
import wish

OPEN = (".xlsx", ".xlsm", ".xls", ".xlsb", ".ods", ".csv", ".tsv")
MONTHS = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()
CODE = re.compile(r"รหัส|เลขที่|เลขประจำตัว|เบอร์|โทร|บาร์โค้ด|ไปรษณีย์|\b(?:code|id|no|barcode|sku|phone|tel|zip)\b", re.I)
RATE = re.compile(r"%|ร้อยละ|เปอร์เซ็น|อัตรา|สัดส่วน|\b(?:rate|percent|ratio)\b", re.I)
EMPTY = "(ว่าง)"
NONE = ("(blank)", "(no name)")  # how the scripts call an empty cell, in the first column and in the others
OPS = {"sum": "ผลรวม", "mean": "ค่าเฉลี่ย", "median": "มัธยฐาน", "max": "ค่าสูงสุด", "min": "ค่าต่ำสุด", "count": "จำนวนแถว", "distinct": "จำนวนที่ไม่ซ้ำ"}
bare = lambda s: re.sub(r" #\d+(?=$|, | and \d)", "", s).replace(" and ", " และอีก ").replace(" more", " รายการ")

SAYS = [  # (the line for the AI, the same for a person)
    (r"LINKED: each row of (.+) with its row of (.+), by (.+)\. Say so", r"ยอดนี้เชื่อมสองตาราง: แต่ละแถวของ {1} ใช้ข้อมูลจาก {2} ที่มี {3} ตรงกัน"),
    (r"LEFT OUT: (\d+) of (\d+) rows of (.+) have a (.+) that (.+) does not hold \((.+)\)\. Nothing of.*", r"{1} จาก {2} แถวของ {3} มี {4} ที่ไม่มีใน {5} ({6} แถว) จึงไม่รู้ข้อมูลจาก {5} ของแถวเหล่านี้ และไม่อยู่ในยอดที่ต้องใช้"),
    (r"LEFT OUT: (\d+) rows of (.+) have a (.+) that (.+) does not hold \((.+)\)\. They.*", r"{1} แถวของ {2} มี {3} ที่ไม่มีใน {4} ({5}) จึงไม่อยู่ในยอดนี้"),
    (r"CHECK: (.+) stands in both tables and is not the same; the one of (.+) was used\. Say so", r"{1} มีอยู่ทั้งสองตารางและไม่ตรงกัน ยอดนี้ใช้ค่าจาก {2}"),
    (r"READ AS: every figure of (.+) has a - behind it \((.+)\), read as baht.*", r"ตัวเลขใน {1} มีขีดต่อท้ายทุกช่อง ({2}) อ่านเป็นราคาบาท ไม่ใช่ค่าติดลบ"),
    (r"READ AS: (\d+) figures of (.+) with a - behind them \((.+)\) as minus.*", r"{2} มี {1} ช่องที่มีขีดต่อท้าย ({3}) อ่านเป็นค่าติดลบ"),
    (r"COUNTED AS 0: (\d+) rows where (.+) says sold out \(หมด\): (.+)", r"{1} แถวเขียนว่าหมดใน {2} จึงนับเป็น 0: {3}"),
    (r"UNIT: (.+) is written in different words \((.+)\); all were counted.*", r"{1} เขียนหน่วยไว้หลายแบบ ({2}) ยอดนี้นับทุกแบบเป็นชิ้นเท่ากันแล้วรวมกัน"),
    (r"UNIT: (.+) is written with '(.*)' in (\d+) rows and with no unit in the others.*?: (.+)", r"{1} มีหน่วย {2} อยู่ {3} แถว แถวอื่นไม่มีหน่วย ยอดนี้ถือว่าเป็นหน่วยเดียวกัน"),
    (r"LEFT OUT: (\d+) of (\d+) rows have no number in (.+?) \((.+)\)(?:\. (.+) may be minus or a price)?\. They are not in the figures.*?: (.*)", r"{1} จาก {2} แถวไม่มีตัวเลขใน {3} จึงไม่อยู่ในยอดนี้ ช่องเหล่านั้นเขียนว่า {4}"),
    (r"UNITS DIFFER: (.+) is in (\d+) units, see (.+); they.*", r"{1} มี {2} หน่วย (ดูคอลัมน์ {3}) เอามารวมกันไม่ได้ จึงแยกยอดตามหน่วย"),
    (r"CURRENCIES DIFFER: (.+) is in (\d+) currencies, see (.+); they.*", r"{1} มี {2} สกุลเงิน (ดูคอลัมน์ {3}) เอามารวมกันไม่ได้ จึงแยกยอดตามสกุล"),
    (r"NOT ADDED UP: (.+) is given for each sheet, see SAME SHEET", r"แยกยอดตามชีต เพราะบางชีตมีแถวซ้ำกัน"),
    (r"NOT ADDED UP: the kinds of (.+) tell the same things more than once: '(.+)' is the sum of (.+)\. Give no total.*", r"ใน {1} มี '{2}' ที่เป็นยอดรวมของ {3} อยู่แล้ว ถ้ารวมทุกแถวจะนับซ้ำ จึงแยกยอดให้"),
    (r"NOT ADDED UP: the kinds of (.+) tell the same things more than once: '(.+)' has the same total as '(.+)'\. Give no total.*", r"ใน {1} '{2}' กับ '{3}' มียอดเท่ากันทุกกลุ่ม อาจเป็นเรื่องเดียวกัน จึงแยกยอดให้ ไม่รวมกัน"),
    (r"SAME SHEET: '(.+)' holds the same ([\d,]+) rows as '(.+)', so they were counted once.*", r"ชีต '{1}' มี {2} แถวเหมือนกับชีต '{3}' จึงนับครั้งเดียว"),
    (r"SAME SHEET: ([\d,]+) of the ([\d,]+) rows of '(.+)' also stand in '(.+)', so a total.*", r"ชีต '{3}' มี {1} จาก {2} แถวซ้ำกับชีต '{4}' รวมสองชีตแล้วจะนับซ้ำ"),
    (r"CHECK: the sheets '(.+)' and '(.+)' hold the same ([\d,]+) rows, and.*", r"ชีต '{1}' กับ '{2}' มี {3} แถวเหมือนกัน และนับทั้งสองชีต ถ้าชีตหนึ่งเป็นสำเนา ให้เลือกเฉพาะชีตเดียว"),
    (r"CHECK: (\d+) rows of sheet '(.+)' are hidden in the file .*?: rows (.+)\. Tell the user", r"ชีต '{2}' มี {1} แถวที่ถูกซ่อนไว้ และนับรวมด้วย (แถวที่ {3})"),
    (r"hidden sheets not read: (.*) \(add --sheet NAME to read one\)", r"ไม่ได้อ่านชีตที่ซ่อนอยู่: {1}"),
    (r"CHECK: the row '(.+)' has '(.+)' in it and was counted as an item.*", r"แถว '{1}' มีคำว่า '{2}' แต่นับเป็นรายการปกติ ตรวจว่าเป็นแถวรวมหรือไม่"),
    (r"CHECK: (\d+) rows equal the sum of the rows above them .*? not as items: (.+)\. Tell the user", r"{1} แถวเท่ากับผลรวมของแถวข้างบน จึงถือเป็นแถวรวมและไม่นับ: {2}"),
    (r"CHECK: (.+) equals the sum of the rows above it and was counted as an item.*", r"{1} เท่ากับผลรวมของแถวข้างบน แต่นับเป็นรายการปกติ ตรวจว่าเป็นแถวรวมหรือไม่"),
]
WHY = [
    (r"(.+) (.+) stands on more than one row of (.+), and it is not known.*", "{1} {2} ซ้ำหลายแถวใน {3} และไม่รู้ว่าแถวไหนถูก"), (r"most of the (.+) in (.+) are not in (.+) \(such as (.+)\)", "{1} ส่วนใหญ่ใน {2} ไม่มีใน {3} (เช่น {4})"),
    (r"it holds words, not numbers", "เป็นข้อความ ไม่ใช่ตัวเลข"), (r"it has no numbers", "ไม่มีตัวเลข"),
    (r"its figures are written in a way that can't be read for certain \((.+)\):.*", "เขียนตัวเลขแบบที่อ่านได้สองทาง ({1}) จึงไม่นำมาคำนวณ"),
    (r"its rows use different units \((.+)\), which.*", "แต่ละแถวใช้คนละหน่วย ({1}) จึงไม่นำมาคำนวณ"),
]
NAMING = {"a column has no name of its own": "บางคอลัมน์ไม่มีชื่อ", "several columns have no name, or the same one": "หลายคอลัมน์ไม่มีชื่อ หรือชื่อซ้ำกัน", "the first row holds figures, not names": "แถวแรกเป็นตัวเลข ไม่ใช่ชื่อคอลัมน์"}
PLAIN = [("no unit", "ไม่มีหน่วย"), (" rows", " แถว"), (", total ", " รวม "), ("blank", "ว่าง"), ("with ไม่มีหน่วย", "ไม่มีหน่วย")]


def thai(line, table=SAYS):
    """The line in Thai. One nobody wrote words for is shown as it is, never dropped."""
    for pattern, say in table:
        m = re.fullmatch(pattern, line, re.S)
        if m:
            out = re.sub(r"\{(\d)\}", lambda k: m[int(k[1])] or "", say)
            for a, b in PLAIN:
                out = out.replace(a, b)
            return bare(out)
    return "หมายเหตุจากโปรแกรม: " + line


def show(x):
    """A figure for a person: two decimals, more only when it is smaller than one, so that 0.004 is never 0."""
    if x == 0 or abs(x) >= 1:
        return f"{x:,.2f}".rstrip("0").rstrip(".")
    return f"{x:,.{min(12, 3 - math.floor(math.log10(abs(x))))}f}".rstrip("0").rstrip(".")


OPENED, LAST, LINKED = [], {}, {}  # LINKED: {place in OPENED: what to tell} for the tables that were put together out of two


class No(ValueError):
    """Why nothing is worked out, in Thai."""


def info(t, f):
    """What a column is and what may be done with it."""
    said = cells(t, f)
    days = dates.column(said, dates.today()) if f not in t.calc else None
    kind = "date" if days else "number" if f in t.calc else "order" if f in t.places() else "text"
    out = {"name": f, "kind": kind, "kinds": len(t.kinds(f, t.rows))}
    if kind == "date":
        out["from"], out["to"] = min(days.values()).isoformat(), max(days.values()).isoformat()
    if kind in ("number", "order"):
        v = [t.num[n][f] for n in t.rows if f in t.num[n]]
        out["min"], out["max"] = (show(min(v)), show(max(v))) if v else ("", "")
        out["code"] = bool(CODE.search(f))
    if kind == "text" and (f in t.mixed or f in t.odd):
        out["why"] = thai(t.why[f], WHY)
    return out


def open_file(path):
    """The tables of a file, what its columns are, and what the person has to know before any figure."""
    OPENED.clear(); LAST.clear(); LINKED.clear(); papers.DOC.clear()
    if isinstance(path, list):
        if len(path) > 1:
            return opened([x for p in path for x in tables_of(p, os.path.splitext(os.path.basename(p))[0])])
        path = path[0]
    if path.lower().endswith(papers.OPEN):
        return papers.open_paper(path)
    return opened(tables_of(path))


def tables_of(path, named=""):
    """[(name, Table or what could not be read as one)] of a file; named: the name of the file, where there are several."""
    if not path.lower().endswith(OPEN):
        raise No("เปิดได้เฉพาะไฟล์ตาราง: " + " ".join(OPEN))
    try:
        return [(" ".join(filter(None, (named, n))), t) for n, t in load(path)]
    except Exception as e:
        if isinstance(e, MemoryError):
            raise
        with open(path, "rb") as f:
            raw = f.read()
        if not raw.strip():
            raise No("ไฟล์นี้ว่างเปล่า ไม่มีข้อมูลข้างใน")
        if raw[:4] == b"\xd0\xcf\x11\xe0" and "EncryptedPackage".encode("utf-16-le") in raw:
            raise No("ไฟล์นี้ติดรหัสผ่าน ให้เปิดใน Excel แล้วเอารหัสออก จากนั้นเลือกไฟล์ใหม่")
        if raw[:4] == b"%PDF":
            raise No("ไฟล์นี้เป็น PDF ที่เปลี่ยนชื่อมา ให้เปลี่ยนท้ายชื่อเป็น .pdf แล้วเลือกใหม่")
        raise No("ไฟล์นี้เสียหาย หรือไม่ใช่ไฟล์ตารางจริง ลองเปิดในโปรแกรมเดิมแล้วบันทึกใหม่เป็น .xlsx หรือ .csv")


def opened(data):
    out, refused = [], []
    for name, t in data:
        if not isinstance(t, Table):
            why = NAMING.get(getattr(t, "why", ""), "อ่านเป็นตารางไม่ได้")
            refused.append((f"ชีต {name}: " if name else "") + f"{why} จึงไม่คำนวณให้ ให้ใส่ชื่อคอลัมน์ให้ครบในแถวเดียวแล้วเปิดใหม่")
            continue
        copies.once(t, "")
        t.called = name or t.name or ""
        OPENED.append(t)
        totals = [x.split("|")[0][:60] for x in t.totals]
        out.append({"name": name or t.name or "", "rows": len(t.rows), "columns": [info(t, f) for f in headings(t)], "titles": t.titles[:3],
                    "warn": ([f"พบแถวรวมในไฟล์ {len(totals)} แถว ไม่นับเป็นรายการ: {bare(', '.join(totals[:5]))}"] if totals else []) + list(dict.fromkeys(map(thai, t.warn)))})
    if not out:
        raise No("; ".join(refused) or "ไม่พบตารางในไฟล์นี้")
    lines = lambda t: "\n".join([",".join(headings(t)), *map(",".join, zip(*([c.get(n, "") for n in t.rows] for c in (cells(t, f) for f in headings(t)))))])
    return {"tables": out, "refused": refused, "weight": sum(papers.weigh(lines(t)) for t in OPENED)}  # as it would be pasted for an AI to read


def link():
    """Puts tables together that share a code, once, when a question needs more than one of them. (the places of the new ones, why others could not be)"""
    if "why" not in LINKED:
        some, whys = links.linked([(t.called or f"ตารางที่ {i + 1}", t) for i, t in enumerate(OPENED)])
        for name, t, tell in some:
            t.called = f"{name} กับตารางที่เชื่อม"
            LINKED[len(OPENED)] = list(dict.fromkeys(map(thai, tell)))
            OPENED.append(t)
        LINKED["why"] = [thai(w, WHY) for w in whys]
    return [i for i in LINKED if i != "why"], LINKED["why"]


def table(i):
    if not 0 <= i < len(OPENED):
        raise No("ยังไม่ได้เปิดไฟล์")
    return OPENED[i]


def column(t, f):
    if f not in headings(t):
        raise No(f"ไม่มีคอลัมน์ {f}")
    return f


def values(i, f, search="", most=60):
    """The different values of a column with their rows, the most frequent first; only those with the letters looked for."""
    t = table(i)
    k = " ".join(search.lower().split())
    some = [("" if v in NONE else v, len(rows)) for v, rows in t.kinds(column(t, f), t.rows).items() if k in v.lower()]
    some.sort(key=lambda x: -x[1])
    return {"values": some[:most], "more": max(0, len(some) - most)}


def number(text, what):
    s = str(text).translate(DIGITS).replace(",", "").strip()
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?", s):
        raise No(f"'{text}' ใน{what}ไม่ใช่ตัวเลข")
    return float(s)


def fits(t, c, notes):
    """(the rows a condition keeps, how it is said)."""
    f = column(t, c["col"])
    if c["how"] in ("in", "out"):
        want = {" ".join(v.split()).lower() for v in c["values"]}
        if not want:
            raise No(f"เงื่อนไขของ {f} ยังไม่ได้เลือกค่า")
        held = {v.lower(): rows for v, rows in t.kinds(f, t.rows).items()}
        if want & {"", EMPTY}:
            want = want - {"", EMPTY} | ({v for v in NONE if v in held} or {NONE[0]})
        gone = [v for v in want if v not in held]
        if gone:
            raise No(f"{f} ไม่มีค่า {', '.join(gone)}")
        rows = {n for v in want for n in held[v]}
        said = " หรือ ".join(" ".join(v.split()) or EMPTY for v in c["values"][:6]) + (f" และอีก {len(c['values']) - 6} ค่า" if len(c["values"]) > 6 else "")
        if c.get("word") and len(want) > 1:  # picked by a word inside the cells
            return (rows, f"{f} มีคำว่า {c['word']} ({len(want):,} แบบ)") if c["how"] == "in" else (set(t.rows) - rows, f"{f} ไม่มีคำว่า {c['word']}")
        return (rows, f"{f} เป็น {said}") if c["how"] == "in" else (set(t.rows) - rows, f"{f} ไม่ใช่ {said}")
    if c.get("spans"):  # several spans of days, or all but them
        days = dates.column(cells(t, f), dates.today())
        if not days:
            raise No(f"{f} ไม่ใช่วันที่")
        spans = [[dates.D.fromisoformat(x) if x else None for x in s] for s in c["spans"]]
        lost = len(t.rows) - len(days)
        if lost:
            notes.append(f"{lost:,} แถวไม่มีวันที่ที่อ่านได้ใน {f} จึงบอกไม่ได้ว่าเข้าเงื่อนไขไหม และไม่อยู่ในยอดนี้")
        tell = lambda d: f"{d.day} {MONTHS[d.month - 1]} {d.year + 543}"
        said = " และ ".join(tell(a) if a == b else f"ตั้งแต่ {tell(a)} ถึง {tell(b)}" if a and b else f"ตั้งแต่ {tell(a)} ขึ้นไป" if a else f"ไม่เกิน {tell(b)}" for a, b in spans)
        rows = {n for n, d in days.items() if any((not a or d >= a) and (not b or d <= b) for a, b in spans) != bool(c.get("not"))}
        return rows, f"{f} {'ไม่ใช่ช่วง ' if c.get('not') else ''}{said}"
    a, b = str(c.get("from") or "").strip(), str(c.get("to") or "").strip()
    if not a and not b:
        raise No(f"เงื่อนไขของ {f} ยังไม่ได้ใส่ช่วง")
    days = dates.column(cells(t, f), dates.today()) if f not in t.calc else None
    if days:
        make = dates.D.fromisoformat
        try:
            lo, hi = a and make(a), b and make(b)
        except ValueError:
            raise No(f"วันที่ในเงื่อนไขของ {f} ไม่ถูกต้อง")
        held, tell = days, lambda d: f"{d.day} {MONTHS[d.month - 1]} {d.year + 543}"
    elif f in t.calc or f in t.places():
        lo, hi = a and number(a, f"เงื่อนไขของ {f}"), b and number(b, f"เงื่อนไขของ {f}")
        held, tell = {n: t.num[n][f] for n in t.rows if f in t.num[n]}, show
    else:
        raise No(f"{f} เป็นข้อความ ใช้เงื่อนไขแบบช่วงไม่ได้")
    if a and b and lo > hi:
        raise No(f"เงื่อนไขของ {f}: ค่าเริ่มมากกว่าค่าสิ้นสุด")
    lost = len(t.rows) - len(held)
    if lost:
        notes.append(f"{lost:,} แถวไม่มี{'วันที่' if days else 'ตัวเลข'}ที่อ่านได้ใน {f} จึงบอกไม่ได้ว่าเข้าเงื่อนไขไหม และไม่อยู่ในยอดนี้")
    past, under = c.get("above"), c.get("below")  # the limit itself is left out
    if a and b and lo == hi and not past and not under:
        return {n for n, x in held.items() if x == lo}, f"{f} เท่ากับ {tell(lo)}" if not days else f"{f} {tell(lo)}"
    rows = {n for n, x in held.items() if (not a or (x > lo if past else x >= lo)) and (not b or (x < hi if under else x <= hi))}
    if past or under:
        return rows, f"{f} " + " และ ".join(filter(None, (a and ("มากกว่า " if past else "ตั้งแต่ ") + tell(lo), b and ("น้อยกว่า " if under else "ไม่เกิน ") + tell(hi))))
    return rows, f"{f} " + (f"ตั้งแต่ {tell(lo)} ถึง {tell(hi)}" if a and b else f"ตั้งแต่ {tell(lo)} ขึ้นไป" if a else f"ไม่เกิน {tell(hi)}")


def day_note(t, f):
    """How the days of a column were read, with one of them, so that a month read as a day is seen."""
    days = dates.column(cells(t, f), dates.today()) or {}
    n = next((n for n, d in days.items() if d.day != d.month and d.day <= 12), None) or next(iter(days), None)
    return [] if n is None else [f"อ่านวันที่ใน {f} แบบนี้: '{cells(t, f)[n]}' คือ {days[n].day} {MONTHS[days[n].month - 1]} {days[n].year + 543}"]


def grouped(t, c, rows, notes):
    """[(name, rows)] and whether they stand in the order of time."""
    f, by = column(t, c["col"]), c.get("part") or ""
    if not by:
        return [(EMPTY if k in NONE else k, r) for k, r in t.kinds(f, rows).items()], False
    days = dates.column(cells(t, f), dates.today()) if f not in t.calc else None
    if not days:
        raise No(f"{f} ไม่ใช่วันที่ แยกตามเวลาไม่ได้")
    key = {"year": lambda d: (d.year,), "month": lambda d: (d.year, d.month), "day": lambda d: (d.year, d.month, d.day)}[by]
    name = {"year": lambda d: str(d.year + 543), "month": lambda d: f"{MONTHS[d.month - 1]} {d.year + 543}", "day": lambda d: f"{d.day} {MONTHS[d.month - 1]} {d.year + 543}"}[by]
    out, called, none = {}, {}, []
    for n in rows:
        if n in days:
            k = key(days[n])
            out.setdefault(k, []).append(n); called[k] = name(days[n])
        else:
            none.append(n)
    return [(called[k], out[k]) for k in sorted(out)] + ([("(ไม่มีวันที่ที่อ่านได้)", none)] if none else []), True


def figure(op, got, rows, t, f):
    """(the figure, the rows it is made of)."""
    if op == "count":
        return len(rows), list(rows)
    if op == "distinct":
        some, _ = different(t, f, rows)
        return len(some), list(rows)
    v = [(n, got[n]) for n in rows if n in got]
    if not v:
        return None, []
    y = [x for _, x in v]
    return {"sum": lambda: math.fsum(y), "mean": lambda: math.fsum(y) / len(y), "median": lambda: statistics.median(y), "max": lambda: max(y), "min": lambda: min(y)}[op](), [n for n, _ in v]


def terms(c):
    """[(sign, column, the column it is multiplied by or None)]: what the figure of a row is made of."""
    return [("+", c["col"], c.get("times") or None), *((s, f, g or None) for s, f, g in c.get("plus") or [])] if c.get("col") else []


named = wish.label


def one_unit(t, some):
    """Columns that say different units or currencies are never taken from each other."""
    said = {}
    for _, f, g in some:
        m = re.search(r"\(([^()]+)\)\s*$", f)
        k = {m[1].strip().lower()} if m else {u.strip().lower() for u in t.units.get(f, {}).values() if u.strip()}
        if k and not g:
            said[f] = k
    if len({frozenset(k) for k in said.values()}) > 1:
        raise No("คิดผลต่างให้ไม่ได้ เพราะแต่ละคอลัมน์ใช้คนละหน่วย: " + ", ".join(f"{f} เป็น {' และ '.join(sorted(k)[:3])}" for f, k in said.items()))


def ask(c):
    """c: table, op, col, times (a column to multiply by), plus [[+ or -, col, times]] (added to or taken from it, row by row), where [{col, how: in | out | range, values | from, to}],
    by {col, part}, by2 (a second grouping within the first), gap (the difference of two groups), more [{op, col, times, plus}]: other figures of the same rows."""
    LAST.clear()
    first, kept = one(c)
    some = [one({**{k: v for k, v in c.items() if k != "more"}, "times": None, "plus": None, **m}) for m in c.get("more") or []]
    if some:
        first["more"] = [x for x, _ in some]
    LAST.update(kept, all=[kept, *(k for _, k in some)])
    return first


def last(k=0):
    """The figure that the page shows, or another one of the same question."""
    if not LAST or not 0 <= k < len(LAST["all"]) or "t" not in LAST["all"][k]:
        raise No("ยังไม่มียอด")
    return LAST["all"][k]


def one(c):
    """(a figure with all that is told of it, what its rows and workbook need)."""
    t, op, notes = table(c["table"]), c["op"], []
    if op not in OPS:
        raise No("ไม่รู้จักวิธีคำนวณนี้")
    f = column(t, c["col"]) if op != "count" else None
    some_ = [] if op in ("count", "distinct") else terms(c)
    times, plus, used_ = some_[0][2] if some_ else None, len(some_) > 1, list(dict.fromkeys(g for s, a, b in some_ for g in (a, b) if g))
    counted = op in ("count", "distinct")
    if not counted:
        for g in used_:
            if column(t, g) not in t.calc and not (g in t.places() and op in ("max", "min") and len(used_) == 1):
                raise No(f"{g} {'เป็นลำดับหรือปี หาได้แค่ค่าสูงสุดและต่ำสุด' if g in t.places() else thai(t.why.get(g, ''), WHY) if g in t.why else 'เป็นเลขลำดับของแถว ไม่ใช่จำนวน'}")
        if plus:
            one_unit(t, some_)
    keep, says = set(t.rows), []
    for w in c.get("where") or []:
        rows, said = fits(t, w, notes)
        keep &= rows
        says.append(said)
        if w["how"] == "range" and w["col"] not in t.calc and dates.column(cells(t, w["col"]), dates.today()):
            notes += day_note(t, w["col"])
    rows = [n for n in t.rows if n in keep]
    x = None if counted else named(some_, (" - ", " + ", " * "))
    title = OPS[op] + (" " + named(some_) if some_ else f" {f}" if f else "")
    if c["table"] in LINKED:
        notes += LINKED[c["table"]]
        if op in ("sum", "mean", "median") and not links.adds_up(t, x):
            raise No(f"{named(some_)} มาจากตารางที่เชื่อม หนึ่งค่าจะถูกนับซ้ำหลายแถว จึงไม่คิด{OPS[op]}ให้ ถ้าต้องการยอดเงินให้คูณกับจำนวน")
    out = {"title": title, "says": says, "of": len(t.rows), "fit": len(rows), "notes": notes, "parts": [], "groups": [], "figure": named(some_) if some_ else f or ""}
    if not rows:
        return {**out, "none": "ไม่มีแถวที่เข้าเงื่อนไขทั้งหมด จึงไม่มียอดให้"}, {}
    got = {} if counted else {n: sum((-1 if s == "-" else 1) * v[a] * (v[b] if b else 1) for s, a, b in some_) for n in rows for v in [t.num[n]] if all(g in v for g in used_)}
    if any(not math.isfinite(y) for y in got.values()):
        raise No("ตัวเลขใหญ่เกินกว่าจะคำนวณได้")
    if counted:
        kinds = copies.kinds(t, rows)
        notes += [thai(copies.note("rows"))] if kinds else []
    elif f in t.calc:
        if set(t.value(x)[1]) != set(used_):  # two headings that differ in capitals only
            raise No(f"มีคอลัมน์อื่นชื่อคล้าย {f} มาก แยกไม่ออก ให้เปลี่ยนชื่อในไฟล์ก่อน")
        kinds = units.kinds(t, x, rows)
        notes += map(thai, units.note(t, x).split("\n")) if kinds else []
    else:
        kinds = {}
    unit = lambda u: u.replace("no unit", "ไม่มีหน่วย") or "ไม่มีหน่วย"
    used = []
    for u, some in (kinds or {None: rows}).items():
        y, from_ = figure(op, got, some, t, f)
        used += from_
        out["parts"].append({"unit": None if u is None else unit(u), "value": None if y is None else show(y), "rows": len(some), "used": len(from_)})
    if op in ("max", "min"):  # the rows that hold it
        best = {u: figure(op, got, some, t, f)[0] for u, some in (kinds or {None: rows}).items()}
        used = [n for u, some in (kinds or {None: rows}).items() for n in some if n in got and got[n] == best[u]]
        out["ties"] = len(used)
    if not counted:
        notes += [thai(l) for l in t.unsaid(used_, rows, 5)]
        if op == "sum":
            of = {} if times or plus else money(t)
            if f in of:
                by = of[f].rsplit(" * ", 1)[1] if of[f] else ""
                notes.insert(0, f"{f} เป็นราคาต่อหนึ่งหน่วย ผลรวมนี้จึงไม่ใช่ยอดเงิน" + (f" ถ้าต้องการยอดเงินให้คูณกับ {by}" if by else ""))
                out["times"] = by if by in t.calc else ""
            if CODE.search(f):
                notes.insert(0, f"{f} ดูเป็นรหัสหรือเลขที่ ผลรวมอาจไม่มีความหมาย")
        if op in ("sum", "mean") and RATE.search(f) and not times and not plus:
            notes.insert(0, f"{f} ดูเป็นร้อยละหรืออัตรา " + ("เอามาบวกกันมักไม่มีความหมาย" if op == "sum" else "ค่าเฉลี่ยนี้ให้ทุกแถวมีน้ำหนักเท่ากัน"))
    if op == "distinct":
        empty = different(t, f, rows)[1]
        notes += [f"{empty:,} แถวไม่มีค่าใน {f} จึงไม่นับ"] if empty else []
    if c.get("by"):
        by, by2, rank = c["by"], c.get("by2"), c.get("rank")  # rank "max" or "min": which group has the most or the least
        way = lambda b: b["col"] + {"month": " รายเดือน", "day": " รายวัน", "year": " รายปี"}.get(b.get("part") or "", "")
        for b in filter(None, (by, by2)):
            notes += day_note(t, b["col"]) if b.get("part") else []

        def group(name, some):
            held = set(some)
            cut = [(None, some)] if not kinds else [(u, r) for u, all_ in kinds.items() for r in [[n for n in all_ if n in held]] if r]
            parts = [(u, *figure(op, got, r, t, f), len(r)) for u, r in cut]
            return {"name": name, "rows": len(some), "size": max((y for _, y, _, _ in parts if y is not None), default=None) if len(parts) == 1 else None,
                    "parts": [{"unit": None if u is None else unit(u), "value": None if y is None else show(y), "used": len(n), "rows": k} for u, y, n, k in parts]}

        def order(some, timed, rank=None):
            return some if timed and not rank else sorted(some, key=lambda g: (g["size"] is None, (g["size"] or 0) * (1 if rank == "min" else -1), g["name"]))

        def most(some):
            size = some[0]["size"] if some else None
            return [g for g in some if size is not None and g["size"] is not None and math.isclose(g["size"], size, rel_tol=1e-12)]
        groups, timed = grouped(t, by, rows, notes)
        if rank and kinds:
            notes.insert(0, "แต่ละกลุ่มมีหลายหน่วย จึงจัดอันดับให้ไม่ได้")
        out["groups"], out["by"] = order([group(*g) for g in groups], timed, None if by2 else rank), way(by)
        if by2:
            held, out["outer"], out["groups"] = dict(groups), out["groups"], []
            for a in out["outer"]:
                inner, timed = grouped(t, by2, held[a["name"]], [])
                some = order([{**group(b, r), "a": a["name"], "b": b} for b, r in inner], timed, rank)
                for g in most(some) if rank and not kinds else []:
                    g["top"] = True
                out["groups"] += [{**g, "name": f"{g['a']} / {g['b']}"} for g in some]
            out["by"] += " และ " + way(by2)
            if c.get("over") and rank:  # which shop and which month: the one best of all
                out.pop("outer")
                out["groups"] = order(out["groups"], False, rank)
                if not kinds and most(out["groups"]):
                    out["first"] = [g["name"] for g in most(out["groups"])]
        elif rank and not kinds and most(out["groups"]):
            out["first"] = [g["name"] for g in most(out["groups"])]
        if c.get("gap"):
            a = [g for g in out["groups"] if g["size"] is not None]
            if len(a) == 2 and not by2:
                hi, lo = sorted(a, key=lambda g: -g["size"])
                out["gap"] = {"value": show(hi["size"] - lo["size"]), "more": hi["name"], "less": lo["name"]}
            else:
                notes.insert(0, "เทียบผลต่างให้ไม่ได้ เพราะ" + ("แต่ละกลุ่มมีหลายหน่วย" if kinds else f"มียอด {len(a)} กลุ่ม ต้องมีสองกลุ่มพอดี"))
    out["notes"] = list(dict.fromkeys(notes))
    out["used"] = len(used)
    taken = set(used)
    first = [(c.get("by") or {}).get("col"), (c.get("by2") or {}).get("col"), *(w["col"] for w in c.get("where") or []), f, *used_]  # the columns the question is about stand first
    return out, dict(t=t, used=used, out=[n for n in t.rows if n not in taken], got=got, first=list(dict.fromkeys(filter(None, first))), op=op, one=len(out["parts"]) == 1, told=out, rank=c.get("rank"))


def rows(which, start=0, most=50, k=0):
    """The rows a figure was made of, or those it was not, as the file writes them."""
    of = last(k)
    t, some = of["t"], of["used" if which == "used" else "out"]
    held = [(f, cells(t, f)) for f in headings(t)]
    return {"head": [f for f, _ in held], "rows": [[c.get(n, "") for _, c in held] for n in some[start:start + most]], "all": len(some)}


def near(most=30, between=2, k=0):
    """The rows a figure was made of among those it was not, in the order of the file: {head, lit, rows: [{on, cells, value}] or {skip}, shown, all, sum}."""
    LAST = last(k)
    t, taken, got = LAST["t"], set(LAST["used"]), LAST["got"]
    held = {f: cells(t, f) for f in headings(t)}
    head = LAST["first"] + [f for f in held if f not in LAST["first"]]
    line = lambda n, on: {"on": on, "cells": [held[f].get(n, "") for f in head], "value": show(got[n]) if on and n in got else None}
    out, wait, shown = [], [], []
    for n in t.rows:
        if n not in taken:
            wait.append(n)
            continue
        if len(shown) == most:
            break
        out += [line(k, False) for k in wait[:between]] + ([{"skip": len(wait) - between}] if len(wait) > between else []) + [line(n, True)]
        wait = []; shown.append(n)
    total = show(math.fsum(got[n] for n in shown)) if LAST["op"] == "sum" and LAST["one"] else None
    return {"head": head, "lit": len(LAST["first"]), "rows": out, "shown": len(shown), "all": len(taken), "sum": total, "op": LAST["op"]}


def workbook(q, name, heard):
    """The last figures as an .xlsx (base64): a sheet of what they are with every warning, and for each one all the rows it was made of. heard: what the page says of the question."""
    if not LAST or not LAST.get("used"):
        raise No("ยังไม่มียอด")
    every, t = [x for x in LAST["all"] if x], LAST["t"]
    say = lambda p: (p["value"] or "ไม่มีตัวเลข") + (f" {p['unit']}" if p["unit"] else "")
    number = lambda p: float(p["value"].replace(",", "")) if p["value"] is not None else "ไม่มีตัวเลข"
    top, tables_, sheets, notes = [[("คำถาม", take.BOLD), (q, take.WRAP)]], [], [], list(heard)
    held = {f: cells(t, f) for f in headings(t)}
    for i, of in enumerate(every):
        out, got, op, used, sheet = of["told"], of["got"], of["op"], of["used"], "แถวที่ใช้" + (f" {i + 1}" if i else "")
        figures = op not in ("count", "distinct")
        formula = {"sum": "SUM", "mean": "AVERAGE", "median": "MEDIAN", "max": "MAX", "min": "MIN", "count": "ROWS"}.get(op)
        if out.get("first"):
            top.append([("มากที่สุด" if of["rank"] == "max" else "น้อยที่สุด", take.BOLD), (f"{', '.join(out['first'])}: {say(out['groups'][0]['parts'][0])}", take.WRAP)])
        if out.get("gap"):
            top.append([("ผลต่าง", take.BOLD), (f"{out['gap']['more']} มากกว่า {out['gap']['less']} อยู่ {out['gap']['value']}", take.WRAP)])
        if of["one"] and formula and used:
            y = float(len(used)) if op == "count" else figure(op, got, used, t, None)[0]
            top.append([(out["title"], take.BOLD), (f"{formula}('{sheet}'!A2:A{len(used) + 1})", float(y))])
            top += [["", (out["parts"][0]["unit"], take.WRAP)]] if out["parts"][0]["unit"] else []
        else:
            top += [[(out["title"] if not j else "", take.BOLD), (say(p), take.WRAP)] for j, p in enumerate(out["parts"])]
        notes += out["notes"]
        if out["groups"]:
            unit, two = any(p["unit"] for g in out["groups"] for p in g["parts"]), "outer" in out
            tables_ += [[], [(x, take.BOLD) for x in (out["by"].split(" และ ") if two else [out["by"]])] + [(out["title"], take.BOLD)] + [("หน่วย", take.BOLD)] * unit]
            tables_ += [[(x, take.WRAP) for x in ((g["a"], g["b"]) if two else (g["name"],))] + [number(p)] + [p["unit"] or ""] * unit for g in out["groups"] for p in g["parts"]]
        head = of["first"] + [f for f in held if f not in of["first"]]
        lines = [[("ที่นำมาคิด" if figures else "ลำดับ", take.BOLD)] + [(f, take.BOLD) for f in head]]
        lines += [[got[n] if figures else j] + [held[f].get(n, "") for f in head] for j, n in enumerate(used, 1)]
        sheets.append((sheet, [14] + [18] * len(head), lines))
    out = LAST["told"]
    top += [[("เฉพาะ" if not i else "", take.BOLD), (x, take.WRAP)] for i, x in enumerate(out["says"])]
    top += [[("ข้อควรรู้" if not i else "", take.BOLD), (x, take.WARN)] for i, x in enumerate(dict.fromkeys(notes))]
    top.append([("ที่มา", take.BOLD), (f"ไฟล์ {name}" + (f" ตาราง {t.called}" if t.called and len(OPENED) > 1 else "") + f" ใช้ {len(LAST['used']):,} จาก {out['of']:,} แถว ดูทุกแถวที่ใช้ในชีต 'แถวที่ใช้'", take.WRAP)])
    return {"file": base64.b64encode(take.book([("สรุป", [22, 70, 18, 14], top + tables_), *sheets])).decode(), "rows": len(LAST["used"])}


def read(q, given=None):
    """What wish.py makes of the words. A table that was put together goes with its question, for the page does not know it."""
    got = wish.read(OPENED[:min((i for i in LINKED if i != "why"), default=len(OPENED))], q, given or {}, lambda: [(i, OPENED[i]) for i in link()[0]], lambda: link()[1])
    i = (got.get("c") or {}).get("table")
    if i in LINKED:
        t = OPENED[i]
        got["table"] = {"name": t.called, "rows": len(t.rows), "columns": [info(t, f) for f in headings(t)], "titles": [], "warn": []}
    return got


def lost(q, plain):
    """What an AI dropped when it put the question into plainer words."""
    return plainer.lost(OPENED[:min((i for i in LINKED if i != "why"), default=len(OPENED))], q, plain)


def call(what, given):
    """One request of the page, both ways as JSON. A failure is told, never raised."""
    try:
        return json.dumps({"ok": {"open": open_file, "ask": ask, "values": values, "rows": rows, "near": near, "workbook": workbook, "places": papers.places, "around": papers.around, "read": read, "lost": lost, "whole": papers.whole}[what](*json.loads(given))}, ensure_ascii=False)
    except (No, papers.Refused) as e:
        return json.dumps({"no": str(e)}, ensure_ascii=False)
    except MemoryError:
        return json.dumps({"no": "หน่วยความจำของเครื่องนี้ไม่พอสำหรับไฟล์นี้ ลองแบ่งไฟล์ หรือเปิดบนคอม"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"no": f"คำนวณไม่สำเร็จ ({type(e).__name__}: {str(e)[:160]}) จึงไม่แสดงยอด"}, ensure_ascii=False)
