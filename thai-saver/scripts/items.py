# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Which "1." is ข้อ 1 and which is the first option under it: read from the run of the numbers over the whole file, never from what a line says.

The items of a file are the run 1, 2, 3 ... that leaves only runs from 1 (options, statements) between its numbers. A number that several places may have equally well gets all of them, and the reader is told."""
import re

from figures import DIGITS

SHAPES = {"N.": r"(\d{1,3})\.(?=\s*[^\s\d.]|\s+\d)", "N)": r"(\d{1,3})\)", "(N)": r"[(\[](\d{1,3})[)\]]", "ข้อ N": r"(?:ข้อ|คำถาม)\s*(?:ที่\s*)?(\d{1,3})(?![\d/]|\.\d)[.):]?"}
FEW = 3  # a run of fewer items tells nothing
PAIRS = 400000  # of numbers to compare: a file with more is left as unsure
MANY = 12  # places of one number that are still worth sending


def marks(text, shape):
    """[(number, where it stands)]: at the start of a line, and in the same line only the ones that go on from there (1. ก  2. ข)."""
    out = []
    for line in re.finditer(r"[^\n]+", text):
        m = re.compile(r"\s*" + shape).match(line[0])
        if not m or not int(m[1]):
            continue
        out.append((int(m[1]), line.start()))
        for x in re.finditer(r"(?<=\s)" + shape, line[0][m.end():]):
            if int(x[1]) == out[-1][0] + 1:
                out.append((int(x[1]), line.start() + m.end() + x.start()))
    return out


class Run:
    """The items of one way of writing numbers: n of them, at[k] the places that may be ข้อ k."""
    def __init__(self, found):
        self.found, self.n, self.at = found, 0, {}
        v, size = [k for k, _ in found], len(found)
        by = {}
        for i, k in enumerate(v):
            by.setdefault(k, []).append(i)
        if size < FEW or sum(len(by[k]) * (len(by.get(k + 1, ())) + len(by.get(k + 2, ())) + len(by.get(1, ()))) for k in by) > PAIRS:
            return
        odd = [0] * (size + 1)  # how many numbers before each place go on from nothing
        for i, k in enumerate(v):
            odd[i + 1] = odd[i] + (k != 1 and (i == 0 or k != v[i - 1] + 1))
        between = lambda i, j: 0 if j <= i + 1 else (v[i + 1] != 1) + odd[j] - odd[i + 2]
        steps = [(i, j, between(i, j) + d - 1) for i, k in enumerate(v) for d in (1, 2) for j in by.get(k + d, ()) if j > i]  # d 2: one number was not read
        steps += [(i, j, between(i, j) + 1) for i, k in enumerate(v) if k >= FEW for j in by.get(1, ()) if j > i]  # a second set that begins at 1 again
        worst = (size + 1, 0)
        fore = [(between(-1, i), -1) if k == 1 else worst for i, k in enumerate(v)]
        for i, j, c in sorted(steps):
            fore[j] = min(fore[j], (fore[i][0] + c, fore[i][1] - 1))
        back = [(between(i, size), 0) for i in range(size)]
        for i, j, c in sorted(steps, reverse=True):
            back[i] = min(back[i], (back[j][0] + c, back[j][1] - 1))
        whole = [(a[0] + z[0], a[1] + z[1]) for a, z in zip(fore, back)]
        best = min(whole)
        path = [i for i in range(size) if whole[i] == best]
        n = max(v[i] for i in path)
        if n < FEW or best[0] > max(1, -best[1] * 0.05) or -best[1] < FEW:
            return
        first, last = min(path), max(path)
        inner = max([v[i] for i in range(first + 1, last) if whole[i] != best], default=0)
        apart, run = [], []  # a run before the items or after them that is longer than any under them may be items too: a second set, or the answers
        for i in [*range(first), *range(last + 1, size), None]:
            if run and (i is None or v[i] == 1 or i == last + 1):
                apart += run if run[0] < first or len(run) > inner else []
                run = []
            if i is not None:
                run.append(i)
        self.n, self.inner = n, inner
        self.line = {}  # the places on the best way through alone
        for i in path:
            self.line.setdefault(v[i], []).append(i)
        for i in sorted(set(path) | set(apart)):
            self.at.setdefault(v[i], []).append(i)

    def sure(self):
        return self.n and all(len(x) == 1 for x in self.at.values())

    def end(self, i, length):
        """Where the item at i ends: at the next item, and for the last one after as much as the longest of the others."""
        here = self.found[i][1]
        stops = sorted({self.found[j][1] for x in self.at.values() for j in x})
        after = [p for p in stops if p > here]
        if after:
            return after[0]
        return min(length, here + max([z - a for a, z in zip(stops, stops[1:])], default=length))


def items(text):
    """The Runs through the file, first the one that tells most: a sure one before an unsure one, then the longest. Empty when no numbers run through it."""
    text = text.translate(DIGITS)
    runs = [Run(marks(text, s)) for s in SHAPES.values()]
    return sorted((r for r in runs if r.n), key=lambda r: (bool(r.sure()), r.n), reverse=True)


def answers(text, runs, k):
    """[(start, end)] where item k stands once more below the items, written another way: the answers at the end (12) 1), one below the other, along a line or in columns."""
    main, out = runs[0], []
    for r in runs[1:]:  # as long a run of another shape, which the options never are
        if r.n * 2 >= main.n and r.n > main.inner and len(r.line.get(k, ())) == 1:
            out.append((r.found[r.line[k][0]][1], r.end(r.line[k][0], len(text))))
    under = max([main.inner] + [r.n for r in runs[1:] if r.n * 2 < main.n])  # the options, in whichever shape
    plain, below = text.translate(DIGITS), main.found[main.line[main.n][0]][1]
    for line in re.finditer(r"[^\n]+", plain[below:]):
        at = list(re.finditer(r"(?<!\S)[(\[]?(\d{1,3})[.)\]](?=\s)", line[0]))
        if len(at) > 1 and max(int(m[1]) for m in at) > under:
            for m, z in zip(at, [m.start() for m in at[1:]] + [len(line[0])]):
                here = below + line.start() + m.start()
                if int(m[1]) == k and here > below:
                    out.append((here, below + line.start() + z))
    return out


def wanted(q):
    """The numbers behind ข้อ in a question: ข้อ 3, ข้อ 3 กับ 7, ข้อ 5-8."""
    out = []
    for m in re.finditer(r"(?<!หัว)ข้อ\s*(?:ที่\s*)?(\d{1,3}(?![\d./]*\d)(?:\s*(?:-|ถึง|กับ|และ|,)\s*(?:ข้อ\s*)?(?:ที่\s*)?\d{1,3}(?![\d./]*\d|\s*[ก-๙]))*)", q.translate(DIGITS)):
        nums = [int(x) for x in re.findall(r"\d+", m[1])]
        if len(nums) == 2 and re.search("-|ถึง", m[1]) and nums[0] < nums[1] <= nums[0] + 60:
            nums = range(nums[0], nums[1] + 1)
        out += [x for x in nums if x not in out]
    return out


def asked(q, text):
    """What the question names by its number: ([(number, start, end)], a line on what is unsure or ""), or ([], "")."""
    nums = wanted(q)
    runs = items(text) if nums else []
    if not runs or any(k not in runs[0].at for k in nums):
        return [], ""
    found = [(k, runs[0].found[i][1], runs[0].end(i, len(text))) for k in nums for i in runs[0].at[k]]
    for k in nums:
        for a, z in answers(text, runs, k):
            if not any(a < y and x < z for _, x, y in found):
                found.append((k, a, z))
    if len(found) > MANY * len(nums):
        return [], ""
    many = [k for k in nums if sum(x[0] == k for x in found) > 1]
    return found, f"CHECK: more than one place in the file is numbered {', '.join(map(str, many))}, and all of them are below. Tell the user which one you answer from, or ask which one is meant" if many else ""


def how_many(q, text):
    """A line that says how many items the file has, when the question asks for it (กี่ข้อ) and one run of numbers goes through the file; else none."""
    run = next(iter(items(text)), None) if re.search("กี่\\s*ข้อ", q) else None
    if not run or not run.sure() or len(run.at) != run.n:
        return []
    return [f"COUNTED: the numbers of the items run from 1 to {run.n} through the file: {run.n} ข้อ. If the question is about another number of ข้อ (how many to pass, to choose), answer it from the text"]
