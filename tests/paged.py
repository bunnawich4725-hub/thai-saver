# -*- coding: utf-8 -*-
"""A translated PDF that keeps its pages. python3 tests/paged.py thai-saver. A stand-in AI, no account, and every file is made here."""
import os, re, sys, tempfile, zlib
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
TMP = tempfile.mkdtemp(); os.chdir(TMP); os.environ["THAI_SAVER_CACHE"] = os.path.join(TMP, "cache")
import ask, job, pdf, paged, typeset
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:900])


WORDS = "การอ่านหนังสือทุกวันช่วยให้เข้าใจภาษาและเรื่องราวใหม่ได้ดี"


def turn(s): return "".join(x if re.fullmatch(r"</?[a-z]{1,2}/?>", x) else re.sub("[A-Za-z]{2,}", lambda m: "น้ำ" if m[0] == "water" else "ที่นี่" if m[0] == "here" else "เข้าใจ"[:max(2, len(m[0]))] if len(m[0]) < 6 else "หนังสือ", x) for x in re.split(r"(</?[a-z]{1,2}/?>)", s))


class AI:
    model, pace = "stand-in", type("P", (), {"most": 0})
    def __init__(self, turn=turn): self.turn, self.sent = turn, []
    def piece(self, change): return 3000

    def call(self, system, prompt, timeout, **how):
        if system.startswith("Check"): return "0", 0, 0, 1
        self.sent.append(prompt)
        return "\n".join(re.sub(r"^(\d+\|)(.*)", lambda m: m[1] + self.turn(m[2]), l) for l in prompt.split("LINES\n", 1)[1].split("\n\nAfter the last")[0].split("\n")) + "\nNAMES", 10, 0, 5


def run(name, ai=None, task="แปลทั้งไฟล์เป็นไทย"):
    job.API = ai = ai or AI()
    try: out = "\n".join(job.job(name, ask.load(name), task, ask_big=False))
    finally: job.API = None
    made = re.search(r"saved: (\S+)", out)
    return out, made and made[1], [l.split("|", 1)[1] for p in ai.sent for l in p.split("LINES\n", 1)[1].split("\n") if re.match(r"\d+\|", l)]


# Helvetica, as wide as every reader knows it
W = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]


def wide(s, size): return sum(W[ord(c) - 32] for c in s) * size / 1000


def make(name, *pages, more=None, page="", form=""):
    """A PDF with these drawings. Fonts: F1 plain, F2 bold, F3 italic, F4 of formulas, F5 of code."""
    fonts = {"F1": "Helvetica", "F2": "Helvetica-Bold", "F3": "Helvetica-Oblique", "F4": "ABCDEF+CMMI10", "F5": "CourierNew", "F6": "CMSY10", "F7": "NAMELS+Cambria", "F8": "ABCDEF+CMSY7"}
    obj = {1: "<</Type/Catalog/Pages 2 0 R>>", 2: f"<</Type/Pages/Count {len(pages)}/Kids[{' '.join(f'{20 + 2 * i} 0 R' for i in range(len(pages)))}]>>"}
    for i, b in enumerate(fonts.values()): obj[3 + i] = f"<</Type/Font/Subtype/TrueType/BaseFont/{b}/Encoding/WinAnsiEncoding/FirstChar 32/LastChar 126/Widths[{' '.join(map(str, W))}]>>"
    obj[11] = obj.pop(10).replace("/WinAnsiEncoding/", "<</Type/Encoding/Differences[42/asteriskmath/oddsign]>>/")
    obj[9] = obj[9].replace("/WinAnsiEncoding/", "<</Type/Encoding/Differences[32" + "".join(f"/g{n}" for n in range(300, 395)) + "]>>/")  # shapes with numbers for names: no one can say which letters they are
    f = "/Font<<" + "".join(f"/{k} {3 + i + (i == 7)} 0 R" for i, k in enumerate(fonts)) + ">>"
    if form: obj[9 + 1] = (f"/Type/XObject/Subtype/Form/BBox[0 0 612 792]/Resources<<{f}>>", form)
    for i, p in enumerate(pages):
        obj[20 + 2 * i] = f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents {21 + 2 * i} 0 R/Resources<<{f}{'/XObject<</X 10 0 R>>' if form else ''}>>{page}>>"
        obj[21 + 2 * i] = ("", p)
    out, at = b"%PDF-1.5\n", {}
    for n, o in obj.items():
        at[n] = len(out)
        if isinstance(o, tuple):
            z = zlib.compress(o[1].encode("latin-1")); o = f"<<{o[0]}/Filter/FlateDecode/Length {len(z)}>>\nstream\n".encode() + z + b"\nendstream"
        else: o = o.encode("latin-1")
        out += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    x = len(out); top = max(obj) + 1
    out += b"xref\n0 %d\n" % top + b"".join(b"%010d 00000 %c \n" % (at.get(n, 0), b"n" if n in at else b"f") for n in range(top)) + b"trailer\n<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (top, x)
    with open(name, "wb") as h: h.write(out)
    return name


def esc(s): return re.sub(r"([\\()])", r"\\\1", s)


def text(x, y, s, font="F1", size=10): return f"BT /{font} {size} Tf {x} {y} Td ({esc(s)}) Tj ET\n"


def para(x, y, s, size=10, to=400, lead=12, font="F1"):
    """Words set into lines no longer than `to`."""
    rows = [""]
    for w in s.split():
        if rows[-1] and wide(rows[-1] + " " + w, size) > to: rows.append("")
        rows[-1] += (" " if rows[-1] else "") + w
    return "".join(text(x, y - k * lead, r, font, size) for k, r in enumerate(rows))


def sheets(path):
    with open(path, "rb") as h: f = pdf.File(h.read())
    return f, [pdf.Page(f, *p, keep=True) for p in f.pages()]


def words(page): return " ".join(b.text for r in pdf.bits_of([l for l in page.letters if l.text.strip()]) for b in r)


def places(page, want): return [(round(l.x, 1), round(l.y, 1)) for l in page.letters if l.text == want]


LONG = "The children walked along the river every morning before school began and they talked about the old boats which their grandfather had built long ago for the people of the village"
A = text(72, 720, "The Old River", "F2", 18) + "0.9 0.2 0.2 rg 72 600 200 40 re f 0 g\n" + para(72, 690, LONG + ". They carried water from here.") + text(300, 40, "7")
make("a.pdf", A)
out, made, sent = run("a.pdf")
t("a PDF comes back as a PDF", made and made.endswith("a-แปล.pdf") and "INCOMPLETE" not in out, out)
f, (p,) = sheets(made or "a.pdf")
t("the file is sound: its list of objects is right", not f.scanned)
t("a paragraph is one line for the AI", any(l.startswith("The children") and l.endswith("from here.") for l in sent), sent)
t("the old words are gone from the page, not covered", not re.search("[A-Za-z]{3}", words(p)), words(p))
t("the translation stands there and can be read and searched", "น้ำ" in words(p) and "ที่นี่" in words(p), words(p))
t("pictures, colours and lines stay as they were", b"0.9 0.2 0.2 rg 72 600 200 40 re f" in p.streams[None][0])
t("what is not translated stays at its place", places(p, "7") == [(300, 40)], places(p, "7"))
title = [l for l in p.letters if l.y > 710]
t("a heading stays large, bold and at its place", title and all(l.bold for l in title) and abs(title[0].size - 18) < 2 and abs(title[0].x - 72) < 0.5 and abs(title[0].y - 720) < 1, [(l.text, l.x, l.y, l.size) for l in title[:3]])
t("nothing runs out of the column or over the next thing", max(l.end for l in p.letters) < 475 and min(l.y for l in p.letters if l.y > 50) > 642, (max(l.end for l in p.letters), min(l.y for l in p.letters if l.y > 50)))
t("no line begins with a mark of the letter before it or in the middle of a word", all(r[0].text[:1] not in "ะาำๆฯัิีึืุู็่้๊๋์" for r in pdf.bits_of(p.letters)))
t("the whole translation as text is beside it", os.path.exists("a-แปล.md") and "น้ำ" in open("a-แปล.md", encoding="utf-8").read() and "a-แปล.md" in out, out)
t("the original is unchanged", "children" in words(sheets("a.pdf")[1][0]))

# a formula and a small raised figure inside a paragraph go along as they are
rows = ["The speed of every boat is measured as", "and the second row goes on until the end of it."]
x = 72 + wide(rows[0] + " ", 10)
F = text(72, 700, rows[0]) + text(x, 700, "v", "F4") + text(x + 5, 698.5, "max", "F4", 7) + text(x + 24, 700, "for all") + text(x + 24 + wide("for all", 10), 703.6, "3", "F1", 7) + text(x + 56, 700, "of them on this long day") + text(72, 688, rows[1]) + text(72, 600, "a+b", "F4") + text(72, 500, "The boats came home")
make("f.pdf", F)
out, made, sent = run("f.pdf"); _, (p,) = sheets(made or "f.pdf")
t("a formula is one mark in the line", any(re.search(r"measured as <a/> for all<b/> of them on", l) for l in sent), sent)
t("its letters are drawn again in their own font", [l.text for l in p.letters if l.drawn and "CMMI" in l.drawn[0].font.name and l.y > 650] == list("vmax"), words(p))
v = [l for l in p.letters if l.text == "v"]; m = [l for l in p.letters if l.text == "m"]
t("and stand to each other as before", v and m and abs((m[0].x - v[0].x) / v[0].size - 0.5) < 0.02 and 0.1 < (v[0].y - m[0].y) / v[0].size < 0.2, v and m and (m[0].x - v[0].x, v[0].y - m[0].y))
t("a formula on its own line is not touched", [q for q in places(p, "b") if 590 < q[1] < 650] == [q for q in places(sheets("f.pdf")[1][0], "b") if 590 < q[1] < 650] != [])
out, made, sent = run("f.pdf", AI(lambda s: re.sub(r"<[a-z]/>", "", turn(s))))
_, (p,) = sheets(made or "f.pdf")
t("a paragraph whose formula the AI lost stays in the original, and that is told", "measured" in words(p) and re.search(r"CHECK: .*page 1", out), (words(p), out))

# what has no room stays and is told
N = text(72, 700, "Cat on top") + "".join(text(72 + wide("Cat on top ", 10), 700, "X1") + text(72, 700 - 11 * k, "9" * 9, size=14) for k in range(1, 3)) + text(72, 500, "The boats came home")
make("n.pdf", N)
out, made, sent = run("n.pdf", AI(lambda s: turn(s) if "home" in s else "หนังสือเล่มใหญ่ที่ยาวมากจนไม่มีที่ว่างพอให้วางลงไปในหน้านี้ได้เลยแม้แต่น้อย"))
_, (p,) = sheets(made or "n.pdf")
t("a translation without room leaves the original", "Cat on top" in words(p), words(p))
t("and says on which page, with the text in the other file", re.search(r"CHECK: .*page 1", out) and "หนังสือเล่มใหญ่" in open(made[:-4] + ".md", encoding="utf-8").read(), out)

# two columns, and a paragraph that goes on in the second
s1 = (LONG + " " + LONG).split()
def col(x, y, ws, n): return para(x, y, " ".join(ws), 9, 210, 11)
half = LONG + " and the whole family came down in the evening to look at the boats"
B = para(72, 700, LONG + ".", 9, 210, 11) + para(72, 600, LONG + ".", 9, 210, 11) + para(72, 500, half, 9, 210, 11) + para(330, 700, "which were painted in many colours by the young men. " + LONG + ".", 9, 210, 11) + para(330, 590, LONG + ".", 9, 210, 11)
make("two.pdf", B)
out, made, sent = run("two.pdf"); _, (p,) = sheets(made or "two.pdf")
t("a sentence that goes on in the next column is one line for the AI", any("look at the boats which were painted" in l for l in sent), sent)
t("and its translation fills both places", any(l.x < 280 and 440 < l.y < 505 for l in p.letters) and any(l.x > 325 and abs(l.y - 700) < 2 for l in p.letters) and not re.search("[a-z]{3}", words(p)), words(p))
t("no column runs into the other", not any(285 < (l.x + l.end) / 2 < 329 for l in p.letters), [(l.text, l.x) for l in p.letters if 285 < l.x < 329])

# tables
grid = "0.5 w " + "".join(f"72 {y} m 372 {y} l S " for y in (700, 680, 660, 640)) + "".join(f"{x} 640 m {x} 700 l S " for x in (72, 222, 372)) + "\n"
T = grid + "".join(text(76, 686 - 20 * k, a) + text(300, 686 - 20 * k, b) for k, (a, b) in enumerate([("Name of fish", "Weight"), ("River carp", "1,250.50"), ("Lake eel", "88")]))
T += text(72, 500, "The boats came home")
make("t.pdf", T)
out, made, sent = run("t.pdf"); _, (p,) = sheets(made or "t.pdf")
t("a row of a table is one line", "Name of fish|Weight" in sent and "River carp|1,250.50" in sent, sent)
t("every cell stays in its place, figures untouched", places(p, "8") == places(sheets("t.pdf")[1][0], "8") and not re.search("[A-Za-z]{3}", words(p)) and sum(l.x < 222 for l in p.letters) and not any(l.x < 222 < l.end for l in p.letters), words(p))
out, made, sent = run("t.pdf", AI(lambda s: turn(s).replace("|", " ")))
_, (p,) = sheets(made or "t.pdf")
t("a row whose cells the AI mixed up stays in the original, and that is told", "River carp" in words(p) and "CHECK" in out, out)

# a whole row in one command, with words that stay
make("one.pdf", text(72, 700, "1,250   ") + "BT /F1 10 Tf 72 680 Td [(44)-5000(Boats on the lake)] TJ ET\n")
out, made, sent = run("one.pdf"); _, (p,) = sheets(made or "one.pdf")
t("figures drawn in the same command as the words stay where they were", places(p, "4") == places(sheets("one.pdf")[1][0], "4") and "Boats" not in words(p), (places(p, "4"), words(p)))

# the command that draws words also moves the place of writing and sets spaces
Q = "BT /F1 10 Tf 12 TL 1 0 0 1 72 700 Tm (Boats on the lake) Tj [-5000(77)] TJ 3 0.5 (Men with nets here) \" 40 TL (88) ' 2 Tr (99) ' 0 Tr ET\n"
make("q.pdf", Q)
out, made, sent = run("q.pdf"); _, (p,) = sheets(made or "q.pdf"); _, (o,) = sheets("q.pdf")
t("what comes after the words that were taken out keeps its place", all(places(p, d) == places(o, d) for d in "789") and "Boats" not in words(p), (places(p, "7"), places(o, "7"), words(p)))

# page turned, page inside a form, text across
make("r.pdf", A, page="/Rotate 90")
out, made, _ = run("r.pdf"); _, (p,) = sheets(made or "r.pdf")
t("a page shown turned is translated too", made and "น้ำ" in words(p) and "children" not in words(p), words(p))
make("x.pdf", "q 1 0 0 1 0 0 cm /X Do Q", form=A)
out, made, _ = run("x.pdf"); _, (p,) = sheets(made or "x.pdf")
t("a page that is drawn as one form is translated", made and "น้ำ" in words(p) and "children" not in words(p), words(p))
make("x2.pdf", A + "/X Do", A + "/X Do", form=text(72, 400, "Company letter paper"))
out, made, _ = run("x2.pdf"); _, ps = sheets(made or "x2.pdf")
t("words in a drawing that several pages share stay, and that is told", "Company" in words(ps[0]) and "CHECK" in out and "children" not in words(ps[1]), out)
make("un.pdf", "Q q q 1 0 0 1 10 0 cm " + A)
out, made, _ = run("un.pdf"); _, (p,) = sheets(made or "un.pdf"); _, (o,) = sheets("un.pdf")
t("a page that leaves states open does not move the translation", min(l.x for l in p.letters) == min(l.x for l in o.letters), min(l.x for l in p.letters))

make("b.pdf", text(72, 700, "Look at") + text(72 + wide("Look at ", 10), 700, "the red boat", "F2") + text(72 + wide("Look at the red boat  ", 10), 700, "on the water") + "0 0 1 rg " + text(72, 660, "Blue words stay blue") + "q 1 1 1 rg " + text(72, 640, "White words stay white") + "Q " + f"72 658.5 {wide('Blue words stay blue', 10)} 0.5 re f\n")
out, made, sent = run("b.pdf"); _, (p,) = sheets(made or "b.pdf")
t("bold words inside a line stay bold", any("<a>the red boat</a>" in l for l in sent) and len({l.bold for l in p.letters if l.y > 690}) == 2, sent)
t("colours stay", {l.drawn[0].ink for l in p.letters if 655 < l.y < 665} == {b"0.0000 0.0000 1.0000 rg"} and {l.drawn[0].ink for l in p.letters if l.y < 645} == {b"1.0000 1.0000 1.0000 rg"}, [l.drawn[0].ink for l in p.letters if l.y < 665][:3])
t("the line under words that are gone is gone", b"0.5 re f" not in p.streams[None][0], p.streams[None][0][:600])

out, made, _ = run("a.pdf", task="แปลทั้งไฟล์เป็นไทย สองภาษา"); _, ps = sheets(made or "a.pdf")
t("two languages: each page and then its translation", len(ps) == 2 and "children" in words(ps[0]) and "น้ำ" in words(ps[1]), len(ps))
out, made, _ = run("a.pdf", AI(lambda s: re.sub("[A-Za-z]+", "水", s)), task="แปลทั้งไฟล์เป็นจีน")
t("a language that the font cannot write gives text, as before", made and made.endswith(".md"), out)
real, typeset.FONTS = typeset.FONTS, os.path.join(TMP, "none"); typeset.face.cache_clear()
out, made, _ = run("a.pdf")
t("without the font the translation comes as text, as before", made and made.endswith(".md"), out)
typeset.FONTS = real; typeset.face.cache_clear()
class Half(AI):
    def call(self, system, prompt, timeout, **how): return re.sub(r"(?m)^1\|.*$", "", super().call(system, prompt, timeout)[0]), 10, 0, 5
make("h.pdf", A); out, made, _ = run("h.pdf", Half()); _, (p,) = sheets(made or "a.pdf")
t("a line the AI left out stays in the original and is told first", "The Old River" in words(p) and out.startswith("INCOMPLETE"), out[:300])
real = paged.Paged.built
def broken(self): raise KeyError("x")
paged.Paged.built = broken; make("k.pdf", A); out, made, _ = run("k.pdf"); paged.Paged.built = real
t("a page that can't be changed still gives the whole translation as text, and that is told", made == "k-แปล.md" and "น้ำ" in open(made, encoding="utf-8").read() and "CHECK" in out, out)
real = typeset.Ink.line
def aside(self, x, y, row, size, turned): real(self, x, y, row, size, turned); self.out.append(b"0 0 9 9 re f")
typeset.Ink.line = aside; out, made, _ = run("a.pdf"); typeset.Ink.line = real
t("only what was there before is compared after the change", made.endswith(".pdf"), out)
real = paged.number
paged.number = lambda x: real(x + 300) if x < -1000 else real(x)
make("m.pdf", "BT /F1 10 Tf 72 700 Td (Boats on the lake) Tj [-9000(77)] TJ ET\n" + text(72, 600, "Another line with words")); out, made, _ = run("m.pdf"); paged.number = real
t("when something else on the page would move, the old words stay and that is told", made.endswith(".md") or "Boats" in words(sheets(made)[1][0]) and "changed safely" in out, out)

# lines stretched to both edges, a raised figure as high as a line of the next column, a root with its bar
def stretched(x, y, ws, to, size=10):
    gap = (to - sum(wide(w, size) for w in ws)) / (len(ws) - 1); out = ""
    for w in ws: out += text(round(x, 2), y, w, size=size); x += wide(w, size) + gap
    return out
make("s.pdf", stretched(72, 700, "All the men who were in the boats went home and slept".split(), 260) + stretched(72, 688, "because every child knew that these nets".split(), 260) + stretched(72, 676, "were the best in all of the land and the sea near it".split(), 260) + text(72, 664, "for a long time."))
out, made, sent = run("s.pdf")
t("a line with wide spaces is one line", any("slept because every child knew that these nets were the best" in l for l in sent), sent)
x = 72 + wide("Divide each of them by ", 10)
make("w.pdf", text(72, 700, "Divide each of them by") + text(x, 707, "V", "F6") + f"{x + 6.7} 708 6 0.4 re f\n" + text(x + 7, 700, "d", "F4") + text(x + 18, 700, "and go on with the other boats"))
out, made, sent = run("w.pdf"); _, (p,) = sheets(made or "w.pdf")
d = [l for l in p.letters if l.text == "d" and l.drawn[0].font.name.endswith("CMMI10")]; bar = [q for q in p.shapes if 0.2 < q[3] - q[1] < 0.6]
t("a bar that belongs to a formula goes along with it", len(bar) == 1 and d and abs(bar[0][0] - d[0].x) < 1 and abs(d[0].x - x - 7) > 1, (bar, d and d[0].x, sent))

# a font that does not say which letters its shapes are
make("n.pdf", "BT /F2 11 Tf 72 700 Td (Overview of the water) Tj /F7 11 Tf 0 -14 Td (These are words that nobody can read) Tj 0 -14 Td (and here are more of them) Tj ET\n" + text(72, 640, LONG[:88]) + text(72, 600, LONG[:60]))
out, made, sent = run("n.pdf"); _, (p,) = sheets(made or "n.pdf"); _, (q,) = sheets("n.pdf")
here = lambda p: [(round(l.x), round(l.y)) for l in p.letters if l.drawn and l.drawn[0].font.name.endswith("Cambria")]
t("letters that can't be read stay on the page", len(here(q)) > 40 and here(p) == here(q), (len(here(p)), len(here(q))))
t("and that is told", "could not be read" in out, out)
make("o.pdf", "BT /F7 11 Tf 72 700 Td (These are words that nobody can read) Tj ET")
try: said = str(pdf.pages("o.pdf")[0].unread)
except ValueError as e: said = str(e)
t("letters without a name are counted as not read", said == "36", said)

# a column of prose with a narrow table beside it, whose lines stand at other heights
W2 = (LONG + ". ") * 5
side = "".join(text(400, 702 - 31 * k, a, size=9) + text(470, 702 - 31 * k, b, size=9) + f"395 {694 - 31 * k} 160 0.5 re f\n" for k, (a, b) in enumerate([("Maker", "Two old men"), ("Boats", "Nine of them"), ("River", "The long one"), ("First built", "July"), ("Colour", "Dark blue")]))
make("q.pdf", para(72, 700, W2, to=300) + side); out, made, sent = run("q.pdf"); sent = list(dict.fromkeys(sent)); _, (p,) = sheets(made or "q.pdf")
t("a column of prose is not mixed with what stands beside it", sent[0].count("The children") == 5 and not any("Maker" in l and "river" in l for l in sent), sent)
t("and its translation stays in its own column", p.letters and not [l for l in p.letters if l.x < 372 < l.end or l.size > 9.3 and l.x > 375], out)
# cells above each other with a line between them are not one paragraph
make("r.pdf", text(72, 700, "Two old men made it") + "66 695.5 200 0.5 re f\n" + text(72, 687, "Nine of them are blue") + "66 682.5 200 0.5 re f\n" + text(72, 674, "Dark as the night"))
r = set(run("r.pdf")[2])
t("a line drawn between two lines parts them", len(r) == 3, r)
# stretched lines one after another, spaces as in a table
make("u.pdf", stretched(72, 700, "All the men who were in the boats went home and slept".split(), 260) + stretched(72, 688, "because every child in there knew".split(), 260) + stretched(72, 676, "that these nets would hold there".split(), 260) + stretched(72, 664, "until the very best ones of all came".split(), 260) + text(72, 652, "for a long time."))
r = set(run("u.pdf")[2])
t("stretched lines are not a table", len(r) == 1, r)
# spaces before the words, and a picture there
make("v.pdf", text(40, 700, " " * 12 + "The boats of the river") + "0.5 0 0 rg 40 695 30 14 re f 0 g\n" + A.replace("720", "500").replace("690", "470"))
_, (p,) = sheets(run("v.pdf")[1] or "v.pdf"); first = [l for l in p.letters if l.text.strip() and l.y > 690]
t("spaces before the words are not a place for them", first and first[0].x > 72, first and first[0].x)
# signs by name, and one sign of a font of its own that has no known name
x = wide("Made by the old men", 10); z = wide("and by the women", 10)
make("x.pdf", f"BT /F1 10 Tf 72 700 Td (Made by the old men) Tj /F8 7 Tf {x} 3 Td (*) Tj /F1 10 Tf 6 -3 Td (and by the women) Tj /F8 7 Tf {z} 3 Td (+) Tj ET\n" + A.replace("720", "500").replace("690", "470"))
out, made, sent = run("x.pdf"); _, (p,) = sheets(made or "x.pdf"); _, (q,) = sheets("x.pdf")
t("a sign is known by its name", "\u2217" in words(q), words(q)[:80])
t("signs without a letter go along with the words", any("men<a/> and by the women" in l for l in sent), sent)
t("and are all still there", [sum(g.code == c for l in p.letters for g in l.drawn) for c in (b"*", b"+")] == [1, 1], out)
# the frame of a table set out with white space is its edge
rows_ = [("First boat", "July 11"), ("Next boat", "June 12"), ("Last boat", "May 2013"), ("No boat", "April 9")]
make("z.pdf", "".join(text(72, 700 - 15 * k, a) + text(150, 700 - 15 * k, b) for k, (a, b) in enumerate(rows_)) + "204 640 0.5 75 re f\n" + para(72, 500, LONG))
out, made, sent = run("z.pdf", AI(lambda s: re.sub("[A-Z][a-z]+ (?=[0-9])", "วันที่สิบสองเดือนกรกฎาคม ", s) if "|" in s else turn(s))); _, (p,) = sheets(made or "z.pdf")
t("a line beside a table ends its room", "First boat|July 11" in sent and max(l.end for l in p.letters if l.y > 600) < 205, (sent, max(l.end for l in p.letters if l.y > 600), out))
print("paged", ok, "ok", bad, "bad"); sys.exit(bad > 0)
