# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Books (.epub) and subtitles (.srt, .vtt), with the standard library only: what they say, and a tree of their pages that writes itself again letter for letter.

An XML library would write a page anew in its own way: other quotes, lost entities, moved names. Here every sign of the file stays where it was unless somebody replaces it, which is what a translation has to do."""
import html, os, posixpath, re, zipfile
from urllib.parse import unquote

TAG = re.compile(r"<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|<![A-Za-z](?:[^>\[]|\[.*?\])*>|<(/?)([A-Za-z_][\w:.-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>", re.S)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
RAW = {"script", "style"}  # what stands in them is no page
ATOMS = {"svg", "math", "audio", "video", "object", "iframe"}  # one thing in a line, whatever is in it
SKIP = RAW | {"pre"}
INLINE = ATOMS | set("a abbr acronym b bdi bdo big br cite code data del dfn em font i img ins kbd label mark q rb rp rt ruby s samp small span strike strong sub sup time tt u var wbr".split())
MOST, DEEP = 200_000_000, 300  # bytes of pages in one book; elements within each other


class Node:
    """An element: how it opens, its kids, how it closes. Text, comments and the like have a raw and no kids."""
    __slots__ = "name", "open", "kids", "close", "raw"

    def __init__(self, name, open_="", kids=None, close="", raw=""):
        self.name, self.open, self.kids, self.close, self.raw = name, open_, kids, close, raw

    def render(self):
        return self.raw if self.kids is None else self.open + "".join(k.render() for k in self.kids) + self.close

    def walk(self):
        yield self
        for k in self.kids or ():
            if isinstance(k, Node):
                yield from k.walk()


def parse(text, page=False):
    """The tree of a file. page: it is HTML, where some elements have no end and capital letters are the same as small ones."""
    root, at = Node("#root", kids=[]), 0
    stack = [root]
    while True:
        m = TAG.search(text, at)
        if m is None or m.start() > at:
            x = text[at:m.start() if m else None]
            if x:
                stack[-1].kids.append(Node("#text", raw=x))
        if m is None:
            return root
        raw, at = m[0], m.end()
        name = m[2] and (m[2].split(":")[-1].lower() if page else m[2])
        if not name:
            stack[-1].kids.append(Node("#other", raw=raw))
        elif m[1]:
            k = next((k for k in range(len(stack) - 1, 0, -1) if stack[k].name == name), 0)
            if k:
                stack[k].close = raw
                del stack[k:]
            else:
                stack[-1].kids.append(Node("#other", raw=raw))
        else:
            n = Node(name, raw, [])
            stack[-1].kids.append(n)
            if not (raw.endswith("/>") or page and name in VOID):
                if page and name in RAW:  # a < in it opens nothing
                    end = re.compile(rf"</(?:\w+:)?{name}\s*>", re.I).search(text, at)
                    if end:
                        n.kids, n.close, at = [Node("#other", raw=text[at:end.start()])], end[0], end.end()
                        continue
                stack.append(n)
                if len(stack) > DEEP:
                    raise ValueError("its pages are damaged")


def attribute(node, name):
    m = re.search(rf"""(?<![\w:.-]){name}\s*=\s*(?:"([^"]*)"|'([^']*)')""", node.open)
    return html.unescape(m[1] if m[1] is not None else m[2]) if m else ""


def inline(n):
    """Does it stand in a line of writing? An <a> or <span> around whole paragraphs does not."""
    return n.kids is None or n.name in ATOMS or n.name in INLINE and all(map(inline, n.kids))


def said(n):
    """The words of an element on one line."""
    if n.kids is None:
        return html.unescape(n.raw) if n.name == "#text" else ""
    return "" if n.name in SKIP | ATOMS else " " if n.name == "br" else "".join(map(said, n.kids))


def tidy(s):
    return re.sub(r"\s+", " ", s.replace("\xad", "").replace("\u200b", "")).strip()


def blocks(n):
    """A page from top to bottom as ("h", level, text), ("p", 0, text) and ("t", 0, rows)."""
    line = []

    def flush():
        text = tidy("".join(map(said, line)))
        line.clear()
        return [("p", 0, text)] if text else []
    for k in n.kids:
        if inline(k):
            line.append(k)
            continue
        yield from flush()
        if re.fullmatch("h[1-6]", k.name):
            text = tidy(said(k))
            if text:
                yield "h", int(k.name[1]), text
        elif k.name == "table":
            rows = [[tidy(said(c)) for c in r.kids if c.name in ("td", "th")] for r in k.walk() if r.name == "tr"]
            wide = max(map(len, rows), default=0)
            rows = [r + [""] * (wide - len(r)) for r in rows if any(r)]
            if len(rows) > 1 and wide > 1:
                yield "t", 0, rows
            else:
                yield from (("p", 0, c) for r in rows for c in r if c)
        elif k.name == "pre":
            text = "".join(html.unescape(x.raw) for x in k.walk() if x.name == "#text").strip()
            if text:
                yield "p", 0, text
        elif k.name not in RAW | {"head"}:
            yield from blocks(k)
    yield from flush()


def letters(raw):
    """(text, its coding) of a page: as its first line says, else UTF-8."""
    coding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "utf-8"
    m = re.match(rb"""<\?xml[^>]*encoding\s*=\s*["']([\w.-]+)""", raw)
    if m and coding == "utf-8":
        coding = m[1].decode("ascii", "replace")
    try:
        return raw.decode(coding), coding
    except (LookupError, UnicodeDecodeError):
        return raw.decode("utf-8", "replace"), "utf-8"


class Epub:
    """A book: its files, its pages in the order they are read, and where title and contents stand."""

    def __init__(self, path):
        name = os.path.basename(path)
        broken = f"{name} is not a readable EPUB file (damaged, or another kind of file with this name). Tell the user"
        try:
            with zipfile.ZipFile(path) as z:
                self.infos = z.infolist()
                if sum(i.file_size for i in self.infos) > MOST * 5 or sum(i.file_size for i in self.infos if re.search(r"(?i)\.(?:x?html?|xml|ncx|opf)$", i.filename)) > MOST:
                    raise ValueError(f"{name} unpacks to more than this skill reads")
                self.files = {i.filename: z.read(i) for i in self.infos}
            box = parse(letters(self.files["META-INF/container.xml"])[0], True)
            self.opf = next(unquote(attribute(n, "full-path")) for n in box.walk() if n.name == "rootfile")
            book = parse(letters(self.files[self.opf])[0], True)
        except (zipfile.BadZipFile, KeyError, StopIteration, RuntimeError, NotImplementedError, EOFError, OSError):
            raise ValueError(broken)
        at = lambda href: posixpath.normpath(posixpath.join(posixpath.dirname(self.opf), unquote(href.split("#")[0])))
        items = {attribute(n, "id"): n for n in book.walk() if n.name == "item"}
        kind = lambda n: attribute(n, "media-type").lower()
        pages = {i: at(attribute(n, "href")) for i, n in items.items() if kind(n) in ("application/xhtml+xml", "text/html", "text/x-oeb1-document")}
        self.nav = {p for i, p in pages.items() if "nav" in attribute(items[i], "properties").split()}
        spine = [pages[x] for x in (attribute(n, "idref") for n in book.walk() if n.name == "itemref") if x in pages]
        self.pages = [p for p in dict.fromkeys(spine + list(pages.values())) if p in self.files]
        self.read = [p for p in dict.fromkeys(spine) if p in self.files and p not in self.nav]
        self.ncx = [p for p in dict.fromkeys(at(attribute(n, "href")) for n in items.values() if kind(n) == "application/x-dtbncx+xml") if p in self.files]
        self.fixed = bool(re.search(r"rendition:layout[^<]*>\s*pre-paginated", letters(self.files[self.opf])[0]))
        self.pictures = sum(kind(n).startswith("image/") for n in items.values())
        locks = self.files.get("META-INF/encryption.xml")
        if locks and {unquote(attribute(n, "URI")) for n in parse(letters(locks)[0], True).walk() if n.name == "cipherreference"} & {*self.pages, self.opf}:
            raise ValueError(f"{name} is locked against copying (DRM), so its text can't be read, and this skill does not open such locks. Tell the user; a copy without DRM from the shop or the publisher can be read")
        if not self.pages:
            raise ValueError(broken)


def book(path):
    """(blocks of the whole book, warnings, how many pictures)."""
    e, out = Epub(path), []
    for p in e.read or e.pages:
        try:
            out += blocks(parse(letters(e.files[p])[0], True))
        except ValueError as x:
            raise ValueError(f"{os.path.basename(path)} can't be read: {x}. Tell the user")
    return out, [], e.pictures


# ---------------------------------------------------------------- subtitles

TIME = re.compile(r"\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})")
STYLED = re.compile(r"(</?(?:i|b|u|s|c|v|font|lang|ruby|rt)\b[^<>]*>|<(?:\d+:)?\d\d:\d\d\.\d{3}>|\{\\[^{}]*\})", re.I)


def seconds(s):
    out = 0.0
    for x in s.replace(",", ".").split(":"):
        out = out * 60 + float(x)
    return out


def cues(text):
    """The file as a list of its lines as they stand and, for every subtitle, (line of its time, [its lines])."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        out.append(lines[i])
        i += 1
        if TIME.match(out[-1]):
            j = i
            while j < len(lines) and lines[j].strip() and not TIME.match(lines[j]):
                j += 1
            if j < len(lines) and TIME.match(lines[j]) and j > i and lines[j - 1].strip().isdigit():  # no empty line between two: the last one is the number of the next
                j -= 1
            out[-1] = (out[-1], lines[i:j])
            i = j
    return out


def spoken(path, text):
    """Subtitles as ("p", time, text) for every minute."""
    out = {}
    for x in cues(text.replace("\r", "")):
        if isinstance(x, tuple):
            s = tidy(html.unescape(STYLED.sub("", " ".join(x[1]))))
            m = int(seconds(TIME.match(x[0])[1]) // 60)
            if s:
                out.setdefault(m, []).append(s)
    if not out:
        raise ValueError(f"{os.path.basename(path)} holds no subtitles that can be read. Tell the user")
    return [("p", f"นาทีที่ {m // 60}:{m % 60:02d}", "\n".join(s)) for m, s in out.items()]
