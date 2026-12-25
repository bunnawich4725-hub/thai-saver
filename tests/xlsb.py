"""Writes small .xlsb files for the checks, with the standard library only. write(path, [(name, rows, options)]).
A cell: text, number, True/False, date, None, ("f", value) for a formula with its saved result, ("e", code) for an error."""
import datetime, struct, zipfile

def rec(k, b=b""):
    out = bytes([k]) if k < 128 else bytes([k & 127 | 128, k >> 7])
    n = len(b)
    while True:
        out += bytes([n & 127 | (128 if n > 127 else 0)])
        n >>= 7
        if not n:
            return out + b
W = lambda s: struct.pack("<I", len(s.encode("utf-16-le")) // 2) + s.encode("utf-16-le")
U = lambda *n: struct.pack("<%dI" % len(n), *n)

def write(path, sheets, d1904=False):
    names, strings = [], {}
    def cell(c, v):
        head = lambda s=0: U(c, s)
        if isinstance(v, tuple) and v[0] == "e":
            return rec(3, head() + bytes([v[1]]))
        if isinstance(v, tuple):
            x = v[1]
            tail = struct.pack("<H", 0) + U(3) + b"\x1e\x01\x00" + U(0)  # the formula =1
            return rec(8, head() + W(x) + tail) if isinstance(x, str) else rec(9, head() + struct.pack("<d", x) + tail)
        if v is None:
            return b""
        if isinstance(v, bool):
            return rec(4, head() + bytes([v]))
        if isinstance(v, datetime.date):
            return rec(5, head(1) + struct.pack("<d", (v - datetime.date(1904, 1, 1) if d1904 else v - datetime.date(1899, 12, 30)).days))
        if isinstance(v, int) and abs(v) < 1 << 28:
            return rec(2, head() + struct.pack("<i", v << 2 | 2))
        if isinstance(v, (int, float)):
            return rec(5, head() + struct.pack("<d", v))
        return rec(7, head() + U(strings.setdefault(v, len(strings))))
    body = []
    for name, rows, *opt in sheets:
        o = opt[0] if opt else {}
        width = max(map(len, rows), default=1)
        b = rec(129) + rec(148, U(0, max(len(rows) - 1, 0), 0, width - 1)) + rec(145)
        for r, row in enumerate(rows):
            b += rec(0, U(r, 0) + struct.pack("<H", 300) + b"\0\0\0" + U(1, 0, max(len(row) - 1, 0))) + b"".join(cell(c, v) for c, v in enumerate(row))
        b += rec(146)
        if o.get("merge"):
            b += rec(177, U(len(o["merge"]))) + b"".join(rec(176, U(*m)) for m in o["merge"]) + rec(178)
        body.append(b + rec(130))
    n = len(sheets)
    book = rec(131) + rec(153, U(1 if d1904 else 0, 0) + W("")) + rec(143) + b"".join(
        rec(156, U(1 if (s[2:] or ({},))[0].get("hidden") else 0, i + 1) + W(f"rId{i + 1}") + W(s[0])) for i, s in enumerate(sheets)) + rec(144) + rec(132)
    xf = lambda parent, fmt: rec(47, struct.pack("<8H", parent, fmt, 0, 0, 0, 0, 0x1008, 0))
    font = rec(43, struct.pack("<HHHHBBBB", 220, 0, 400, 0, 0, 2, 0, 0) + bytes([7, 1, 0, 0, 0, 0, 0, 255]) + b"\2" + W("Calibri"))
    line = b"\0" + b"\0" + bytes(8)
    style = (rec(278) + rec(615, U(1)) + rec(44, struct.pack("<H", 170) + W("dd/mm/yyyy")) + rec(616) + rec(611, U(1)) + font + rec(612)
             + rec(603, U(1)) + rec(45, U(0) + bytes([3, 65, 0, 0, 0, 0, 0, 255]) * 2 + U(0) + bytes(40) + U(0)) + rec(604)
             + rec(613, U(1)) + rec(46, b"\0" + (b"\0\0" + bytes(8)) * 5) + rec(614)
             + rec(626, U(1)) + xf(0xFFFF, 0) + rec(627) + rec(617, U(2)) + xf(0, 0) + xf(0, 170) + rec(618) + rec(279))
    sst = rec(159, U(len(strings), len(strings))) + b"".join(rec(19, b"\0" + W(s)) for s in strings) + rec(160)
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    rel = lambda items: '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="{i}" Type="{R}{t}" Target="{p}"/>' for i, t, p in items) + "</Relationships>"
    M = "application/vnd.ms-excel."
    types = [("/xl/workbook.bin", M + "sheet.binary.macroEnabled.main"), ("/xl/styles.bin", M + "styles"), ("/xl/sharedStrings.bin", M + "sharedStrings")] + [(f"/xl/worksheets/sheet{i + 1}.bin", M + "worksheet") for i in range(n)]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' + "".join(f'<Override PartName="{p}" ContentType="{t}"/>' for p, t in types) + "</Types>")
        z.writestr("_rels/.rels", rel([("rId1", "officeDocument", "xl/workbook.bin")]))
        z.writestr("xl/_rels/workbook.bin.rels", rel([(f"rId{i + 1}", "worksheet", f"worksheets/sheet{i + 1}.bin") for i in range(n)] + [(f"rId{n + 1}", "styles", "styles.bin"), (f"rId{n + 2}", "sharedStrings", "sharedStrings.bin")]))
        z.writestr("xl/workbook.bin", book)
        z.writestr("xl/styles.bin", style)
        z.writestr("xl/sharedStrings.bin", sst)
        for i, b in enumerate(body):
            z.writestr(f"xl/worksheets/sheet{i + 1}.bin", b)
