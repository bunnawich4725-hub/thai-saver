# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""ข้อ 1 is the item and not the option 1 under it: items.py SKILL_FOLDER [how many random exams]. No network, no AI."""
import os, random, re, sys, tempfile, zipfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import ask, items, lookup

good = bad = 0
MARKS = "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e3a\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e4d"  # as wide as nothing
TOPIC = "อาหาร ยา น้ำ อากาศ กีฬา การนอน ความเครียด ฟัน ตา หู".split()


def t(name, right, seen=""):
    global good, bad
    good, bad = good + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:400].replace("\n", " / "))


def name(i): return f"ชุดที่ {chr(3585 + i % 40)}{i * 37 % 101}ก"


def exam(n, item="{}.", option="{}.", options=lambda i: 5, start=1, inline=False):
    out = []
    for i in range(start, start + n):
        out.append(item.format(i) + f" ข้อใดกล่าวถึงเรื่อง{TOPIC[i % 10]}{name(i)} ได้ถูกต้องที่สุดตามหลักสุขภาพ")
        some = [option.format(k) + f" คำตอบ{'กขคงจฉ'[k - 1]} ว่าด้วย{TOPIC[(i + k) % 10]}แบบ {i * k}" for k in range(1, options(i) + 1)]
        out += [" ".join(some[k:k + 2]) for k in range(0, len(some), 2)] if inline else some
    return out


def word(lines, f):
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    with zipfile.ZipFile(f, "w") as z: z.writestr("word/document.xml", f"<w:document {W}><w:body>" + "".join(f"<w:p><w:r><w:t>{l}</w:t></w:r></w:p>" for l in lines) + "</w:body></w:document>")


def pdf(lines, f):
    """A PDF whose letters are looked up in one table of codes."""
    code = {c: i + 1 for i, c in enumerate(sorted(set("".join(lines))))}
    cmap = "1 begincodespacerange <0000> <FFFF> endcodespacerange\n" + "".join(f"1 beginbfchar\n<{i:04X}> <{ord(c):04X}>\nendbfchar\n" for c, i in code.items())
    pages = [lines[i:i + 34] for i in range(0, len(lines), 34)]
    flat = " ".join(f"{i} [0]" for c, i in code.items() if c in MARKS)
    body = {1: "<</Type/Catalog/Pages 2 0 R>>", 2: f"<</Type/Pages/Kids[{' '.join(f'{100 + 2 * i} 0 R' for i in range(len(pages)))}]/Count {len(pages)}>>", 3: "<</Type/Font/Subtype/Type0/BaseFont/T/Encoding/Identity-H/DescendantFonts[4 0 R]/ToUnicode 5 0 R>>",
            4: f"<</Type/Font/Subtype/CIDFontType2/BaseFont/T/DW 500/W[{flat}]>>", 5: f"<</Length {len(cmap)}>>stream\n{cmap}\nendstream"}
    for i, p in enumerate(pages):
        c = "BT " + " ".join(f"/F 12 Tf 1 0 0 1 50 {740 - k * 20} Tm <{''.join(f'{code[x]:04X}' for x in l)}> Tj" for k, l in enumerate(p)) + " ET"
        body[100 + 2 * i] = f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 800]/Resources<</Font<</F 3 0 R>>>>/Contents {101 + 2 * i} 0 R>>"; body[101 + 2 * i] = f"<</Length {len(c)}>>stream\n{c}\nendstream"
    out, at = "%PDF-1.5\n", {}
    for k, x in body.items(): at[k] = len(out); out += f"{k} 0 obj\n{x}\nendobj\n"
    end = len(out); out += "xref\n" + "".join(f"{k} 1\n{v:010d} 00000 n \n" for k, v in at.items()) + f"trailer<</Size 1000/Root 1 0 R>>\nstartxref\n{end}\n%%EOF"
    open(f, "wb").write(out.encode("latin-1"))


def text(lines, f):
    with open(f, "w", encoding="utf-8") as x: x.write("\n".join(lines))


def sent(f, q): return "\n".join(ask.answer([f, q]).split("\n")[1:])
def has(o, i): return name(i) in o


tokens = lookup.tokens
old = os.getcwd()
with tempfile.TemporaryDirectory() as box:
    os.chdir(box)
    try:
        for save, end in ((text, "txt"), (word, "docx"), (pdf, "pdf")):
            for style in (("{}.", "{}."), ("{}.", "{})"), ("{})", "({})"), ("ข้อ {}", "{}."), ("ข้อที่ {}.", "{}.")):
                L, f = exam(60, *style), f"a.{end}"; save(["ข้อสอบปลายภาค วิชาสุขศึกษา"] + L, f)
                for i in (1, 2, 5, 6, 37, 60):
                    o = sent(f, f"ข้อ {i} ถามว่าอะไร")
                    t(f"{end} {style} ข้อ {i} is sent", has(o, i), o); t(f"{end} {style} ข้อ {i} without the others", sum(has(o, k) for k in range(1, 61)) <= 2 and tokens(o) < 700, (tokens(o), o)); t(f"{end} {style} ข้อ {i} has its options", o.count(" ว่าด้วย") >= 5, o)
                o = sent(f, "มีข้อสอบกี่ข้อ"); t(f"{end} {style} counts the items", "60 ข้อ" in o, o)
            o = sent(f, "ข้อ 3 กับข้อ 7 ต่างกันอย่างไร"); t(f"{end} two items", has(o, 3) and has(o, 7), o)
            save(exam(30, inline=True), f); o = sent(f, "ข้อ 4 ถามว่าอะไร"); t(f"{end} two options on a line", has(o, 4) and tokens(o) < 700, o)
            save(["ตอนที่ 1"] + exam(20) + ["ตอนที่ 2"] + [l.replace("ได้ถูก", "ชุดหลังได้ถูก") for l in exam(20)], f); o = sent(f, "ข้อ 7 ถามว่าอะไร"); t(f"{end} two sets: both places and it says so", o.count(name(7)) >= 2 and "more than one place" in o, o)
            save(exam(40) + ["เฉลย"] + [f"{i}. ข้อ {'กขคง'[i % 4]}" for i in range(1, 41)], f); o = sent(f, "ข้อ 9 ตอบอะไร"); t(f"{end} the answers at the end come too", has(o, 9) and "9. ข้อ ข" in o, o)
            # an answer that is a number itself: 12. 1, 12) 1, (12) 1, several on a line, in columns
            pick = lambda i: i * 7 % 5 + 1
            KEYS = {k: [f.format(i, pick(i)) for i in range(1, 41)] for k, f in (("dot", "{}. {}"), ("bracket", "{}) {}"), ("brackets", "({}) {}"))}
            some = {**KEYS, "five on a line": ["  ".join(KEYS["bracket"][i:i + 5]) for i in range(0, 40, 5)], "five on a line, dots": ["  ".join(KEYS["dot"][i:i + 5]) for i in range(0, 40, 5)], "in columns": ["  ".join(KEYS["bracket"][i::10]) for i in range(10)]}
            for options in ("{}.", "{})"):
                for way, key in some.items():
                    save(exam(40, "{}.", options) + ["เฉลย"] + key, f)
                    for i in (12, 37):
                        o = sent(f, f"เฉลยข้อ {i}"); t(f"{end} options {options} answers {way}: ข้อ {i} comes with its answer", has(o, i) and re.search(rf"(?<!\d){i}[.)] {pick(i)}(?!\d)", o) and tokens(o) < 900, o)
            save(exam(40), f); o = sent(f, "เฉลยข้อ 3"); t(f"{end} no answers in the file: only the item", has(o, 3) and "more than one" not in o and not has(o, 40), o)
            save(exam(40, option="{})", inline=True), f); o = sent(f, "ข้อ 1 ถามว่าอะไร"); t(f"{end} the options of the last item are no answers", "more than one" not in o and not has(o, 40), o)
        for line, n in {"1.5 เมตร": 0, "2.3 หัวข้อย่อย": 0, "12.50 บาท": 0, "3. 5 คนเดินทาง": 1, "4. ข้อความ": 1, "7.ติดกัน": 1}.items(): t(f"numbers that begin {line}", len(items.marks(line, items.SHAPES["N."])) == n, items.marks(line, items.SHAPES["N."]))
        text(["วิธีทำ"] + [f"{i}. {x}" for i, x in enumerate(("เตรียมของ", "ล้างมือ", "ผสม"), 1)] + ["เรื่องอื่นที่ไม่มีเลข " * 40] * 9, "b.txt")
        o = sent("b.txt", "ต้องตอบถูกกี่ข้อจึงผ่าน"); t("a list of 3 steps is counted as 3 and the text decides", "answer it from the text" in o, o)
        FILL = " ผู้ใช้ต้องแจ้งเจ้าหน้าที่ก่อนเข้าใช้และดูแลความสะอาดตามที่หน่วยงานประกาศไว้" * 6
        rule = lambda c, i: [f"{i}. ระเบียบ{TOPIC[i]}ของหมวด {c} รหัส {c}{i}7" + FILL, f"(1) ยื่นแบบ{TOPIC[c]}{name(c * i)}", f"(2) รอผล{TOPIC[i]}{name(c + i)}", f"(3) รับของ{name(c * 9 + i)}"]
        L = [x for c in range(1, 7) for x in [f"หมวด {c}", *[y for i in range(1, 7) for y in rule(c, i)]]]
        for save, f in ((word, "r.docx"), (pdf, "r.pdf")):  # the numbers begin again under each chapter
            save([x[:60 + k % 7 * 4] for k, x in enumerate(L)] if f == "r.pdf" else L, f); o = sent(f, "หมวด 4 ข้อ 3 ว่าอย่างไร"); t(f"{f} the item of the chapter that is named", "รหัส 437" in o and "รหัส 137" not in o and "รหัส 447" not in o, o)
            o = sent(f, "ข้อ 3 ว่าอย่างไร"); t(f"{f} without a chapter every place comes", all(f"รหัส {c}37" in o for c in range(1, 7)), o)
        L = [x for i in range(1, 31) for x in (f"ข้อ {i} เรื่อง{TOPIC[i % 10]} รหัส ก{i}จ" + FILL, "1. ยื่นแบบ", "2. รอผล", "3. รับของ")]; word(L, "c.docx")
        for i in (1, 2, 3, 29): o = sent("c.docx", f"ข้อ {i} ว่าอย่างไร"); t(f"clause {i} of a contract", f"รหัส ก{i}จ" in o and o.count("รหัส ก") == 1, o)
        for q, want in {"ข้อ 3": [3], "ข้อที่ ๑๒": [12], "ข้อ 3 กับ 7": [3, 7], "ข้อ 5-8": [5, 6, 7, 8], "ข้อ 4.2": [], "หัวข้อ 3": [], "ข้อ 1/2569": [], "ข้อมูล 3 รายการ": [], "ข้อ 3 และ 5 คนแรก": [3], "ข้อ 100": [100]}.items(): t(f"the numbers in {q}", items.wanted(q) == want, items.wanted(q))
        text(exam(60), "run.txt"); import subprocess  # as the command is run, not only as it is imported
        o = subprocess.run([sys.executable, os.path.join(os.path.dirname(ask.__file__), "ask.py"), "run.txt", "ข้อ 5 ถามว่าอะไร"], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}).stdout; t("the command sends the item", has(o, 5) and tokens(o) < 700, o)
        o = subprocess.run([sys.executable, os.path.join(os.path.dirname(ask.__file__), "ask.py")], input="run.txt ข้อ 5 ถามว่าอะไร", capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}).stdout; t("the command that reads the question from its input too", has(o, 5) and tokens(o) < 700, o)
        R = random.Random(7)
        for k in range(int(sys.argv[2]) if len(sys.argv) > 2 else 300):  # any number of options, some lines lost, notes with a number in front
            n, item = R.randint(4, 90), R.choice(("{}.", "{})", "ข้อ {}")); some = [R.choice((0, 2, 3, 4, 4, 4, 5, 5)) for _ in range(n + 1)]
            L = exam(n, item, R.choice(("{}.", "{})", "({})")), options=lambda i: some[i])
            if n > 45 and R.random() < 0.4: L.pop(R.choice([i for i, l in enumerate(L) if " คำตอบ" in l] or [len(L) - 1]))
            body = "\n".join(L); i = R.randint(1, n); got, note = items.asked(f"ข้อ {i} ว่าอย่างไร", body); right = [name(i) in body[a:z] for _, a, z in got]
            t(f"random exam {k}: ข้อ {i} of {n} is among what is sent", any(right) or not got, (item, some[1:12], [body[a:z] for _, a, z in got][:3])); t(f"random exam {k}: a single place is the right one", len(got) != 1 or right[0], (item, some[1:12], [body[a:z] for _, a, z in got]))
            FOUND = globals().get("FOUND", 0) + (len(got) == 1)
        print("one place for", FOUND, "of the random exams")
    finally: os.chdir(old)
print("items", good, "ok", bad, "bad"); sys.exit(bool(bad))
