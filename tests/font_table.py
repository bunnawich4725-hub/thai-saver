# -*- coding: utf-8 -*-
"""Makes scripts/font/sarabun.json: which shapes of the font Sarabun stand for Thai letters with their marks, and where. python3 tests/font_table.py thai-saver

Only for whoever changes the font; it needs uharfbuzz (Apache-2.0) and fonttools (MIT). The skill itself reads the finished table, so it needs neither.
A Thai letter with its marks looks the same whatever stands beside it, so a table of all of them is enough."""
import itertools, json, os, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
F = os.path.join(sys.argv[1], "scripts", "font")
BASES = [chr(c) for c in range(0xE01, 0xE2F)]
MIDDLE, TOP = ["", *"ัิีึืฺุู็ํ"], ["", *"่้๊๋์๎"]


def shaper(path):
    face = hb.Face(hb.Blob.from_file_path(path))
    font = hb.Font(face)

    def shape(text, features=None):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        hb.shape(font, b, features or {})
        return [(i.codepoint, p.x_offset, p.y_offset, p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]
    return shape


def table(path):
    """{"chars", "glyphs", "widths"} for single letters, and "thai": [[bases, {marks: [[glyph, x after the letter before it ends, y, width], ...]}], ...]"""
    shape, tt = shaper(path), TTFont(path)
    cmap, hmtx, order = tt.getBestCmap(), tt["hmtx"], tt.getReverseGlyphMap()
    chars = [c for c in sorted(cmap) if c < 0x10000]
    out = {"chars": "".join(map(chr, chars)), "glyphs": [order[cmap[c]] for c in chars], "widths": [hmtx[cmap[c]][0] for c in chars]}
    kinds = {}
    for b in BASES:
        own = shape(b)[0]
        does = {}
        for m, t, am in itertools.product(MIDDLE, TOP, ["", "ำ"]):
            if not m + t + am or am and m:
                continue
            got = shape(b + m + t + am)
            row, pen = [], 0
            for k, (g, x, y, w) in enumerate(got):
                row.append([0 if k == 0 and g == own[0] else g, pen + x - (own[3] if k else 0), y, 0 if k == 0 and w == own[3] else w])
                pen += w
            does[m + t + am] = row
        kinds.setdefault(json.dumps(does, ensure_ascii=False, separators=(",", ":")), []).append(b)
    out["thai"] = [["".join(bs), json.loads(k)] for k, bs in kinds.items()]
    h = tt["hhea"]
    out["box"] = [tt["head"].xMin, tt["head"].yMin, tt["head"].xMax, tt["head"].yMax, h.ascent, h.descent, tt["OS/2"].sCapHeight]
    return out


if __name__ == "__main__":
    made = {k: table(os.path.join(F, f"Sarabun-{k}.ttf")) for k in ("Regular", "Bold")}
    with open(os.path.join(F, "sarabun.json"), "w", encoding="utf-8") as f:
        json.dump(made, f, ensure_ascii=False, separators=(",", ":"))
    print({k: (len(v["chars"]), len(v["thai"])) for k, v in made.items()}, os.path.getsize(f.name))
