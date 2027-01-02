# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A column that says in which unit the quantities of its row are: 12 ชิ้น and 5 ลิตร are never added to 17.

It goes by the headings and the cells of the rows that are left, never by the words of the question. Money, and a column with a measure of its own, adds up as ever."""
import re
from collections import Counter

import again
import coins
import copies
from figures import fmt
from marks import DASH
from words import COUNTED_BY, PIECES
from worth import ANY, MEASURE, PER, TIME, bare, unit

SURE = r"(?:ชื่อ)?หน่วย\s*(?:นับ|วัด|เรียก)|ลักษณนาม|uoms?|u/m|u\.o\.m\.?|unit of measure(?:ment)?|measure(?:ment)? unit"  # nothing but a unit of measure
MAYBE = r"หน่วย(?:\s*สินค้า)?|units?"  # may also be a part of an organisation: one of its words has to be a known unit
LOOSE = r"(?:ชื่อ)?หน่วย.*|(?:.*[^a-z])?(?:units?|uom)(?:[^a-z].*)?"  # หน่วยขาย, หน่วย/Unit, sales unit: only when every cell is a known unit and no column above is there
KNOWN = re.compile("|".join([ANY, *map(re.escape, PIECES), "บาท|ชิ้น|pcs?|pieces?|ea|each|sets?|rolls?|cans?|pairs?|ml|มล|cm|ซม|รีม|มัด"]), re.I)
ONE_UNIT = {**{k: MEASURE[k] for k in ("kg", "g", "ton", "l", "m")}, "ชิ้น": "ชิ้น|pcs?|pieces?", "แพ็ค": "แพ็?[คก]|packs?"}  # spellings of one unit
CASH = re.compile(r"ราคา|ทุน|บาท|เงิน|มูลค่า|งบ|กำไร|^ค่า.|ภาษี|ส่วนลด|ลดราคา|หนี้|ชำระ|มัดจำ|รายได้|รายรับ|รายจ่าย|ค่าใช้จ่าย|฿|\b(?:price|cost|baht|thb|usd|discount|tax|vat|profit|revenue|income|expenses?|budget|fees?|paid|debt)\b", re.I)
EITHER = re.compile(r"(?:ยอด|ผล)?รวม(?:ทั้งหมด|ทั้งสิ้น|สุทธิ)?|ยอด(?:ขาย|ซื้อ|สุทธิ)?(?:รวม)?|สุทธิ|(?:grand |sub.?|net )?total|amount|value|(?:net |total )?sales", re.I)  # money, or a quantity where nothing else can be one
OTHER = re.compile(r"^(?:จำนวน|กี่)?\s*(?:" + COUNTED_BY + r"|สาขา|ราย(?!การ)|ลูกค้า|ใบเสร็จ|ออเดอร์|คำสั่งซื้อ|ชั่วโมง|พนักงาน)|คะแนน|อายุ|%|ร้อยละ|เปอร์เซ็?น|อัตรา|สัดส่วน|รหัส|ลำดับ|^ที่$|เลขที่|เบอร์|โทร|บาร์โค้ด|เวลา|ปีที่|"
                   r"\b(?:score|rating|rate|percent|year|age|days?|hours?|time|orders?|customers?|people|code|barcode|id|no|lat|lon|rank)\b", re.I)
SIZE = re.compile(r"น้ำหนัก|ความ(?:ยาว|กว้าง|สูง|หนา|จุ)|^(?:กว้าง|ยาว|สูง|หนา)|ระยะ|พื้นที่|ปริมาตร|ขนาด|อุณหภูมิ|บรรจุ|\b(?:weight|length|width|height|size|volume|area|distance|capacity)\b", re.I)


def told(t, f):
    """{row: what the column says}, the first column included."""
    return {n: t.base.get(n, n) for n in t.rows} if f == t.first and f not in t.raw else t.raw[f]


def column(t):
    """(the column of units or None, the columns counted in them)."""
    if t.measured is None:
        cells = {f: {v.strip(" .") for v in set(told(t, f).values())} - {"", *DASH} for f in [*filter(None, [t.first]), *t.raw] if f not in t.calc}
        cells = {f: c for f, c in cells.items() if not c or not c <= {"บาท", "฿", "THB", "baht"}}  # the unit of a price counts nothing
        some = [f for f, c in cells.items() if re.fullmatch(SURE, bare(f)) or re.fullmatch(MAYBE, bare(f)) and any(map(KNOWN.fullmatch, c))]
        some = some or [f for f, c in cells.items() if c and re.fullmatch(LOOSE, bare(f), re.I) and not SIZE.search(f) and not CASH.search(f) and all(map(KNOWN.fullmatch, c))]
        t.measured = (some[0], quantities(t)) if len(some) == 1 else (None, set())
    return t.measured


def quantities(t):
    """The columns that the unit beside them belongs to: not money, and with no measure of their own."""
    def own(f):
        u = unit(f, t.label.get(f, ""))
        return bool(u and u not in TIME and (u != "piece" or not re.search("หน่วย|unit|รายการ|item", f, re.I)) or PER.search(f) and u not in TIME)
    free = [f for f in t.calc if not CASH.search(f) and not own(f) and not OTHER.search(re.sub(r"(?:ต่อ|/|per)\s*\S+$", "", bare(f)) or f)]
    either = [f for f in free if EITHER.fullmatch(bare(f))]
    sure = [f for f in free if f not in either and not SIZE.search(f)]
    priced = any(re.search("ราคา|ทุน|price|cost", f, re.I) for f in t.calc)
    for f in either:
        rows = [v for v in t.num.values() if f in v and any(g in v for g in sure)]
        adds = len(sure) > 1 and rows and all(abs(sum(v.get(g, 0) for g in sure) - v[f]) < 0.005 for v in rows)
        if adds or not sure and not priced:
            sure = sure + [f] if adds else either
            break
    return set(sure or [f for f in free if SIZE.search(f)])


def kinds(t, x, names):
    """{kind: its rows} when a total over these rows would be wrong: they are in several currencies or units, or count something twice; else {}. Two reasons at once cut the rows by both.
    t.cause keeps [(why, the column that says it, {kind: its rows} by it alone)]."""
    ways = [("coins", lambda: coins.kinds(t, x, names), lambda: coins.columns(t)[0]),
            ("copies", lambda: copies.kinds(t, names), lambda: t.sheetcol),
            ("units", lambda: of_units(t, x, names), lambda: column(t)[0]),
            ("again", lambda: again.kinds(t, x, names) if x in t.calc else {}, lambda: t.again[x, len(t.rows)][0])]
    by, cause = {}, []
    for why, some, where in ways:
        more = some()
        if not more:
            continue
        said = {n: u for u, rows in more.items() for n in rows}
        cut = {}
        for u, rows in by.items():
            for n in rows:
                cut.setdefault((u or "no unit") + " / " + (said[n] or "no unit"), []).append(n)
        if by and len(cut) == len(by):
            continue  # the kinds before it keep these apart already
        by = cut or more
        cause.append((why, where(), more))
    if by:
        t.cause[x] = cause
    return by


def of_units(t, x, names):
    """{unit: its rows} when the rows hold quantities of more than one unit that the formula would add up, else {}. Rows with no unit stand under ""."""
    f, some = column(t)
    if not f or not set(x and t.value(x)[1]) <= some or re.search(r"[/÷]", x) or re.search(r"[*×]", x) and len(t.value(x)[1]) > 1:
        return {}
    said, by, spelled = told(t, f), {}, {}
    for n in names:
        w = " ".join(said.get(n, "").split())
        w = "" if w in DASH else w
        k = w.lower().strip(" .")
        k = next((u for u, v in ONE_UNIT.items() if k and (re.fullmatch(v, k) or re.fullmatch(v, k + "."))), k)
        by.setdefault(k, []).append(n)
        spelled.setdefault(k, Counter())[w] += 1
    if sum(map(bool, by)) < 2:
        return {}
    name = {k: min(c, key=lambda w: (-c[w], w)) for k, c in spelled.items()}
    return {name[k]: by[k] for k in sorted(by, key=lambda k: (not k, -len(by[k]), name[k]))}


def of_row(t, x, names):
    """{row: " ชิ้น"}, to stand behind the figure of one row; empty when one unit holds for all of them."""
    said = [more for why, _, more in t.cause[x] if why in ("coins", "units")] if kinds(t, x, names) else []
    return {n: f" {u}" for more in said for u, rows in more.items() for n in rows if u}


def named(x, u):
    return f"{x} ({u or 'no unit'})"


def note(t, x):
    """A line for every reason, see kinds."""
    say = {"again": lambda by: again.note(t, x), "coins": lambda by: coins.note(t, x, by), "copies": lambda by: copies.note(x),
           "units": lambda by: f"UNITS DIFFER: {x} is in {len(by)} units, see {column(t)[0]}; they can't be added together, so give each with its unit and no total of all"}
    return "\n".join(say[why](by) for why, _, by in t.cause[x])


def totals(t, x, v, size=str, among=None):
    """The line "x: count, total, average" for [(row, figure)], or one for every unit and a note. among: the rows that tell whether units differ."""
    line = lambda head, y: f"{head}: count {size(len(y))}, total {fmt(sum(y))}, average {fmt(sum(y) / len(y))}"
    by, got = kinds(t, x, among or [n for n, _ in v]), dict(v)
    if not by:
        return [line(x, [y for _, y in v])]
    each = [(u, [got[n] for n in rows if n in got]) for u, rows in by.items()]
    return [line(named(x, u), y) for u, y in each if y] + ([] if among else [note(t, x)])
