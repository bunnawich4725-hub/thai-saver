# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A book (.epub), a Word file or subtitles translated so that the result is the same kind of file with the same shape.

Every paragraph becomes one line for book.py. What stands inside a line and is no writing (words in bold, a link, the number of a note, a picture) is sent as a short mark, <a>so</a> or <a/>,
and put back where the translation has the mark. What is around a whole line is not sent. Everything that is not writing stays in the file letter for letter.
The AI may lose a mark: code sees it, the line is asked for again, and if it stays lost the words, links to notes and pictures are kept and the user is told. A page is never broken by it.
"""
import html, io, os, re, zipfile
from collections import Counter

import book, markup, slips
from figures import tokens
from markup import Node
from reader import decode
from thai import cut

KINDS = (".epub", ".docx", ".srt", ".vtt")
MARKS = " Marks like <a>words</a> and <a/> in a line are its formatting: put every one of them into the translation once, each around or beside the same words as in the line."
MARK = re.compile(r"<\s*(/?)\s*([a-z]{1,2})\s*(/?)\s*>")
FILE = re.compile(r"[\w-]+\.(?:x?html?|xml|png|jpe?g|gif|svg|docx?|pdf|epub)", re.I)  # the name of a file, which some converters write as the title of a page
LACKS = "[ยังไม่ได้แปล] "
TONGUES = (("th", "ไทย|thai"), ("en", "อังกฤษ|english"), ("zh", "จีน|chinese"), ("ja", "ญี่ปุ่น|japanese"), ("ko", "เกาหลี|korean"), ("fr", "ฝรั่งเศส|french"), ("de", "เยอรมัน|german"), ("es", "สเปน|spanish"), ("lo", "ลาว|lao"),
           ("my", "พม่า|burmese"), ("km", "เขมร|khmer"), ("vi", "เวียดนาม|vietnamese"), ("ms", "มาเลย์|malay"), ("id", "อินโด|indonesian"), ("ru", "รัสเซีย|russian"), ("ar", "อาหรับ|arabic"))
BOTH = re.compile(r"(?:สอง|๒|2)\s*ภาษา|คู่(?:กับ)?(?:ต้นฉบับ|ภาษาเดิม)|ควบคู่|bilingual|side by side", re.I)
ABOVE = re.compile("[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]")  # signs above and below a Thai letter take no room in a line
WIDE, FAST = {"th": 35}, {"th": 17}  # letters in a line of subtitles and in a second, by the Thai guide of Netflix for grown-ups
OPEN_WIDE, OPEN_FAST = 42, 20  # and for other languages
STANZA = 600  # letters: above this, lines divided by <br> are lines of their own and no poem


def tongue(task):
    """The code of the language that the order names, "th" when it names none, "" when it names two."""
    t = task.lower()
    named = [c for c, words in TONGUES if re.search(rf"(?:เป็น|\b(?:in)?to\b)\s*(?:ภาษา)?\s*(?:{words})", t)] or [c for c, words in TONGUES if re.search(words, t)]
    return named[0] if len(named) == 1 else "" if named else "th"


# ---------------------------------------------------------------- marks in a line

def marks(line):
    return [(bool(m[1]), m[2], bool(m[3])) for m in MARK.finditer(line)]


def bare(line):
    return MARK.sub("", line)


def nested(found):
    open_ = []
    for end, name, alone in found:
        if end and (not open_ or open_.pop() != name):
            return False
        if not end and not alone:
            open_.append(name)
    return not open_


def fits(line, turned):
    """Has the translation every mark of the line, each once, none crossing another and none emptied?"""
    a, b = marks(line), marks(turned)
    return Counter(a) == Counter(b) and (nested(b) or not nested(a)) and len(re.findall(r"<([a-z]+)>\s*</\1>", turned)) <= len(re.findall(r"<([a-z]+)>\s*</\1>", line))


def raw(x):
    """What an item writes: text, an element, or a list of them."""
    return x if isinstance(x, str) else "".join(map(raw, x)) if isinstance(x, (list, tuple)) else x.render()


class Item:
    """A piece of a line. kind: t text, v one thing that stays whole, o and c the two ends of something around words, f words that stay as they are (code), b the end of a line, x where a line is divided, < and > what goes to its front and to its end."""
    __slots__ = "kind", "raw", "text", "look", "mate"

    def __init__(self, kind, raw="", text="", look=None, mate=None):
        self.kind, self.raw, self.text, self.look, self.mate = kind, raw, text, look, mate  # look: how the words look, for Word


class Slot:
    """One line to translate, in its place in the tree of the file."""
    name = "#slot"
    kids = None

    def __init__(self, items, write, both="", single=False):
        """write(text, look): words as the file writes them. both: what divides the two languages, where both may stand."""
        self.write, self.both, self.dropped, self.out = write, "" if single else both, False, None
        self.before, self.after = [i.raw for i in items if i.kind == "<"], []
        last = [i.raw for i in items if i.kind == ">"]
        core = [i for i in items if i.kind not in "<>"]
        self.look = self.usual(core)
        empty = lambda i: i.kind in "vb" or i.kind == "t" and not i.text.strip()
        while core:
            if empty(core[0]):
                self.before.append(core.pop(0).raw)
            elif empty(core[-1]):
                self.after.insert(0, core.pop().raw)
            elif core[0].kind == "o" and core[0].mate is core[-1]:
                self.before.append(core.pop(0).raw)
                self.after.insert(0, core.pop().raw)
            else:
                break
        for at, side in (0, self.before), (-1, self.after):  # spaces at the ends are not sent
            if core and core[at].kind == "t":
                x, s = core[at], core[at].text
                body = (re.sub(r"^\s*[.,:;)\]]*\s+", "", s) if self.before else s.lstrip()) if at == 0 else s.rstrip()
                if body != s:
                    gap = write(s[:len(s) - len(body)] if at == 0 else s[len(body):], x.look)
                    side.append(gap) if at == 0 else side.insert(0, gap)
                    core[at] = Item("t", write(body, x.look), body, x.look)
        self.after += last
        self.source = [i.raw for i in core]
        core = self.whole_words(core)
        self.line, self.names = self.encode(core)

    def usual(self, core):
        n = Counter()
        for i in core:
            n[i.look] += len(i.text.strip()) if i.kind == "t" else 0
        return n.most_common(1)[0][0] if n else None

    def whole_words(self, core):
        """A mark in the middle of a word, as around the large first letter of a chapter, would cut the word for the AI; a translation has no such place, so it goes."""
        joined = lambda a, b: bool(re.search(r"[^\W\d_\u0E00-\u0E7F]$", a) and re.match(r"[^\W\d_\u0E00-\u0E7F]", b))
        for i in [i for i in core if i.kind == "o" and "href" not in raw(i.raw) and not re.match(r"<(?:\w+:)?(?:su[bp]|ruby|rt)\b", raw(i.raw))]:
            a, z = core.index(i), core.index(i.mate)
            near = lambda some: next((x.text for x in some if x.kind not in "oc"), "")
            if joined(near(core[a - 1::-1]) if a else "", near(core[a:])) or joined(near(core[z::-1]), near(core[z + 1:])):
                core, self.dropped = [x for x in core if x is not i and x is not i.mate], True
        return core

    def encode(self, core):
        text, names, k, n = [], {}, 0, 0
        literal = "".join(i.text for i in core)
        known = {}

        def new():
            nonlocal n
            while True:
                n += 1
                name = (chr(96 + (n - 1) // 26) if n > 26 else "") + chr(97 + (n - 1) % 26)
                if not re.search(rf"<\s*/?\s*{name}\b", literal):
                    return name
        while k < len(core):
            i = core[k]
            if i.kind == "t":
                text.append(i.text)
            elif i.kind in "vb":
                some = [i.raw]
                while k + 1 < len(core) and core[k + 1].kind in "vb":
                    k += 1
                    some.append(core[k].raw)
                name = new()
                names[name] = ("v", some, all("<br" in raw(x) for x in some))
                text.append(f"<{name}/>")
            elif i.kind == "f":
                name = new()
                names[name] = ("f", i.raw, None)
                text.append(f"<{name}>{i.text}</{name}>")
            elif i.kind == "o":
                some, look, last = [i], i.look, i
                while core[k + 1].kind == "o" and core.index(core[k + 1].mate) + 1 == core.index(last.mate):  # two around the same words are one mark
                    k += 1
                    last = core[k]
                    some.append(last)
                    look = look if last.look is None else last.look
                name = new()
                names[name] = ("p", ([x.raw for x in some], [x.mate.raw for x in reversed(some)]), look)
                known[id(some[0].mate)] = name
                for x in some[1:]:
                    known[id(x.mate)] = ""
                text.append(f"<{name}>")
            elif i.kind == "c":
                text.append(f"</{known[id(i)]}>" if known.get(id(i)) else "")
            k += 1
        return re.sub(r"[ \t\r\n]+", " ", "".join(text)), names

    def fill(self, turned, again=False):
        """The translation as the file writes it. Marks that are lost, doubled or crossing are left out; what stays whole is always there, unless it stands `again` beside the source."""
        found, good, open_ = [m for m in MARK.finditer(turned) if m[2] in self.names], set(), []
        for m in found:
            kind = self.names[m[2]][0]
            if kind == "v":
                continue
            if m[1]:
                k = next((k for k in range(len(open_) - 1, -1, -1) if open_[k][2] == m[2]), None)
                if k is not None:
                    if m[2] not in {turned_[2] for turned_ in found if turned_.start() in good}:
                        good |= {open_[k].start(), m.start()}
                    del open_[k:]
            elif m[3] and kind == "f":
                good.add(m.start())
            else:
                open_.append(m)
        out, looks, at, used, quiet = [], [self.look], 0, set(), False
        for m in found + [None]:
            text = turned[at:m.start() if m else None]
            if text and not quiet:
                out.append(self.write(text, looks[-1]))
            if m is None:
                break
            at, (kind, x, look) = m.end(), self.names[m[2]]
            if kind == "v":
                if m[2] not in used and not m[1]:
                    used.add(m[2])
                    out.append(raw(x) if not again or look else "")
            elif m.start() not in good:
                continue
            elif kind == "f":
                if not m[1]:
                    out.append(raw(x))
                quiet = not m[1] and not m[3]
            elif m[1]:
                out.append(raw(x[1]))
                looks.pop()
            else:
                out.append(re.sub(r"""\s(?:xml:)?id\s*=\s*(?:"[^"]*"|'[^']*')""", "", raw(x[0])) if again else raw(x[0]))
                looks.append(looks[-1] if look is None else look)
        return "".join(out) + "".join(raw(x) for n, (kind, x, br) in self.names.items() if kind == "v" and n not in used and not br and not again)

    def put(self, turned, both=False):
        source = raw(self.source)
        new = self.write(LACKS, self.look) + source if turned is None else source + self.both + self.fill(turned, True) if both and self.both else self.fill(turned)
        self.out = raw(self.before) + new + raw(self.after)

    def render(self):
        return raw(self.before) + raw(self.source) + raw(self.after) if self.out is None else self.out


def lines(items, write, both="", single=False):
    """Items as what stands in the file: Slots for the lines with letters, and the rest as it is. An element that begins in one line and ends in another divides them."""
    open_, whole = [], set()
    for i in items:
        if i.kind == "o":
            open_.append(i)
        elif i.kind == "c" and i.mate in open_:
            k = open_.index(i.mate)
            whole |= {id(i), id(i.mate)}
            del open_[k:]
    parts, now = [], []
    brs, size = [k for k, i in enumerate(items) if i.kind == "b"], sum(len(i.text) for i in items)
    long_ = brs and (size > STANZA or size / (len(brs) + 1) > 120)
    inside = [0]  # an x inside a pair makes the pair two halves, each of which divides too
    for i in items:
        inside.append(inside[-1] + (i.kind == "x"))
    place = {id(i): k for k, i in enumerate(items)}
    for i in items:
        if i.kind in "oc" and id(i) in whole:
            a, z = sorted((place[id(i)], place[id(i.mate)]))
            if inside[a] != inside[z]:
                whole -= {id(i), id(i.mate)}
    for k, i in enumerate(items):
        double = i.kind == "b" and any(0 <= j < len(items) and items[j].kind == "b" for j in (k - 1, k + 1))
        if i.kind == "x" or i.kind in "oc" and id(i) not in whole or i.kind == "b" and (long_ or double) and not any(x.kind == "o" and x.mate not in now for x in now):
            parts += [now, i]
            now = []
        else:
            now.append(i)
    out = []
    for some in parts + [now]:
        if isinstance(some, Item):
            out.append(Node("#other", raw=raw(some.raw)) if isinstance(some.raw, str) else Group(some.raw))
        elif any(i.kind == "t" and book.LETTER.search(i.text) for i in some):
            out.append(Slot(some, write, both, single))
        elif some:
            out.append(Group([i.raw for i in some]))
    return out


class Group:
    """Things that stay as they are, one after the other; a text box inside one of them may still be translated."""
    name, kids = "#group", None

    def __init__(self, some):
        self.some = some

    def render(self):
        return raw(self.some)


# ---------------------------------------------------------------- pages of a book

def escape(text, look=None):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"{look[0]}{text}{look[1]}" if look else text


CODE = {"code", "kbd", "samp", "tt", "var"}


def of_page(kids):
    """The items of a line in HTML."""
    out = []
    for n in kids:
        words = markup.said(n)
        if n.name == "#text":
            text = re.sub(r"\s+", " ", html.unescape(n.raw).replace("\xad", ""))
            out.append(Item("t", n.raw, text))
        elif n.kids is None:
            out.append(Item("<", n))
        elif n.name == "br":
            out.append(Item("b", n))
        elif n.name in markup.ATOMS or n.name in markup.VOID or n.name == "input":
            out.append(Item("v", n))
        elif not words.strip():
            pictures = any(k.name in markup.ATOMS | {"img", "br"} for k in n.walk())
            out.append(Item("v", n) if pictures else Item("<", n) if not words else Item("t", n, " "))
        elif n.name in CODE or markup.attribute(n, "translate") == "no":
            out.append(Item("f", n, re.sub(r"\s+", " ", words)) if n.kids else Item("v", n))
        elif n.name == "a" and markup.attribute(n, "href") and not book.LETTER.search(words) and len(words) < 12 or "pagebreak" in markup.attribute(n, "epub:type"):  # the number of a note, or of a page of the printed book
            out.append(Item("v", n))
        else:
            inner, front, back = of_page(n.kids), [], []
            for some, at, side in (inner, 0, front), (inner, -1, back):  # spaces stand outside
                while some and some[at].kind == "t" and not some[at].text.strip():
                    side.append(some.pop(at))
                x = some[at] if some else None
                body = (x.text.lstrip() if at == 0 else x.text.rstrip()) if x and x.kind == "t" else None
                if body is not None and body != x.text:
                    side.append(Item("t", " ", " "))
                    some[at] = Item("t", escape(body), body)
            out += [*front, *pair(n.open, inner, n.close), *back]
    return out


def common(items):
    """Books made by a converter wrap every few words in a <span>. The one around most of a line is how the line looks and no mark, as in Word."""
    n, k, rest, runs_ = Counter(), 0, 0, []
    while k < len(items):
        i = items[k]
        z = items.index(i.mate) if i.kind == "o" and i.mate in items else k
        if z > k and all(x.kind == "t" for x in items[k + 1:z]) and i.raw.startswith("<span") and " id=" not in i.raw:
            n[i.raw] += sum(len(x.text.strip()) for x in items[k + 1:z])
            runs_.append((k, z))
        elif i.kind == "t":
            rest += len(i.text.strip())
        k = z + 1
    usual, size = n.most_common(1)[0] if n else ("", 0)
    if rest or len([1 for k, _ in runs_ if items[k].raw == usual]) < 2 or size * 2 <= sum(len(i.text.strip()) for i in items):
        return items
    out, k = [], 0
    for a, z in runs_ + [(len(items), 0)]:
        out += items[k:a]
        if a < len(items):
            k = z + 1
            if items[a].raw == usual:
                look = (usual, items[z].raw)
                out += [Item("t", escape(x.text, look), x.text, look) for x in items[a + 1:z]]
            else:
                out += items[a:z + 1]
    for i in out:
        if i.kind == "o":
            i.look = ""
    return out


def page(n, single=False):
    """Puts a Slot in the place of every line of a page."""
    kids, line = [], []

    def flush():
        kids.extend(lines(common(of_page(line)), escape, "<br/>", single) if book.LETTER.search("".join(map(markup.said, line))) else line)
        line.clear()
    for k in n.kids:
        if markup.inline(k):
            line.append(k)
        else:
            flush()
            if k.name not in markup.SKIP and k.kids is not None:
                page(k, single or k.name in ("head", "nav"))
            kids.append(k)
    flush()
    n.kids = kids


def slots(x):
    """The Slots in a tree, in the order in which they are read, also those inside what stands as it is (a text box of Word)."""
    if isinstance(x, Slot):
        yield from (s for y in (x.before, x.source, x.after) for s in slots(y))
        yield x
    elif isinstance(x, (list, tuple)):
        yield from (s for y in x for s in slots(y))
    elif isinstance(x, Group):
        yield from slots(x.some)
    elif isinstance(x, Node) and x.kids:
        yield from slots(x.kids)


# ---------------------------------------------------------------- Word

SAME = re.compile(r"<w:(?:lang|noProof|spacing|kern|w|webHidden|rPrChange)\b[^>]*/>|<w:rPrChange\b.*?</w:rPrChange>|\sw:(?:hint|rsid\w*)=\"[^\"]*\"", re.S)  # differences between two runs that nobody sees
AROUND = {"w:hyperlink", "w:ins", "w:smartTag", "w:moveTo", "w:customXml", "w:dir", "w:bdo"}
FRONT, BACK = {"w:bookmarkStart", "w:commentRangeStart", "w:permStart", "w:moveToRangeStart", "w:moveFromRangeStart"}, {"w:bookmarkEnd", "w:commentRangeEnd", "w:permEnd", "w:moveToRangeEnd", "w:moveFromRangeEnd", "w:del", "w:moveFrom"}


def run(text, look):
    return f'<w:r>{look or ""}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def pair(open_, some, close, look=None):
    o, c = Item("o", open_, look=look), Item("c", close)
    o.mate, c.mate = c, o
    return [o, *some, c]


def of_word(kids):
    """The items of a paragraph of Word. A field is kept whole with what it shows, but the words of a link made as a field are words."""
    out = []
    for n in kids:
        if n.kids is None or n.name in ("w:pPr", "w:proofErr"):
            continue
        if n.name == "w:r":
            look = next((k.render() for k in n.kids if k.name == "w:rPr"), "")
            alone = lambda k: Node("w:r", n.open, [x for x in n.kids if x.name == "w:rPr"] + [k], n.close)
            for k in n.kids:
                if k.kids is None or k.name in ("w:rPr", "w:lastRenderedPageBreak", "w:softHyphen"):
                    continue
                if k.name == "w:t" or k.name == "w:noBreakHyphen":
                    text = "-" if k.name == "w:noBreakHyphen" else html.unescape("".join(x.raw for x in k.kids if x.name == "#text")).replace("\xad", "").replace("\u200b", "")
                    if 'xml:space="preserve"' not in k.open and k.name == "w:t":
                        text = text.strip(" \t\r\n")
                    out.append(Item("t", run(text, look), text, look))
                elif k.name in ("w:tab", "w:ptab"):
                    out.append(Item("x", alone(k)))
                elif k.name in ("w:br", "w:cr") and markup.attribute(k, "w:type") in ("", "textWrapping"):
                    out.append(Item("b", alone(k)))
                elif k.name == "w:fldChar":
                    out.append(Item(markup.attribute(k, "w:fldCharType"), alone(k)))
                elif k.name == "w:instrText":
                    out.append(Item("instr", alone(k), html.unescape("".join(x.raw for x in k.kids if x.name == "#text"))))
                elif k.name == "w:delText":
                    out.append(Item(">", alone(k)))
                else:
                    out.append(Item("v", alone(k)))
        elif n.name in AROUND:
            out += pair(n.open, of_word(n.kids), n.close)
        elif n.name == "w:sdt":
            inner = next((k for k in n.kids if k.name == "w:sdtContent"), None)
            if inner is None or not inner.kids:
                out.append(Item("v", n))
            else:
                k = n.kids.index(inner)
                out += pair([n.open, n.kids[:k], inner.open], of_word(inner.kids), [inner.close, n.kids[k + 1:], n.close])
        else:
            out.append(Item("<" if n.name in FRONT else ">" if n.name in BACK else "v", n))
    while True:  # fields, the innermost first
        z = next((k for k, i in enumerate(out) if i.kind == "end"), None)
        a = next((k for k in range((z or 0) - 1, -1, -1) if out[k].kind == "begin"), None)
        if z is None or a is None:
            break
        some = out[a:z + 1]
        mid = next((k for k, i in enumerate(some) if i.kind == "separate"), len(some) - 1)
        if re.match(r"\s*HYPERLINK\b", "".join(i.text for i in some[:mid] if i.kind == "instr")) and mid < len(some) - 1:
            out[a:z + 1] = pair([i.raw for i in some[:mid + 1]], some[mid + 1:-1], some[-1].raw)
        else:
            out[a:z + 1] = [Item("v", [i.raw for i in some])]
    for i in out:
        if i.kind in ("begin", "separate", "end", "instr"):  # a field that goes on in another paragraph
            i.kind = "x"
    return out


def looks(items):
    """Words that look other than most of the paragraph get a pair of marks."""
    key = lambda look: re.sub(r"<w:rPr>\s*</w:rPr>", "", SAME.sub("", look or ""))
    n = Counter()
    for i in items:
        if i.kind == "t":
            n[key(i.look)] += len(i.text.strip())
    usual = n.most_common(1)[0][0] if n else ""
    plain = next((i.look for i in items if i.kind == "t" and key(i.look) == usual), None)
    some = []
    for i in items:  # spaces look like the rest, unless they are underlined to be written on
        if i.kind != "t" or key(i.look) == usual or i.text == i.text.strip():
            some.append(i)
        elif not i.text.strip():
            some.append(Item("v", i.raw) if "<w:u " in i.look + " " or "<w:u/" in i.look else Item("t", run(i.text, plain), i.text, plain))
        else:
            body = i.text.strip()
            at = i.text.index(body)
            some += [Item("t", run(x, look), x, look) for x, look in ((i.text[:at], plain), (body, i.look), (i.text[at + len(body):], plain)) if x]
    items = some
    out, k = [], 0
    while k < len(items):
        i = items[k]
        if i.kind != "t":
            out.append(i)
            k += 1
            continue
        some = [i]
        while k + 1 < len(items) and items[k + 1].kind == "t" and key(items[k + 1].look) == key(i.look):
            k += 1
            some.append(items[k])
        text, look = "".join(x.text for x in some), plain if key(i.look) == usual else i.look
        one = Item("t", run(text, look), text, look)
        out += [one] if key(i.look) == usual else pair("", [one], "", look)
        k += 1
    return out


def words(root):
    """Puts Slots in the place of the lines of every paragraph, in tables and text boxes too."""
    for box in [n for n in root.walk() if n.kids]:  # the large first letter of a chapter is a paragraph of its own in Word: back to its word
        for cap in [k for k in box.kids if k.name == "w:p" and "w:dropCap=" in "".join(x.open for k_ in k.kids if k_.name == "w:pPr" for x in k_.kids)]:
            at = box.kids.index(cap)
            after = next((k for k in box.kids[at + 1:] if k.name == "w:p"), None)
            if after is not None and after.kids and len(markup.said(cap).strip()) < 4:
                front = sum(k.name == "w:pPr" for k in after.kids)
                after.kids[front:front] = [k for k in cap.kids if k.name != "w:pPr"]
                del box.kids[at]
    for p in [n for n in root.walk() if n.name == "w:p"]:
        if p.kids:
            head = [k for k in p.kids if k.name == "w:pPr"]
            items = looks(of_word(p.kids))
            if any(i.kind == "t" and book.LETTER.search(i.text) for i in items):
                p.kids = head + lines(items, run, "<w:r><w:br/></w:r>")


def dressed(text, to):
    """Word keeps the weight, slant and size of Thai letters apart from those of Latin ones (bCs beside b): a file that has only the one gets the other too."""
    for a in "b", "i", "sz":
        if to == "th":
            text = re.sub(rf"<w:{a}(\s[^<>]*)?/>(?!\s*<w:{a}Cs\b)", lambda m: f"{m[0]}<w:{a}Cs{m[1] or ''}/>", text)
        elif to:
            text = re.sub(rf"(<w:{a}(?:\s[^<>]*)?/>\s*)?<w:{a}Cs(\s[^<>]*)?/>", lambda m: m[0] if m[1] else f"<w:{a}{m[2] or ''}/>{m[0]}", text)
    return text


# ---------------------------------------------------------------- the files

class Shape:
    """What book.Text is for a page of writing: what has to be translated, and where it goes."""
    both = False

    def __init__(self, path):
        self.path, self.notes = path, []
        self.read()
        self.slots = [s for s in self.all() if s.line]
        self.text = "\n".join(s.line for s in self.slots)

    def ready(self, task, to, limit):
        """Which lines are sent, into which language."""
        self.code, self.both, self.left = tongue(task), bool(BOTH.search(task)), 0
        letter, self.parts = book.FOREIGN if to == "th" else book.THAI if to == "en" else book.LETTER, {}
        for s in self.slots:
            say = bool(letter.search(book.BARE.sub("", bare(s.line)))) and not FILE.fullmatch(s.line)
            self.left += not say
            if say:
                parts = cut(s.line, limit) if tokens(s.line) > limit else [s.line]
                self.parts[id(s)] = parts if sum((marks(p) for p in parts), []) == marks(s.line) else [s.line]
        self.todo = list(dict.fromkeys(p for parts in self.parts.values() for p in parts))
        return self

    def put(self, got):
        """The translation as plain lines, to be shown."""
        return "\n".join(bare("".join(got.get(p) or LACKS + p for p in self.parts[id(s)]) if id(s) in self.parts else s.line) for s in self.slots)

    def fill(self, got):
        for s in self.slots:
            parts = self.parts.get(id(s))
            if parts:
                s.put("".join(got[p] for p in parts) if all(p in got for p in parts) else None, self.both)

    def said(self, got):
        """What the user has to know of the shape."""
        out = list(self.notes)
        lost = [l for l in self.todo if l in got and not fits(l, got[l])]
        if lost:
            out.append(f"CHECK: in {len(lost)} lines the AI lost marks of the formatting, also after a second try. Their words, pictures and links to notes are there, but some words may lack bold, italics or a link. Tell the user which: " + "; ".join(f"'{bare(got[l])[:60]}'" for l in lost[:5]))
        return out


class Book(Shape):
    end = ".epub"

    def read(self):
        e = self.epub = markup.Epub(self.path)
        self.trees, self.codes, bad = {}, {}, []
        for p in [e.opf] + e.read + [p for p in e.pages if p not in e.read] + e.ncx:
            text, self.codes[p] = markup.letters(e.files[p])
            try:
                tree = markup.parse(text, True)
            except ValueError:
                bad.append(posix(p))
                continue
            self.trees[p] = tree
            if p == e.opf or p in e.ncx:
                for n in list(tree.walk()):
                    if n.name == "text" or p == e.opf and re.match(r"<(?:\w+:)?(?:title|description)\b", n.open) and "&lt;" not in n.render():
                        n.kids = lines(of_page(n.kids), escape, single=True)
            else:
                page(tree, p in e.nav)
        if bad:
            self.notes.append(f"INCOMPLETE: {len(bad)} pages of the book are damaged and were left as they were: {', '.join(bad[:5])}. Tell the user")
        if e.fixed:
            self.notes.append("CHECK: in this book every word has a fixed place on the page (fixed layout), so longer or shorter words may cover pictures. Tell the user to look through the pages")
        code = sum(n.name == "pre" and bool(book.LETTER.search("".join(k.raw for k in n.walk() if k.name == "#text"))) for t in self.trees.values() for n in t.walk())
        if code:
            self.notes.append(f"{code} blocks of code in the book stay as they are.")
        if e.pictures > 1:
            self.notes.append(f"Words inside the {e.pictures} pictures of the book are not translated.")

    def all(self):
        for tree in self.trees.values():
            yield from slots(tree)

    def save(self, got, out):
        self.fill(got)
        new = dict(self.epub.files)
        for p, tree in self.trees.items():
            text = tree.render()
            if self.code and not self.both:
                text = self.spoken(p, text)
            try:
                new[p] = text.encode(self.codes[p])
            except UnicodeEncodeError:  # a page in an old coding without Thai letters
                new[p] = re.sub(r"(<\?xml[^>]*encoding\s*=\s*[\"'])[\w.-]+", r"\g<1>utf-8", re.sub(r"(?i)(charset\s*=\s*[\"']?)[\w-]+", r"\g<1>utf-8", text, count=1), count=1).encode("utf-8")
        packed(out, self.epub.infos, new)

    def spoken(self, p, text):
        """The language that the page says it is in: reading programs break lines and read aloud by it."""
        if p == self.epub.opf:
            return re.sub(r"(<(?:\w+:)?language\b[^>]*>)\s*[\w-]+\s*(?=</)", rf"\g<1>{self.code}", text, count=1)
        m = re.search(r"<(?:\w+:)?html\b[^>]*>", text)
        was = re.search(r"\blang\s*=\s*[\"']([\w-]+)", m[0]) if m else None
        if was:
            return re.sub(rf"(\s(?:xml:)?lang\s*=\s*[\"']){re.escape(was[1])}(?=[\"'])", rf"\g<1>{self.code}", text)
        return text[:m.end() - 1] + f' xml:lang="{self.code}"' + text[m.end() - 1:] if m else text


class Word(Shape):
    end = ".docx"

    def read(self):
        try:
            with zipfile.ZipFile(self.path) as z:
                self.infos = z.infolist()
                if sum(i.file_size for i in self.infos if i.filename.endswith(".xml")) > markup.MOST:
                    raise ValueError(f"{os.path.basename(self.path)} unpacks to more than this skill reads")
                self.files = {i.filename: z.read(i) for i in self.infos}
        except (zipfile.BadZipFile, KeyError, RuntimeError, NotImplementedError, EOFError):
            raise ValueError(f"{os.path.basename(self.path)} is not a readable Word file")
        self.trees = {}
        for p in sorted((p for p in self.files if re.fullmatch(r"word/(?:document\d*|header\d*|footer\d*|footnotes|endnotes)\.xml", p)), key=lambda p: "document" not in p):
            tree = markup.parse(self.files[p].decode("utf-8-sig"))
            words(tree)
            self.trees[p] = tree
        if any(re.match("word/(?:charts|diagrams)/", p) for p in self.files):
            self.notes.append("CHECK: words inside charts and SmartArt are not translated. Tell the user")
        if any(re.search(r"<w:(?:ins|del)\s", self.files[p].decode("utf-8", "replace")) for p in self.trees):
            self.notes.append("WARNING: this Word file has tracked changes that nobody accepted yet. New words were translated, deleted ones stay in the file as deleted and in their own language. Tell the user")

    def all(self):
        for tree in self.trees.values():
            yield from slots(tree)

    def save(self, got, out):
        self.fill(got)
        new = dict(self.files)
        for p, tree in self.trees.items():
            new[p] = dressed(tree.render(), self.code).encode("utf-8")
        for p in "word/styles.xml", "word/numbering.xml":
            if p in new:
                new[p] = dressed(new[p].decode("utf-8-sig"), self.code).encode("utf-8")
        packed(out, self.infos, new)


class Subtitles(Shape):
    end = ".srt"

    def read(self):
        with open(self.path, "rb") as f:
            raw_ = f.read()
        text = decode(raw_)
        self.mark = "\ufeff" if raw_[:3] == b"\xef\xbb\xbf" else ""
        self.line = "\r\n" if "\r\n" in text else "\n"
        self.end = os.path.splitext(self.path)[1].lower()
        self.cues = []
        for x in markup.cues(text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")):
            if isinstance(x, tuple):
                two = sum(bool(re.match(r"(?:<[^>]*>|\{[^}]*\})*\s*[-–—]\s*\S", l)) for l in x[1]) > 1
                x = (x[0], [self.cue(l) for l in x[1]] if two else [self.cue("\n".join(x[1]))] if x[1] else [], x[1])
            self.cues.append(x)
        if not any(isinstance(x, tuple) for x in self.cues):
            raise ValueError(f"{os.path.basename(self.path)} holds no subtitles that can be read. Tell the user")

    def write(self, text, look=None):
        return escape(text) if self.end == ".vtt" else text

    def cue(self, text):
        items, open_ = [], []
        dash = re.match(r"((?:<[^>]*>|\{[^}]*\})*)(\s*[-–—]\s*)(?=\S)", text)
        for x in markup.STYLED.split(dash[1] + "\0" + text[dash.end():] if dash else text):
            if markup.STYLED.fullmatch(x or ""):
                name = re.match(r"</?(\w+)", x)
                kind = "v" if not name or name[1].isdigit() else "c" if x[1] == "/" else "o"
                i = Item(kind, x, look=None)
                if kind == "o":
                    open_.append((name[1].lower(), i))
                elif kind == "c":
                    k = next((k for k in range(len(open_) - 1, -1, -1) if open_[k][0] == name[1].lower()), None)
                    if k is not None:
                        i.mate, open_[k][1].mate = open_[k][1], i
                        del open_[k:]
                items.append(i)
            elif x:
                if x[0] == "\0":
                    items.append(Item("x", dash[2]))
                    x = x[1:]
                if x:
                    items.append(Item("t", x, re.sub(r"\s+", " ", html.unescape(x) if self.end == ".vtt" else x)))
        return lines(items, self.write, "\n")

    def all(self):
        for x in self.cues:
            if isinstance(x, tuple):
                yield from slots(x[1])

    def said(self, got):
        fast, most = [], FAST.get(self.code, OPEN_FAST)
        for x in self.cues:
            if isinstance(x, tuple):
                own = [s for s in slots(x[1]) if all(p in got for p in self.parts.get(id(s), [""]))]
                size = sum(len(ABOVE.sub("", bare("".join(got[p] for p in self.parts[id(s)])))) for s in own)
                a, z = (markup.seconds(t) for t in markup.TIME.match(x[0]).groups())
                if size > most * max(z - a, 0.1) * 1.1 and size > 10:
                    fast.append(x[0].split("-->")[0].strip())
        return super().said(got) + ([f"CHECK: {len(fast)} of {sum(isinstance(x, tuple) for x in self.cues)} subtitles have more than {most} letters a second, too many to read in their time: {', '.join(fast[:6])}. Their times were not changed. Tell the user"] if fast else [])

    def save(self, got, out):
        self.fill(got)
        wide, text = WIDE.get(self.code, OPEN_WIDE), []
        for x in self.cues:
            if not isinstance(x, tuple):
                text.append(x)
                continue
            text.append(x[0])
            for some in x[1]:
                done = "".join(s.render() for s in some)
                new = any(isinstance(s, Slot) and s.out is not None for s in some)
                text += [l for part in done.split("\n") for l in (folded(part, wide) if new and len(x[1]) == 1 and not (self.both and part in "\n".join(x[2])) else [part])]
        with open(out, "xb") as f:
            f.write((self.mark + "\n".join(text)).replace("\n", self.line).encode("utf-8"))


def folded(text, wide):
    """A subtitle on one line, or on two that are about as long as each other, the lower one the longer, divided at a space or between two Thai words."""
    spots = [(m.start(), m.end()) for m in markup.STYLED.finditer(text)]
    shown = [i for i in range(len(text)) if not any(a <= i < z for a, z in spots)]
    plain = "".join(text[i] for i in shown)
    size = lambda s: len(ABOVE.sub("", s))
    if size(plain) <= wide:
        return [text]
    places = {m.end(): 0 for m in re.finditer(r"\s+(?=\S)", plain)}
    for m in re.finditer(r"[\u0E01-\u0E4E]+", plain):
        at = m.start()
        for part, known in slips.split(m[0], slips.words()):
            if at > m.start() and known and before:
                places.setdefault(at, 4)  # a space is worth four letters of balance
            before, at = known, at + len(part)
    if not places:
        return [text]
    cost = lambda k: abs(size(plain[k:]) - size(plain[:k])) + places[k] + 2 * (size(plain[:k]) > size(plain[k:])) + 100 * (max(size(plain[:k].rstrip()), size(plain[k:])) > wide)
    k = shown[min(places, key=cost)]
    return [text[:k].rstrip(" "), text[k:]]


def posix(p):
    return p.rsplit("/", 1)[-1]


def packed(out, infos, files):
    """A zip with the same files in the same order, each packed as it was."""
    box = io.BytesIO()
    with zipfile.ZipFile(box, "w", zipfile.ZIP_DEFLATED) as z:
        for i in sorted(infos, key=lambda i: i.filename != "mimetype"):
            new = zipfile.ZipInfo(i.filename, i.date_time)
            new.external_attr, new.compress_type = i.external_attr, zipfile.ZIP_STORED if i.filename == "mimetype" or i.compress_type == zipfile.ZIP_STORED else zipfile.ZIP_DEFLATED
            z.writestr(new, files[i.filename])
    with open(out, "xb") as f:
        f.write(box.getvalue())


def of(path):
    """The file as a Shape, or None for a kind that is translated into a page of text."""
    end = os.path.splitext(path)[1].lower()
    return {".epub": Book, ".docx": Word, ".srt": Subtitles, ".vtt": Subtitles}[end](path) if end in KINDS else None
