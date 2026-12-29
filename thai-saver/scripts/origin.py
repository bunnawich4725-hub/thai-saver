# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""Where in the file an answer from a table stands: the sheet and the rows, as Excel numbers them. Found by code, so no AI has to copy a place and none can make one up."""
import csv, io, os, re

from figures import norm
from placed import NUMBER, Table, groups, mentions, plain, value
from reader import EXCEL, clean, read_text, separator, workbook

MOST = 8  # runs of rows that are named one by one; more are only counted


def sheets(path, only=""):
    """[(sheet name, head, [(row number, cells)])] of a table file, or [] when its rows have no number a user could look up."""
    if path.lower().endswith(EXCEL):
        raw = [(name, [(getattr(r, "at", i), r) for i, r in enumerate(rows, 1)]) for name, hidden, rows, _ in workbook(path) if norm(only) in norm(name) and (only or not hidden)]
    elif path.lower().endswith((".csv", ".tsv")):
        text = read_text(path)
        raw = [("", list(enumerate(csv.reader(io.StringIO(text), delimiter=separator(text, path) or ","), 1)))]
    else:
        return []
    out = []
    for name, rows in raw:
        s = clean([r for _, r in rows], name)
        if s and s.rows:
            full = [(n, r) for n, r in rows if any(c is not None and str(c).strip() for c in r)][-len(s.rows):]  # clean() drops empty rows and what stands above the head
            out.append((name, s.head, [(n, cells) for (n, _), cells in zip(full, s.rows)]))
    return out


def runs(numbers):
    """3, 5-7: rows in as few words as they can be told."""
    out = []
    for n in sorted(set(numbers)):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return "แถว " + ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out) if len(out) <= MOST else f"{sum(b - a + 1 for a, b in out)} แถว ระหว่างแถว {out[0][0]} ถึง {out[-1][1]}"


def held(table, text, question):
    """(the rows of a table an answer tells of, whether figures of theirs are in it): by the names in the answer, else by those in the question, with the figures beside them."""
    said = mentions(table, text)
    figures = {value(m[0]) for m in NUMBER.finditer(text) if not any(a <= m.start() < b for a, b, _ in said)} - {None}
    has = lambda n: any(value(c) in figures for c in table.rows[n])
    asked = [x[2] for x in mentions(table, question)]
    names = [x[2] for g in groups(said, text) for x in g] or asked
    if not names:
        some = [n for n in range(len(table.rows)) if has(n)]
        return (some, True) if 0 < len(some) <= 3 else ([], False)
    for one in asked:  # ตรัง in the question narrows ม.ค. in the answer
        names = [x & one or x for x in names]
    every = set().union(*names)
    beside = {n for a in names for b in names if a != b for n in a & b}
    sure = [n for n in sorted(every) if has(n)]
    return (sure, True) if sure else (sorted(beside or every), False)


def origin(path, text, lines, question, only="", doubted=False):
    """One line for the user: ที่มา: ชีต 'มกราคม' แถว 5. "" when no row can be told."""
    text = re.sub(r"(?m)^\s*\d+[.)]\s", " ", text)
    every = sheets(path, only)
    named = [s for s in every if s[0] and plain(s[0]) and (plain(s[0]) in plain(question) or plain(s[0]) in plain(text))]
    found = []
    for name, head, rows in named or every:
        table = Table(head, [r for _, r in rows])
        some, sure = held(table, text, question)
        found.append((name, [rows[n][0] for n in some], sure, rows))
    if any(sure for _, _, sure, _ in found):
        found = [x for x in found if x[2]]
    where = [(name, some) for name, some, _, _ in found if some]
    whole = any(re.match(r"worked out from all \d+ rows|WORKED OUT by code from all", l) for l in lines)
    if whole and not any(sure for _, _, sure, _ in found):
        where = [(name, [n for n, _ in rows]) for name, _, _, rows in found]
    if not where:
        return ""
    count = sum(len(r) for _, r in where)
    told = "; ".join((f"ชีต '{name}' " if name else "") + runs(some) for name, some in where[:4]) + (f"; และอีก {len(where) - 4} ชีต" if where[4:] else "")
    summed = not any(sure for _, _, sure, _ in found) and count > 1
    return ("ให้ดูที่: " if doubted else "คิดจาก: " if summed else "ที่มา: ") + told + ("" if where[0][0] else f" ของ {os.path.basename(path)}")
