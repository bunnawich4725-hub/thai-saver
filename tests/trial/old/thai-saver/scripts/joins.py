# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""One question over several files: which files are meant, and whether their rows may stand in one table.

The rows of all files become one table with a column for the file, so that every question works on it as on one file. They are added up under three conditions:
the files are of one kind, no row stands in two of them, and the user is told which files and how many rows were counted. What breaks a condition is found in the
files, never in the words of the question. Then no total over the files is given: an AI that sees a doubtful total passes it on (tried on 1 Jan 2027, 3 of 3)."""
import itertools, os, re, statistics
from collections import Counter

import units
from files import MADE, files_here, listing
from figures import few, fmt, norm
from reader import FILES, Sheet, split_totals, tables
from table import Table, grid
from worth import STOCK

COLUMN, MOST, SHOWN = "ไฟล์", 40, 12  # the column of the file; files in one question; files whose own figures are shown
COUNT = {w: i for i, w in enumerate("สอง สาม สี่ ห้า หก เจ็ด แปด เก้า สิบ".split(), 2)}
EVERY = re.compile(r"\s*(?:ของ|ใน|จาก)?\s*(?:ทุก(?:ๆ)?\s*ไฟล์|ทั้ง\s*(?P<n>\d+|" + "|".join(COUNT) + r")\s*ไฟล์|(?:โดย)?(?:แยก|แบ่ง|เทียบ)?\s*(?:เป็น)?(?:ตาม|ราย|แต่ละ)\s*(?:แต่ละ)?ไฟล์|\b(?:all|every|each)\s+(?:the\s+)?files?\b)", re.I)
WHOLE = re.compile("แปล|สรุป|translat|summar", re.I)  # a job over a file, not a figure from it
BILL = re.compile(r"เลขที่(?!บัญชี|บ้าน|นั่ง)|เลขบิล|บิล|ใบ(?:เสร็จ|กำกับ|สั่ง|ส่ง|แจ้ง)|invoice|receipt|order\s*(?:no|id|number)|bill", re.I)
EACH = re.compile(r"ราคา|ทุน|ต่อ|เฉลี่ย|price|cost|average|\bper\b", re.I)  # a figure of one piece: its sum over rows says nothing
MONEY = re.compile("พันบาท|หมื่นบาท|แสนบาท|ล้านบาท|ดอลลาร์|usd|thousand|million", re.I)


def which(words):
    """(the files, the words without them) when the request is for several files, else None: then all goes on as for one file."""
    text = " ".join(words)
    if not words or words[0] in ("table", "get", "top", "where", "sum") or any(w in ("table", "get", "top", "where", "sum") for w in words[1:2]) or WHOLE.search(text):
        return None
    found, named, left = files_here(), [], text
    typed = [w.strip("\"'“”,") for w in words]
    for p in [w for w in typed if re.search(r"[\\/]", w) and w.lower().endswith(FILES) and os.path.isfile(os.path.expanduser(w))]:
        named.append(os.path.expanduser(p)); left = left.replace(p, "\0")
    for p in sorted(found, key=lambda p: -len(os.path.basename(p))):  # the longest name first: a.csv is also the end of ba.csv
        base = os.path.basename(p)
        if base.lower() in left.lower():
            named.append(p); left = re.sub(re.escape(base), "\0", left, flags=re.I)
    named = list({os.path.realpath(p): p for p in named}.values())
    if len(named) > 1:
        lost = [w for w in re.findall(r"\S+", left) if w.strip("\"'“”,").lower().endswith(FILES)]
        if lost:
            raise ValueError(f"no file '{lost[0]}' here. Files here: {listing(found)}")
        left = re.sub(r"\s*(?:และ|กับ|,|\+|&|\band\b)?\s*\0", lambda m: " ", left)
        left = re.sub(r"(?:ของ|จาก|ใน|ระหว่าง|ไฟล์|เทียบ)(?=\s|$)|^\s*(?:เปรียบ)?เทียบ", " ", left)
        paths = sorted(named, key=lambda p: text.lower().find(os.path.basename(p).lower()))
    else:
        m = EVERY.search(text)
        if named or not m:
            return None
        paths = sorted((p for p in found if not re.search(MADE, os.path.basename(p))), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p)])  # 2 before 10
        if len(paths) < 2:
            return None
        if m["n"] and (int(m["n"]) if m["n"].isdigit() else COUNT[m["n"]]) != len(paths):
            raise ValueError(f"the request says {m['n']} files, but there are {len(paths)} here. Ask the user which ones are meant: {listing(paths)}")
        left = EVERY.sub(" ", text)
    if len(paths) > MOST:
        raise ValueError(f"{len(paths)} files are too many for one question, {MOST} is the most. Ask the user to name the files or to put them in a folder of their own")
    return paths, left.split()


def names(paths):
    """A short name for each file, with its folder only where two are called the same."""
    stem = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    return [s if stem.count(s) == 1 else os.path.splitext(os.path.relpath(p))[0].replace("\\", "/") for s, p in zip(stem, paths)]


def kind(got):
    """Why the files are not of one kind."""
    first, *more = [{norm(h): h for h in s.head} for _, s in got]
    for (n, _), head in zip(got[1:], more):
        if set(head) != set(first):
            return [f"{got[0][0]} and {n} have different columns ({few([h for k, h in {**first, **head}.items() if k not in head or k not in first], 6)})"]
    said = [(n, sorted({x.lower() for x in MONEY.findall(" ".join(s.titles))})) for n, s in got]
    return ["the titles name different units of money: " + "; ".join(f"{n}: {', '.join(x) or 'none'}" for n, x in said)] if len({tuple(x) for _, x in said}) > 1 else []


def bills(got, head):
    """[pairs of files that hold the same bill], or None when no column numbers the rows of every file."""
    for k, h in enumerate(head):
        cells = [[r[k] for r in rows] for _, rows in got]
        if BILL.search(h) and all(all(c) and len(set(c)) == len(c) for c in cells):
            held, out = [dict(zip(c, rows)) for c, (_, rows) in zip(cells, got)], []
            for (a, x), (b, y) in itertools.combinations(zip([n for n, _ in got], held), 2):
                both = x.keys() & y.keys()  # numbers that start again every month are the same, their rows are not
                if both and sum(sum(map(str.__eq__, x[i], y[i])) - 1 for i in both) > len(both) * (len(head) - 1) / 2:
                    out.append(f"{a} and {b} hold the same {h}: {len(both)} rows, such as {next(i for i in x if i in both)}")
            return out
    return None


def twice(got):
    """(why not to add up, what to tell) for rows that stand in two files letter by letter."""
    stop, tell, held = [], [], [(n, Counter(map(tuple, rows))) for n, rows in got]
    for (a, x), (b, y) in itertools.combinations(held, 2):
        both, least = sum((x & y).values()), min(sum(x.values()), sum(y.values()))
        if both:
            (stop if both * 2 >= least else tell).append(f"{a} and {b} have {both} of {least} rows that are the same")
    return stop, tell


def odd(got, each):
    """Files whose figures say that they hold another file again, or count in another unit: by each column's total and its middle value."""
    sums, middle = [], []
    for t in each:
        use = {f: [v[f] for v in t.num.values() if f in v] for f in t.calc if not EACH.search(f) and not units.OTHER.search(f)}
        sums.append({f: sum(v) for f, v in use.items() if sum(v)}); middle.append({f: statistics.median(v) for f, v in use.items() if v and statistics.median(v) > 0})
    near, out, n = lambda x, y: abs(x - y) <= max(0.011, abs(y) * 1e-9), [], len(each)
    for i, mine in enumerate(sums):
        rest = [j for j in range(n) if j != i]
        like = lambda some: [f for f in mine if all(f in sums[j] for j in some) and near(mine[f], sum(sums[j][f] for j in some))]
        for j in rest[i:]:
            if mine and len(like([j])) == len(mine) == len(sums[j]) and len(got[i][1]) == len(got[j][1]):
                out.append(f"{got[i][0]} and {got[j][0]} have as many rows and the same totals")
        # one column alone may come out by chance among thousands of ways to add up some of the files, two do not
        groups = [rest] if n > 2 else []
        if 3 < n <= 12:
            groups += [c for k in range(2, n - 1) for c in itertools.combinations(rest, k)]
        hit = next((c for c in groups if len(like(c)) >= (1 if len(c) == n - 1 else 2)), None)
        if hit:
            out.append(f"{got[i][0]} has the total of {', '.join(got[j][0] for j in hit)} together, as a summary of them would")
    if out:  # a row of a summary is large for that reason, not for its unit
        return out
    for f in dict.fromkeys(f for m in middle for f in m):
        have = [(m[f], got[i][0]) for i, m in enumerate(middle) if f in m]
        low, high = min(have), max(have)
        if 300 <= high[0] / low[0] <= 3000:
            out.append(f"{f}: a usual row is {fmt(low[0])} in {low[1]} and {fmt(high[0])} in {high[1]}, as if one of them counted in thousands")
    return out


def joined(paths):
    """(the files and their rows in one line, the table of all or None, why they are not to be added up, what else to tell)."""
    got, tell, other = [], [], []
    for n, p in zip(names(paths), paths):
        some = tables(p)
        if not some:
            other.append(os.path.basename(p))
        elif len(some) > 1 or some[0].unread or not some[0].rows or len(some[0].head) < 2:
            return f"FILES {len(paths)}: {few(names(paths), MOST)}", None, [f"{n} has several tables, or headings that cannot be read"], []
        else:
            got.append((n, split_totals(some[0])))
    if other:
        tell.append(f"INCOMPLETE: not tables, so not counted: {few(other)}. Tell the user")
    if len(got) < 2:
        return None
    line = f"FILES {len(got)}: " + "; ".join(f"{n} {len(s.rows)} rows" for n, s in got)
    why = kind(got)
    if why:
        return line, None, why, tell
    head = got[0][1].head; order = list(map(norm, head)); lined = []
    for n, s in got:
        at = [list(map(norm, s.head)).index(h) for h in order]
        lined.append((n, [[r[i] for i in at] for r in s.rows]))
    each = [grid(Sheet("", [], head, [list(r) for r in rows])) for _, rows in lined]
    if not all(isinstance(t, Table) for t in each):
        return line, None, ["a file is no table with names and figures"], tell
    same = bills(lined, head)
    why, some = twice(lined) if same is None else (same, [])
    why = why or odd(lined, each)
    stock = [h for h in head if re.search(STOCK, h, re.I)]
    if some and not stock:  # two branches may well have as many left of one thing
        tell.append(f"WARNING: {few(some, 4)}. They are counted in both. Tell the user")
    if stock:
        tell.append(f"WARNING: {few(stock)} is a balance. It adds up over branches, never over months: tell the user when the files are of different dates")
    tell += [f"{n}: {w}" for n, s in got for w in s.warn]
    name = COLUMN if COLUMN not in head else "file"
    table = grid(Sheet("", [f"[{n}] {x}" for n, s in got for x in s.titles], head + [name], [r + [n] for n, rows in lined for r in rows]))
    table.parts = [n for n, _ in got]
    return line, table, why, tell
