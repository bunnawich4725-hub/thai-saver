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
    if want is None: good = not told and lines[0].startswith("FILES")
    elif want[0] == "differs": good = len(told) >= 1 and any(l.startswith("DIFFERS") and want[1] in l and want[2] in l for l in told)
    else: good = any(l.startswith("OUTDATED") and re.search(rf"Answer by [^']*\('[^']*{re.escape(want[1])}", l) and want[2] in l for l in told)
    found[want and want[0]][0] += good; found[want and want[0]][1] += 1
    if not good: print("  ", question, "| want", want, "| told", [l[:250] for l in told] or ("" if any(l.startswith("FILES") for l in lines) else lines[:3]))
print("disagreements told", *found["differs"], "| older ones told", *found["older"], "| nothing told where nothing disagrees", *found[None])
t("disagreements between files", all(a == b for a, b in found.values()), found)

# ---- which files are meant
A = ["สัญญาจ้างก่อสร้าง", "# ข้อ 1 ค่าจ้าง", "ค่าจ้างเหมา 450,000 บาท แบ่งจ่าย 3 งวด", "# ข้อ 2 ค่าปรับ", "ส่งงานช้าปรับวันละ 500 บาท"]
B, C = "แผนงานก่อสร้าง\n\nช่างประจำ 6 คน แล้วเสร็จ 30 กันยายน 2569\n", "วัสดุ,จำนวน,ราคาต่อหน่วย (บาท)\nปูน,120,145\nทราย,30,450\nเหล็กเส้น,200,182\n"
SITE = {"สัญญา.docx": A, "แผนงาน.txt": B, "วัสดุ.csv": C}
old = os.getcwd()
with tempfile.TemporaryDirectory() as box:
    os.chdir(box)
    try:
        os.mkdir("งาน")
        for n, c in SITE.items(): make(os.path.join("งาน", n), c)
        q = lambda *w: ask.answer(list(w)).split("\n")
        a = q("งาน", "ค่าปรับ", "ส่งงานช้าเท่าไร")
        t("a folder: every file of it, with its mark", all(f"] {n}" in a[0] for n in SITE) and any(re.match(r"\[E\d · ข้อ 2\]", l) for l in a) and any("500 บาท" in l for l in a), a)
        a = q("งาน/สัญญา.docx", "งาน/แผนงาน.txt", "ช่างกี่คน")
        t("two files by name, not the third", "[E1] สัญญา.docx; [E2] แผนงาน.txt" in a[0] and "วัสดุ" not in "\n".join(a) and "ช่างประจำ 6 คน" in "\n".join(a), a)
        a = q("ค่าจ้างในสัญญา", "กับ", "แผนงาน", "ว่ายังไง")
        t("two files named only in the question", "from their names" in a[0] and "สัญญา.docx" in a[0] and "แผนงาน.txt" in a[0], a)
        a = q("ทุกไฟล์", "ปูนกี่ถุง")
        t("every file", "all in this folder" in a[0] and any("ปูน" in l and "120" in l for l in a), a)
        a = q("ช่างกี่คน")
        t("no file named among a few: all are asked", "no file was named" in a[0] and any("ช่างประจำ 6 คน" in l for l in a), a)
        a = q("งาน/สัญญา.docx", "ค่าปรับเท่าไร")
        t("one file goes its own way", a[0].startswith("FILE งาน") and not any("E1" in l for l in a), a)
        with open("งาน/เสีย.pdf", "wb") as f: f.write(b"no pdf")
        a = q("งาน", "ค่าปรับเท่าไร")
        t("a file that can't be read is told, and the others answer", any(l.startswith("WARNING: 'เสีย.pdf' can't be read") for l in a) and any("500 บาท" in l for l in a), a)
        os.remove("งาน/เสีย.pdf")
        for i in range(6): make(f"งาน/บันทึก{i}.txt", f"บันทึกครั้งที่ {i}\n\nเรื่องทั่วไปของวัน\n")
        a = q("งาน", "ค่าปรับส่งงานช้าเท่าไร")
        t("more than five: the closest, and the rest are named", any(l.startswith("CHECK: only 5 files") for l in a) and "สัญญา.docx" in a[0] and a[0].count("[E") == 5, a)
        a = q("งาน", "ข้อ", "2", "ว่าอะไร")
        t("a clause by its number", any(re.match(r"\[E\d · ข้อ 2\]", l) for l in a), a)

        # ---- the answer for the user, by an AI that is made up
        import wrap
        class Fake:
            model, url, room, think = "ทดสอบ", "", 32000, 0
            def __init__(self, *say): self.plan, self.got = list(say), []
            def call(self, system, prompt, timeout, most=0):
                self.got.append(prompt)
                return (self.plan.pop(0) if self.plan else "YES"), 0
        def told(say, *w): return wrap.respond(list(w), Fake(say))[0]
        a = told("ปรับวันละ 500 บาท\nQUOTE: ส่งงานช้าปรับวันละ 500 บาท", "งาน/สัญญา.docx", "งาน/แผนงาน.txt", "ส่งงานช้าปรับเท่าไร")
        t("the place in the answer holds the name of the file", "สัญญา.docx · ข้อ 2" in a and "E1" not in a and "ยังไม่แน่ใจ" not in a, a)
        make("กฎใหม่.docx", ["กฎหอ", "คืนเงินประกันภายใน 45 วัน"]); make("กฎเดิม.docx", ["สัญญาเช่า", "คืนเงินประกันภายใน 30 วัน"])
        a = told("ภายใน 45 วัน\nQUOTE: คืนเงินประกันภายใน 45 วัน", "กฎใหม่.docx", "กฎเดิม.docx", "คืนเงินประกันภายในกี่วัน")
        t("a disagreement that the AI kept quiet is told by code", "ไฟล์บอกไม่ตรงกัน" in a and "กฎเดิม.docx" in a and "30 วัน" in a and "says" not in a, a)
        a = told("กฎใหม่ว่า 45 วัน แต่กฎเดิมว่า 30 วัน\nQUOTE: คืนเงินประกันภายใน 45 วัน\nQUOTE: คืนเงินประกันภายใน 30 วัน", "กฎใหม่.docx", "กฎเดิม.docx", "คืนเงินประกันภายในกี่วัน")
        t("one that it told is not told twice", "ไฟล์บอกไม่ตรงกัน" not in a and "ยังไม่แน่ใจ" not in a, a)
        make("ราคาเก่า.csv", "สินค้า,ราคา\nปูน,130\nทราย,400\n"); make("ราคา2.csv", "สินค้า,ราคา\nปูน,145\nทราย,400\n")
        a = told("ราคาเก่า.csv ว่า 130 บาท ส่วน ราคา2.csv ว่า 145 บาท", "ราคาเก่า.csv", "ราคา2.csv", "ปูนราคาเท่าไร")
        t("a right answer over two tables is not doubted", "ยังไม่แน่ใจ" not in a and "คำเตือน" not in a, a)
        with open("พัง.docx", "wb") as f: f.write(b"no")
        a = told("ภายใน 45 วัน\nQUOTE: คืนเงินประกันภายใน 45 วัน", "กฎใหม่.docx", "พัง.docx", "คืนเงินประกันภายในกี่วัน")
        t("a file that can't be read is told by code too", "พัง.docx" in a, a)
        a = wrap.bare(q("กฎใหม่.docx", "กฎเดิม.docx", "คืนเงินประกันภายในกี่วัน"))
        t("with no AI, plain Thai", "says" not in a and "FILES" not in a and "ไฟล์บอกไม่ตรงกัน" in a, a)
    finally: os.chdir(old)

# ---- the same writing in one file and in several: what is needed is found as often
import several
from build import Paper
sys.path.insert(0, os.path.join(H, "docs"))
import dev
load, halves = several.load, {}


def cut(path):
    if "#" not in path: return load(path)
    whole, n, of = re.match(r"(.+)#(\d)of(\d)", path).groups()
    if (whole, of) not in halves:
        doc = load(whole + ".docx")[0][1]
        size, at, files = len(doc.parts), 0, [[] for _ in range(int(of))]
        for i, p in enumerate(doc.parts): files[i * int(of) // size].append(p)
        halves[whole, of] = [Paper("", f, [], [], 0) for f in files]
    return [("", halves[whole, of][int(n)])]


several.load = cut
one = many = asks = 0
squeeze = lambda s: re.sub(r"\s", "", s)
for name in dev.ASK:
    path = os.path.join(H, "docs", "files", name)
    if not os.path.exists(path + ".docx"): continue
    for q, want, _ in dev.ASK[name]:
        if not want or any(re.search("headings|NO DATA", w) for w in want): continue  # the shape of one file is asked
        a, b = ask.answer([path + ".docx", *q.split()]), "\n".join(ask.run_several([f"{path}#{i}of4.docx" for i in range(4)], q.split(), ""))
        hold = lambda x: all(squeeze(w) in squeeze(x) for w in want)
        asks += 1; one += hold(a); many += hold(b)
        if hold(a) and not hold(b): print("   lost in several files:", q, want)
several.load = load
print(f"needed text found: one file {one}, four files {many} of {asks}")
t("as complete as one file", many >= one and asks > 20)

# ---- long odd text is read in a moment
import clash, time
odd = ["ก" * 4000, "1 " * 2000, "๑๒ วัน " * 600, "ที่คือ" * 700, "วัน 5 " * 700 + "ต่อ " * 500, "(" * 3000, "ร้าน" * 900]
start = time.time()
for x in odd: clash.pairs(({"E1": [(x, "")] * 12, "E2": [(x[::-1], "")] * 12}, {"E1": x[:90], "E2": x[-90:]}), "ค่าเช่ากี่บาท")
t("long odd text", time.time() - start < 20, time.time() - start)
print("several", ok, "ok", bad, "bad"); sys.exit(bool(bad))
