# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A column whose kinds of rows tell the same things again: all visitors, Thai visitors, foreign visitors. A total over them counts everybody twice.

It goes by the figures alone, never by a name or a word of the question: one kind has to be the sum of others, over all rows and in every group of another column."""
import itertools
from collections import defaultdict

MOST, GROUPS = 12, 6  # kinds in such a column; groups in which the sum has to hold, so that it is no chance


def cells(t, f):
    """{row: what it says}, the first column included."""
    return {n: t.base.get(n, n) for n in t.rows} if f == t.first and f not in t.raw else t.raw[f]


def found(t, x):
    """(the column, the kind, the kinds it is the sum of) for the figures of x, or None."""
    of = {n: v[x] for n, v in t.num.items() if x in v and n in t.rows}
    if len(of) < 2 * GROUPS:
        return None
    said = {f: cells(t, f) for f in dict.fromkeys([*filter(None, [t.first]), *t.raw]) if f != x}
    size = {f: len({c.get(n, "") for n in of}) for f, c in said.items()}
    beside = [f for f in said if GROUPS <= size[f] <= len(of) / 2]
    for f, c in said.items():
        if f in t.calc or not 2 <= size[f] <= MOST:
            continue
        total = defaultdict(float)
        for n, y in of.items():
            total[c.get(n, "")] += y
        some = [k for k, y in total.items() if k and y > 0]
        for a in some:
            for k in range(1, len(some)):
                for parts in itertools.combinations([b for b in some if b != a], k):
                    if abs(total[a] - sum(total[b] for b in parts)) <= max(0.011, total[a] * 1e-7) and any(holds(of, c, said[g], a, parts) for g in beside if g != f):
                        return f, a, parts
    return None


def holds(of, kind, group, a, parts):
    """Is it the sum in every group as well?"""
    whole, rest, rows = defaultdict(float), defaultdict(float), defaultdict(lambda: [0, 0])
    for n, y in of.items():
        k, g = kind.get(n, ""), group.get(n, "")
        if k == a:
            whole[g] += y; rows[g][0] += 1
        elif k in parts:
            rest[g] += y; rows[g][1] += 1
    if len({round(y, 2) for y in whole.values()}) < GROUPS or any(abs(whole[g] - rest[g]) > max(0.011 * sum(r), abs(whole[g]) * 1e-6) for g, r in rows.items()):
        return False
    # two branches with one target are two branches: one kind tells another again only when it cuts it up otherwise
    return len(parts) > 1 or sum(r[0] != r[1] for r in rows.values()) * 2 >= len(rows)


def kinds(t, x, names):
    """{kind: its rows} when a total over these rows would count something twice, else {}."""
    key = x, len(t.rows)
    if key not in t.again:
        t.again[key] = found(t, x)
    if not t.again[key]:
        return {}
    f, a, parts = t.again[key]
    said, by = cells(t, f), defaultdict(list)
    for n in names:
        by[said.get(n, "")].append(n)
    return dict(by) if a in by and any(b in by for b in parts) else {}


def note(t, x):
    f, a, parts = t.again[x, len(t.rows)]
    return f"NOT ADDED UP: the kinds of {f} tell the same things more than once: '{a}' {'is the sum of ' + ', '.join(map(repr, parts)) if len(parts) > 1 else f'has the same total as {parts[0]!r}'}. Give no total of all; give the figure of the kind that is asked for, or ask the user which is meant"
