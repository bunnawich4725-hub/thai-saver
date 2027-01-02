# -*- coding: utf-8 -*-
"""Whole texts translated line by line. python3 tests/book.py thai-saver. A stand-in AI in this program, no account.
The cases in CASES are also put to docs/translate.html when node is there, so that the page and the skill cut, ask and read alike."""
import json, os, re, subprocess, sys, tempfile, threading, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
TMP = tempfile.mkdtemp(); os.chdir(TMP); os.environ["THAI_SAVER_CACHE"] = os.path.join(TMP, "cache")
import ask, book, job
job.SHORT = False  # long pieces; the short requests are in slips.py
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:700])


class AI:
    """Answers every line as it is asked to, except for what `spoil` does to the answer."""
    model, pace = "stand-in", type("P", (), {"most": 0})

    def __init__(self, spoil=None, slow=0, piece=300): self.sent, self.spoil, self.slow, self.size, self.lock = [], spoil, slow, piece, threading.Lock()
    def piece(self, change): return self.size

    def call(self, system, prompt, timeout, most=None):
        if system.startswith("Check"): return "0", 0, 0, 1  # the second reading: tests/slips.py
        with self.lock: self.sent.append(prompt); n = len(self.sent)
        time.sleep(self.slow)
        lines = prompt.split("LINES\n", 1)[1].split("\n"); said = [re.sub(r"^(\d+\|)(.*)", lambda m: m[1] + turn(m[2]), l) for l in lines]
        if self.spoil: said = self.spoil(n, said)
        return "\n".join(said), 100, 0, 50


def turn(s): return "แปล " + re.sub(r"[A-Za-z]+", "คำ", re.sub(r"https?://\S+", lambda m: m[0].replace("h", "ฮฮ", 1), s)).replace("ฮฮ", "h")


def run(ai, text, task="แปลทั้งไฟล์เป็นไทย", name="a.txt", big=False, keep=False):
    with open(name, "w", encoding="utf-8") as f: f.write(text)
    if not keep:
        for x in os.listdir("."):
            if "-แปล" in x: os.remove(x)
    job.API = ai
    try: out = "\n".join(job.job(name, ask.load(name), task, ask_big=big))
    finally: job.API = None
    made = re.search(r"saved: (\S+)", out)
    return out, open(made[1], encoding="utf-8").read() if made else ""


BOOK = "# The Lake\n\n" + "\n\n".join(f"Paragraph {i} tells of {i * 37 + 100} boats and of the long way home that they took in the year {1900 + i}." for i in range(60)) + "\n\n- first item\n- second item\n\n```\nkeep_me(1)\n```\n\n12,500\n"
out, made = run(AI(), BOOK)
t("all of it, in order", "INCOMPLETE" not in out and "covers the whole file" in out and [int(x) for x in re.findall(r"^แปล คำ (\d+)", made, re.M)] == list(range(60)), out)
t("headings, lists, code and bare numbers stand as they were", all(x in made for x in ("# แปล คำ คำ\n", "\n- แปล คำ คำ\n", "```\nkeep_me(1)\n```", "\n12,500\n")), made[-200:])
t("as many lines as before", made.count("\n") == BOOK.count("\n"), (made.count("\n"), BOOK.count("\n")))
ai = AI(); run(ai, BOOK); t("code and bare numbers are not sent", not any("keep_me" in p or "|12,500" in p for p in ai.sent))
ai = AI(); out, made = run(ai, "\n\n".join(["The same words again and again."] * 50 + ["Another line."])); t("the same line is sent once and stands everywhere", len(ai.sent) == 1 and ai.sent[0].count("same words") == 1 and made.count("แปล คำ คำ คำ คำ คำ คำ.") == 50, made[:200])

# ---- what an AI gets wrong
out, made = run(AI(lambda n, s: s[:2] + s[3:] if n == 2 else s), BOOK); t("one line left out: asked for again, and there", "INCOMPLETE" not in out and "[ยังไม่ได้แปล]" not in made, out)
ai = AI(lambda n, s: s[:2] + s[3:] if n == 2 else s); run(ai, BOOK); ends = [p.split("LINES\n")[1].count("\n") + 1 for p in ai.sent]; t("only that line is asked for again", 1 in ends, ends)
out, made = run(AI(lambda n, s: [l for l in s if "1937" not in l]), BOOK); t("left out both times: told first, and marked where it is missing", out.startswith("INCOMPLETE: 1 of ") and "[ยังไม่ได้แปล] Paragraph 37 " in made and "covers the whole file" not in out, out)
def split_one(n, s): return s[:1] + [s[1][:20], s[1][20:]] + s[3:] if n == 1 and len(s) > 4 else s
out, made = run(AI(split_one), BOOK); t("one lost and one broken in two, so that the count is right: seen all the same", "INCOMPLETE" not in out and "[ยัง" not in made and made.count("\n") == BOOK.count("\n"), out)
out, made = run(AI(lambda n, s: [re.sub(r"^\d+\|", "", l) for l in s]), BOOK); t("no numbers, but every line: taken by order", "INCOMPLETE" not in out and "แปล คำ 59" in made, out)
try: run(AI(lambda n, s: ["Here is a summary of it."]), BOOK); said = ""
except ValueError as e: said = str(e)
t("no line at all: fails, and nothing is saved", "line by line" in said and not [x for x in os.listdir(".") if "-แปล" in x], said)
out, _ = run(AI(lambda n, s: [l.replace("1395", "1359") for l in s]), BOOK); t("a number changed: told, with its line", "CHECK: 1 lines" in out and "1395" in out, out)
out, _ = run(AI(lambda n, s: [re.sub(r"\b19(\d\d)\b", lambda m: str(int(m[0]) + 543), l) for l in s]), BOOK); t("a year in พ.ศ. is no fault", "CHECK" not in out, out)
out, _ = run(AI(lambda n, s: [l.replace("https://a.example/x", "https://a.example/y") for l in s]), "See https://a.example/x for more of it.\n\n" * 1 + BOOK); t("a link changed: told", "https://a.example/x" in out.split("Result")[0].split("Start of")[0], out)
out, _ = run(AI(lambda n, s: ["```"] + s + ["```", "NAMES", "nothing"]), BOOK); t("fences around it and an empty NAMES do no harm", "INCOMPLETE" not in out and "CHECK" not in out, out)

# ---- names
def named(n, s): return s + ["NAMES", "Paragraph=ย่อหน้า", "Nowhere=ไม่มี"]
ai = AI(lambda n, s: named(n, [l.replace("แปล คำ", "แปล ย่อหน้า") for l in s])); out, _ = run(ai, BOOK)
t("a name of the first piece goes with the later ones, one that is not there does not", all("NAMES\nParagraph=ย่อหน้า\n" in p for p in ai.sent[1:-1]) and not any("Nowhere" in p for p in ai.sent), ai.sent[1][:200])
ai = AI(lambda n, s: [f"{l} ชื่อ{n}" for l in s] + ["NAMES", f"Paragraph=ชื่อ{n}"], slow=.02); out, _ = run(ai, BOOK); t("the first name holds; another for the same is told", "more than one way" in out and "Paragraph = ชื่อ1" in out, out)
ai = AI(); run(ai, "Abraham met Ham." + "\n\nAbraham went home." * 3); t("a name inside another word is not that name", not book.stands("Ham", "Abraham") and book.stands("Ham", "met Ham."))

# ---- time runs out, and the second run goes on
def again(change=lambda s: s, **more):
    longest = job.LONGEST; job.LONGEST = .5; one = AI(slow=.12, piece=60); first = run(one, BOOK)
    job.LONGEST = longest; two = AI(piece=60); return one, first, two, run(two, change(BOOK), keep=True, **more)
lines_of = lambda ai: [l.split("|", 1)[1] for p in ai.sent for l in p.split("LINES\n")[1].split("\n")]
one, (out1, made1), two, (out2, made2) = again()
t("out of time: told, marked, and how to go on", out1.startswith("INCOMPLETE") and "the time was over" in out1 and 'big FILE "แปลทั้งไฟล์เป็นไทย"' in out1 and "[ยังไม่ได้แปล]" in made1, out1)
t("the second run finishes it", "INCOMPLETE" not in out2 and "[ยัง" not in made2 and "from an earlier run" in out2, out2)
t("not one line is paid for twice", not set(lines_of(one)) & set(lines_of(two)) and len(lines_of(one)) + len(lines_of(two)) == len(set(lines_of(one) + lines_of(two))), (len(lines_of(one)), len(lines_of(two))))
three = AI(piece=60); run(three, BOOK, keep=True); t("finished and asked for once more: done anew", len(lines_of(three)) == len(lines_of(one)) + len(lines_of(two)), len(lines_of(three)))
four = AI(piece=60); out, made = run(four, BOOK.replace("Paragraph 7 tells", "Paragraph 7 now tells"), keep=True); t("one line of the file changed: only that one is sent", len(lines_of(four)) == 1 and "แปล คำ 59" in made, lines_of(four))
five = AI(piece=60); run(five, BOOK, task="แปลทั้งไฟล์เป็นไทย แบบสุภาพ", keep=True); t("another wish: nothing of the first is used", len(lines_of(five)) == len(lines_of(three)))
os.environ["THAI_SAVER_CACHE"] = "0"; job.LONGEST, was = .5, job.LONGEST; out, _ = run(AI(slow=.12, piece=60), BOOK); job.LONGEST = was; t("nothing may be kept: said so", "INCOMPLETE" in out and "begin anew" in out, out); os.environ["THAI_SAVER_CACHE"] = os.path.join(TMP, "cache")
import kept; t("`forget` deletes what was kept", kept.forget()[0] >= 1 and not kept.ours(kept.folder()))

# ---- what goes the old way
for task, yes in (("แปลทั้งไฟล์เป็นไทย", 1), ("ช่วยแปลหนังสือเล่มนี้เป็นภาษาอังกฤษให้หน่อย", 1), ("translate to Thai", 1), ("แปลและสรุปเป็นไทย", 0), ("แปลเฉพาะบทที่ 2", 0), ("แปลหน้า 3 เป็นไทย", 0)): t(f"whole or part: {task}", book.whole(task) == bool(yes))
EN, TH = "The boats came home late.", "เรือกลับบ้านช้ามากในวันนั้น"
for task, text, to in (("แปลเป็นไทย", EN, "th"), ("แปลเป็นภาษาอังกฤษ", TH, "en"), ("แปลทั้งไฟล์", EN, "th"), ("แปลทั้งไฟล์", TH, ""), ("แปลเป็นญี่ปุ่น", EN, ""), ("แปลเป็นอังกฤษ", EN, ""), ("translate into English", TH, "en"), ("แปลไฟล์ภาษาอังกฤษนี้เป็นไทย", EN, "th"), ("แปลอังกฤษ", TH, "")): t(f"language: {task}", book.target(task, text) == to, book.target(task, text))
open("t.csv", "w", encoding="utf-8").write("name,price\n" + "\n".join(f"hat {i},{i}" for i in range(40))); job.API = ai = type("Old", (AI,), {"call": lambda self, s, p, x: (self.sent.append(p) or "ผล", 1, 0, 1)})(); job.job("t.csv", ask.load("t.csv"), "แปลทั้งไฟล์เป็นไทย"); job.API = None; t("a table goes as before", ai.sent and "TASK: " in ai.sent[0], ai.sent[:1])

# ---- a figure in another unit is no lost figure, and a second answer that leaves English words in does not take the place of a whole one
GDP, WHOLE, HALF = "Real GDP (purchasing power parity) 2024: $144.137 billion", "GDP ที่แท้จริง (ความเท่าเทียมของอำนาจซื้อ) 2024: 1.44137 แสนล้านดอลลาร์", "Real GDP (purchasing power parity) 2024: $144.137 พันล้านดอลลาร์"
for a, b, gone in ((GDP, WHOLE, []), (GDP, HALF, []), (GDP, WHOLE.replace("แสนล้าน", "หมื่นล้าน"), ["144.137"]), (GDP, WHOLE.replace("แสนล้าน", "แสน"), ["144.137"]), ("5 billion", "5 ล้าน", ["5"]), ("5 to 10 million", "5 ล้านถึง 10 ล้าน", []), ("1,500,000 people", "1.5 ล้านคน", []), ("1.5 ล้านบาท", "1,500,000 baht", []), ("Python 3.10", "Python 3.1", ["3.10"]), ("$144.137 billion", "144.137 ดอลลาร์", ["144.137"]), ("$15 billion", "15 ดอลลาร์", ["15"]), ("$15 billion", "1.5 ล้านดอลลาร์", ["15"]), ("$144B", "144 ล้านดอลลาร์", ["144"]), ("$144B", "1.44 แสนล้านดอลลาร์", []),
                      ("100-200 billion", "1-2 แสนล้าน", []), ("5 million to 10 million", "5 ถึง 10 ล้าน", []), ("$5 to $10 million", "5-10 ล้านดอลลาร์", []), ("1 million people", "คนหนึ่งล้านคน", []), ("2 million", "สองล้าน", []), ("a 7B model on Block 30B", "โมเดล 7B ที่ตึก 30B", []), ("5 ล้านบาท", "5M baht", []), ("3 ล้านบาท", "three million baht", []), ("sold 300K units", "ขาย 300 ชิ้น", ["300"]), ("sold 300K units", "ขาย 3 แสนชิ้น", []), ("300M users", "ผู้ใช้ 300 คน", ["300"]), ("a 25-million-dollar home", "บ้านราคา 25 ล้านดอลลาร์", []), ("a 4K screen", "จอ 4K", []),
                      ("144 billion (2024)", "144 (พันล้านดอลลาร์) 2567", []), ("20 million and 300 cats", "20 ล้าน และแมว 300 ตัว", [])):
    t(f"lost: {a} > {b}", book.lost(a, b) == gone, book.lost(a, b))
t("English words left in are seen; names, code, links, titles in quotation marks and words told in brackets are not", book.left(GDP, HALF) == "purchasing power parity" and not any(book.left(a, b) for a, b in ((GDP, WHOLE), ("Use New York Stock Exchange data", "ใช้ข้อมูล New York Stock Exchange"), ("Run `pip install that thing` now", "รัน `pip install that thing` ตอนนี้"), ('He read "the long way home" twice', 'เขาอ่าน "the long way home" สองรอบ'), ("the social contract of open source", "สัญญาประชาคม (the social contract of open source)"))))
def two(first, second): return lambda n, s: [f"{x.split('|')[0]}|{first if n == 1 else second}" if "144.137" in x else x for x in s]
def told(first, second): out, made = run(AI(two(first, second)), GDP + "\n\nThe boats came home."); return made, out.split("Result:")[0]
made, out = told(WHOLE, HALF); t("right at once: not asked for again", WHOLE in made and "CHECK: 1 lines" not in out, out)
made, out = told(WHOLE.replace("1.44137", "1.44"), HALF); t("the second answer is half English: the first stays, and its figure is told", "1.44 แสนล้าน" in made and "144.137" in out, made + out)
made, out = told(HALF, HALF); t("half English both times: told", "partly not translated" in out, out)

# ---- a line that is only code is not sent, one with strange letters is asked for again, a missing list of names is told
t("only code: not sent", book.Text("`Waiting` {#state}\nRun it", "th", 500).todo == ["Run it"])
t("letters of a third alphabet are seen", book.strange("She ran", "เธอ\u0637วิ่ง") and not book.strange("She ran", "เธอวิ่ง") and not book.strange("the Pod", "ใช้Podได้"))
class Slips(AI):
    def call(self, s, p, x):
        out = super().call(s, p, x)
        return (out[0].split("NAMES")[0].replace("คำ 7 ", "คำ\u0637 7 ", 1), *out[1:])
six = Slips(piece=900); out, made = run(six, BOOK); t("strange letters twice: told", "letters of another language" in out and "INCOMPLETE" not in out, out); t("no list of names: told", "gave no list of names" in out, out)
import build
b = build.Build(); b.head("One", 0, 1); b.head("Two", 1, 1); b.para("first", 1); b.head("Empty", 1, 2); b.head("Three", 1, 2); b.para("ข้อ 1 second", 2); b.para("ข้อ 2 third", 3)
t("headings once, in order, those without words too, no page numbers", re.sub(r"\n+", "|", build.Paper("x", b.parts, b.outline, [], 3).running()).strip("|") == "# One|## Two|first|## Empty|## Three|ข้อ 1 second|ข้อ 2 third", build.Paper("x", b.parts, b.outline, [], 3).running())

# ---- the page does the same
W = "It was the best of times, it was the worst of times, it was the age of\nwisdom, it was the age of foolishness, it was the epoch of belief, it was\nthe epoch of incredulity.\n\nShort line\nnext line\n"
TOP = "---\nreviewers:\n- someone\ntitle: Big Boats\nkind: page\ndescription: >-\n  They go far.\ntags:\n  - sea trade\n---\n\n- Name: a boat\n---\nThe end"
t("the block at the top of a page: only what a reader sees is sent, and its names of fields stay", book.Text(TOP, "th", 500).todo == ["Big Boats", "They go far.", "Name: a boat", "The end"] and book.Text(TOP, "th", 500).put({"Big Boats": "เรือ"}).split("\n")[3] == "title: เรือ", book.Text(TOP, "th", 500).lines)
CASES = [["text", TOP, "th"], ["text", BOOK, "th"], ["text", W, "th"], ["text", "เรือลำนี้ 1,250 บาท\n\nNginx\n> อ้างอิง ๒๕๖๙\n| ก | ข |\n| ค | ง |", "en"], ["text", "1. One\n2. Two\n  - [x] done thing\nhttps://a.example/only\n---", "th"],
         ["answer", ["a b", "c d"], "1| ก\n2|ข\nต่อ\n\nNAMES\na b=ก\nzz=q"], ["answer", ["a b", "c d"], "ก\nข"], ["answer", ["a b", "c d"], "ก"], ["answer", ["a b", "c d"], "```\n๒|ข\n2|ค\n```"],
         ["answer", ["Anna Smith came", "x"], "1|แอนนา สมิธ มา\n2|x\nNAMES:\n- Anna Smith = แอนนา สมิธ"], ["text", "`Waiting` {#state}\n{{< note name=\"x\" >}}\nRun `a` now", "th"],
         ["answer", ["A long line that nobody turned into Thai"], "1|A long line that nobody turned into Thai"], ["answer", ["A long line that nobody turned into Thai"], "1|A long line that nobody turned into Thai", ["A long line that nobody turned into Thai"]],
         ["answer", ["She ran", "The Pod ran"], "1|เธอطวิ่ง\n2|พPodวิ่ง"], ["answer", ["She ran"], "1|เธอطวิ่ง", ["She ran"]], ["strange", "much sooner", "เร็utกว่า"], ["strange", "use tcp now", "ใช้tcpได้"], ["strange", "ก א", "a א"], ["answer", ["one long line"], "1|ก\n2|ข\n3|ค"], ["answer", ["a b", "c d"], "1|ก\n2|ข\n3|ค"], ["prompt", list("abcdefghij"), {}], ["lost", "in 1999, 1,250 of 3 and ๔๕", "พ.ศ. 2542 1250 สาม"], ["lost", "75% of 3.50 and 75", "75 3.5"], ["lost", "$144.137 billion (2024 est.), 100 species", "1.44137 แสนล้านดอลลาร์ (ประมาณการปี 2567) 100 พันธุ์"], ["lost", "$144.137 billion and 5 million", "144.137 ล้าน และ 5 พัน"], ["lost", "๒.๕ หมื่นล้านบาท", "25 Billion baht"], ["lost", "sold 300K units", "ขาย 300 ชิ้น"], ["lost", "sold 300K units", "ขาย 3 แสนชิ้น"], ["lost", "a 25-million-dollar home", "บ้านราคา 25 ล้านดอลลาร์"], ["lost", "a 4K screen", "จอ 4K"], ["lost", "$144.137 billion", "144.137 ดอลลาร์"], ["lost", "$15 billion", "15 ดอลลาร์"], ["lost", "$15 billion", "1.5 ล้านดอลลาร์"], ["lost", "$144B", "144 ล้านดอลลาร์"], ["lost", "$144B", "1.44 แสนล้านดอลลาร์"], ["lost", "100-200 billion", "1-2 แสนล้าน"], ["lost", "5 million to 10 million", "5 ถึง 10 ล้าน"], ["lost", "$5 to $10 million", "5-10 ล้านดอลลาร์"], ["lost", "1 million people", "คนหนึ่งล้านคน"], ["lost", "2 million", "สองล้าน"], ["lost", "a 7B model on Block 30B", "โมเดล 7B ที่ตึก 30B"], ["lost", "5 ล้านบาท", "5M baht"], ["lost", "3 ล้านบาท", "three million baht"], ["lost", "144 billion (2024)", "144 (พันล้านดอลลาร์) 2567"], ["lost", "20 million and 300 cats", "20 ล้าน และแมว 300 ตัว"], ["prompt", ["Anna came", "she left"], {"Anna": "แอนนา", "Ann": "แอน"}]]
t("a page broken into lines is put together, short lines are not", [p for _, ps in book.Text(W, "th", 5000).lines if ps for p in ps][1:] == ["Short line", "next line"], book.Text(W, "th", 5000).lines)


def here(c):
    if c[0] == "text": x = book.Text(c[1], c[2], 10 ** 6); return [x.todo, x.left, x.put({l: f"<{l}>" for l in x.todo[1:]})]
    if c[0] == "answer": return list(book.answer(*c[1:]))
    if c[0] == "strange": return book.strange(c[1], c[2])
    return book.lost(c[1], c[2]) if c[0] == "lost" else book.prompt(c[1], c[2])


PAGE = os.path.join(ROOT, "docs", "translate.html")
if os.path.exists(PAGE):
    script = re.search(r"<script id=\"core\">(.*?)</script>", open(PAGE, encoding="utf-8").read(), re.S)[1]
    open("core.js", "w", encoding="utf-8").write(script + "\nconst C=JSON.parse(require('fs').readFileSync('cases.json','utf8'));console.log(JSON.stringify([RULES,...C.map(run)]))")
    json.dump(CASES, open("cases.json", "w", encoding="utf-8"))
    try: r = subprocess.run(["node", "core.js"], capture_output=True, encoding="utf-8")
    except FileNotFoundError: print("no node here: the page was not compared")
    else:
        got = json.loads(r.stdout) if r.returncode == 0 else []
        t("the page runs", got, r.stderr[-600:])
        if got:
            t("the page gives the same rules", got[0] == book.RULES, got[0])
            for c, g in zip(CASES, got[1:]): t(f"the page does the same: {json.dumps(c, ensure_ascii=False)[:60]}", g == here(c), (g, here(c)))
print("book", ok, "ok", bad, "bad"); sys.exit(bool(bad))
