# -*- coding: utf-8 -*-
"""What code sees to be wrong in a translated book, and that only those lines are asked for again. python3 tests/slips.py thai-saver. No account.
The garbled lines are from a real answer of an AI to a novel of 1865; the good ones are ordinary Thai."""
import os, re, sys, tempfile, threading
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
TMP = tempfile.mkdtemp(); os.chdir(TMP); os.environ["THAI_SAVER_CACHE"] = os.path.join(TMP, "cache")
import ask, book, job, slips
WAS, job.SHORT = job.SHORT, False  # the long form with its second reading first, the usual one at the end
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:900])


# ---- words that are none
for line, turned in (("'What a pity!' poor Alice thought.", "'น่าเสียดาย' อลิซผู้คณาน่าสงสารคิด"), ("She stood looking at the house.", "เธอืนมองบ้านอยู่"), ("In a minute or two", "เพียงชั่วครื้อมันก็หยุด"), ("they were learning to draw", "พวกเำลังเรียนวาดรูป"),
                     ("dipped his watch into the tea", "จุ่มนาฬิกปลงไปในน้ำชา"), ("He was looking at the sky.", "ตาสของเขามองฟ้า"), ("So she turned round.", "เธวจึงหันหลัง"), ("Come back again", "กลับมาก่อนเเถอะนะ")):
    t(f"garbled: {turned}", slips.garbled(line, turned, ["อลิซ"]), turned)
GOOD = [("Alice met the Duchess and a flamingo.", "อลิซพบดัชเชสกับนกฟลามิงโก"), ("Edwin and Morcar, the earls of Mercia", "เอ็ดวินกับมอร์คาร์แห่งเมอร์เซีย"), ("The minister signed it in 1994.", "รัฐมนตรีลงนามเมื่อ พ.ศ. 2537 ณ กรุงเทพมหานคร"), ("He read the report very slowly, again and again.", "เขาอ่านรายงานช้ามากๆ ซ้ำแล้วซ้ำเล่า"),
        ("The container runs in a Kubernetes cluster.", "คอนเทนเนอร์ทำงานในคลัสเตอร์ของ Kubernetes"), ("Economic growth slowed while inflation rose.", "เศรษฐกิจขยายตัวช้าลงขณะที่เงินเฟ้อสูงขึ้น")]
for line, turned in GOOD: t(f"no garbled word: {turned}", not slips.garbled(line, turned), slips.garbled(line, turned))
t("one sign in the middle of a word", slips.risky({"when I get it home": "ตอนที่ฉันพา1มันกลับบ้าน"}, {}, []) and not slips.risky({"3 of them": "มี3คน"}, {}, []))

# ---- names
TEXT = ["The Hatter looked at Alice.", "Then Alice asked the Hatter why.", "Once the Mad Hatter and Mary Ann sang, and Mary Ann laughed with Mary.", "But Mary was out, and the March of time went on.", "It was Alice who saw Mary.", "THE END", "Well said."]
names = slips.capitals(TEXT); t("names are found, and words that only begin a sentence are not", {"Alice", "Hatter", "Mary Ann", "Mary"} <= set(names) and not {"Then", "Once", "But", "Well", "The", "It"} & set(names), names)
t("what the AI says of them", slips.named(names, "Alice=อลิซ\n- Hatter = ช่างหมวก\nNobody=ไม่มี\nMary=Марy\nMary=แมรี่") == {"Alice": "อลิซ", "Hatter": "ช่างหมวก", "Mary": "แมรี่"}, slips.named(names, "Alice=อลิซ\n- Hatter = ช่างหมวก\nNobody=ไม่มี\nMary=Марy\nMary=แมรี่"))
F = {"Mary": "แมรี่", "Mary Ann": "แมรีแอนน์", "Alice": "อลิซ"}
t("another spelling is seen", slips.unnamed("Alice ran.", "อลิสวิ่ง", F) == ["Alice"] and not slips.unnamed("Alice ran.", "อลิซวิ่ง", F)); t("a name inside a longer one is not looked for", not slips.unnamed("Mary Ann ran.", "แมรีแอนน์วิ่ง", F))
t("a name the AI mostly writes otherwise is not paid for again", not slips.risky({f"Alice ran {i} times.": f"อลิสวิ่ง {i} ครั้ง" for i in range(30)}, F, F.values()))
long = {f"{i} boats went out on the lake in the morning and came back before the night fell over the hills and the town.": f"เรือ {i} ลำออกไปในทะเลสาบตอนเช้าและกลับมาก่อนค่ำจะปกคลุมเนินเขาและเมือง" for i in range(30)}
cut = {**long, "And all the people who stood on the shore were glad, and they sang, and ate, and told stories until the morning came again.": "ผู้คนดีใจ"}
t("a line far shorter than the others", [w for w in slips.risky(cut, {}, [], slips.usual(cut.items())).values()] == ["much shorter"] and not slips.risky(long, {}, [], slips.usual(long.items())))


# ---- borrowed words, and spellings that no Thai word has
t("a word that comes in three lines is borrowed, one that comes once may be garbled", slips.borrowed(["ดูทราฟฟิกนี้", "มีทราฟฟิกมาก", "ทราฟฟิกช้า", "เธอืนมอง"]) and not any("ืน" in x for x in slips.borrowed(["ดูทราฟฟิกนี้", "มีทราฟฟิกมาก", "ทราฟฟิกช้า", "เธอืนมอง"])))
t("no garbled word is excused because a long line has a word that sounds like it", all(slips.garbled("He stopped to listen. He could not tell what it was, but one thing he was sure of, at that time of the day.", x) for x in ("เขาสโตปฟัง", "แตาสิ่งหนึ่งที่เขามั่นใจ")))

# ---- the AI reads its own work: only words that stand there are replaced
P = [("There was a puzzled frown on his face.", "มีรอยยิ้มงุนงงบนใบหน้าของเขา"), ("Alice paid 250 baht.", "อลิซจ่าย 250 บาท"), ("He did not go.", "เขาไม่ไป"), ("She sat down.", "เธอนั่งลง"), ("It rained.", "ฝนตก")]
for said, want in (("1|รอยยิ้มงุนงง|รอยขมวดคิ้วงุนงง", {P[0][0]: "มีรอยขมวดคิ้วงุนงงบนใบหน้าของเขา"}), ("2|อลิซ|อลิส", {}), ("2|250 บาท|สองร้อยบาท", {}), ("3|ไม่ไป|ไม่ไป (ควรใช้คำว่า ไม่ได้ไป)", {}), ("3|ไม่เคยไป|ไม่ได้ไป", {}), ("9|ไม่ไป|ไม่ได้ไป", {}), ("3|ไม่ไป|ไม่ได้ผู้คณาไป", {}),
                   ("0", {}), ("No faults found.", {})):
    t(f"reading again: {said[:40]}", slips.mended(P, said, {"Alice": "อลิซ"}, ["อลิซ"]) == want, slips.mended(P, said, {"Alice": "อลิซ"}, ["อลิซ"]))
t("more than half of the lines changed: a second translator, no reader", not slips.mended([(f"He had {i} boats.", f"เขามี {i} ลำ") for i in range(30, 40)], "\n".join(f"{i}|เขามี|เขาได้" for i in range(1, 7)), {}, []))
t("the order may say that it is not wanted", not any(book.reread(x) for x in ("แปลทั้งไฟล์เป็นไทย ไม่ต้องตรวจทาน", "แปลทั้งไฟล์ ไม่ต้องอ่านทวน", "แปลทั้งเล่มแบบประหยัด")) and book.reread("แปลทั้งไฟล์เป็นไทย"))


# ---- a whole job with a stand-in AI
class AI:
    model, pace = "stand-in", type("P", (), {"most": 0})

    def __init__(self, turn, names="Alice=อลิซ\nMabel=มาเบล"): self.sent, self.turn, self.names, self.lock, self.reading, self.says = [], turn, names, threading.Lock(), [], lambda p: "0"
    def piece(self, change): return 700

    def call(self, system, prompt, timeout, most=None):
        if system.startswith("Check"):
            self.reading.append((system, prompt))
            return self.says(prompt), 70, 0, 2
        with self.lock: self.sent.append((system, prompt))
        if "name=translation" in system:
            if self.names is None: raise ValueError("busy")
            return self.names, 30, 0, 10
        lines = re.findall(r"(?m)^(\d+)\|(.*)", prompt); again = len(lines) < 9
        return "\n".join(f"{i}|{self.turn(l, again, prompt)}" for i, l in lines) + "\nNAMES", 100, 0, 50


def run(ai, text, task="แปลทั้งไฟล์เป็นไทย"):
    for x in os.listdir("."): os.path.isfile(x) and os.remove(x)
    with open("a.txt", "w", encoding="utf-8") as f: f.write(text)
    job.API = ai
    try: out = "\n".join(job.job("a.txt", ask.load("a.txt"), task, ask_big=False))
    finally: job.API = None
    return out, open(re.search(r"saved: (\S+)", out)[1], encoding="utf-8").read()


BOOK = "\n\n".join(f"On day {i + 100} we saw how Alice went to the lake with Mabel and came home." for i in range(60))
good = lambda l, again, p: f"วันที่ {re.findall('[0-9]+', l)[0]} อลิซไปทะเลสาบกับมาเบลแล้วกลับบ้าน"
ai = AI(good); out, made = run(ai, BOOK)
t("one request for the names, before the pieces, and they stand in every piece", sum("name=translation" in s for s, _ in ai.sent) == 1 and "Alice|" in ai.sent[0][1] and all("Alice=อลิซ" in p for _, p in ai.sent[1:]), ai.sent[:2])
t("nothing wrong: no line is sent twice and nothing is told", "CHECK" not in out and sum(len(re.findall(r"(?m)^\d+\|", p)) for s, p in ai.sent[1:]) == 60, out)
pieces = len(ai.sent) - 1
ai = AI(lambda l, again, p: good(l, 0, p) if again else good(l, 0, p).replace("กลับบ้าน", "กลัืบบ้าน") if "day 107" in l else good(l, 0, p).replace("อลิซ", "อลิส") if "day 131" in l else good(l, 0, p)); out, made = run(ai, BOOK)
t("a garbled word and another spelling: both asked for again in one request, and mended", "CHECK" not in out and "อลิส" not in made and "กลัืบ" not in made and len(ai.sent) == pieces + 2 and len(re.findall(r"(?m)^\d+\|", ai.sent[-1][1])) == 2, (out, ai.sent[-1]))
ai = AI(lambda l, again, p: good(l, 0, p).replace("กลับบ้าน", "กลัืบบ้าน") if "day 107" in l else good(l, 0, p)); out, made = run(ai, BOOK); t("wrong both times: told", "CHECK: 1 lines" in out and "day 107" in out and "not Thai words" in out, out)
ai = AI(lambda l, again, p: ("วันที่ 107 ไป" if again else good(l, 0, p).replace("กลับบ้าน", "กลัืบบ้าน").replace("107", "107")) if "day 107" in l else good(l, 0, p)); out, made = run(ai, BOOK.replace("day 107", "day 107 of 1865")); t("still told when the second answer loses a number", "CHECK" in out, out)
ai = AI(lambda l, again, p: good(l, 0, p) if again else good(l, 0, p).replace("กลับบ้าน", "กลัืบบ้าน") if re.search("day 10[0-7]", l) else good(l, 0, p)); out, made = run(ai, BOOK.replace("lake", "sea")); t("an AI that garbles Thai often is named as weak, also when the second try mends it", "weak in Thai" in out and "กลัืบ" not in made, out)
ai = AI(good, None); out, made = run(ai, BOOK); t("no answer about the names: the book is translated all the same", "covers the whole file" in out and "อลิซ" in made, out)
for name, text, lines in (("a.md", "---\ntitle: A\nkind: page\n---\n# Boats\n\n" + BOOK[:900] + "\n\n| Boat | Price |\n|---|---|\n| Red one | 120 |\n| Blue one | 340 |\n\n" + BOOK[900:1500], True), ("b.md", "| Boat | Price |\n|---|---|\n| Red one | 120 |\n| Blue one | 340 |\n", False)):
    with open(name, "w", encoding="utf-8") as f: f.write(text)
    t(f"{name}: text with a table in it goes line by line, a table alone does not", bool(job.running(name, ask.load(name), "แปลทั้งไฟล์เป็นไทย")) == lines)
ai = AI(good); run(ai, BOOK[:200].replace("lake", "pond")); t("one piece: no request for names", len(ai.sent) == 1, ai.sent)
fix = lambda p: "\n".join(f"{k}|ไปทะเลสาบ|ไปที่ทะเลสาบ" for k in re.findall(r"(?m)^(\d+)\|.*day 120\b", p)) or "0"
ai = AI(good); ai.says = fix; out, made = run(ai, BOOK)
t("read again: every line once, beside its source, and only what was named is changed", sum(len(re.findall(r"(?m)^=\|", p)) for _, p in ai.reading) == len([l for l in BOOK.split("\n") if l.strip()]) and made.count("ไปที่ทะเลสาบ") == 1 and "mended in 1 lines" in out, (out, len(ai.reading)))
ai = AI(good); out, made = run(ai, BOOK, "แปลทั้งไฟล์เป็นไทย ไม่ต้องตรวจทาน"); t("the order says no: nothing is read again", not ai.reading and "read its translation again" not in out, out)
def busy(p): raise ValueError("busy")
ai = AI(good); ai.says = busy; out, made = run(ai, BOOK); t("no answer while reading: the translation stands, and it is told", "were not read again" in out and "covers the whole file" in out and "อลิซ" in made, out)
half = [0]
def tired(p):
    half[0] += 1
    if half[0] > 1: raise ValueError("busy")
    return fix(p)
ai = AI(good); ai.says = tired; out, made = run(ai, BOOK); first = [p for _, p in ai.reading[:1]]
rest = AI(good); rest.says = fix; job.API = rest
try: out2 = "\n".join(job.job("a.txt", ask.load("a.txt"), "แปลทั้งไฟล์เป็นไทย", ask_big=False))
finally: job.API = None
done = re.findall(r"(?m)^\d+\|(.*)", "\n".join(first)) if len(ai.reading) > 1 else []
t("the time ran out while reading: the same order reads only the rest, translates nothing again, and keeps what was mended", done and "were not read again" in out and "big FILE" in out and not rest.sent and sorted(done + [l for _, p in rest.reading for l in re.findall(r"(?m)^\d+\|(.*)", p)]) == sorted(l for l in BOOK.split("\n") if l) and "CHECK" not in out2, (out, out2, len(done), len(rest.reading)))
t("a name after Dr. or Mr. is one, and the title alone is none", slips.capitals(["Dr. Bull smiled.", "Mr Bull rose.", "Dr. Worm sat.", "Mr. Worm ate.", "Then Bull ran."]).keys() == {"Bull", "Worm"}, slips.capitals(["Dr. Bull smiled.", "Mr Bull rose.", "Dr. Worm sat.", "Mr. Worm ate.", "Then Bull ran."]))
Q = [("The Jackal ran home.", "แจ็กคัลวิ่งกลับบ้าน")] + [("x", "y")] * 9
t("a mend does not give a word of the whole text another form in one line", not slips.mended(Q, "1|แจ็กคัลวิ่ง|หมาไนวิ่ง", {}, [], slips.borrowed(["แจ็กคัลวิ่ง"] * 3)) and slips.mended(Q, "1|แจ็กคัลวิ่ง|หมาไนวิ่ง", {}, []))
Z = [("He was innocent or guilty.", 'เขา "ไร้เดียงสาหรือผิด" ก็ได้'), ("Dr. Bull sat.", "ดร. บูลล์นั่ง")]
for said, want in (("1|innocent or guilty|ไร้เดียงสาหรือผิด|บริสุทธิ์หรือผิด", 'เขา "บริสุทธิ์หรือผิด" ก็ได้'), ("1|ไร้เดียงสา\n1|บริสุทธิ์", 'เขา "บริสุทธิ์หรือผิด" ก็ได้'), ("1|innocent|ไร้เดียงสา\n\n1|innocent|บริสุทธิ์", 'เขา "บริสุทธิ์หรือผิด" ก็ได้'),
                   ('1|"ไร้เดียงสา"=|"บริสุทธิ์"', 'เขา "บริสุทธิ์หรือผิด" ก็ได้'), ('1|"ไร้เดียงสาหรือผิด"|บริสุทธิ์หรือผิด', 'เขา "บริสุทธิ์หรือผิด" ก็ได้'), ("1|ไร้เดียงสา", None)):
    t(f"the forms in which faults are named: {said}", slips.mended(Z, said, {}, []).get(Z[0][0]) == want, slips.mended(Z, said, {}, []))
t("the reader is told the one spelling of a name that is written otherwise", slips.reading(Z, {"Bull": "บูล"}).startswith("NAMES\nBull=บูล\n\nBLOCKS\n1|") and "NAMES" not in slips.reading(Z, {"Bull": "บูลล์"}))
t("a mend does not respell a fixed name that stands in the line twice", not slips.mended([("Bull saw Bull.", "บูลเห็นบูลนั้น")], "1|เห็นบูล|เห็นบูลล์", {"Bull": "บูล"}, ["บูล"]))
t("two wordings for the user to choose from are no mend", not slips.mended([("dishonest", "ซื่อสัตย์ต่ำ")], "1|ซื่อสัตย์ต่ำ|ไม่ซื่อสัตย์/คดโกง", {}, []))
# ---- the form in many short requests
t("short requests are the usual form for another AI", WAS is True)
job.SHORT = True
ai = AI(good); ai.names = "Alice=อลิซ"; ai.reads, ai.how = {"x": 1}, []
plain = ai.call; ai.call = lambda system, prompt, timeout, most=None, reading=False: (ai.how.append(reading), plain(system, prompt, timeout))[1]
out, made = run(ai, BOOK); asked = [p for s, p in ai.sent[1:]]; whole = [l for l in BOOK.split("\n") if l]
numbered = lambda p: re.findall(r"(?m)^\d+\|(.*)", p)
t("short requests: every line once, none longer than it may be, nothing read again, and the AI may think a little", sorted(l for p in asked for l in numbered(p)) == sorted(whole) and all(sum(map(len, numbered(p))) <= book.FEW for p in asked) and len(asked) > 4 and not ai.reading and all(ai.how[1:]) and not ai.how[0] and "CHECK" not in out and "covers the whole file" in out, (out, len(asked), ai.how))
t("short requests: the text just before is shown, and the fixed names", all(("BEFORE\n" in p) != (numbered(p)[0] == whole[0]) and "Alice=อลิซ" in p for p in asked) and all(whole[whole.index(numbered(p)[0]) - 1] in p for p in asked if numbered(p)[0] != whole[0]), asked[:2])
ai = AI(lambda l, again, p: good(l, 0, p).replace("กลับบ้าน", "กลัืบบ้าน") if "day 107" in l and not again else good(l, 0, p)); out, made = run(ai, BOOK); t("short requests: a garbled word is asked for again and mended", "กลัืบ" not in made and "CHECK" not in out and len(ai.sent) == len(asked) + 2, out)
job.SHORT = False
print(f"slips {ok} ok {bad} bad"); sys.exit(bool(bad))
