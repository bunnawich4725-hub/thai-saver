# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""Which rows of a sheet are its headings, and what each column is called. Read from the shape of the cells, never from the words of a question.

The rows of headings are told from the rows of data by what stands below them (as in Pytheas, VLDB 2020: a heading is a word over figures), and two or
three rows of headings become one name for each column, the upper one first (header trees, Chen and Cafarella, VLDB 2013): ไตรมาส 2 · จริง.
A name is never made up. When the columns cannot be named for certain, the caller sends the rows as they stand."""
import re

NUMBER = re.compile(r"[฿$(\s-]*\d[\d,]*(?:\.\d+)?\s*%?\)?\s*(?:บาท|฿)?")
MARK = re.compile(r"[-–—./x?*]*|n/?a|ไม่มี|ไม่ระบุ|null|none", re.I)
MONTH = r"(?:[ก-ฮ]\.\s?[ก-ฮ]\.|(?:เม|มี|มิ)\.\s?[ยค]\.|ม\.?ค\.?|มกรา\w*|กุมภา\w*|มีนา\w*|เมษา\w*|พฤษภา\w*|มิถุนา\w*|กรกฎา\w*|สิงหา\w*|กันยา\w*|ตุลา\w*|พฤศจิกา\w*|ธันวา\w*|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)"
DAY = r"(?:วัน)?(?:จันทร์|อังคาร|พุธ|พฤหัส(?:บดี)?|ศุกร์|เสาร์|อาทิตย์|จ|อ|พ|พฤ|ศ|ส|อา|(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*)\.?"
DATE = re.compile(rf"\d{{4}}-\d\d?-\d\d?(?: 00:00(?::00)?)?|\d\d?\s*[/-]\s*\d\d?(?:\s*[/-]\s*\d{{2,4}})?|\d\d?[\s-]*{MONTH}\s*-?\s*(?:\d{{2,4}})?|{DAY}(?:\s*\d\d?(?:\s*[/-]\s*\d\d?)?)?", re.I)
YEAR = re.compile(r"(?:19|20|25)\d\d")
DEEP = 3  # rows of headings below the first one


def kind(c):
    return "" if not c else "mark" if MARK.fullmatch(c) else "date" if DATE.fullmatch(c) else "number" if NUMBER.fullmatch(c) else "word"


def days(row):
    """The columns of a row that is days or dates side by side, from the first to the last, or [] when it is none."""
    at = [i for i, c in enumerate(row) if kind(c) == "date"]
    if len(at) >= 3 and len({row[i] for i in at}) >= min(len(at), 5):
        return at
    at = [i for i, c in enumerate(row) if re.fullmatch(r"\d\d?", c) and 1 <= int(c) <= 31]
    ones = [int(row[i]) for i in at]
    return at if len(at) >= 5 and all(b == a + 1 or b == 1 and a >= 28 for a, b in zip(ones, ones[1:])) else []


def calendar(rows, j):
    """Is row j days side by side over rows that are not?"""
    at = days(rows[j])
    below = [r for r in rows[j + 1:j + 21] if not days(r)]
    return at if below and len(below) >= 0.7 * len(rows[j + 1:j + 21]) or at and rows[j + 1:j + 2] and days(rows[j + 1]) and calendar(rows, j + 1) else []


def figures(rows, start):
    """The columns that hold figures from a row on."""
    some = rows[start:start + 40]
    out = []
    for i in range(len(rows[0])):
        kinds = [k for k in (kind(r[i]) for r in some) if k not in ("", "mark")]
        if kinds and kinds.count("number") >= 0.6 * len(kinds):
            out.append(i)
    return out


def under(rows, over, j):
    """Is row j a second row of headings below row j - 1?"""
    row, up = rows[j], rows[j - 1]
    if calendar(rows, j):
        return True
    kinds, cols = list(map(kind, row)), figures(rows, j + 1)
    if "number" in kinds or kinds.count("word") < 2 or not any(rows[j + 1:]):
        return False
    words = [i for i in cols if kinds[i] in ("word", "date")]
    if cols and not words:
        return False
    wide = bool(over[j - 1])  # cells merged across, as Excel says
    gap = any(i and not up[i] and any(up[:i]) and row[i] and i in words for i in range(len(row)))
    twice = any(up[i] and up[i] == up[i + 1] for i in range(len(up) - 1))
    if not cols:  # words over words: only cells merged across tell it
        return wide and not any(over[j + 1:j + 6]) and all(row[i] for i in over[j - 1])
    return wide or gap or twice


def found(rows, over, k):
    """(first, last) row of the headings around row k, which the count of filled cells chose."""
    last = k
    for j in range(k + 1, min(k + 1 + DEEP, len(rows) - 1)):
        if last == j - 1 and under(rows, over, j) or calendar(rows, j):
            last = j
    first = k
    while first and k - first < DEEP and last < len(rows) - 1:
        up, row = rows[first - 1], rows[first]
        named = [i for i, c in enumerate(up) if c]
        spans = bool(over[first - 1]) and len(named) + len(over[first - 1]) < 0.9 * len(row) + (len(named) > 1) * len(row)
        fills = any(not row[i] for i in named) and len(named) > 1
        same = len([c for c in row if c]) > len({c for c in row if c})
        if any(kind(c) == "number" and not YEAR.fullmatch(c) for c in up) and not days(up) or not (spans or len(named) > 1 and (fills or same)) or not any(row[i] for i in range(len(row)) if i not in named):
            break
        if not figures(rows, last + 1) and not calendar(rows, last) and not spans:
            break
        first -= 1
    return first, last


def names(rows, over):
    """One name for each column from its rows of headings."""
    whole = []
    for r, (row, merged) in enumerate(zip(rows, over)):
        row = list(row)
        if r < len(rows) - 1:
            for i in range(1, len(row)):
                if i in merged:
                    row[i] = row[merged[i]]
                elif not row[i] and not any(over) and rows[r + 1][i] and row[i - 1] and rows[r + 1][i - 1]:  # ไตรมาส 1 written once over its columns
                    row[i] = row[i - 1]
        whole.append(row)
    out = []
    for i in range(len(rows[0])):
        out.append(" · ".join(dict.fromkeys(re.sub(r"\s+", " ", r[i]) for r in whole if r[i])))
    return out


def unsure(head, rows, deep):
    """Why the columns cannot be named for certain, or "". deep: were there several rows of headings?"""
    held = [i for i in range(len(head)) if any(r[i] for r in rows)]
    blank = [i for i in held if not head[i]]
    twice = {h for h in head if h and head.count(h) > 1}
    if deep and (blank or twice):
        return "a column has no name of its own"
    if len(blank) > 1 and len(blank) >= 0.25 * len(held) or len(twice) > 1:
        return "several columns have no name, or the same one"
    cols = figures([head] + rows, 1)
    if cols and len(rows) > 1 and all(kind(head[i]) == "number" for i in cols) and not all(YEAR.fullmatch(head[i]) for i in cols) and not days(head):
        return "the first row holds figures, not names"
    return ""


def blocks(rows, at):
    """The tables of a sheet that stand one below the other with an empty row between: [(first, end)] of the rows. at: the number of each row in the file. What is not clearly another table stays with the one above it."""
    starts = [0] + [i for i in range(1, len(rows)) if at[i] > at[i - 1] + 1] + [len(rows)]
    out = []
    for a, b in zip(starts, starts[1:]):
        body = rows[a:b]
        k = 1 if len(body) > 2 and sum(map(bool, body[0])) == 1 else 0
        filled = lambda r: [i for i, c in enumerate(r) if c]
        top = filled(body[k]) if len(body) > k + 1 else []
        cols = [i for i in figures(body, k + 1) if i in top] if top else []
        head = len(top) > 1 and "number" not in map(kind, body[k]) and cols and all(kind(body[k][i]) == "word" for i in cols)
        title = len(out) == 1 and max(len(filled(r)) for r in rows[out[0][0]:out[0][1]]) < 2  # one cell a row above the first table is what stands over it, however many lines
        if out and out[-1][1] - out[-1][0] > 1 and not title:
            before = statistics_width(rows[out[-1][0]:out[-1][1]])
            wide = max(len(filled(r)) for r in body)
            thin = before >= 6 and 1 < wide <= before / 2 and len(body) > 1
            if head or thin or len(body) > 3 and calendar_any(body):
                out.append([a, b])
                continue
        if out:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


def statistics_width(rows):
    some = sorted(sum(map(bool, r)) for r in rows)
    return some[len(some) // 2]


def calendar_any(rows):
    return any(calendar(rows, j) for j in range(min(4, len(rows) - 1)))
