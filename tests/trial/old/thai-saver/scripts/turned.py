# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""Whether an answer turns around the very words it quotes: must for need not, at least for at most, the ceiling for the rate.

Both texts are Thai and one rests on the other, so what is compared is small: the word that stands at a figure, what may or
must be done, who does it, one word against its opposite. The kinds are those of de Marneffe and others (Finding
Contradictions in Text, 2008): negation, opposites and figures can be held side by side by rules, a figure only beside its own
unit and name; what follows from knowledge of the world can't. Whatever can be read in two ways is left alone: a right answer
that is doubted costs more than one that is missed.
"""
import re

from dates import month_of
from figures import DIGITS
from words import BUT, MONTHS, SMALL_NUMBERS, WEEKDAYS

ONES = {w: str(n) for n, w in enumerate(SMALL_NUMBERS.split("|"), 1)}
ONLY = "เฉพาะ(?!เจาะจง|กิจ)|เท่านั้น"
LIMIT = [("most", "ไม่(?:ได้|ควร|ให้|ต้อง)?เกิน|ไม่มากกว่า|ไม่สูงกว่า|สูงสุด|มาก(?:ที่)?สุด|อย่างมาก|เพดาน|เต็มที่|จำกัด(?:ไว้)?"), ("least", "อย่างน้อย|ขั้นต่ำ|ไม่น้อยกว่า|ไม่ต่ำกว่า|ตั้งแต่"),
         ("under", "(?<!ไม่)(?:ต่ำกว่า|น้อยกว่า)|ไม่ถึง|ไม่ครบ|เบากว่า|สั้นกว่า|เตี้ยกว่า"), ("over", "(?<!ไม่)(?:เกิน(?!ไป)|มากกว่า|สูงกว่า)|หนักกว่า|นานกว่า|ยาวกว่า")]
AFTER_UNIT = [("least", "ขึ้นไป|เป็นต้นไป|เป็นอย่างน้อย"), ("most", "ลงมา|ลงไป|เป็นอย่างมาก")]
AGAINST = {frozenset(x) for x in (("most", "least"), ("over", "under"))}  # never both true
EXCEPT = "ยกเว้น|เว้นแต่|เว้นเสียแต่|นอกจาก"
BORDER = {frozenset(x) for x in (("most", "over"), ("least", "under"))}  # the two sides of one border: over 20 kg costs more, and: up to 20 kg does not
TOP = re.compile("สูงสุด|มาก(?:ที่)?สุด|ไม่เกินเท่า|เพดาน")
RANGE = re.compile(r"(\d+(?:\.\d+)?)[ก-๙.]{0,12}?(?:ถึง|-|–)(\d+(?:\.\d+)?)")
STOP = "(?<!อ)งด(?!งาม|[ัิีึืุูาะ])"  # not the end of เครื่อง before ดื่ม
NAY = re.compile("ห้าม|" + STOP + "|ปฏิเสธ|เพิ่มเติม|(?:เสีย|คิด|จ่าย|เก็บ)\\S{0,12}เพิ่ม|ปรับ(?!ปรุง|อากาศ|ราคา|ขึ้น|ลด)|ตัดสิทธิ์|หมดสิทธิ์|(?:ไม่|มิ)(?!เกิน|มากกว่า|สูงกว่า|น้อยกว่า|ต่ำกว่า|ถึง\\d|ถึงกำหนด|ครบ\\d)")
SPAN = r"วัน(?!ที่)|เดือน|ปี|ชั่วโมง|นาที|สัปดาห์|วินาที"
PER = r"(ปี|เดือน|สัปดาห์|วัน|คืน|ชั่วโมง|นาที|ครั้ง|เที่ยว|รอบ|คน|ตัว|ชิ้น|คัน|ห้อง|หลัง|ใบ|งวด|กิโลกรัม|กิโลเมตร|ลิตร|ตารางเมตร|หน่วย|ทริป|โครงการ|ขั้นตอน|รายการ|ราย|แผ่น|เล่ม|มื้อ|เครื่อง|ครอบครัว|ครัวเรือน|หุ้น|กล่อง|ถุง)"
SUM = re.compile("รวม(?:กัน|ทั้งหมด|ทั้งสิ้น|แล้ว|$)|ทั้งหมด|ทั้งสิ้น")
SIDES = [("ผู้ว่าจ้าง", "ผู้รับจ้าง"), ("ผู้ให้เช่า", "ผู้เช่า"), ("นายจ้าง", "ลูกจ้าง"), ("ผู้ซื้อ", "ผู้ขาย"), ("ผู้ให้กู้", "ผู้กู้"), ("ผู้โอน", "ผู้รับโอน")]
OPPOSITE = [(re.compile(a), re.compile(b)) for a, b in (
    ("เพิ่มขึ้น|สูงขึ้น|แพงขึ้น|มากขึ้น|โตขึ้น|ปรับขึ้น|ราคาขึ้น|^ขึ้น", "ลดลง|ต่ำลง|ถูกลง|น้อยลง|ปรับลด|หดตัว|ลดราคา"), ("ระงับ|พัก(?:สิทธิ|ใช้|งาน|การ|ใบ)|ชั่วคราว", "เพิกถอน|ยกเลิก|ถาวร|พ้น(?:จาก|สภาพ)|ไล่ออก|ให้ออก|ตลอดไป|หมดสภาพ"),
    ("(?:ไม่|มิได้|ไม่ได้)รวม(?!กัน)|แยกต่างหาก|คิดแยก", "(?<!ไม่)(?<!ได้)รวม(?!กัน|ทั้ง|แล้วไม่|แล้วต้อง|เป็น)"), ("กำไร", "ขาดทุน"), ("(?:ไม่(?:ต้อง)?(?:เสีย|จ่าย|คิด|เก็บ)|ปลอด)(?=ค่า|เงิน)|ไม่มีค่าใช้จ่าย|ฟรี", "(?<!ไม่)(?:ต้อง(?:เสีย|จ่าย|ชำระ)|(?<!ต้อง)เสียค่า|เก็บค่า|คิดค่า)|\\dบาท"), ("ซ้าย", "ขวา"), ("(?<!ภาย)(?<!ข้าง)ในเวลา(?:ทำการ|งาน|ราชการ)", "นอกเวลา"), ("ด้านหน้า|ข้างหน้า", "ด้านหลัง|ข้างหลัง"), ("ชั้นบน|ด้านบน", "ชั้นล่าง|ด้านล่าง"),
    ("(?<!ไม่)(?<!ไม่ได้)อนุมัติ", "ไม่(?:ได้)?อนุมัติ|ปฏิเสธ"), ("(?<!ไม่)สมัครใจ", "บังคับ"))]
OPEN, SHUT = re.compile("เปิด"), re.compile("(?<!เ)ปิด")
LONG = 2000  # letters read of an answer or its quotes: rules that hold every figure against every other are for sentences, not for pages
PIECE = 4  # letters that count as shared


def flat(s):
    """Digits as 1 2 3, small numbers in words as digits, no space beside a figure, so that what belongs to it stands at it."""
    s = re.sub(r"\[.*?\]", " ", s.translate(DIGITS).replace("ํา", "ำ"))
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s)
    s = re.sub(rf"({SMALL_NUMBERS})(?=\s*(?:{SPAN}|บาท|คน|ครั้ง|ชิ้น|คืน|ใบ))(?<!ที่)", lambda m: ONES[m[1]], s)
    s = re.sub(r"ร้อยละ\s*(\d[\d.]*)", r"\1%", s).replace("เปอร์เซ็นต์", "%")
    return re.sub(r"\s*(\d+(?:\.\d+)*)[ \t]*", r"\1", s)


def clauses(s):
    return [c for c in re.split(rf"\s+|[;\n]|(?={BUT}|(?<!รวม)แต่(?!ละ|ง)|ส่วน(?!ลด|ตัว|กลาง|รวม)|หาก|(?:และ|โดย)(?:ผู้(?=ว่าจ้าง|รับจ้าง|ให้เช่า|เช่า|ซื้อ|ขาย|ให้กู้|กู้|โอน|รับโอน)|นายจ้าง|ลูกจ้าง)|และผู้|และนาย|และลูก)", s) if c and c.strip()]


def pieces(s):
    s = re.sub(r"[^ก-๙a-z]", " ", s.lower())
    return {w[i:i + PIECE] for w in s.split() for i in range(len(w) - PIECE + 1)}


def at(text, words):
    """The name of the last of some patterns in a text."""
    found = [(m.end(), n) for n, p in words for m in re.finditer(p, text)]
    return max(found)[1] if found else ""


class Figure:
    """A figure and what stands at it."""
    def __init__(self, m, clause, before, after):
        self.n, self.clause, self.unit = m[0], clause, (re.match(r"%|[ก-๙]{1,12}|°?[a-z]+", after) or [""])[0]
        near = before[-28:]
        self.limit = at(after[:26], [(n, rf"^[ก-๙%]{{0,14}}?(?:{p})") for n, p in AFTER_UNIT]) or at(near, LIMIT)
        self.per = {x for x in re.findall(PER + "ละ", before[-30:]) + re.findall(r"^[^\d]{0,12}?(?:ต่อ|/)" + PER, after)}
        self.each = bool(re.search("แต่ละ", near)) or bool(re.search(r"[ก-๙]ละ", before[-24:]))
        self.sum = bool(SUM.search(near))
        self.label = before


def figures(s):
    out = []
    for c in clauses(s):
        last = 0
        for m in re.finditer(r"\d+(?:\.\d+)*", c):
            out.append(Figure(m, c, c[last:m.start()], c[m.end():]))
            if len(out) > 1 and out[-2].clause == c and out[-2].per and not out[-1].per and re.fullmatch(r"[ก-๙]{0,8}(?:เป็น|เหลือ|ถึง)|-|–", c[last:m.start()]):
                out[-1].per = out[-2].per  # จากตารางเมตรละ 45 บาทเป็น 40 บาท
            last = m.end()
    return out


KINDS = [r"บาท|ล้าน", SPAN + "|ขวบ", "%", r"น\.|โมง|นาฬิกา|^\.|^ถึง\d", "คน|ราย|ท่าน", "กิโลเมตร|เมตร|เซน|กม|ซม", "กิโลกรัม|กรัม|ตัน|กก"]
kind = lambda f: next((i for i, k in enumerate(KINDS) if re.match(k, f.unit)), f.unit[:3]) if not re.fullmatch(r"\d{1,2}\.\d\d", f.n) else 3


def limits(said, told, answer, quote):
    """At least for at most; and over 7 kg may, where over 7 kg may not."""
    for a in said:
        for q in told:
            if a.n != q.n or not a.limit or not q.limit or a.limit == q.limit:
                continue
            two = frozenset((a.limit, q.limit))
            same = len(NAY.findall(a.clause)) % 2 == len(NAY.findall(q.clause)) % 2
            if two in AGAINST or two in BORDER and same and len(pieces(a.clause) & pieces(q.clause)) >= 4:
                if not any(x.n == a.n and x.limit in (a.limit, "") for x in told if x is not q):
                    return f"เอกสารใช้ {a.n} เป็นขอบเขตคนละด้านกับคำตอบ"
    return ""


def when(said, told, answer, quote):
    """Before for after, and a wait for a term: within 30 days, and only after 30 days."""
    def way(f, s):
        i = s.find(f.clause) if f.clause in s else 0
        near = s[max(0, s.find(f.n, i) - 24):s.find(f.n, i)]
        within = bool(re.search("ภายใน|ไม่เกิน", near))
        before = bool(re.search("ก่อน(?!จึง|ถึง|หน้านี้|แล้ว|\\s*$)|ล่วงหน้า", s))
        later = bool(re.search("หลัง(?!คา|บ้าน|ละ)|พ้น(?!จาก)|ผ่านไป", s))
        waits = bool(re.search("(?:หลัง(?:จาก)?|พ้น|ผ่านไป|รอ(?:ให้)?(?:ครบ|พ้น)?)$", near))
        return within, before, later, waits
    for a in said:
        for q in told:
            if a.n != q.n or not re.match(SPAN, q.unit) or not re.match(SPAN, a.unit):
                continue
            aw, ab, al, await_ = way(a, answer)
            qw, qb, ql, qwait = way(q, quote)
            nay = bool(NAY.search(quote)) != bool(NAY.search(answer))
            if qb and not ql and al and not ab or ql and not qb and ab and not al and not aw:
                return "ก่อนกับหลังสลับกัน"
            if not nay and (qw and not aw and await_ or ql and not qw and not qb and aw):
                return f"เอกสารกับคำตอบใช้ {a.n} {q.unit[:8]} คนละแบบ คือภายในกำหนด กับหลังพ้นกำหนด"
            if qwait and await_ and nay and re.search("(?<!ไม่)ได้", answer) and not NAY.search(answer):
                return f"หลัง {a.n} {q.unit[:8]} เอกสารไม่ให้ทำ แต่คำตอบว่าได้"
    return ""


def per(said, told, answer, question):
    """A day's rate for a year's, one step's for all of them, and the ceiling given as the rate."""
    asks = set(re.findall(PER + "ละ(?:เท่า|กี่)", question))
    for a in said:
        some = [q for q in told if q.n == a.n]
        if not some:
            continue
        mine = a.per or (asks if len(said) == 1 else set())
        theirs = set().union(*(q.per for q in some))
        long = [{x for x in some if re.match(SPAN, x)} for some in (a.per, theirs)]  # เดือนละ 5 บาทต่อเล่ม for วันละ 5 บาทต่อเล่ม
        if a.per and theirs and not a.per & theirs or all(long) and not long[0] & long[1]:
            return f"เอกสารคิด {a.n} ต่อ{'/'.join(sorted(theirs))} แต่คำตอบว่าต่อ{'/'.join(sorted(a.per))}"
        if mine and not theirs and any(mine & q.per and kind(q) == kind(some[0]) for q in told if q.n != a.n):
            return f"{a.n} ในเอกสารไม่ใช่อัตราต่อ{'/'.join(sorted(mine))}"
        if any(q.sum for q in some) and (a.each or a.per) and not a.sum or a.sum and not any(q.sum for q in some) and theirs:
            return f"เอกสารกับคำตอบใช้ {a.n} คนละแบบ คือรวมทั้งหมด กับแต่ละหน่วย"
    top = TOP.search(question)
    for a in said:
        some = [q for q in told if q.n == a.n]
        if some and (a.limit == "most" or top and len(said) == 1) and not any(q.limit for q in some) and any(q.limit == "most" and kind(q) == kind(some[0]) for q in told):
            return f"{a.n} ในเอกสารไม่ใช่เพดาน"
    return ""


def swapped(said, told):
    """500 points for 100 baht, where the quote has 100 points for 500 baht: a figure with the unit of the other."""
    for a in said:
        mine = {q.unit[:3] for q in told if q.n == a.n}
        if len(a.unit) > 2 and mine and all(len(u) > 2 for u in mine) and a.unit[:3] not in mine and any(q.unit[:3] == a.unit[:3] and q.n != a.n for q in told) and any(b.unit[:3] in mine and b.n != a.n and any(q.n == b.n for q in told) for b in said):
            return f"{a.n} ในเอกสารเป็นจำนวนของหน่วยอื่น ไม่ใช่{re.match('[ก-๙]*', a.unit)[0][:8]}"
    return ""


def named(said, told, answer, question):
    """The figure of another thing in the same sentence: the child's price for the grown-up's."""
    given = {a.n for a in said}
    for a in said:
        own = [q for q in told if q.n == a.n]
        if len(own) != 1:
            continue
        own, about = own[0], pieces(a.label)
        if own.limit == "over" and a.limit == "most" and NAY.search(own.clause):
            continue  # ห้ามเกิน 6 งวด is ไม่เกิน 6 งวด
        if own.limit and (a.limit == own.limit or own.limit == "most" and TOP.search(question)):
            continue
        rivals = [q for q in told if q.n != a.n and kind(q) == kind(own) and q.clause != own.clause or q.n not in given and q.clause == own.clause and kind(q) == kind(own) and pieces(q.label) - pieces(own.label)]
        asked, ends = pieces(question), RANGE.search(own.clause)
        for r in rivals:
            if ends and {r.n, own.n} == set(ends.groups()) or own.clause == r.clause and re.search(rf"{r.n}[ก-๙]{{0,8}}(?:เป็น|เหลือ){own.n}(?!\d)", own.clause):
                continue  # จาก 45 บาทเป็น 40 บาท: one thing, then and now
            mine, theirs = pieces(own.label if own.clause == r.clause else own.clause), pieces(r.label if own.clause == r.clause else r.clause)
            for words, sure in ((about, 2), (asked, 3)):
                if words is asked and (r.n in given or about & (mine - theirs)):
                    continue
                if len(words & (theirs - mine)) >= max(sure, 2 * len(words & (mine - theirs)) + 1):
                    return f"{a.n} ในเอกสารเป็นของเรื่องอื่น ส่วนเรื่องที่ถามอยู่ข้าง {r.n}"
        if ends and len(given) == 1 and ends[1] != ends[2]:
            if a.n == ends[1] and re.search("(?<!เ)ปิด|เลิก|สิ้นสุด|ถึงกี่|หมด", question) and not re.search("เปิด|เริ่ม", question) or a.n == ends[2] and re.search("เปิด|เริ่ม", question) and not re.search("(?<!เ)ปิด|เลิก|ถึงกี่", question):
                return f"{a.n} เป็นอีกปลายหนึ่งของช่วงที่ถาม"
    return ""


NEED_NOT = "ไม่(?:จำเป็น)?(?:ต้อง)(?!การ)|ไม่จำเป็น|ไม่บังคับ|หรือไม่ก็ได้|ยกเว้นไม่ต้อง"
BANNED = "ห้าม|ไม่อนุญาต|ไม่ให้|" + STOP + "|ไม่ได้(?!รับ|ระบุ|กล่าว)|ไม่สามารถ|ต้องไม่|ไม่รับ|มิให้"
MUST = "(?<!ไม่)(?<!เป็น)ต้อง(?!การ|ไม่)"
MAY = "(?<!ไม่)(?<!ไม่สามารถ)ได้(?!รับ|แก่|แล้ว|เงิน|คนละ|วันละ|เดือนละ|ครั้งละ|\\d|ส่วน|คะแนน)|(?<!ไม่)อนุญาต|(?<!ไม่)สามารถ"
SAYS = [("need not", NEED_NOT), ("banned", BANNED), ("must", MUST), ("may", MAY)]
IF = re.compile(ONLY + "|เมื่อ|ถ้า|หาก|กรณี|หลัง|ก่อน|ภายใน|ไม่เกิน|" + BUT)


def duties(s):
    s, out = re.sub("(?:เท่าไหร่|เท่าไร)", "", s), set()
    for name, p in SAYS:
        if re.search(p, s):
            out.add(name)
            s = re.sub(p, " ", s)
    return out


def duty(answer, quote, question):
    """Must for need not, may for may not."""
    a = duties(answer)
    if len(a) != 1:
        return ""
    a = a.pop()
    bare = lambda s: pieces(re.sub("|".join(p for _, p in SAYS), " ", s))
    want = bare(answer) | bare(question)
    some = sorted(((len(want & bare(c)), -i, c) for i, c in enumerate(clauses(quote))), reverse=True)
    if not some or some[0][0] < 3 and len(some) > 1:
        return ""
    clause = some[0][2]
    q = duties(clause)
    if len(q) != 1 or len(some) > 1 and some[1][0] == some[0][0] and duties(some[1][2]) != q:
        return ""
    q = q.pop()
    if {a, q} == {"must", "need not"}:
        return "เอกสารว่าไม่ต้อง แต่คำตอบว่าต้อง" if q == "need not" else "เอกสารว่าต้อง แต่คำตอบว่าไม่ต้อง"
    if (a == "may" or a == "must" and re.search("ห้าม|ไม่อนุญาต", clause) and len(bare(answer) & bare(clause)) >= 4) and q == "banned" and not re.search(IF, quote) and not NAY.search(answer):
        return "เอกสารห้ามหรือปฏิเสธ แต่คำตอบว่า" + ("ได้" if a == "may" else "ต้อง")
    if a == "banned" and q == "may":
        cond = re.search(rf"(?:{IF.pattern})(.*)", quote)
        rest = pieces(cond[1]) if cond else set()
        flat_no = (re.search("ห้าม|ไม่อนุญาต", answer) or len(bare(question) - bare(quote)) <= 4) and len(bare(answer) & bare(clause)) >= 4 and not rest & pieces(answer + " " + question)
        limit = re.search(r"ได้(?:ไม่เกิน|สูงสุด|มากสุด)\d", clause) and not re.search(r"\d", question + answer) and pieces(re.sub("|".join(p for _, p in SAYS), " ", answer)) <= pieces(clause)
        if limit or not cond and not re.search("โดย", quote) or rest and len(rest & pieces(question)) >= 0.6 * len(rest) or flat_no:
            return "เอกสารว่าได้ แต่คำตอบว่าไม่ได้"
    m = re.search("อาจ(?!ารย์)([ก-๙]{4})", quote)
    if m and "ต้อง" + m[1] in answer:
        return "เอกสารว่าอาจ แต่คำตอบว่าต้อง"
    return ""


def scope(answer, quote, question):
    """Every case for only this case, and only for except."""
    held = re.compile(ONLY + "|" + BUT)
    every = re.search("ทุก[ก-๙]{2,}|ทั้งหมดไม่มีข้อยกเว้น|เสมอ", answer)
    if every and held.search(quote) and not held.search(answer) and not every[0][:6] in quote and "ทุก" not in question:
        return "เอกสารมีเงื่อนไขหรือข้อยกเว้น แต่คำตอบว่าทุกกรณี"
    if re.search(ONLY + "|บาง(?=ประเภท|ชนิด|ส่วน|ราย|คน|วัน|สาขา)", answer) and "ทุก" in quote and not held.search(quote):
        return "เอกสารว่าทุกอย่าง แต่คำตอบว่าเฉพาะบางอย่าง"
    answer = re.sub(r"^\s*ไม่ได้[\s,]*(?=(?:จะ)?ต้อง)", "", answer) if re.search("ได้(?:ต่อ)?เมื่อ|ก็ต่อเมื่อ|ต้อง", quote) else answer  # ไม่ได้ ต้องแจ้งก่อน is ได้เมื่อแจ้งก่อน
    two = [re.search(EXCEPT, x) for x in (answer, quote)]
    if all(two) and len(NAY.findall(answer[:two[0].start()])) % 2 != len(NAY.findall(quote[:two[1].start()])) % 2 and len(pieces(answer[two[0].end():]) & pieces(quote[two[1].end():])) >= 3 and len(pieces(answer[:two[0].start()]) & pieces(quote[:two[1].start()])) >= 3:
        return "กฎกับข้อยกเว้นสลับกัน"
    m = re.search(rf"(?:{EXCEPT})(?:กรณี|สำหรับ)?(.+)", quote)
    if m:
        out = pieces(m[1].split()[0] if m[1].split() else "")
        nay = bool(NAY.search(quote[:m.start()])) == bool(NAY.search(answer))
        only = re.search(rf"เฉพาะ(?:กรณี|เมื่อ|ถ้า)?([^\s]+)", answer)
        if only and nay and out and len(pieces(only[1]) & out) >= 0.6 * len(out):
            return "เอกสารว่ายกเว้น แต่คำตอบว่าเฉพาะ"
        if nay and not held.search(answer) and out and len(pieces(question) & out) >= 0.7 * len(out) and not figures(quote[m.start():]):
            return "สิ่งที่ถามเป็นข้อยกเว้นในเอกสาร แต่คำตอบใช้กฎทั่วไป"
    return ""


def sooner(answer, quote):
    if not re.search("แล้วแต่", quote):
        return ""
    ways = [("ก่อน", "(?:ถึง|เกิด|ครบ|มา)[ก-๙]{0,4}ก่อน|เร็วกว่า"), ("หลัง", "(?:ถึง|เกิด|ครบ|มา)[ก-๙]{0,4}(?:หลัง|ช้า)|ช้ากว่า|หลังสุด|ทั้งสองอย่าง"), ("ต่ำกว่า", "ต่ำกว่า|น้อยกว่า"), ("สูงกว่า", "สูงกว่า|มากกว่า")]
    q, a = ({n for n, p in ways if re.search(p, s)} for s in (quote[quote.index("แล้วแต่"):], answer))
    return f"เอกสารว่าแล้วแต่อย่างที่{q.pop()} แต่คำตอบว่าอย่างที่{a.pop()}" if len(q) == len(a) == 1 and q != a else ""


def around(answer, quote):
    """Before the meal for after the meal: the same words behind the other of the two."""
    for one, other in (("ก่อน", "หลัง"), ("หลัง", "ก่อน")):
        for m in re.finditer(other + r"(?:จาก)?(?!จาก|นั้น|ละ|คา|บ้าน)([ก-๙\d]{4,8})", answer):
            there = re.search(one + "(?:จาก)?" + re.escape(m[1]), quote)
            if there and bool(NAY.search(answer)) == bool(NAY.search(quote[:there.end()])) and not re.search(other + "(?:จาก)?" + re.escape(m[1]), quote) and one not in answer:
                return "ก่อนกับหลังสลับกัน"
    return ""


def denied(answer, quote):
    """What the quote says is not done, said to be done: คืนให้ for ไม่คืน."""
    if NAY.search(answer) or IF.search(answer) and not IF.search(quote) or re.search(EXCEPT, quote):
        return ""
    if {w for w in ("ก่อน", "หลัง", "ภายใน") if w in answer} - {w for w in ("ก่อน", "หลัง", "ภายใน") if w in quote}:
        return ""
    for m in re.finditer("(?:ไม่|มิ)(?!ได้|ต้อง|เกิน|มี|ใช่|น้อย|มาก|ต่ำ|สูง|ว่า|ครบ|ถึง|ควร|ให้|อาจ|สามารถ|เสีย|คิด|รวม|หมด)([ก-๙]{3})", quote):
        if re.match("(?:ยัง|จะ|บริษัท)?" + m[1], answer.strip()) and not re.search("(?<!ไม่)(?<!มิ)" + m[1], quote):
            return "เอกสารปฏิเสธ แต่คำตอบไม่ได้ปฏิเสธ"
    return ""


def opposite(answer, quote):
    for one, other in OPPOSITE:
        q, a = ((bool(one.search(s)), bool(other.search(s))) for s in (quote, answer))
        if q in ((True, False), (False, True)) and a == q[::-1]:
            w = (other if q[0] else one).search(answer)
            if not re.search("ไม่(?:ได้|มี)?$", answer[:w.start()]):
                return f"คำตอบว่า '{w[0]}' ซึ่งตรงข้ามกับในเอกสาร"
    if not re.search(rf"\d|วัน|เวลา|ถึง|{BUT}", quote):
        q, a = ((bool(OPEN.search(s)), bool(SHUT.search(s))) for s in (quote, answer))
        if q != a and True in q and True in a and not (all(q) or all(a)) and not NAY.search(answer):
            return "เปิดกับปิดสลับกัน"
    return ""


def dates(answer, quote, question):
    """Another month or day of the week than the quote names."""
    for name, find in (("เดือน", lambda s: {month_of(x) for x in re.findall(MONTHS + r"|[มกพสตธ]\.\s?[คพย]\.|เม\.\s?ย\.|มี\.\s?ค\.|มิ\.\s?ย\.", s)}), ("วัน", lambda s: set(re.findall(rf"(?:วัน)({WEEKDAYS})(?!ละ)", s)))):
        a, q = find(answer) - {None}, find(quote) - {None}
        if a and q and not a & q and not a <= find(question):
            return f"ชื่อ{name}ในคำตอบไม่ตรงกับในเอกสาร"
    return ""


def parties(answer, quote, question):
    """The buyer for the seller."""
    for two in SIDES:
        long = max(two, key=len)
        def seen(s):
            """[(place, which)]: ผู้เช่า inside ผู้ให้เช่า does not count."""
            return sorted((m.start(), x) for x in two for m in re.finditer(x, s))
        a, q = seen(answer), seen(quote)
        if not a or len({x for _, x in q}) < 2:
            continue
        start = lambda s: next((x for x in two if s.startswith(x)), "")
        if len({x for _, x in a}) == 2:
            if start(answer) and start(quote) and start(answer) != start(quote) and not re.search("ถูก|ได้รับ|จาก|โดย", answer + quote) and len(pieces(answer) & pieces(quote)) >= 6:
                return "สองฝ่ายสลับกัน"
            continue
        rid = lambda s: pieces(re.sub("|".join(two), " ", s))
        want, best = rid(answer) | rid(question), []
        for c in clauses(quote):
            who = seen(c)
            if who:
                best.append((len(want & rid(c)), who[0][1]))
        best.sort(reverse=True)
        if len(best) > 1 and best[0][0] >= best[1][0] + 2 and best[0][1] != a[0][1]:
            return f"ในเอกสารเรื่องนี้เป็นของ{best[0][1]} แต่คำตอบว่า{a[0][1]}"
    return ""


def turned(answer, quotes, question):
    """How an answer turns its quotes around, in Thai for the user; "" when nothing of the kind is seen."""
    answer, question = flat(answer[:LONG]), flat(question[:LONG])
    quote = flat(" ".join(quotes)[:LONG])
    said, told = figures(answer), figures(quote)
    return (sooner(answer, quote) or limits(said, told, answer, quote) or when(said, told, answer, quote) or per(said, told, answer, question) or swapped(said, told) or named(said, told, answer, question)
            or around(answer, quote) or denied(answer, quote) or opposite(answer, quote) or dates(answer, quote, question) or parties(answer, quote, question) or scope(answer, quote, question) or duty(answer, quote, question))
