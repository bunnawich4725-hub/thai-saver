#!/usr/bin/env python3
"""The mark of ไทยเซฟเวอร์, an open book of crystal: number 04 of the pictures the owner chose from, drawn again as shapes. draw.py OUT: mark.svg, and mark-small.svg with fewer facets and heavier lines for small sizes."""
import os, sys
AXIS = 738
flip = lambda pts: [(2 * AXIS - x, y) for x, y in pts]
d = lambda pts: "M" + "L".join(f"{x - 90:g} {y - 60:g}" for x, y in pts) + "z"


def mark(small=False):
    line, w = "#0f6650", 44 if small else 27
    grads, body = [], []

    def fill(name, a, b, at=(0, 0, 1, 1)):
        grads.append(f'<linearGradient id="{name}" x1="{at[0]}" y1="{at[1]}" x2="{at[2]}" y2="{at[3]}"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')
        return f"url(#{name})"

    def shape(pts, paint, edge=0, more=""):
        body.append(f'<path d="{d(pts)}" fill="{paint}"' + (f' stroke="{line}" stroke-width="{edge}" stroke-linejoin="miter"' if edge else "") + more + "/>")
    hull = [(140, 330), (738, 530), (738, 1230), (140, 1016)]
    shape(hull[:2] + flip(hull[:1]) + flip(hull[3:]) + hull[2:], line, w)
    for side, turn in (("l", lambda p: p), ("r", flip)):
        at = (lambda a, b, c, e: (a, b, c, e)) if side == "l" else (lambda a, b, c, e: (1 - a, b, 1 - c, e))
        right = side == "r"
        # the cover behind, its lower lip, the page that stands up, the page in front
        shape(turn([(140 + w / 2, 330 + w * .7), (738, 530), (738, 1230 - w / 2), (140 + w / 2, 1016 - w * .35)]), fill(side + "c", "#a5dd84", "#1f8a6b", at(.1, 0, .25, .7)))
        shape(turn([(160, 1008), (250, 950), (738, 1216), (738, 1216)]), fill(side + "k", "#35a083", "#0f6650", at(0, 0, 1, .6)))
        if not small:
            shape(turn([(388, 143), (738, 478), (738, 800), (388, 620)]), fill(side + "b", "#bfe6bd", "#eef8ee", at(0, 0, .8, .7)), w)
        a, b, c, e, x = (254, 233), (738, 484), (738, 1212), (254, 940), (488, 738)
        shape(turn([a, b, c, e]), line, w)
        for n, pts, p, q, v in (("t", [a, b, x], "#d8f0e0" if not right else "#e3f6dc", "#f0faea" if not right else "#c9f0a8", (0, 0, 1, .6)), ("o", [a, x, e], "#d9eee5" if not right else "#cfeccb", "#6fbf9f" if not right else "#6cc98a", (0, .1, 1, .6)),
                                ("u", [e, x, c], "#3fa585", "#a5d2bf", (.3, 0, .7, 1)), ("i", [b, c, x], "#d4f5bb" if not right else "#a6e08a", "#7fcb9c" if not right else "#6fcb92", (1, 0, .3, .9))):
            shape(turn(pts), fill(side + n, p, q, at(*v)))
        if not small:  # the rim of the crystal
            inner = [(335, 393), (738, 500), (738, 1160), (335, 842)]
            body.append(f'<path fill-rule="evenodd" fill="#fff" fill-opacity=".34" d="{d(turn([a, b, c, e]))}{d(turn(inner))}"/>')
        for p, q in ((a, c), (e, b)):
            (x1, y1), (x2, y2) = turn([p, q])
            body.append(f'<path d="M{x1 - 90} {y1 - 60}L{x2 - 90} {y2 - 60}" stroke="#f3fcf2" stroke-width="{16 if small else 9}" stroke-opacity=".92"/>')
        shape(turn([a, b, c, e]), "none", w)
    body.append(f'<path d="M{AXIS - 90} 424V1152" stroke="{line}" stroke-width="{w + 4}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1296 1210"><defs>{"".join(grads)}</defs>{"".join(body)}</svg>'


if __name__ == "__main__":
    for name, small in (("mark.svg", False), ("mark-small.svg", True)):
        with open(os.path.join(sys.argv[1], name), "w") as f:
            f.write(mark(small))
