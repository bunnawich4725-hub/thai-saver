# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A PDF translated on its own pages: the words of a paragraph are taken out of the file and the translation is set in their place.

Pictures, lines, colours and everything that is not translated stay as the file draws them. A formula inside a paragraph goes along as it is, as one mark.
What can't be set (no room, a drawing that several pages share, a table without lines whose cells can't be told apart) stays in the original language, and that is told.
Every page is read again after the change: when anything else on it moved, the old page is used."""
import os, re, statistics, unicodedata
from collections import Counter

import book, pdf, shaped, slips
from shaped import Item, Shape, Slot
from typeset import OBJECT, Box, Drawn, Ink, Look, Made, face, fit, number
from pdf import Name, Ref, Stream

MATH = re.compile(r"CMMI|CMSY|CMEX|CMBSY|MSAM|MSBM|EUFM|EUSM|RSFS|STMARY|WASY|Math|Symbol|MTMI|MTSY|MTEX|[TP]XSY|[TP]XMI|BBOLD|ESINT|Dingbat|Wingding", re.I)
MONO = re.compile(r"Courier|Mono|CMTT|Consol|Typewriter|Menlo|SFTT|Inconsolata", re.I)
BOLD = re.compile(r"Medi\b|Demi|CMBX|CMB\d|SFBX|SFB\d|-Bd|LMRoman\w*-Bold", re.I)  # names that do not say bold
HANGS = re.compile(r"CMSY|CMEX", re.I)  # roots and large brackets hang from the line above
BULLET = re.compile(r"[-–•●○▪◦·➢✓■□►▶*]$")
START = re.compile(r"(?:[(\[]?(?:\d{1,3}|[๐-๙]{1,3}|[a-zA-Zก-ฮ])[.)\]]\s|\[\d+\]|[•●○▪◦➢✓■►]|\d+(?:\.\d+)+\.?\s|ข้อ\s*[\d๐-๙]+)")
SPOT = re.compile("([\x01-\x03\x05])(\\d*)\x04")  # 1 drawn letters, 2 and 3 the ends of a look, 5 code
LATIN = {"th", "en", "fr", "de", "es", "it", "pt", "id", "ms", "vi", "nl"}
ODD = ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError, EOFError, RecursionError
LATE = 1_500  # pages: above this the whole would be held in memory too long


def write(text, look=None):
    return re.sub("[\x00-\x08]", "", text)


class Piece(pdf.Bit):
    """Letters that stand together on one line, with the letters."""
    def __init__(self, letters):
        full = [k for k, l in enumerate(letters) if l.text.strip()]
        letters = letters[full[0]:full[-1] + 1]
        super().__init__(letters)
        self.letters = letters
        some = [l for l in letters if l.text.strip()]
        self.size = Counter(round(l.size, 1) for l in some).most_common(1)[0][0]
        self.y = statistics.median_low([l.y for l in some if abs(l.size - self.size) < 0.1])
        self.ink = Counter(l.drawn[0].ink if l.drawn else None for l in some).most_common(1)[0][0]
        self.top, self.foot = self.y + 0.8 * self.size, self.y - 0.25 * self.size


def rows(letters):
    """Lines of letters, with small raised and lowered ones in the line they belong to."""
    some = []
    for y, _, r in pdf.rows_of(letters):  # a raised figure may stand as high as a line of the next column
        most = max(l.size for l in r if l.text.strip() or len(r) == 1) if any(l.text.strip() for l in r) else 1
        for part in ([l for l in r if l.size >= 0.85 * most], [l for l in r if l.size < 0.85 * most]):
            if part:
                some.append([statistics.median(l.y for l in part), statistics.median(l.size for l in part), part])
    out = sorted(some, key=lambda r: -r[1])
    signs = {id(r): all(l.drawn and HANGS.search(l.drawn[0].font.name) for l in r[2] if l.text.strip()) for r in out}
    for r in out * 3:  # what stands beside a small letter finds its line only after that letter did
        near = [h for h in out if h is not r and (h[1] * 0.85 > r[1] and abs(h[0] - r[0]) < 0.65 * h[1] or signs[id(r)] and not signs[id(h)] and 0.1 * h[1] < r[0] - h[0] < 1.3 * h[1])]
        groups = []
        for l in r[2] if near else []:
            if groups and l.x - groups[-1][-1].end < 0.3 * l.size:
                groups[-1].append(l)
            else:
                groups.append([l])
        for g in groups:
            if not any(l.text.strip() for l in g):
                continue
            a, z = g[0].x, g[-1].end
            touch = [(abs(h[0] - r[0]), k) for k, h in enumerate(near) if not any(p.text.strip() and p.size > 0.9 * h[1] and min(p.end, z) - max(p.x, a) > 0.5 * min(z - a, p.end - p.x) for p in h[2])
                     and any(p.text.strip() and (-0.2 * h[1] < g[0].x - p.end < 0.9 * h[1] or -0.2 * h[1] < p.x - g[-1].end < 0.3 * h[1]) for p in h[2])]
            if touch:
                near[min(touch)[1]][2].extend(g)
                gone = set(map(id, g))
                r[2] = [l for l in r[2] if id(l) not in gone]
    for r in out:
        r[2].sort(key=lambda l: l.x)
    return sorted((r for r in out if any(l.text.strip() for l in r[2])), key=lambda r: -r[0])


def beside(pieces):
    """A column of running text with something else next to it, whose lines stand at other heights: (x between them, top, foot)."""
    prose = [b for b in pieces if len(b.text) > 25]
    for edge, sign in ((lambda b: b.end, 1), (lambda b: b.x, -1)):
        for at, n in Counter(round(edge(b)) for b in prose).most_common(3):
            mine = [b for b in prose if abs(edge(b) - at) < 2.5]
            if len(mine) < 5:
                continue
            s = statistics.median(b.size for b in mine)
            x = at + sign * 0.5 * s
            over = [b for b in pieces if b.x < x + 0.3 * s and b.end > x - 0.3 * s]
            low, high = min(b.y for b in mine), max(b.y for b in mine)
            if any(low <= b.y <= high for b in over):
                continue
            top, foot = min((b.foot for b in over if b.y > high), default=1e9), max((b.top for b in over if b.y < low), default=-1e9)
            band = [b for b in pieces if foot < b.y < top]
            own, other = [b for b in band if (b.end < x) == (sign > 0)], [b for b in band if (b.end < x) != (sign > 0)]
            if len(other) > 2 and sum(all(abs(b.y - o.y) > 0.12 * s for o in own) for b in other) >= 0.5 * len(other):
                return x, top, foot
    return None


def merged(lines, even=False):
    """A line stretched to both edges of its column has wide spaces, and is one line all the same. even: only when its spaces are about equal."""
    for k, r in enumerate(lines):
        if len(r) > 1:
            near = [b for n in (k - 1, k + 1) if 0 <= n < len(lines) for b in [max(lines[n], key=lambda b: b.end - b.x)] if abs(b.y - r[0].y) < 2 * b.size]
            gaps = [z.x - a.end for a, z in zip(r, r[1:])]
            if any(abs(b.x - r[0].x) < 1.6 * b.size and abs(b.end - r[-1].end) < 0.7 * b.size and b.end - b.x > 12 * b.size and abs(b.size - r[0].size) < 0.6 for b in near) and all(g < 3 * r[0].size for g in gaps) and not pdf.LIST.match(r[0].text) and not (even and (len(r) < 3 or max(gaps) - min(gaps) > 0.5 * r[0].size)):
                lines[k] = [Piece([l for b in r for l in b.letters])]
    return lines


class Cell:
    """Words that are set together: a paragraph, or one cell of a table."""
    def __init__(self, page, lines, room=None):
        self.page, self.lines, self.room, self.more, self.cap = page, lines, room, None, None  # room: the cell (left, right, foot); more: where the paragraph goes on
        self.size = Counter(b.size for b in lines).most_common(1)[0][0] if lines else 10
        self.same = False  # its translation is the same words: nothing is changed there
        steps = [a.y - z.y for a, z in zip(lines, lines[1:]) if a.y > z.y]
        self.lead = statistics.median(steps) / self.size if steps else 0

    def own(self):
        """Every line of it, also where it goes on."""
        return ([(self.page, self.cap)] if self.cap else []) + [(self.page, b) for b in self.lines] + (self.more.own() if self.more else [])


class Block:
    """What is one line for the AI: a paragraph, or a row of a table."""
    def __init__(self, cells, place=True):
        self.cells, self.place, self.slot, self.looks, self.drawn, self.set = cells, place, None, [], [], None
        self.why, self.bars, self.lost = "" if place else "drawing", [], False

    def pages(self):
        return sorted({p.number for c in self.cells for p, _ in c.own()})


class Leaf:
    """One page: its blocks in reading order, and what stands on it."""
    def __init__(self, number_, page, x=None):
        """x: where other pages of the file are divided into two columns."""
        page.grids = []
        self.number, self.page, self.blocks, self.cells, self.side = number_, page, [], [], None
        self.rules = sorted((min(a, c), max(a, c), b) for a, b, c, d in page.lines if abs(b - d) < 0.5 and abs(a - c) > 20)
        self.posts = [(a, min(b, d), max(b, d)) for a, b, c, d in page.lines if abs(a - c) < 0.5 and abs(b - d) > 8]
        letters = page.letters
        for l in letters:
            l.bold = l.bold or bool(l.drawn and BOLD.search(l.drawn[0].font.name))
        known, spots, turn = {id(g) for l in letters for g in l.drawn}, {}, page.turned
        for l in letters:
            spots.setdefault(l.text[:1], []).append(l)
        for l, x, y in page.raw:  # drawn twice, a little aside: bold made by the program
            if l.text.strip() and l.drawn and id(l.drawn[0]) not in known:
                x, y = x * turn[0] + y * turn[2], x * turn[1] + y * turn[3]
                for o in spots.get(l.text[:1], []):
                    if abs(o.x - x) < 0.12 * o.size and abs(o.y - y) < 0.12 * o.size:
                        o.bold = True
        share = Counter(l.drawn[0].show if l.drawn else -1 for l in letters)
        keys = Counter()
        for k, n in share.items():
            keys[page.shows[k][0] if k >= 0 else None] += n
        total = sum(keys.values()) or 1
        side = {k for k in keys if k is not None and keys[k] < 0.5 * total}  # words inside drawings
        inside = [l for l in letters if l.drawn and page.shows[l.drawn[0].show][0] in side]
        page.letters = [l for l in letters if not (l.drawn and page.shows[l.drawn[0].show][0] in side)]
        found, rest = pdf.ruled(page)
        lines = pdf.bits_of(None, rows=rows(rest), make=Piece) if any(l.text.strip() for l in rest) else []
        self.pieces = [b for r in lines for b in r]
        self.x = pdf.gutter(lines, page.wide)
        if self.x is None and x and sum(b.x < x - 1 and b.end > x + 1 for b in self.pieces) < 0.2 * len(self.pieces) and all(sum(b.end - b.x > 0.25 * page.wide for b in some) > 3 for some in ([b for b in self.pieces if b.end <= x], [b for b in self.pieces if b.x >= x])):
            self.x = x
        part = None if self.x else beside(self.pieces)
        if self.x:
            order = [("line", r) for r in pdf.in_order(lines, self.x)]
        elif part:  # each part is read by itself
            self.side, top, foot = part
            mid = lambda l: (l.x + l.end) / 2 < self.side
            parts = [[l for l in rest if l.y >= top], [l for l in rest if foot < l.y < top and mid(l)], [l for l in rest if foot < l.y < top and not mid(l)], [l for l in rest if l.y <= foot]]
            sets = [pdf.bits_of(None, rows=rows(some), make=Piece) for some in parts if any(l.text.strip() for l in some)]
            self.pieces = [b for some in sets for r in some for b in r]
            order = [o for some in sets for o in pdf.spaced(merged(some, True)) + [None]]
        else:
            order = pdf.spaced(merged(lines, True))
        for t, g in sorted(zip(found, page.grids), key=lambda t: -t[0][3]):
            k = next((k for k, o in enumerate(order) if o and (o[1][0].y if o[0] == "line" else o[2]) < t[3]), len(order))
            order.insert(k, ("grid", g, t[3]))
        run = []
        for o in order:
            if o and o[0] == "line":
                run.append(o[1])
                continue
            self.writing(run)
            run = []
            if o:
                self.grid(*o[1]) if o[0] == "grid" else self.columns(o)
        self.writing(run)
        if any(l.text.strip() for l in inside):
            more = pdf.bits_of(None, rows=rows(inside), make=Piece)
            self.pieces += [b for r in more for b in r]
            self.blocks += [Block([Cell(self, [b])], False) for r in more for b in r]
        page.letters = letters
        turn = lambda x, y: (x * page.turned[0] + y * page.turned[2], x * page.turned[1] + y * page.turned[3])
        self.shapes = []
        for s in page.shapes:
            (a, b), (c, d) = turn(s[0], s[1]), turn(s[2], s[3])
            self.shapes.append((min(a, c), min(b, d), max(a, c), max(b, d)) + s[4:])
        self.left, self.right = min((b.x for b in self.pieces), default=0), max((b.end for b in self.pieces), default=0)
        self.foot = min((b.foot for b in self.pieces), default=0)

    def thin(self, q, line):
        """Is it a short line in this line of writing: over a root, in a fraction?"""
        return not q[7] and q[3] - q[1] < 0.13 * line.size and line.y - 1.0 * line.size < q[1] < line.y + 1.3 * line.size and q[2] - q[0] < 15 * line.size

    # ------------------------------------------------------------ what belongs together
    def writing(self, lines):
        """Lines outside tables as paragraphs."""
        merged(lines)
        bits = [b for r in lines for b in r]
        self.pieces = [b for b in self.pieces if not any(b.letters[0] in x.letters and b is not x for x in bits if abs(x.y - b.y) < 1)] if len(bits) else self.pieces
        self.pieces += [b for b in bits if not any(b is x for x in self.pieces)]
        if not bits:
            return
        steps = [a.y - max(z.y for z in near) for a in bits for near in [[z for z in bits if 0.9 * a.size < a.y - z.y < 2.5 * a.size and abs(a.size - z.size) < 0.6 and z.x < a.end and a.x < z.end]] if near]
        step = statistics.median(steps) if len(steps) > 2 else 0
        runs, caps = [], []
        for b in bits:
            if len(b.text) == 1 and b.text.isalpha() and any(z.size < 0.6 * b.size and 0 <= z.x - b.end < 1.5 * z.size and b.y - 0.3 * z.size < z.y < b.y + b.size for z in bits):
                caps.append(b)
                continue
            for r in reversed(runs[-12:]):
                a = r[-1]
                down, was = a.y - b.y, r[-2].y - a.y if len(r) > 1 else 0
                if any(a.y - 0.1 * a.size > y > b.y + 0.6 * b.size and x < min(a.x, b.x) - 2 and z > max(a.end, b.end) + 2 for x, z, y in self.rules):
                    continue
                if not (0 < down and abs(a.size - b.size) < 0.08 * a.size and a.ink == b.ink and a.bold == b.bold and b.x < a.end and a.x < b.end):
                    continue
                if down < (1.3 * was if was else max(1.25 * step if step < 2.2 * a.size else 0, 1.75 * a.size)) and down < 2.6 * a.size:
                    left = min(z.x for z in r)
                    middle = abs((a.x + a.end) - (b.x + b.end)) < 3
                    if middle or -3 * a.size < b.x - left < 3.2 * a.size:
                        r.append(b)
                        break
            else:
                runs.append([b])
        new = []
        for r in runs:
            new += [Cell(self, x) for x in parted(r)]
        for c in caps:
            p = min((p for p in new if 0 <= p.lines[0].x - c.end < 1.5 * p.size and c.y < p.lines[0].y + p.size and p.lines[0].y < c.y + c.size), key=lambda p: p.lines[0].x, default=None)
            if p:
                p.cap = c
            else:
                new.append(Cell(self, [c]))
        rank = {id(b): k for k, b in enumerate(bits)}
        new.sort(key=lambda c: rank[id(c.lines[0])])
        self.cells += new
        self.blocks += [Block([c]) for c in new]

    def grid(self, home, held, xs, ys):
        """A table drawn with lines: each row is a line for the AI, each cell is set by itself."""
        for r in range(len(ys) - 1):
            cells = []
            for c in range(len(xs) - 1):
                if home[r, c] != (r, c) or not any(l.text.strip() for l in held.get((r, c), [])):
                    continue
                last = max(k for (i, k), h in home.items() if h == (r, c))
                low = max(i for (i, k), h in home.items() if h == (r, c))
                lines = [b for row in pdf.bits_of(None, 3, rows(held[r, c]), Piece) for b in row]
                self.pieces += lines
                cells.append(Cell(self, lines, (xs[c], xs[last + 1], ys[low + 1])))
            if cells:
                self.blocks.append(Block(cells))

    def columns(self, o):
        """A table set out with white space alone."""
        block = o[5]
        if len(o[1]) != len(block):  # cells of several lines: which line belongs to which is a guess
            for r in block:
                self.blocks.append(Block([Cell(self, [b]) for b in r], False))
                self.blocks[-1].why = "table"
            return
        starts = sorted({b.x for r in block for b in r})
        for k, r in enumerate(block):
            cells = []
            for i, b in enumerate(r):
                right = min([x for x in starts if x > b.end + 0.3 * b.size], default=self.page.wide)
                right = min([right, *(x.x for x in r[i + 1:i + 2]), *(x for x, low, high in self.posts if x > b.end - 1 and low < b.y + 0.3 * b.size < high)]) - 0.5 * b.size
                cells.append(Cell(self, [b], (b.x, max(right, b.end), b.y - 0.3 * b.size)))
            self.blocks.append(Block(cells))

    # ------------------------------------------------------------ room
    def boxes(self, c):
        """Where the translation of a cell may stand."""
        out, s = [], c.size
        mine = {id(b) for b in c.lines}
        x0, x1 = min(b.x for b in c.lines), max(b.end for b in c.lines)
        first, last = c.lines[0], c.lines[-1]
        if c.room:
            a, z, foot = c.room
            gap_l, gap_r = x0 - a, z - x1
            side = "center" if gap_l > 0.5 * s and abs(gap_l - gap_r) < 0.2 * (z - a) and abs(gap_l - gap_r) < 1.2 * s + 2 else "right" if gap_r < 0.8 * s and gap_l > 2.5 * s and len(c.lines) == 1 else "left"
            pad = max(1.0, min(gap_l, gap_r, 0.6 * s))
            lo, hi = (a + pad, z - pad) if side != "left" else (x0, max(x1, z - pad))
            return [Box(self, lo, hi, first.y, min(foot + 0.05 * s, last.y - 0.3 * s), side=side)]
        rest = [b.x for b in c.lines[1:]]
        left = Counter(round(x, 0) for x in rest).most_common(1)[0][0] if rest else x0
        left = min(rest, key=lambda x: abs(x - left)) if rest else x0
        edge_l, edge_r = self.left, self.right
        mid = self.x or self.side
        if mid:
            edge_l, edge_r = (self.left, max((b.end for b in self.pieces if b.end <= mid + 1), default=mid)) if x1 <= mid + 1 else (min((b.x for b in self.pieces if b.x >= mid - 1), default=mid), self.right) if x0 >= mid - 1 else (edge_l, edge_r)
        things = [(b.x, b.foot, b.end, b.top) for b in self.pieces if id(b) not in mine and b is not c.cap] + [q[:4] for q in self.shapes if q[2] > q[0] or q[3] > q[1]]
        low, high = last.foot, first.top
        floor, wall_l, wall_r = self.foot, edge_l, edge_r
        for a, f, z, t in things:
            if a <= x0 + 1 and z >= x1 - 1 and f <= low + 1 and t >= high - 0.3 * s:  # it stands inside: a coloured field
                floor, wall_l, wall_r = max(floor, f + 0.1 * s), max(wall_l, a + 0.3 * s), min(wall_r, z - 0.3 * s)
            elif t > low and f < high:  # beside it
                if a >= x1 - 1:
                    wall_r = min(wall_r, a - 0.5 * s)
                elif z <= x0 + 1:
                    wall_l = max(wall_l, z + 0.5 * s)
        mid = statistics.median((b.x + b.end) / 2 for b in c.lines)
        center = len(c.lines) > 1 and all(abs((b.x + b.end) / 2 - mid) < 2 for b in c.lines) and max(b.x for b in c.lines) - x0 > s or len(c.lines) == 1 and abs(mid - (edge_l + edge_r) / 2) < 3 and x0 - edge_l > 2 * s and edge_r - x1 > 2 * s
        if center:
            half = max(min(mid - wall_l, wall_r - mid), (x1 - x0) / 2)
            lo, hi, first_x, side = mid - half, mid + half, None, "center"
        else:
            lo, hi, first_x, side = left, max(x1, wall_r) if len(c.lines) == 1 else x1, first.x, "left"
            if c.cap:
                lo = first_x = c.cap.x
        for a, f, z, t in things:  # what stands below it
            if a < hi and z > lo and t <= low + 0.3 * s:
                floor = max(floor, t + 0.15 * s)
        out.append(Box(self, lo, hi, first.y, min(floor, last.y - 0.3 * s), first_x, side))
        return out + (c.more.page.boxes(c.more) if c.more else [])


def parted(run):
    """Lines that follow each other as paragraphs: a new one begins after a line that had room for more, at an indent, or with a number of its own."""
    if len(run) < 2:
        return [run]
    mids = [(b.x + b.end) / 2 for b in run]
    right, s = max(b.end for b in run), run[0].size
    first = lambda b: next((l.end for l, n in zip(b.letters, b.letters[1:]) if not n.text.strip() or n.x - l.end > 0.17 * s), b.end) - b.x
    if max(mids) - min(mids) < 3 and max(b.x for b in run) - min(b.x for b in run) > 0.5 * s:  # centred
        wide, out = max(b.end - b.x for b in run), [[run[0]]]
        for a, b in zip(run, run[1:]):
            if len(run) > 3 and a.end - a.x + first(b) + 0.2 * s < 0.97 * wide:
                out.append([b])
            else:
                out[-1].append(b)
        return out
    usual = Counter(round(b.x) for b in run).most_common(1)[0][0]
    out = [[run[0]]]
    for a, b in zip(run, run[1:]):
        word = first(b)
        thai = bool(book.THAI.search(b.text[:3]))
        full = a.end + (1.5 * s if thai else word + 0.2 * s) > right
        steady = len(out[-1]) < 2 or abs(out[-1][1].x - b.x) < 0.8 * s
        indent = b.x - usual > 0.8 * s and not (len(out[-1]) == 1 and b.x > a.x and b is run[-1]) and not (len(out[-1]) >= 1 and abs(b.x - (out[-1][1].x if len(out[-1]) > 1 else b.x)) < 0.5 * s and b.x > out[-1][0].x + 0.5)
        if not full or indent or not steady and b.x < out[-1][1].x or START.match(b.text + " ") and (b.x < a.x - 0.8 * s or re.search(r"[.:;]$", a.text) and not re.match(r"\d", b.text) or b.x <= usual + 1 and re.match(r"\[\d+\]", b.text) and re.match(r"\[\d+\]", run[0].text)):
            out.append([b])
        else:
            out[-1].append(b)
    return out


class Paged(Shape):
    end = ".pdf"

    def read(self):
        with open(self.path, "rb") as f:
            self.file = pdf.File(f.read())
        found = self.file.pages()
        if "Encrypt" in self.file.trailer or not found or len(found) > LATE:
            raise ValueError("no page to change")
        self.found = found
        self.leaves = [Leaf(i + 1, pdf.Page(self.file, *p, keep=True)) for i, p in enumerate(found)]
        sides = [f.x for f in self.leaves if f.x]
        if sides:
            x = statistics.median(sides)
            self.leaves = [f if f.x else Leaf(f.number, f.page, x) for f in self.leaves]
        letters = [l for f in self.leaves for l in f.page.letters if l.text.strip()]
        if len(letters) < 20 or sum(l.ghost or not l.drawn for l in letters) > 0.3 * len(letters):
            raise ValueError("no text that is drawn")
        n = Counter(bool(MONO.search(l.drawn[0].font.name)) for l in letters if l.drawn)
        self.code_ = n[True] < 0.5 * len(letters)
        self.greek = sum("\u0370" <= l.text[0] <= "\u03ff" for l in letters) < 0.2 * len(letters)
        self.times = Counter()
        for f in self.leaves:
            for k, some in f.page.streams.items():
                self.times[k] += len(some) if k is not None else 0
        sizes = Counter()
        for f in self.leaves:
            for c in f.cells:
                sizes[round(c.size)] += sum(len(b.text) for b in c.lines)
        self.body = sizes.most_common(1)[0][0] if sizes else 10
        self.chain()
        self.blocks = [b for f in self.leaves for b in f.blocks if b.cells]
        self.on = {f.number: [] for f in self.leaves}
        for b in self.blocks:
            self.slot(b)
            for n in b.pages():
                self.on[n].append(b)

    def chain(self):
        """A paragraph that goes on in the next column or on the next page is one."""
        places = []
        for f in self.leaves:
            some = [c for c in f.cells if round(c.size) == self.body and len(c.lines[0].text) > 15]
            sides = [[c for c in some if c.lines[0].end <= f.x + 1], [c for c in some if c.lines[0].x >= f.x - 1]] if f.x else [some]
            places += [s for s in sides if s]
        for a, b in zip(places, places[1:]):
            p, q = min(a, key=lambda c: c.lines[-1].y), max(b, key=lambda c: c.lines[0].y)
            last, first = p.lines[-1].text, q.lines[0].text
            near = q.page.number - p.page.number <= 1
            if near and len(p.lines) > 1 and not re.search(r"[.!?:;”\"]$", last) and re.match(r"[a-z(]", first) and p.lines[-1].end > max(l.end for l in p.lines) - 6 * p.size and not q.cap and p.lines[0].bold == q.lines[0].bold:
                p.more = q
                q.page.blocks = [x for x in q.page.blocks if x.cells[0] is not q]

    # ------------------------------------------------------------ a block as a line with marks
    def slot(self, block):
        items = []
        for k, c in enumerate(block.cells):
            if k:
                items.append(Item("t", "|", "|"))
            items += self.items(block, c)
        if len(block.cells) > 1 and any("|" in b.text for c in block.cells for b in c.lines):
            block.place, block.why = False, "table"
        for c in block.cells:
            for p, b in c.own():
                for l in b.letters:
                    if l.text.strip() and not all(self.can(p, g) for g in l.drawn or (None,)):
                        block.place, block.why = False, "drawing"
        words = "".join(i.text if i.kind == "t" else OBJECT if i.kind in "vf" else "" for i in items)
        formula = len(block.cells) == 1 and any(MATH.search(g.font.name) for d in block.drawn for g in d.glyphs) and len(re.findall(r"(?<!\S)[^\W\d_]{2,}[,.;:]?(?!\S)", words)) < 3
        if formula:
            block.place = False
        if not formula and any(i.kind == "t" and i.text.strip(" |") for i in items):
            s = Slot(items, write)
            if s.line:
                block.slot = s

    def can(self, leaf, g):
        """May this letter be taken out and drawn again?"""
        if g is None or g.ink is None or g.mode > 2:
            return False
        key = leaf.page.shows[g.show][0] if g.show < len(leaf.page.shows) else -1
        return key is None or key != -1 and self.times[key] == 1

    def frozen(self, l, line, size):
        """Is it a sign of a formula, or a small raised or lowered one?"""
        if not l.drawn or "\ufffd" in l.text or "\ue000" <= l.text[0] <= "\uf8ff" or MATH.search(l.drawn[0].font.name):
            return True
        if l.size < 0.85 * size and abs(l.y - line.y) > 0.08 * size:
            return True
        c = l.text[0]
        return self.greek and "\u0370" <= c <= "\u03ff" or not face().has(c) and not (c.isalpha() and unicodedata.category(c) != "Lm" and ord(c) < 0x1D400)

    def items(self, block, c):
        """The letters of a cell as words, looks and drawn things."""
        parts = []  # [kind, text, look, letters, line]
        before = None
        for _, line in c.own():
            cap = line is c.cap
            usual = [b.x - a.end for a, b in zip(line.letters, line.letters[1:]) if a.text.strip() and b.text.strip()]
            usual = max(0, statistics.median(usual)) if len(usual) > 5 else 0
            if before is not None and not before.cap_:
                old = parts[-1][1] if parts and parts[-1][0] == "t" else ""
                if re.search(r"[a-z]-$", old) and re.match("[a-z]", line.text):
                    a, z = re.search(r"([A-Za-z]+)-$", old)[1].lower(), re.match("[A-Za-z]+", line.text)[0].lower()
                    known = self.english()
                    if a + z in known or not (a in known and z in known):
                        parts[-1][1] = old[:-1]
                elif not (re.search("[\u0E01-\u0E4E]$", old) and re.match("[\u0E01-\u0E4E]", line.text) and not before.tail):
                    parts.append(["t", " ", None, [], line])
            a = None
            for k, l in enumerate(line.letters):
                if not l.text.strip():
                    if parts and a is not None:
                        parts.append(["t", " ", None, [], line])
                    continue
                if a is not None and l.x - a.end > max(0.17 * line.size, 2.5 * usual) and line.letters[k - 1].text.strip():
                    parts.append(["t", " ", None, [], line])
                a = l
                if not cap and self.frozen(l, line, c.size) or BULLET.match(l.text) and not any(p[1].strip() or p[0] != "t" for p in parts) and len(line.text) > 1:
                    kind, look = "v", None
                elif self.code_ and MONO.search(l.drawn[0].font.name):
                    kind, look = "f", None
                else:
                    g = l.drawn[0]
                    kind, look = "t", (l.bold or g.mode == 2, g.font.slant, g.ink)
                last = parts[-1] if parts else None
                if last and last[0] == kind and last[2] == look and last[4] is line and last[3]:
                    last[1] += l.text
                    last[3].append(l)
                else:
                    parts.append([kind, l.text, look, [l], line])
            line.cap_ = cap
            before = line
        # what stands between two signs of a formula without a word in it is a part of it
        k = 0
        while k < len(parts):
            if parts[k][0] in "vf":
                n = k + 1
                while n < len(parts) and parts[n][0] == "t" and parts[n][4] is parts[k][4] and not re.search(r"[^\W\d_]|[,;]\s*$|\.$", parts[n][1]):
                    n += 1
                if k < n < len(parts) and parts[n][0] == parts[k][0] and parts[n][4] is parts[k][4] and sum(len(p[1]) for p in parts[k + 1:n]) < 12:
                    parts[k][1] += "".join(p[1] for p in parts[k + 1:n + 1])
                    parts[k][3] = [l for p in parts[k:n + 1] for l in p[3]]
                    del parts[k + 1:n + 1]
                    continue
            k += 1
        looks = Counter()
        for p in parts:
            if p[0] == "t" and p[2]:
                looks[p[2]] += len(p[1])
        c.look = Look(*looks.most_common(1)[0][0]) if looks else Look(False, False, b"0 g")
        runs = []  # words of one look together
        for kind, text, look, letters, line in parts:
            if kind == "t":
                look = None if look is None or look == c.look.key() or not re.search(r"[^\W\d_]", text) else look
                if runs and runs[-1][0] == "t" and (runs[-1][2] == look or not text.strip()):
                    runs[-1][1] += text
                    continue
                if runs and runs[-1][0] == "t" and look and runs[-1][2] is None and not runs[-1][1].strip() and len(runs) > 1 and runs[-2][0] == "t" and runs[-2][2] == look:
                    runs[-2][1] += runs.pop()[1] + text
                    continue
            runs.append([kind, text, look, letters, line])
        out, c.words = [], "".join(r[1] for r in runs if r[0] == "t")
        for kind, text, look, letters, line in runs:
            if kind == "t":
                text = pdf.tidy(text)
                if look:
                    block.looks.append(Look(*look))
                    a, z = Item("o", f"\x02{len(block.looks) - 1}\x04"), Item("c", "\x03\x04")
                    a.mate, z.mate = z, a
                    lead, tail = text[:len(text) - len(text.lstrip())], text[len(text.rstrip()):]
                    out += ([Item("t", lead, lead)] if lead else []) + [a, Item("t", write(text.strip()), text.strip()), z] + ([Item("t", tail, tail)] if tail else [])
                else:
                    out.append(Item("t", write(text), text))
            else:
                d = Drawn([g for l in letters for g in l.drawn], min(l.x for l in letters), max(l.end for l in letters), line.y, c.size)
                if BULLET.match(text) and letters[0] is line.letters[0]:  # the words begin where they did
                    after = next((l for l in line.letters[1:] if l.text.strip()), None)
                    if after and after.x - d.x < 3 * c.size:
                        d.wide = max(0.1, (after.x - d.x) / c.size - 0.25)
                elif kind == "v":
                    leaf = next(p for p, b in c.own() if b is line)
                    d.bars = [q for q in leaf.shapes if leaf.thin(q, line) and q[0] > d.x - 1.5 and q[2] < d.end + 1.5]
                    block.bars += [(leaf, q) for q in d.bars]
                    d.bars = [q[:4] for q in d.bars]
                d.text = text
                block.drawn.append(d)
                out.append(Item(kind, f"{chr(1) if kind == 'v' else chr(5)}{len(block.drawn) - 1}\x04", text if kind == "f" else ""))
        return out

    known = None

    def english(self):
        if self.known is None:
            self.known = slips.common()
        return self.known

    def all(self):
        for b in self.blocks:
            if b.slot:
                yield b.slot

    def put(self, got):
        out = []
        for b in self.blocks:
            parts = self.parts.get(id(b.slot)) if b.slot else None
            text = "".join(got.get(p) or shaped.LACKS + p for p in parts) if parts else b.slot.line if b.slot else ""
            row = len(b.cells) > 1
            for n, x in b.slot.names.items() if parts else ():  # a formula as its letters
                if x[0] == "v":
                    text = re.sub(rf"<\s*{n}\s*/\s*>", lambda m: "".join(b.drawn[int(k)].text for k in re.findall("\x01(\\d+)", "".join(x[1]))), text)
            text = shaped.bare(text) if text else "|".join(" ".join(x.text for _, x in c.own()) for c in b.cells)
            out.append(text if row and out and "|" in out[-1] else "\n" + text)
        self.plain = "\n".join(out).strip("\n")
        return self.plain

    # ------------------------------------------------------------ the translation on the page
    def runs(self, block, turned):
        """The translation by cells, as runs of words and drawn things; None when marks or cells are lost."""
        s = block.slot
        whole = [n for n, x in s.names.items() if x[0] in "vf"]
        if any(len(re.findall(rf"<\s*/?\s*{n}\s*/?\s*>", turned)) not in ((1,) if s.names[n][0] == "v" else (1, 2)) for n in whole):
            return None
        s.put(turned)
        cells = s.out.split("|") if len(block.cells) > 1 else [s.out]
        if len(cells) != len(block.cells):
            return None
        out = []
        for c, text in zip(block.cells, cells):
            runs, looks, at = [], [c.look], 0
            for m in list(SPOT.finditer(text)) + [None]:
                words = text[at:m.start() if m else None]
                if words:
                    if not all(face(b).has(words) for b in (False, True)):
                        return None
                    runs.append((words, looks[-1]))
                if m is None:
                    break
                at = m.end()
                if m[1] in "\x01\x05":
                    runs.append((block.drawn[int(m[2])], None))
                elif m[1] == "\x02":
                    looks.append(block.looks[int(m[2])])
                elif len(looks) > 1:
                    looks.pop()
            out.append(runs)
            c.same = len(block.cells) > 1 and re.sub(r"\s+", "", "".join(x for x, _ in runs if not isinstance(x, Drawn))) == re.sub(r"\s+", "", c.words)
        return out

    def fill(self, got):
        todo = []
        for b in self.blocks:
            b.set, parts = None, self.parts.get(id(b.slot)) if b.slot else None
            if not parts or not all(p in got for p in parts):
                b.why = b.why if parts else ""
                b.place = b.place and bool(parts)
                b.lost = bool(parts)
                continue
            b.lost = False
            turned = "".join(got[p] for p in parts)
            if not b.place or turned == b.slot.line:
                b.place, b.why = False, "" if turned == b.slot.line else b.why
                continue
            runs = self.runs(b, turned)
            if runs is None:
                b.place, b.why = False, "marks"
                continue
            todo.append((b, runs))
        scales = {}
        for turn in range(2):  # first how small each has to be, then all of a kind about the same
            for b, runs in todo:
                b.set = []
                for c, r in zip(b.cells, runs):
                    if c.same:
                        b.set.append((c.size, []))
                        continue
                    kind = round(c.size * 2), bool(c.room)
                    boxes = c.page.boxes(c)
                    lead = c.lead if c.lead else LEAD_ALONE
                    some = sorted(scales.get(kind, []))
                    most = max(0.8, some[len(some) // 4]) if turn and len(some) > 3 else 1.0
                    one = fit(r, boxes, c.size, lead, most) if any(x if isinstance(x, Drawn) else x.strip() for x, _ in r) else (1.0, [])
                    if one is None:
                        b.set = None
                        break
                    if not turn and (len(c.lines) > 1 or c.room):
                        scales.setdefault(kind, []).append(one[0])
                    b.set.append((c.size * one[0], one[1]))
                if b.set is None:
                    b.why = "room"
        for b in self.blocks:
            b.place = b.set is not None
        for leaf in self.leaves:
            self.apart(leaf)
        self.scales = [s[0] / c.size for b in self.blocks if b.set for c, s in zip(b.cells, b.set)]

    def apart(self, leaf):
        """No translation may stand on other words: the one that does goes back to the original."""
        still = [b for b in leaf.pieces if b.text]
        while True:
            owner = {}
            for b in self.on[leaf.number]:
                if b.place:
                    for c in b.cells:
                        for p, line in c.own():
                            if p is leaf and not c.same:
                                owner[id(line)] = b
            spots = [(l.x, l.y, l.end, l.size, None, l) for l in still if id(l) not in owner]
            for b in set(owner.values()):
                for size, some in b.set:
                    for box, x, y, row in some:
                        if box.page is leaf:
                            spots.append((x, y, x + (row[-1][1] + row[-1][0][2]) * size, size, b, None))
            clash = None
            for k, (x, y, end, size, b, _) in enumerate(spots):
                if b is None:
                    continue
                for x2, y2, end2, size2, other, line in spots:
                    if other is not b and min(end, end2) - max(x, x2) > 0.3 * min(size, size2) and min(y + 0.7 * size, y2 + 0.7 * size2) - max(y - 0.1 * size, y2 - 0.1 * size2) > 0.3 * min(size, size2):
                        clash = b if other is None or sum(len(c.words) for c in b.cells) <= sum(len(c.words) for c in other.cells) else other
                        break
                if clash:
                    break
            if not clash:
                return
            clash.place, clash.set, clash.why = False, None, "room"

    def taken(self, leaf):
        """What goes from this page: (commands that go, letters in them that stay, lines under words that go)."""
        while True:
            mine, spots, lines = {}, {}, []
            for b in self.on[leaf.number]:
                if b.place:
                    for c in b.cells:
                        for p, line in c.own():
                            if p is leaf and not c.same:
                                lines.append(line)
                                for l in line.letters:
                                    for g in l.drawn:
                                        mine[id(g)] = b
                                    spots.setdefault(l.text[:1], []).append((l, b))
            shows, stay, bad = {}, [], None
            for g in (g for l, _, _ in leaf.page.raw for g in l.drawn if id(g) in mine):
                shows[g.show] = mine[id(g)]
            turn = leaf.page.turned
            for l, x, y in leaf.page.raw:
                for g in l.drawn[:1]:
                    if id(g) in mine or not l.text.strip():
                        continue
                    a, b_ = x * turn[0] + y * turn[2], x * turn[1] + y * turn[3]
                    twin = next((b for o, b in spots.get(l.text[:1], []) if abs(o.x - a) < 0.15 * o.size and abs(o.y - b_) < 0.15 * o.size), None)
                    if twin:  # drawn twice to look bold
                        if self.can(leaf, g):
                            shows[g.show] = twin
                            mine[id(g)] = twin
                        else:
                            bad = twin
            for l, x, y in leaf.page.raw:
                for g in l.drawn:
                    if g.show in shows and id(g) not in mine and l.text.strip():
                        if self.can(leaf, g):
                            stay.append(g)
                        else:
                            bad = shows[g.show]
            if not bad:
                break
            bad.place, bad.why = False, "drawing"
        under = []
        for q in leaf.shapes:
            a, f, z, t, key, i, k, other = q
            if not other and t - f < 2 and (key is None or self.times[key] == 1) and any(t - f < 0.13 * b.size and b.y - 0.35 * b.size < (t + f) / 2 < b.y + 0.02 * b.size and a > b.x - 2 and z < b.end + 2 for b in lines):
                under.append((key, i, k))
        for b in self.on[leaf.number]:
            if b.place and b.set:
                under += [q[4:7] for p, q in b.bars if p is leaf]
        return shows, stay, list(dict.fromkeys(under))

    def page_(self, made, leaf, alias):
        """(the new page, how many lines went) or None when nothing on it changes."""
        shows, stay, under = self.taken(leaf)
        sets = [(size, line) for b in self.on[leaf.number] if b.place for size, some in b.set for line in some if line[0].page is leaf]
        if not shows and not sets:
            return None
        page, edits = leaf.page, {}
        for n in shows:
            key, i, k, op, go, args = page.shows[n]
            new = (b"%s Tw %s Tc " % (number(args[0]), number(args[1])) if op == '"' else b"") + (b"T* " if op in "'\"" else b"")
            edits.setdefault(key, []).append((i, k, b" " + new + (b"[%s] TJ " % number(-1000 * go) if go else b"")))
        for key, i, k in under:
            edits.setdefault(key, []).append((i, k, b" "))
        for i, k in page.spare:
            edits.setdefault(None, []).append((i, k, b" "))
        fonts = {}

        def name(f):
            k = ("own", f.name) if not isinstance(f, (Ref, dict)) else ("ref", int(f)) if isinstance(f, Ref) else ("dict", id(f))
            if k not in fonts:
                fonts[k] = (Name(f"TsF{len(fonts)}"), alias(f) if k[0] == "own" else f)
            return fonts[k][0].encode()
        ink = Ink(name)
        turned = lambda m: pdf.times(m, page.turned)
        for g in stay:
            x, y = turned(g.m)[4:]
            ink.drawn([g], x, y, x, y, 1, turned)
        for size, (_, x, y, row) in sets:
            ink.line(x, y, row, size, turned)
        a, b, c, d, e, f = pdf.times(page.base, page.turned)
        n = a * d - b * c
        back = d / n, -b / n, -c / n, a / n, (c * f - d * e) / n, (b * e - a * f) / n
        for key, some in edits.items():
            text = bytearray(page.streams[key][0])
            for i, k, new in sorted(some, reverse=True):
                text[i:k] = new
            edits[key] = bytes(text)
        main = edits.pop(None, page.streams[None][0])
        for key, text in edits.items():
            old = self.file.get(Ref(key))
            made.new[key] = Stream({**{k: v for k, v in old.info.items() if k not in ("DecodeParms", "DP", "F")}, "Filter": Name("FlateDecode")}, packed(text))
        whole = b"q\n" + main + b"\n" + b"Q " * (page.open + 1) + b"\nq " + b" ".join(map(number, back)) + b" cm\n" + b"\n".join(ink.out) + b"\nQ"
        old, up = self.found[leaf.number - 1]
        res = dict(self.file.get(up.get("Resources"), {}))
        res["Font"] = {**self.file.get(res.get("Font"), {}), **dict(fonts.values())}
        return {**old, "Contents": made.stream(whole), "Resources": res}, set(shows), len(under), 2 + len(main)

    def built(self):
        """The file with every page that could be set."""
        made, own = Made(self.file), {}
        numbers = {id(v): k for k, v in self.file.kept.items() if isinstance(v, dict)}

        def alias(f):
            return own.setdefault(f.name, (made.add({}), f))[0]
        face(False).used, face(True).used = {}, {}
        new, kids = {}, {}
        for leaf in self.leaves:
            got, at = self.page_(made, leaf, alias), numbers.get(id(self.found[leaf.number - 1][0]))
            if got and at is None:
                raise ValueError("a page that is no object of its own")
            if got and self.both:
                extra = made.add(got[0])
                kids[at] = extra
            elif got:
                made.new[at] = got[0]
            new[leaf.number] = got and got[1:]
        for ref, f in own.values():
            made.new[int(ref)] = made.font(f)
        if kids:
            self.pairs(made, kids)
        return made.bytes(), new

    def pairs(self, made, kids):
        """Each translated page after its own."""
        def walk(ref, seen):
            n = self.file.get(ref)
            if int(ref) in seen or not isinstance(n, dict) or not isinstance(self.file.get(n.get("Kids")), list):
                return 2 if int(ref) in kids else 1
            out, count = [], 0
            for k in self.file.get(n["Kids"]):
                if not isinstance(k, Ref):
                    raise ValueError("a page that is no object of its own")
                count += walk(k, seen | {int(ref)})
                out += [k] + ([kids[int(k)]] if int(k) in kids else [])
            made.new[int(ref)] = {**n, "Kids": out, "Count": count}
            return count
        walk(self.file.get(self.file.trailer["Root"])["Pages"], set())

    def moved(self, data, new):
        """Pages on which something else is not where it was, seen by reading the new file."""
        f, bad, n = pdf.File(data), [], 0
        found = f.pages()
        if f.scanned or len(found) != len(self.leaves) + (sum(map(bool, new.values())) if self.both else 0):
            return [leaf.number for leaf in self.leaves]
        for leaf in self.leaves:
            got = new[leaf.number]
            n += bool(got and self.both)
            if got:
                page, (gone, under, size) = pdf.Page(f, *found[n], keep=True), got
                seen = lambda p: [(g.font.name, g.code, g.m[4], g.m[5], g) for l, _, _ in p.raw for g in l.drawn if g.code != b" "]
                old = [g for g in seen(leaf.page) if g[4].show not in gone]
                now = [g for g in seen(page) if not (page.shows[g[4].show][0] is None and page.shows[g[4].show][1] >= size)]
                if len(old) != len(now) or any(a[:2] != b[:2] or abs(a[2] - b[2]) > 0.3 or abs(a[3] - b[3]) > 0.3 for a, b in zip(old, now)) or sum(not (q[4] is None and q[5] >= size) for q in page.shapes) != len(leaf.page.shapes) - under:
                    bad.append(leaf.number)
            n += 1
        return bad

    def save(self, got, out):
        """Writes the PDF and the text beside it; the path of the main one."""
        stem = out[:-len(self.end)]
        try:
            data = self.safe(got)
            with open(out, "xb") as f:
                f.write(data)
        except ODD:  # the translation is paid for: it is never lost for a page that is built strangely
            self.end, out = ".md", None
        k, self.beside = 1, stem + ".md"
        while os.path.exists(self.beside):
            k += 1
            self.beside = f"{stem}-{k}.md"
        with open(self.beside, "x", encoding="utf-8") as f:
            f.write(self.plain.rstrip("\n") + "\n")
        return out or self.beside

    def safe(self, got):
        self.fill(got)
        while True:
            data, new = self.built()
            bad = set(self.moved(data, new))
            if not bad:
                break
            for b in self.blocks:
                if b.place and bad & set(b.pages()):
                    b.place, b.why = False, "page"
        if not any(b.place for b in self.blocks):
            raise ValueError("nothing could be set")
        return data

    def said(self, got):
        if self.end == ".md":
            return ["CHECK: this PDF is built in a way that could not be changed safely, so the translation is a page of text. Tell the user"]
        out = [f"The whole translation as plain text is in {os.path.basename(self.beside)}, next to it."]
        kept = [b for b in self.blocks if b.why and not b.place and b.slot and not b.lost]
        if kept:
            on = sorted({n for b in kept for n in b.pages()})
            why = {"room": "no room for the translation", "marks": "the AI lost a formula or a cell", "drawing": "words inside drawings", "table": "tables whose cells can't be told apart", "page": "pages that could not be changed safely"}
            say = ", ".join(f"{why[k]} ({n})" for k, n in Counter(b.why for b in kept).most_common())
            out.append(f"CHECK: {len(kept)} of {sum(bool(b.slot) for b in self.blocks)} places stay in the original language in the PDF, on page{'s' if len(on) > 1 else ''} {', '.join(map(str, on[:15]))}{' and more' if len(on) > 15 else ''}: {say}. Their translation is in {os.path.basename(self.beside)}. Tell the user")
        odd = {f.number: sum("\ufffd" in l.text for l in f.page.letters) for f in self.leaves}
        odd = [n for n, k in odd.items() if k > 3]
        if odd:
            out.append(f"CHECK: letters on page{'s' if len(odd) > 1 else ''} {', '.join(map(str, odd[:15]))}{' and more' if len(odd) > 15 else ''} could not be read, because the file does not say which letter each shape is: they stay as they are and are not translated. Tell the user")
        small = sum(s < 0.85 for s in self.scales)
        if small:
            out.append(f"{small} of {len(self.scales)} places have letters 15 to 30% smaller than before, to fit.")
        return out


LEAD_ALONE = 1.38


def packed(b):
    import zlib
    return zlib.compress(b, 9)


def of(path, task):
    """The PDF as a Shape, or None when it has to become a page of text: no font here, a language the font can't write, a scan, or a file that can't be changed."""
    if not path.lower().endswith(".pdf") or not face(False) or not face(True) or shaped.tongue(task) not in LATIN:
        return None
    try:
        got = Paged(path)
    except ODD:
        return None
    size = lambda some: sum(len(b.slot.line) for b in some if b.slot)
    return got if size(b for b in got.blocks if b.place) > 0.4 * size(got.blocks) else None
