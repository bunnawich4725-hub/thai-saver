# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What a question that comes with slots says of the rows by itself: its names, its limits, its periods, what it leaves out, and the words nobody could read.

It is read the way a question without slots is (thai.py, query.py, said.py), on a copy of the table, and gives rows, never figures. slots.py puts them together
with the rows of the slots: only rows that both mean are counted."""
import copy, re

import dates, guard
from figures import norm
from lookup import OUT as SOLD_OUT, respelled
from query import narrow
from said import rows_of
from thai import NOT, SAID, WORD
from words import EARNED, GROUPS, REORDER
from worth import STOCK

MADE = "it was made from the dates"


def tidy(s):
    return " ".join(re.sub(r"\(.*?\)", " ", s).split())


def headings(t):
    return list(dict.fromkeys(f for f in [t.first, *t.raw] if f))


def cells(t, f):
    """{row: what it says in this column}."""
    return {n: t.base.get(n, n) for n in t.rows} if f == t.first else t.raw[f]


def values_said(t, q):
    """Every value of a column of words that the question writes out: [(value, column, where)], the longest first, none inside another or inside a heading."""
    k, out, taken = q.lower(), [], []
    for f in headings(t):
        for m in re.finditer(re.escape(tidy(f).lower()) + r"(?![ก-๙])" if len(tidy(f)) > 1 else "$^", k):
            taken.append(m.span())
    some = {" ".join(v.split()): f for f in headings(t) if (f in t.why or f == t.first) and t.why.get(f) != MADE for v in dict.fromkeys(cells(t, f).values()) if re.search(r"[^\W\d]", v) and (len(norm(v)) > 1 or re.match("[A-Z]", v))}
    for v in sorted((v for v in some if v.lower() in k), key=len, reverse=True):  # in a large file nearly every value is a stranger to the question
        if re.fullmatch(r"กี่บาท|เท่าไห?ร่?บาท|" + EARNED + r"|baht|revenue|sales|ขาย|ซื้อ|รับ|จ่าย|รวม|ยอด|ทั้งหมด|มี|ไม่มี|สินค้า", v):
            continue
        edge = [x if re.search(y, v) else "" for x, y in ((r"(?<![A-Za-z0-9])", r"^[A-Za-z0-9]"), (r"(?![A-Za-z0-9])", r"[A-Za-z0-9]$"))]
        for m in re.finditer(edge[0] + re.escape(v) + edge[1], q, 0 if len(v) == 1 else re.I):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append(m.span())
                out.append((v.lower(), some[v], m.start()))
    return out


def left_away(low, leaves, names):
    """Where the names stand that a word such as ตัด, ไม่เอา or นอกจาก leaves out: the ones right behind it and those joined to them, or the one right before it."""
    marked = low
    for v, _, at in names:
        marked = marked[:at] + "\ue000" * len(v) + marked[at + len(v):]
    lead, found = r"\s*(?:เอา|นับ|รวม|คิด|รายการ|บิล|แถว|ของ|สินค้า|จังหวัด|สาขา|ที่|ซึ่ง|เป็น|ถูก|โดน|สถานะ|กลุ่ม|หมวด|พวก|\\s)*", set()
    for a, b in leaves:
        m = re.match(rf"{lead}\ue000+(?:\s*(?:และ|กับ|หรือ|รวมถึง|,|/)\s*{lead}\ue000+)*", marked[b:])
        if m:
            found |= {at for _, _, at in names if b <= at < b + m.end()}
        else:
            m = re.match(r"\s*(?:$|\s|แล้ว|นะ|ออก|เลย)", marked[b:]) and re.search(rf"\ue000+\s*(?:ที่|ก็|นั้น|นี่)?\s*$", marked[:a])
            found |= {at for v, _, at in names if m and at + len(v) == a - len(m[0]) + len(m[0].rstrip("ที่ก็นั้นนี่ "))}
    return found


# ---------------------------------------------------------------- the rows the question itself means

OWNED = "ของ|ลาย|" + GROUPS
NEAR = REORDER + r"|เหลือน้อย|ใกล้(?:ถึง|ครบ|จะ)|หมดอายุ|ค้างสต\S{0,3}"
VAGUE = r"ขายดี(?!\s*(?:ที่)?\s*สุด|กว่า|ขึ้น|ไหม)|(?:\ue001|ราคา|เหลือ|ทุน|ขาย|ที่|จำนวน)\s*(?:แพง|ถูก|เยอะ|น้อย|สูง|ต่ำ|ไม่ดี|ไม่ออก|ช้า|มาก)(?:ๆ|\s*ๆ)?(?!\s*(?:ที่)?\s*สุด|กว่า|ขึ้น|ลง|เท่า|ต้อง|แค่|[ะ-ฺ็-๎])"


class Heard:
    """names, limits: the rows the question means by its names, and by its limits and periods (None: it says none); say: how each was read, with its rows;
    open: words that may be a name or a limit and choose no rows; read: were all its names read; left_out: does it leave something out; lines: for the reader."""
    def __init__(self):
        self.names, self.limits, self.say, self.open, self.read, self.left_out, self.lines, self.vague, self.owner, self.unsure, self.unused = None, None, [], [], True, False, [], [], [], "", []

    def limit(self, rows, say):
        self.limits = set(rows) if self.limits is None else self.limits & set(rows)
        self.say.append((say, set(rows)))


def without(text, word):
    """The text with this word gone; word is written as norm() writes it."""
    return re.sub(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, word)), " ", text, count=1, flags=re.I) if word else text


def plain_leaves(t, q):
    """ตัดที่ยกเลิกออก, หักของที่คืน, ไม่เอาฝ่ายขาย: written as ไม่รวม and the name, which the reader of names knows."""
    q = re.sub(r"ใกล้\s*(?:จะ)?\s*หมด(?:แล้ว)?", "ใกล้หมด", q)
    q = re.sub(r"(?:ตัด|เอา|หัก|ลบ)((?:(?!ตัด|\s{2}).){1,60}?)\s*(?:ออก|ทิ้ง)(?:ไป)?(?:ก่อน)?(?:แล้ว)?(?=\s|$)", r" ไม่รวม\1 ", q)
    q = re.sub(r"(?<!ที่)(?<!ถูก)(?<!ของ)ทิ้ง(\S(?:(?!\s{2}).){0,58}?)\s*(?:ไป|ออก|ก่อน|เลย|ซะ)(?:ก่อน|เลย|แล้ว|นะ|ซะ)*(?=\s|$)", r" ไม่รวม\1 ", q)
    q = re.sub(r"(?:ตัด|หัก)(?=\s*(?:ของ|รายการ|บิล|ที่|แถว|สินค้า))", " ไม่รวม", q)
    q = re.sub(r"(?:ไม่รวม|ไม่นับ|ไม่เอา|นอกจาก|ยกเว้น)\s*(?:บิล|แถว|จังหวัด|ออเดอร์|ใบเสร็จ|คน|ถูก|สถานะ|\s)*(?:ที่)?\s*(?:ถูก|โดน|สถานะ)?", lambda m: " " + re.match("ไม่รวม|ไม่นับ|ไม่เอา|นอกจาก|ยกเว้น", m[0])[0], q)
    of = "|".join(re.escape(tidy(f)) for f in sorted(headings(t), key=len, reverse=True) if f not in t.calc and len(tidy(f)) > 1)
    return re.sub(rf"(ไม่รวม|ไม่นับ|ไม่เอา|นอกจาก|ยกเว้น)\s*(?:{of})\s*(?=[^\s])", r"\1", q) if of else q


def shared_front(t, text):
    """ผ้าเบรกวีออสกับซีวิค: the second name is ผ้าเบรกซีวิค, when the file has such names and none that begins with ซีวิค."""
    known = list({norm(v) for f in headings(t) if f in t.why or f == t.first for v in cells(t, f).values() if v and len(v) < 80})
    if len(known) > 5000:
        return text
    for m in reversed(list(re.finditer(r"\s*(?:และ|กับ|หรือ|,|/)\s*", text))):
        a, b = re.search(r"\S*$", text[:m.start()])[0].lower(), re.match(r"\S*", text[m.end():])[0].lower()
        left = next((a[i:] for i in range(max(0, len(a) - 40), len(a) - 3) if any(norm(a[i:]) in k for k in known)), "")
        right = next((b[:i] for i in range(min(len(b), 40), 2, -1) if any(norm(b[:i]) in k for k in known)), "")
        if left and right and not any(k.startswith(norm(right)) for k in known):
            front = next((left[:i] for i in range(len(left) - 2, 2, -1) if any(norm(left[:i] + right) in k for k in known)), "")
            text = text[:m.end()] + front + text[m.end():]
    return text


CHAT = r"(?:ลูกค้า|เขา|มี|คน|เพื่อน|พี่|น้อง|แม่|พ่อ|หัวหน้า|เจ้านาย)?(?:โทร|ทัก|ไลน์|แชท|สอบถาม|อยาก|มา|ถาม)+(?:มา|ว่า|ถาม)*"
LEAVE = "ไม่รวม|ไม่นับ|ไม่เอา|นอกจาก|ยกเว้น"


def by_owner(t, text, heard):
    """ของเทียบ, สีดำ, ไม่รวมกล่องใหญ่: words so common or so short that the reader of names passes over them. They count when names of the file hold them as they stand."""
    held = [cells(t, f) for f in headings(t) if f in t.why or f == t.first]
    normed = [{v: norm(v) for v in set(c.values())} for c in held]
    every = " ".join(k for c in normed for k in set(c.values()))  # one look tells that no name holds it
    kept, out, end = [], [], 0

    def longest(a, least):
        """(word, rows, end) of the longest stretch from here that names hold and that ends where a word ends."""
        w = norm(re.match(r"[^,/]{0,60}", text[a:])[0])  # มาลี ศรีสุข has a space in it
        for i in range(min(len(w), 40), least - 1, -1):
            after = w[i:]
            edge = re.match(r"\s|$", rest_of(text[a:], w[:i])) if after else True
            if not edge and not WORD.match(after) and not re.match(f"{LEAVE}|{OWNED}|\\d", after) or w[i - 1] in "เแโใไ":
                continue
            hit = {n for c, of in zip(held, normed) for some in [{v for v, k in of.items() if w[:i] in k}] if some for n, v in c.items() if v in some and n in t.rows} if w[:i] in every else set()
            if hit:
                return (w[:i], hit, len(text) - len(rest_of(text[a:], w[:i]))) if len(hit) < len(t.rows) else None
        return None
    for m in re.finditer(rf"(?P<not>{LEAVE})\s*|(?<![เแโใไ])(?={OWNED})", text):
        if m.start() < end:
            continue
        found = longest(m.end(), 3 if m["not"] else 4)
        start = m.start()
        while found:
            word, hit, end = found
            (out if m["not"] else kept).append((word, hit, start, end))
            link = m["not"] and re.match(r"\s*(?:และ|กับ|หรือ|,|รวมถึง)\s*", text[end:])
            start = end
            found = longest(end + link.end(), 3) if link else None
    for w, hit, a, b in sorted(out + (kept if len(kept) > 1 else []), key=lambda x: -x[2]):  # of ของแท้กับของเทียบ the two together
        text = text[:a] + " " + text[b:]
    if out:
        heard.left_out = True
        heard.limit(set(t.rows) - set().union(*(x[1] for x in out)), "without " + ", ".join(x[0] for x in out))
    for some in sorts(kept):
        heard.owner.append((", ".join(x[0] for x in some), set().union(*(x[1] for x in some))))
    return text


def sorts(some):
    """Parts of names in groups: those that never stand in one name are of one sort (วีออส, ซีวิค) and are added; those that do (ผ้าเบรก, วีออส) narrow each other."""
    out = []
    for x in some:
        for group in out:
            if not any(x[1] & y[1] for y in group):
                group.append(x)
                break
        else:
            out.append([x])
    return out


def rest_of(text, word):
    """What follows the word at the beginning of the text."""
    m = re.match(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, word)), text, re.I)
    return text[m.end():] if m else text[len(word):]


def by_short(t, text, heard):
    """ชา, S, 01: a value of one or two letters, which the reader of names passes over. It counts where it stands as a word of its own; every value said of its column goes with it."""
    said = values_said(t, text)
    short = {f for v, f, _ in said if len(norm(v)) < 3}
    if not short:
        return text
    low = text.lower()
    talk = [m.span() for m in WORD.finditer(low)]
    leaves = [m.span() for m in re.finditer(LEAVE + "|" + guard.OUT.pattern, low)]
    away = left_away(low, leaves, said)
    spans = [(at, at + len(v)) for v, _, at in said]
    alone = lambda a, b: not any(x <= a and b <= y and (x, y) != (a, b) for x, y in talk) and (a == 0 or low[a - 1].isspace() or not low[a - 1].isalnum() and not re.match("[ะ-๎]", low[a - 1]) or a in {y for _, y in talk + leaves + spans} or low[a:b].isascii()) and (
        b == len(low) or not re.match("[ก-๎]", low[b]) or b in {x for x, _ in talk + leaves + spans} or low[a:b].isascii())
    gone = []
    for f in short:
        mine = [(v, at) for v, g, at in said if g == f]
        if not all(alone(at, at + len(v)) for v, at in mine if len(norm(v)) < 3):
            mine = [(v, at) for v, at in mine if len(norm(v)) > 2 or alone(at, at + len(v))]
            if not any(len(norm(v)) < 3 for v, _ in mine):
                continue
        for out in (False, True):
            words = {v for v, at in mine if (at in away) == out}
            if words:
                hit = {n for n, x in cells(t, f).items() if " ".join(x.lower().split()) in words}
                heard.limit(set(t.rows) - hit if out else hit, ("without " if out else "") + ", ".join(v for v, at in mine if v in words))
                heard.left_out |= out
        gone += [(at, at + len(v)) for v, at in mine]
        gone += [(a, b) for a, b in leaves if any(at in away and b <= at and not low[b:at].strip() for _, at in mine)]
    for a, b in sorted(gone, reverse=True):
        text = text[:a] + " " + text[b:]
    return text


def column_after(t, text):
    """The columns a leave-out names: โอที of ชั่วโมงโอที."""
    after = re.match(r"(?:รวม|นับ|คิด|เอา)?(?:ค่า)?([^\s,]+)", text)
    k = after and norm(after[1])
    return [f for f in t.calc if k and len(k) > 2 and len(norm(tidy(f))) > 1 and (norm(tidy(f)).startswith(k) or k.startswith(norm(tidy(f))) or k in norm(f) or len(norm(tidy(f))) > 4 and any(k.startswith(norm(tidy(f))[i:]) for i in range(1, len(norm(tidy(f))) - 3)))]


def by_stock(t, text, heard):
    """ใกล้หมด, ของหมด, ต่ำกว่าจุดสั่งซื้อ: the rows, where a column of what is left (and a reorder point) makes it certain. Returns the text without those words."""
    soon = re.search(REORDER + "|เหลือน้อย(?!\\s*(?:ที่)?สุด)", text)
    what = rows_of(t, text) if not soon else None
    if what and what[1] in ("<", "="):
        a, sign, b, rest = what
        heard.limit([n for n in t.rows if a in t.num[n] and (b not in t.calc or b in t.num[n]) and (t.num[n][a] < t.num[n][b] if sign == "<" else t.num[n][a] == b)], f"{a} {sign} {b}")
        return rest
    text = what[3] if what else text  # หลายวันสุด: the most, which is no name
    left, point = ([f for f in t.calc if re.search(w, f.lower())] for w in (STOCK, "จุดสั่ง|จุดเติม|ขั้นต่ำ|reorder|minimum"))
    m = soon
    if m and len(left) == len(point) == 1 and left != point:
        a, b = left[0], point[0]
        heard.limit([n for n in t.rows if a in t.num[n] and b in t.num[n] and t.num[n][a] < t.num[n][b]], f"{a} < {b}")
        return re.sub(REORDER + "|เหลือน้อย", " ", text)
    if soon:
        return text
    m = re.search(SOLD_OUT, text.lower())
    if m and len(left) == 1:
        heard.limit([n for n in t.rows if t.num[n].get(left[0]) == 0], f"{left[0]} = 0")
        return text[:m.start()] + " " + text[m.end():]
    return text


def listen(t, q, known=(), figure=""):
    """What the question says of the rows by itself. known: the words the slots hold; figure: the words that say what is asked for."""
    heard = Heard()
    if not q.strip():
        return heard
    t = copy.copy(t)  # reading a question makes columns and remembers a scope: the table stays as it is
    t.raw, t.why, t.asked, t.slots = dict(t.raw), dict(t.why), (None, None), known
    text = shared_front(t, plain_leaves(t, q))
    chosen = t.yes_no(text)
    if chosen and chosen[0]:
        heard.limit(chosen[0], chosen[1])
        text = chosen[2]
    text = by_stock(t, text, heard)
    for _ in range(3):
        rest, keep, lines, stop, _ = narrow(t, text, [])
        if not stop:
            if keep is not None:
                heard.limit(keep, "; ".join(lines))
            text = rest
            break
        found = re.search(r"which field '(.*?)' is about", stop)
        words = found[1].split(", ") if found else [text[a:b].strip() for a, b, _, _ in dates.atoms(text, dates.today())]
        if not words:
            break
        heard.open += words
        for w in words:
            text = text.replace(w, " ")
    bare = text
    for f in sorted(headings(t), key=len, reverse=True):
        bare = bare.replace(tidy(f), "\ue001")
    vague = [m[0].strip() for p in (NEAR, VAGUE) for m in re.finditer(p, bare)]
    vague = [w for w in vague if not re.search(re.escape(w) + r"\s*(?:ที่)?สุด", bare)]
    heard.vague = [w for w in vague if re.fullmatch(VAGUE, w) and not re.fullmatch(NEAR, w)]
    heard.open += [w for w in vague if w not in heard.vague]
    for w in vague:
        text = text.replace(w, " ")
    # the names
    text = by_short(t, by_owner(t, text, heard), heard)
    text, read = respelled(t, text)
    asks = [m[1] for m in re.finditer(r"กี่\s*([ก-๙a-z]+)", text.lower())]
    known_names = list({norm(v) for f in headings(t) if f in t.why or f == t.first for v in cells(t, f).values() if v and len(v) < 80})[:5000]
    for _ in range(12):
        s = t.scope(text)
        if not s.stop:
            break
        words = s.unknown
        if not words:  # it can't be told which names go together, or what is left out
            m = NOT.search(norm(text))
            if "matches what follows" in s.stop and m and column_after(t, norm(text)[m.end():]):  # ไม่รวมโอที: a column, not rows
                text = without(text, m[0])
                continue
            heard.unsure = s.stop
            break
        for w in words:
            name = next((w[i:j] for i in range(len(w)) for j in range(len(w), i + 2, -1) if i + len(w) - j and all(not x or SAID.fullmatch(x) or re.fullmatch(CHAT, x) for x in (w[:i], w[j:])) and any(w[i:j] in k for k in known_names)), None)
            if name:  # อะไหล่รถซิตี้
                text = re.sub(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, w)), f" {name} ", text, count=1, flags=re.I)
                continue
            if re.fullmatch(CHAT, w):
                text = without(text, w)
                continue
            talk = any(a.startswith(w) or w.startswith(a) for a in asks) or w in norm(figure) or any(w in norm(k) for k in known)
            if not talk and not any(w in x for x, _ in heard.owner):
                heard.open.append(w)
            text = without(text, w)
    if s.stop:
        heard.read, heard.unsure = False, s.stop
        heard.say += [(w, rows) for w, rows in heard.owner]
        return heard
    heard.lines = [l for l in read if l.startswith("READ AS")]
    heard.say += [(w, rows) for w, rows in heard.owner if s.rows is None or set(s.rows) - rows]
    heard.unused = [w for w in s.unused if not any(w in norm(x) for x in [*known, figure])]
    if s.rows is not None:
        heard.names, heard.left_out = set(s.rows), s.left_out or heard.left_out
        heard.say.append((s.said, set(s.rows)))
    return heard
