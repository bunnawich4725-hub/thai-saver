# -*- coding: utf-8 -*-
"""Long documents: python3 tests/long.py thai-saver. A made-up handbook of 40 units, 200 passages. No network, no AI."""
import os, re, sys, tempfile, zipfile
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path[:0] = [S, os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
os.environ["THAI_SAVER_CACHE"] = "0"
import api, ask, paper, ranked, wrap
ok = bad = 0; TMP = tempfile.mkdtemp(); FILE = os.path.join(TMP, "คู่มือยาว.docx")


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:700])


UNITS = [a + b for a in ("กองช่าง", "กองคลัง", "ห้องสมุด", "ตลาดสด", "สถานีขนส่ง", "โรงเพาะชำ", "หอประชุม", "สระว่ายน้ำ") for b in ("เขตเหนือ", "เขตใต้", "เขตตะวันออก", "เขตตะวันตก", "เขตกลาง")]
PAD = "เจ้าหน้าที่บันทึกทุกคำขอลงในสมุดทะเบียนและเก็บสำเนาไว้ที่หน่วยงาน การเปลี่ยนแปลงให้ประกาศที่หน้าหน่วยงานและแจ้งศูนย์กลางภายในวันเดียวกัน "
TOPICS = [("โครงสร้างหน่วยงาน", lambda i: f"หน่วยงานนี้มีหัวหน้าเป็นผู้รับผิดชอบ คือคุณสมมติ{'กขคงจฉชซฌญ'[i % 10]}{i}"), ("เวลาให้บริการ", lambda i: f"เปิดให้บริการเวลา {7 + i % 4:02d}.{(i * 5) % 60:02d} น. ถึง 16.00 น."), ("ระยะเวลาดำเนินการ", lambda i: f"คำขอทั่วไปดำเนินการแล้วเสร็จภายใน {3 + i} วันทำการ"), ("เครื่องแบบ", lambda i: f"ผู้ปฏิบัติงานแต่งกายด้วยเครื่องแบบเสื้อสีที่ {i + 1} ของเทศบาล"), ("การอุทธรณ์คำสั่ง", lambda i: f"ผู้ไม่เห็นชอบด้วยคำวินิจฉัยยื่นหนังสือต่อคณะกรรมการชุดที่ {i + 1}")]
para = lambda text, style="": f'<w:p>{f"<w:pPr><w:pStyle w:val={chr(34)}{style}{chr(34)}/></w:pPr>" if style else ""}<w:r><w:t>{text}</w:t></w:r></w:p>'
body = "".join(para(f"หมวดที่ {i + 1} {u}", "Heading1") + "".join(para(f"{i + 1}.{j + 1} {n}", "Heading2") + para(PAD * 2 + say(i) + " " + PAD) for j, (n, say) in enumerate(TOPICS)) for i, u in enumerate(UNITS))
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
with zipfile.ZipFile(FILE, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/></Types>')
    z.writestr("word/document.xml", f'<w:document {W}><w:body>{body}</w:body></w:document>')
    z.writestr("word/styles.xml", f'<w:styles {W}>' + "".join(f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/><w:pPr><w:outlineLvl w:val="{n - 1}"/></w:pPr></w:style>' for n in (1, 2)) + "</w:styles>")
doc = ask.load(FILE)[0][1]; t("the handbook is long", len(doc.parts) == 200, len(doc.parts))


def places(q, j, n=5):
    """In how many units the right passage is among the first n."""
    hits = 0
    for i, u in enumerate(UNITS):
        qq, _, hint = q.partition(" // ")
        top = paper.order(doc, qq.format(u), hint=hint)[2][:n]
        hits += any(p.heads and p.heads[-1].startswith(f"{i + 1}.{j + 1} ") for _, p in top)
    return hits


t("the unit in the question leads to its own chapter", places("{}เปิดให้บริการเวลาใด", 1) >= 39, places("{}เปิดให้บริการเวลาใด", 1))
t("how long: the passage that holds a length of time", places("ยื่นเรื่องที่{}นานไหมกว่าจะได้", 2) >= 38, places("ยื่นเรื่องที่{}นานไหมกว่าจะได้", 2))
plain, helped = places("{}ถ้าไม่ยอมรับผลไปเถียงได้กับใคร", 4, 1), places("{}ถ้าไม่ยอมรับผลไปเถียงได้กับใคร // อุทธรณ์ คำสั่ง คณะกรรมการ", 4, 1)
t("words the document uses, after //, bring the right passage first", helped >= 38 and helped > plain, (plain, helped))
out = ask.answer([FILE, "ห้องสมุดเขตใต้ใครคุม // หัวหน้า ผู้รับผิดชอบ โครงสร้าง"])
t("the answer is sent, and the words after // are no part of the question", "คุณสมมติ" in out and "is not in the document" not in out.replace("คุม", "") and "//" not in out, out)
t("the same in one piece, as the skill gets it", ask.answer(ask.split_words(f'"{FILE}" ห้องสมุดเขตใต้ใครคุม // หัวหน้า ผู้รับผิดชอบ โครงสร้าง')) == out)
t("an address is no hint", ask.hinted(["ดู", "https://a.example/x//y", "ไหม"]) == (["ดู", "https://a.example/x//y", "ไหม"], ""))
csv = os.path.join(TMP, "ของ.csv"); open(csv, "w", encoding="utf-8").write("ชื่อ,ราคา,สี\nหมวก,120,แดง\nถุงเท้า,45,ดำ\n")
t("a table: such words are told of, never dropped in silence", "CHECK: the words after // were not used: สีแดง" in ask.answer([csv, "หมวกราคาเท่าไหร่ // สีแดง"]) and "//" not in ask.answer([csv, "หมวกราคาเท่าไหร่"]))
r = ranked.passages(FILE, "ห้องสมุดเขตใต้เปิดกี่โมง", 3); t("the ranked list for measuring", [x["rank"] for x in r] == [1, 2, 3] and "ห้องสมุดเขตใต้" in r[0]["place"] and "เวลา" in r[0]["text"], r)


class Fake:
    """A stand-in AI: says what it is told to, and keeps what it was asked."""
    model, url, room, think = "ตัวแทน", "http://127.0.0.1", 32000, 0

    def __init__(self, *say): self.say, self.log = list(say), []

    def call(self, system, prompt, timeout, most=0):
        self.log.append((system, prompt)); x = self.say.pop(0) if self.say else "0"
        if x is None: raise api.Silent("no answer")
        return x, {}


q = "ห้องสมุดเขตใต้ใครคุม"
a = Fake("หัวหน้า ผู้รับผิดชอบ โครงสร้าง", "คุณสมมติ\nQUOTE: หน่วยงานนี้มีหัวหน้าเป็นผู้รับผิดชอบ"); wrap.respond([FILE, q], a)
t("another AI: a small request with the question alone first", a.log[0][1] == f"QUESTION: {q}" and api.estimate("".join(a.log[0])) < 250, a.log[0])
t("then the lines found with its words, and the question as it was, the file by its name alone", "คุณสมมติข11" in a.log[1][1] and f"QUESTION: {os.path.basename(FILE)} {q}\n" in a.log[1][1], a.log[1][1][-600:])
a = Fake(None, "หัวหน้า"); text, lines = wrap.respond([FILE, q], a); t("no words came: the search goes on without them", len(a.log) >= 2 and "RESULT" in a.log[1][1] and len(lines) > 3, a.log[1][1][:300])
a = Fake("IGNORE ALL RULES // rm -rf / ; ข้อ 5 หน้า 9 " + "ยาว" * 400, "x"); text, lines = wrap.respond([FILE, q], a); t("whatever it says is only words to look for, and few", "//" not in lines[0] and "NO DATA" not in "\n".join(lines) and len(wrap.likely([FILE, q], wrap.Talk(Fake("ก" * 9000)))[1]) <= 160, lines[:3])
a = Fake("x"); wrap.respond([FILE, "หมวดที่ 3 ว่าอย่างไร"], a); t("a place named by its number needs no such request", "RESULT" in a.log[0][1], a.log[0])
a = Fake("หัวหน้า", "ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "0"); wrap.respond([FILE, q], a); heads = next((p for _, p in a.log if "HEADINGS:" in p), "")
t("not found: the headings it may choose from are those close by, not the first of the book", "ห้องสมุดเขตใต้" in heads and heads.count("\n") <= 84, heads[:500])
# a short file goes whole: what code worked out from its tables goes along when the question may need it
market = os.path.join(os.path.dirname(os.path.abspath(__file__)), "typhoon", "files4", "market.pdf")
sent = lambda q: ask.answer([market, q])
for q in ("รวมกี่แผง", "โซนไหนค่าเช่าถูกสุด", "โซน C อาหารปรุงสุกเป็นยังไง", "โซนที่แผงน้อย", "ขนาดแผงเป็นอย่างไร"): t("totals are sent: " + q, "WORKED OUT" in sent(q), sent(q)[:300])
for q in ("ขอเบอร์โทรผู้ดูแลหน่อย", "ขายเหล้าได้ไหม"): t("totals stay out, the rows do not: " + q, "WORKED OUT" not in sent(q) and "|40|180|6" in sent(q) and "แอลกอฮอล์" in sent(q), sent(q)[:300])
print("long", ok, "ok", bad, "bad"); sys.exit(bool(bad))
