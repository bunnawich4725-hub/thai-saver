"""Writes small .ods, .xls (Excel 97) and .pptx files with the standard library, for the tests: no program that could is on every machine they run on.

A cell is text, a number, None, or (number, "0 \"กล่อง\"") for one with a number format. hidden: the numbers of hidden rows, from 0."""
import io, struct, zipfile
from html import escape


def pack(files):
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in files.items(): z.writestr(n, t)
    return f.getvalue()


def shown(x, code):
    return code.replace('"', "").replace("0", str(x), 1)


def ods(sheets, hidden=(), unseen=()):
    def cell(c):
        if c is None: return "<table:table-cell/>"
        x, code = c if isinstance(c, tuple) else (c, "0")
        return f'<table:table-cell office:value-type="string"><text:p>{escape(x)}</text:p></table:table-cell>' if isinstance(x, str) else f'<table:table-cell office:value-type="float" office:value="{x}"><text:p>{escape(shown(x, code))}</text:p></table:table-cell>'
    spaces = " ".join(f'xmlns:{n}="urn:oasis:names:tc:opendocument:xmlns:{n}:1.0"' for n in ("office", "table", "text", "style"))
    body = "".join(f'<table:table table:name="{escape(name)}"' + (' table:style-name="no"' if name in unseen else "") + ">" + "".join(
        "<table:table-row" + (' table:visibility="filter"' if i in hidden else "") + ">" + "".join(map(cell, r)) + '<table:table-cell table:number-columns-repeated="1000"/></table:table-row>' for i, r in enumerate(rows))
        + '<table:table-row table:number-rows-repeated="1048000"><table:table-cell table:number-columns-repeated="1024"/></table:table-row></table:table>' for name, rows in sheets)
    return pack({"mimetype": "application/vnd.oasis.opendocument.spreadsheet", "content.xml": f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {spaces}><office:automatic-styles><style:style style:name="no" style:family="table"><style:table-properties table:display="false"/></style:style></office:automatic-styles><office:body><office:spreadsheet>{body}</office:spreadsheet></office:body></office:document-content>'})


def xls(sheets, hidden=(), unseen=(), locked=False):
    rec = lambda kind, body=b"": struct.pack("<HH", kind, len(body)) + body
    wide = lambda s, n: struct.pack("<H" if n == 2 else "<B", len(s.encode("utf-16-le")) // 2) + b"\x01" + s.encode("utf-16-le")
    texts, codes, parts = [], ["General"], []
    place = lambda some, x: some.index(x) if x in some else some.append(x) or len(some) - 1
    for name, rows in sheets:
        b = rec(0x809, struct.pack("<HHHHII", 0x600, 0x10, 0, 0, 0, 0))
        for r in hidden: b += rec(0x208, struct.pack("<HHHHHHI", r, 0, 9, 255, 0, 0, 0x120))
        for r, row in enumerate(rows):
            for c, x in enumerate(row):
                x, style = (x[0], place(codes, x[1])) if isinstance(x, tuple) else (x, 0)
                if isinstance(x, str): b += rec(0xFD, struct.pack("<HHHI", r, c, style, place(texts, x)))
                elif isinstance(x, int) and abs(x) < 2 ** 28: b += rec(0x27E, struct.pack("<HHHi", r, c, style, x << 2 | 2))
                elif x is not None: b += rec(0x203, struct.pack("<HHHd", r, c, style, x))
        parts.append(b + rec(0x0A))
    table, chunks = struct.pack("<II", len(texts), len(texts)), []
    for s in texts:  # a text that does not fit goes on in the next record, with a byte in front that tells how wide its letters are
        raw = s.encode("utf-16-le"); head = struct.pack("<HB", len(raw) // 2, 1)
        if len(table) + len(head) + 2 > 8000: chunks.append(table); table = b""
        table += head
        while raw:
            n = (8000 - len(table)) // 2 * 2; table, raw = table + raw[:n], raw[n:]
            if raw: chunks.append(table); table = b"\x01"
    chunks.append(table)
    def book(at):
        b = rec(0x809, struct.pack("<HHHHII", 0x600, 5, 0, 0, 0, 0)) + (rec(0x2F, b"\x01\x00" + bytes(52)) if locked else b"")
        b += b"".join(rec(0x41E, struct.pack("<H", 164 + i) + wide(c, 2)) for i, c in enumerate(codes)) + b"".join(rec(0xE0, struct.pack("<HH", 0, 164 + i if i else 0) + bytes(16)) for i in range(len(codes)))
        b += b"".join(rec(0x85, struct.pack("<IBB", a, name in unseen, 0) + wide(name, 1)) for a, (name, _) in zip(at, sheets))
        return b + b"".join(rec(0x3C if i else 0xFC, c) for i, c in enumerate(chunks)) + rec(0x0A)
    at, size = [], len(book([0] * len(sheets)))
    for p in parts: at.append(size); size += len(p)
    data = book(at) + b"".join(parts)
    data = data.ljust(max(4096, -(-len(data) // 512) * 512), b"\0")
    n, end, free = len(data) // 512, 0xFFFFFFFE, 0xFFFFFFFF
    f = next(k for k in range(1, 109) if k * 128 >= n + 1 + k)  # sectors of the table of sectors
    fat = [*range(1, n), end, end] + [0xFFFFFFFD] * f
    entry = lambda name, kind, child, start, length: name.encode("utf-16-le").ljust(64, b"\0") + struct.pack("<HBBIII", 2 * len(name) + 2, kind, 1, free, free, child) + bytes(36) + struct.pack("<IQ", start, length)
    head = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(16) + struct.pack("<5H", 0x3E, 3, 0xFFFE, 9, 6) + bytes(6) + struct.pack("<9I", 0, f, n, 0, 4096, end, 0, end, 0) + struct.pack("<109I", *[n + 1 + i if i < f else free for i in range(109)])
    return head + data + (entry("Root Entry", 5, 1, end, 0) + entry("Workbook", 2, free, 0, len(data))).ljust(512, b"\0") + struct.pack(f"<{128 * f}I", *fat, *[free] * (128 * f - len(fat)))


def web(rows):
    return ("<html><head><meta charset='utf-8'><style>td{x:1}</style></head><body><table border=1>" + "".join("<tr>" + "".join(f"<td>{escape(str('' if c is None else c))}</td>" for c in r) + "</tr>" for r in rows) + "</table></body></html>").encode("utf-8")


def pptx(slides):
    """slides: [(title, [text or rows], notes)]"""
    spaces = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    rel = lambda some: '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="{i}" Type="http://x/{kind}" Target="{to}"/>' for i, kind, to in some) + "</Relationships>"
    words = lambda s: f'<a:bodyPr/>' + "".join(f"<a:p><a:r><a:t>{escape(l)}</a:t></a:r></a:p>" for l in s.split("\n"))
    shape = lambda role, s: f'<p:sp><p:nvSpPr><p:nvPr>{role and chr(60) + "p:ph type=" + chr(34) + role + chr(34) + "/>"}</p:nvPr></p:nvSpPr><p:txBody>{words(s)}</p:txBody></p:sp>'
    grid = lambda rows: "<p:graphicFrame><a:graphic><a:graphicData><a:tbl>" + "".join("<a:tr>" + "".join(f"<a:tc><a:txBody>{words(str(c))}</a:txBody></a:tc>" for c in r) + "</a:tr>" for r in rows) + "</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
    files = {"ppt/presentation.xml": f'<p:presentation {spaces}><p:sldIdLst>' + "".join(f'<p:sldId id="{256 + i}" r:id="r{i}"/>' for i in range(len(slides))) + "</p:sldIdLst></p:presentation>",
             "ppt/_rels/presentation.xml.rels": rel([(f"r{i}", "slide", f"slides/slide{i + 1}.xml") for i in range(len(slides))])}
    for i, (title, body, notes) in enumerate(slides, 1):
        files[f"ppt/slides/slide{i}.xml"] = f"<p:sld {spaces}><p:cSld><p:spTree>{shape('title', title)}{''.join(shape('', x) if isinstance(x, str) else grid(x) for x in body)}{shape('sldNum', str(i))}</p:spTree></p:cSld></p:sld>"
        if notes:
            files[f"ppt/slides/_rels/slide{i}.xml.rels"] = rel([("n", "notesSlide", f"../notesSlides/n{i}.xml")])
            files[f"ppt/notesSlides/n{i}.xml"] = f"<p:notes {spaces}><p:cSld><p:spTree>{shape('body', notes)}</p:spTree></p:cSld></p:notes>"
    return pack(files)
