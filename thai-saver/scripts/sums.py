# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""The sums an AI writes out in its answer, done again by code: 236,500 - 200,000 = 36,500, 40,000 × 2% × 3.

A figure that no line holds is right when it comes out of figures that do stand there, by the working the answer itself shows
(as Proof-Carrying Numbers, arXiv 2509.06902: a figure counts as verified only when its own check passes; otherwise it stays marked)."""
import re
from figures import DIGITS

HIDDEN = {ord(c): None for c in "\u200b\u200c\u200d\u2060\ufeff\u00ad"}  # characters nobody sees, inside a figure too
WORDS = {"ลบ": "-", "ลบด้วย": "-", "ลบออกด้วย": "-", "หัก": "-", "หักด้วย": "-", "หักออกด้วย": "-", "บวก": "+", "บวกด้วย": "+", "บวกกับ": "+", "คูณ": "*", "คูณด้วย": "*", "คูณกับ": "*", "หาร": "/", "หารด้วย": "/"}
SIGNS = {"−": "-", "–": "-", "—": "-", "×": "*", "x": "*", "X": "*", "·": "*", "÷": "/"}
TOKEN = re.compile(r"(?P<num>(?<![\d.,A-Za-z])\d[\d,]*(?:\.\d+)?)\s*(?P<pc>%%|เปอร์เซ็นต์)?|(?P<op>[-+*×÷−–—·]|/(?![ก-๙])|(?<![ก-๙])/|(?<![A-Za-z])[xX](?![A-Za-z]))|(?P<par>[()=])|(?P<word>(?:%s)(?=\s|[ก-๙ ]{0,26}\d))|(?P<rest>(?<=[ก-๙])/(?=[ก-๙])|[^\s\d()=*+×÷−–—·|;:\[\]-]+?(?=\s|$|[\d()=*+×÷−–—·|;:\[\]/-]))|(?P<gap>\s+)|(?P<other>.)" % "|".join(sorted(WORDS, key=len, reverse=True)))
APART = re.compile(r"(?:ต่าง|ห่าง|ผิดไป|ผิดพลาด|ผิด|เพิ่ม|เหลือ|เกิน|ขาด|ลดลง|มากกว่า|น้อยกว่า|สูงกว่า|ต่ำกว่า|กำไร|ควรจะเป็น)[^\d\n]{0,25}$")  # a difference is told here


def clean(s):
    return s.translate(DIGITS).translate(HIDDEN)


def key(x):
    """A figure in the one spelling proof.py compares: 36,500.00 is 36500."""
    x = x.replace(",", "")
    return x.rstrip("0").rstrip(".") if "." in x else x


def near(value, raw):
    """Is the figure the value, rounded no more than its own last place?"""
    places = len(raw.split(".")[1]) if "." in raw else 0
    return abs(value - float(raw.replace(",", ""))) <= (0.5 * 10 ** -places if places or value != round(value) else 0) + 1e-6


def value(some):
    """What the tokens of one side come to, or None when they make no sum. 5% after - or + is a part of what stands before it."""
    some = list(some)
    while some and some[0] == "(" and some.count("(") > some.count(")"):
        some.pop(0)
    while some and some[-1] == ")" and some.count(")") > some.count("("):
        some.pop()
    at = 0

    def one():
        nonlocal at
        t = some[at]
        at += 1
        if t == "(":
            v = add()
            if some[at] != ")":
                raise ValueError
            at += 1
            return v[0], False
        if not isinstance(t, tuple):
            raise ValueError
        return (float(t[0].replace(",", "")) / (100 if t[1] else 1)), t[1]

    def times():
        nonlocal at
        v, part = one()
        while at < len(some) and some[at] in ("*", "/"):
            op, part = some[at], False
            at += 1
            w = one()[0]
            v = v * w if op == "*" else v / w
        return v, part

    def add():
        nonlocal at
        v, part = times()
        while at < len(some) and some[at] in ("+", "-"):
            sign = 1 if some[at] == "+" else -1
            at += 1
            w, rate = times()
            v, part = v * (1 + sign * w) if rate and not part else v + sign * w, part and rate
        return v, part
    try:
        v = add()[0]
        return v if at == len(some) else None
    except (ValueError, IndexError, ZeroDivisionError, OverflowError):
        return None


def chains(line):
    """Every written-out sum of a line: [(its sides, each a list of tokens, start, end)]. Units and names between the figures are passed over: 342 ชิ้น ลบด้วย จองแล้ว 118 ชิ้น = 224."""
    out, run, start, end, passed = [], [], 0, 0, 0

    def close():
        nonlocal run, passed
        while run and not isinstance(run[-1], tuple) and run[-1] != ")":
            run.pop()
        if any(x in run for x in "+-*/"):
            sides, side = [], []
            for x in run + ["="]:
                if x == "=":
                    sides.append(side)
                    side = []
                else:
                    side.append(x)
            out.append((sides, start, end))
        run, passed = [], 0
    for m in TOKEN.finditer(line):
        kind = m.lastgroup if m.lastgroup != "pc" else "num"
        last = run[-1] if run else None
        if kind == "gap":
            continue
        if kind == "rest":
            passed += len(m[0])
            if passed > 40:
                close()
            continue
        if kind == "num":
            if isinstance(last, tuple) or last == ")":
                close()
            if not run:
                start = m.start()
            run.append((m["num"], bool(m["pc"])))
        elif kind == "word" or kind == "op":
            if not (isinstance(last, tuple) or last == ")"):
                close()
                continue
            run.append(WORDS.get(m[0]) or SIGNS.get(m[0], m[0]))
        elif m[0] == "(":
            if isinstance(last, tuple) or last == ")":
                close()
            if not run:
                start = m.start()
            run.append("(")
        elif m[0] in (")", "="):
            if not run or m[0] == ")" and run.count("(") <= run.count(")") and "=" in run:
                close()
                continue
            if m[0] == "=" and not (isinstance(last, tuple) or last == ")"):
                close()
                continue
            if m[0] == ")" and run.count("(") <= run.count(")"):
                close()
                continue
            run.append(m[0])
        else:
            close()
            continue
        end, passed = m.end(), 0
    close()
    return out


def proven(text, known):
    """(the figures of an answer that code gets as well, from figures that are known; the answer with only the outcome of those sums in it)."""
    text = clean(re.sub(r"\[.*?\]", lambda m: " " * len(m[0]), text))
    good, places = set(), []
    told = {key(x) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    have = lambda t: key(t[0]) in known or key(t[0]) in good or key(t[0]) == "100"
    found, at = [], 0
    for line in text.split("\n"):
        found += [(sides, a + at, b + at, line) for sides, a, b in chains(line)]
        at += len(line) + 1
    for _ in range(3):  # a later sum may stand on the result of an earlier one
        for sides, a, b, line in found:
            for i, side in enumerate(sides):
                nums = [t for t in side if isinstance(t, tuple)]
                if len(nums) < 2 or not all(map(have, nums)):
                    continue
                v = value(side)
                if v is None:
                    continue
                if i + 1 < len(sides):  # what the answer says it comes to
                    nxt = [t for t in sides[i + 1] if isinstance(t, tuple)]
                    if len(nxt) == 1 and near(v * (100 if nxt[0][1] and not (any(t[1] for t in nums) and near(v, nxt[0][0])) else 1), nxt[0][0]):
                        good.add(key(nxt[0][0]))
                        places.append((a, b))
                    elif len(nxt) > 1 and value(sides[i + 1]) is not None and abs(value(sides[i + 1]) - v) < 1e-6 * max(1, abs(v)):
                        good |= {key(t[0]) for t in nxt if any(near(value(part), t[0]) for part in inner(side))}
                elif i == 0 and (re.search(r"[*×xX÷+]|\s[-−–—]\s|ลบ|คูณ|หาร|บวก|หัก", line)):
                    hit = {x for x in told if near(v, x) or near(v * 100, x)}
                    good |= hit
                    places += [(a, b)] if hit else []
        firm = [(m, key(m[1])) for m in re.finditer(r"(?<![\d.,A-Za-z])(\d[\d,]*(?:\.\d+)?)(\s*(?:%|เปอร์เซ็นต์))?", text)]
        sure = [float(k) for _, k in firm if k in known or k in good]
        for m, k in firm:  # and what follows from two figures of the answer: ผิดไป 1,000 beside 95,750 and 94,750; คิดเป็น 25% beside the part and the whole
            if k in known or k in good or not good and len(sure) < 2:
                continue
            if m[2] and any(b and abs(a / b * 100 - float(k)) < (0.05 if "." not in m[1] else 0.5 * 10 ** -len(m[1].split(".")[1])) for a in sure for b in sure if a < b):
                good.add(k)
            elif not m[2] and APART.search(text[:m.start()]) and any(abs(a - b - float(k)) < 1e-6 for a in sure for b in sure if b and a != b):
                good.add(k)
    for a, b in sorted(set(places), reverse=True):
        whole = text[a:b]
        text = text[:a] + (whole[whole.rindex("=") + 1:] if "=" in whole else " ").rjust(b - a) + text[b:]
    return good, text


def inner(side):
    """The parts in brackets of a side, worked out, and the side itself."""
    out, open_ = [side], []
    for i, x in enumerate(side):
        if x == "(":
            open_.append(i)
        elif x == ")" and open_:
            out.append(side[open_.pop() + 1:i])
    return [p for p in out if value(p) is not None]
