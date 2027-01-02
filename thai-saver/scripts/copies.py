# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A sheet of a workbook that holds the rows of another sheet again: a backup, or a copy that somebody went on with. Added together they count everything twice.

It goes by the rows alone, and by the name of the sheet. Two months with the same wages are two months: sheets whose rows have no date of their own are only told of."""
import re
from collections import Counter

import dates
from figures import norm

LEAST = 3  # rows; fewer are alike by chance
MARK = re.compile(r"\(\d+\)\s*$|copy|สำเนา|สำรอง|backup|แก้ไข|แก้แล้ว|ล่าสุด|เดิม|เก่า|final|\bv\d", re.I)  # how a copy is called


def rows_of(t):
    """{sheet: its rows, each without the name of the sheet}."""
    said, out = t.raw[t.sheetcol], {}
    for n in t.rows:
        out.setdefault(said.get(n, ""), Counter())[(t.base.get(n, n), *(t.raw[f].get(n, "") for f in t.raw if f != t.sheetcol))] += 1
    return out


def pairs(t):
    """[(sheet, the sheet before it that holds its rows too, how many of them, how many it has)]."""
    of = list(rows_of(t).items())
    out = []
    for i, (b, rows) in enumerate(of):
        hit = [(sum((rows & some).values()), a, sum(some.values())) for a, some in of[:i]]
        same, a, size = max(hit, key=lambda h: h[0], default=(0, "", 0))
        if same >= LEAST and same * 2 >= min(sum(rows.values()), size):
            out.append((b, a, same, sum(rows.values()), same == size == sum(rows.values())))
    return out


def once(t, said):
    """Leaves out a sheet that is a copy of another, unless the request names it or asks for each sheet; told in t.warn. A copy that was changed stays, and t.apart keeps the two from being added up."""
    if not t.sheetcol or t.sheetcol not in t.raw or len(t.parts) < 2:
        return
    found = pairs(t)
    if not found:
        return
    now, k = dates.today(), norm(said)
    dated = any(f != t.sheetcol and dates.column({n: t.base.get(n, n) for n in t.rows} if f == t.first else t.raw[f], now) for f in filter(None, [t.first, *t.raw]))
    named = [p for p in t.parts if len(norm(p)) > 1 and norm(p) in k]
    named = [p for p in named if not any(p != o and norm(p) in norm(o) for o in named)]
    gone = set()
    for b, a, same, size, whole in found:
        sure = dated or MARK.search(a) or MARK.search(b)
        if whole and sure and not {a, b} <= set(named) and norm(t.sheetcol) not in k:
            gone.add(a if b in named else b)
            t.warn.append(f"SAME SHEET: '{b}' holds the same {size:,} rows as '{a}', so they were counted once. Say so")
        elif sure:
            t.apart = True
            t.warn.append(f"SAME SHEET: {same:,} of the {size:,} rows of '{b}' also stand in '{a}', so a total or a count over both is wrong. Say this and give one sheet, or ask the user which is right")
        elif whole and not (dates.month_of(a) and dates.month_of(b) or dates.atoms(a, now) and dates.atoms(b, now)):
            t.warn.append(f"CHECK: the sheets '{a}' and '{b}' hold the same {size:,} rows, and the figures here count both. Tell the user, in case one is a copy")
    if gone:
        t.drop_sheets(gone)


def kinds(t, names):
    """{sheet: its rows} when two of them hold the same rows, else {}."""
    if not t.apart:
        return {}
    by = {}
    for n in names:
        by.setdefault(t.raw[t.sheetcol].get(n, ""), []).append(n)
    return by if len(by) > 1 else {}


def note(x):
    return f"NOT ADDED UP: {x} is given for each sheet, see SAME SHEET"
