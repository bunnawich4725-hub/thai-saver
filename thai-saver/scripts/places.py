# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Columns whose numbers say which one and not how much: the year or the rank in front of a table, places written 1st, 2nd or อันดับ 3.

They can be compared and have a highest and a lowest, and are never added up: a total of years says nothing."""
import re

from figures import NUM, grouped, num
from marks import DASH

PLACE = re.compile(rf"(?:อันดับ(?:ที่)?|ลำดับ(?:ที่)?|ที่|no\.?|#|№)?\s*({NUM})\s*(?:st|nd|rd|th|\.)?", re.I)
ORDER = {"st", "nd", "rd", "th"}


def read(v):
    m = PLACE.fullmatch(v.strip())
    return num(m[1]) if m and grouped(m[1]) else None


def columns(t):
    """{column: {row: its number}}: the first column, and columns of places. One that holds words in half of its rows is none."""
    out = {}
    for f in [*filter(None, [t.first]), *t.why]:
        if f in t.mixed and not {u for u in t.mixed[f] if u} <= ORDER:
            continue  # 24 and 2 โหล
        cells = {n: t.base.get(n, n) for n in t.rows} if f == t.first and f not in t.raw else t.raw.get(f, {})
        cells = {n: v for n, v in cells.items() if v.strip() and v.strip() not in DASH and v != "(no name)"}
        got = {n: x for n, v in cells.items() for x in [read(v)] if x is not None}
        if got and 2 * len(got) > len(cells):
            out[f] = got
    return out
