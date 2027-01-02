# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A figure that needs two tables: the quantities stand in one, the price or the kind of each code in another.

Every row of the one is completed with its row of the other, by the column that both have. Three conditions, found in the tables and never in the words of the question:
each code stands once in the other table, so that no row is counted twice; codes that the other table lacks are told; and a figure of the other table alone, which
would come back with every row, is not added up (adds_up). The same rules as in data models: many rows to one, additive figures only from the side of the many."""
import re
from collections import Counter

from figures import few, norm
from heard import cells, headings, tidy
from marks import DASH
from reader import Sheet
from table import Table, grid

CODE = re.compile(r"รหัส|เลขที่|เลขทะเบียน|บาร์โค้ด|\b(?:sku|code|barcode|id|no)\b", re.I)
MOST = 6  # tables looked at together


def key_of(t, f):
    """{row: what it says in this column, as it is compared}, without the empty ones."""
    return {n: norm(v) for n, v in cells(t, f).items() if norm(v) and v.strip() not in DASH and v != "(no name)"}


def shared(a, b):
    """[(column of a, column of b)] with one heading, that may name a row: no column of plain quantities."""
    of = {norm(tidy(f)): f for f in headings(b)}
    some = [(f, of[norm(tidy(f))]) for f in headings(a) if norm(tidy(f)) in of]
    return [(f, g) for f, g in some if f not in a.calc or CODE.search(f)]


def once(t, f):
    """({code: its row}, codes that stand on rows that differ)."""
    out, twice = {}, []
    same = lambda n, m: all(c.get(n, "") == c.get(m, "") for c in (cells(t, g) for g in headings(t)))
    for n, k in key_of(t, f).items():
        if k not in out:
            out[k] = n
        elif not same(out[k], n):
            twice.append(cells(t, f)[n])
    return out, twice


def link(many, one):
    """(the table of many with the columns of one, what to tell), or (None, why not); both are (name, Table)."""
    (a, x), (b, y) = many, one
    pairs, why = shared(x, y), ""
    for f, g in pairs:
        rows, twice = once(y, g)
        mine = key_of(x, f)
        found = sum(k in rows for k in mine.values())
        if twice:
            why = why or f"{g} {few(dict.fromkeys(twice), 3)} stands on more than one row of {b}, and it is not known which one counts; both together would count rows twice"
            continue
        if not mine or 2 * found < len(mine):
            why = why or f"most of the {f} in {a} are not in {b} (such as {few(dict.fromkeys(cells(x, f)[n] for n, k in mine.items() if k not in rows), 3)})"
            continue
        have = {norm(tidy(h)): h for h in headings(x)}
        new = [h for h in headings(y) if norm(tidy(h)) not in have]
        if not new:
            continue
        said = {h: cells(y, h) for h in headings(y)}
        its = {n: rows.get(k) for n, k in mine.items()}
        tell = [f"LINKED: each row of {a} with its row of {b}, by {f}. Say so"]
        lost = Counter(cells(x, f).get(n) or "blank" for n in x.rows if its.get(n) is None)
        if lost:
            tell.append(f"LEFT OUT: {sum(lost.values())} of {len(x.rows)} rows of {a} have a {f} that {b} does not hold ({few((f'{k}: {c}' for k, c in lost.most_common()), 6)}). Nothing of {b} is known for them, so they are in no figure that needs it. Tell the user")
        single = len(set(mine.values())) == len(mine)  # one row to one: nothing comes back twice, but rows that only the other table has would be missed
        alone = [cells(y, g)[m] for taken in [set(mine.values())] for k, m in rows.items() if k not in taken] if single else []
        if alone:
            tell.append(f"LEFT OUT: {len(alone)} rows of {b} have a {g} that {a} does not hold ({few(alone, 6)}). They are in no figure here. Tell the user")
        for h in headings(y):  # a price in both: the one of the row counts
            h_ = have.get(norm(tidy(h)))
            if h_ and h != g and any(m is not None and norm(cells(x, h_).get(n, "")) != norm(said[h].get(m, "")) for n, m in its.items()):
                tell.append(f"CHECK: {h_} stands in both tables and is not the same; the one of {a} was used. Say so")
        head = headings(x)
        mine_ = [cells(x, h) for h in head]
        t = grid(Sheet("", [], head + new, [[c.get(n, "") for c in mine_] + [said[h].get(its.get(n), "") for h in new] for n in x.rows]), move=False)
        if not isinstance(t, Table) or len(t.rows) != len(x.rows):
            return None, f"{a} and {b} could not be put together"
        t.titles, t.totals, t.sheetcol, t.parts, t.file, t.warn = x.titles, x.totals, x.sheetcol, x.parts, x.file, [*x.warn, *(w for w in y.warn if w not in x.warn)]
        t.linked = {**x.linked, **{h: b for h in new if not single}}
        return t, tell
    return None, why


def linked(data):
    """[(name, Table, what to tell)] for every table that others complete, the one with the most rows first; and why others could not."""
    some = [(n, t) for n, t in data if isinstance(t, Table) and not t.common and not t.note and not t.across]
    out, whys, done = [], {}, set()
    if not 1 < len(some) <= MOST:
        return out, []
    for n, t in sorted(some, key=lambda x: -len(x[1].rows)):
        full, tell = t, []
        for m, other in some:
            if other is t:
                continue
            got, said = link((n, full), (m, other))
            if got:
                full, tell = got, tell + said
                done.add(frozenset((n, m)))
            elif said:
                whys.setdefault(frozenset((n, m)), said)
        if full is not t:
            out.append((n, full, tell))
    return out, [why for pair, why in whys.items() if pair not in done]  # that it goes one way only is no fault


def adds_up(t, x):
    """May the figure x be added up over the rows? Its part from the other table comes back with every row, so it has to be multiplied by something of the row: with that at 0 nothing may be left."""
    used = t.value(x)[1]
    if not any(f in t.linked for f in used):
        return True
    n = next(iter(t.rows))
    keep = t.num[n]
    try:
        for size in (1.0, 7.0):
            t.num[n] = {**{f: size + i for i, f in enumerate(used)}, **{f: 0.0 for f in used if f not in t.linked}}
            if t.value(x)[0](n) != 0:
                return False
    finally:
        t.num[n] = keep
    return True
