# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""One question over several files: several.py SKILL_FOLDER [CASES]. The cases stand in several_cases.py."""
import os, re, runpy, sys, tempfile, zipfile
from xml.sax.saxutils import escape

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
import ask

CASES = runpy.run_path(sys.argv[2] if len(sys.argv) > 2 else os.path.join(H, "several_cases.py"))["CASES"]
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:1200])


def make(path, contents):
    if isinstance(contents, str):
        with open(path, "w", encoding="utf-8") as f: f.write(contents)
        return
    para = lambda i, x: ('<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>' if not i or x.startswith("# ") else "<w:p>") + f'<w:r><w:t xml:space="preserve">{escape(re.sub("^# ", "", x))}</w:t></w:r></w:p>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + "".join(para(i, x) for i, x in enumerate(contents)) + "</w:body></w:document>")


def asked(files, question, *more):
    """The lines for a question over files made for it."""
    with tempfile.TemporaryDirectory() as box:
        old = os.getcwd(); os.chdir(box)
        try:
            for n, c in files.items(): make(n, c)
            return ask.answer([*files, *question.split(), *more]).split("\n")
        finally: os.chdir(old)


found = {"differs": [0, 0], "older": [0, 0], None: [0, 0]}
for files, question, want in CASES:
    lines = asked(files, question)
    told = [l for l in lines if l.startswith(("DIFFERS", "OUTDATED"))]
    if want is None: good = not told
    elif want[0] == "differs": good = len(told) >= 1 and any(l.startswith("DIFFERS") and want[1] in l and want[2] in l for l in told)
    else: good = any(l.startswith("OUTDATED") and re.search(rf"Answer by [^']*\('[^']*{re.escape(want[1])}", l) and want[2] in l for l in told)
    found[want and want[0]][0] += good; found[want and want[0]][1] += 1
    if not good: print("  ", question, "| want", want, "| told", told or lines[:9])
print("disagreements told", *found["differs"], "| older ones told", *found["older"], "| nothing told where nothing disagrees", *found[None])
