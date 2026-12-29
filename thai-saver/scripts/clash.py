# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""Whether two files say different things about what is asked, told before an AI answers: 30 days in one and 45 in the other.

First the statements closest to the question in each file, then each held against those of the other files (as CLASH does for policies, arXiv
2611.36774: first the pairs, then a look at each; most of its false finds were a rule beside its exception, or two rules for two things). An older
edition, a draft or a cancelled one is no contradiction but outdated: the answer goes by the one in force, and both are named (the kinds of conflict of
arXiv 2506.08500). One amount in other units or digits is one amount. What may be about two things is not told.
"""
import re

from dates import month_of
from figures import DIGITS, norm
from turned import EXCEPT, duties, figures, flat, pieces
from words import MONTHS, WEEKDAYS

# (what is measured, the unit as written, how many of the smallest one it is)
SCALE = [(k, re.compile(u), n) for k, u, n in (
    ("time", "นาที", 1), ("time", "ชั่วโมง|ชม", 60), ("time", "วัน(?!ที่|จันทร์|อังคาร|พุธ|พฤหัส|ศุกร์|เสาร์|อาทิตย์)|คืน(?!เงิน|ของ)", 1440), ("time", "สัปดาห์|อาทิตย์", 10080), ("time", "เดือน", 43200), ("time", "ปี", 525600),
    ("money", "ล้านบาท", 1e6), ("money", "แสนบาท", 1e5), ("money", "หมื่นบาท", 1e4), ("money", "พันบาท", 1e3), ("money", "บาท|฿", 1), ("share", "%", 1),
    ("weight", "กิโลกรัม|กก|กิโล(?!เมตร)|โล(?!เมตร)", 1000), ("weight", "กรัม", 1), ("weight", "ตัน", 1e6), ("length", "กิโลเมตร|กม", 1e5), ("length", "ตารางเมตร|ตร", 1), ("length", "เมตร", 100), ("length", "เซน|ซม", 1), ("length", "มิลลิเมตร|มม", 0.1),
    ("volume", "มิลลิลิตร|มล", 1), ("volume", "ลิตร", 1000))]
CLOCK = re.compile(r"(?<!\d)([01]?\d|2[0-4])[.:]([0-5]\d)\s*(?:น\.?|นาฬิกา)?(?!\d|\s*(?:บาท|ล้าน|%|กิโล|กก|เมตร))")
SPOKEN = [(re.compile(a), f) for a, f in (
    (r"(\d{1,2})\s*โมงเช้า", lambda h: h), (r"บ่าย\s*(\d)\s*(?:โมง)?", lambda h: h + 12), (r"(\d)\s*ทุ่ม", lambda h: h + 18), (r"ตี\s*(\d)", lambda h: h), (r"(\d)\s*โมงเย็น", lambda h: h + 12), (r"(\d{1,2})\s*(?:นาฬิกา|น\.)", lambda h: h))]
DAY = re.compile(rf"(?<!\d)(\d{{1,2}})\s*({MONTHS})[ก-๙]*")
IDLE = re.compile("ได้|ให้|จะ|ของ|ที่|จาก|ภายใน|ไม่เกิน|อยู่|เป็น|คือ|ต้อง|สามารถ|ทุก|ต่อ|ใน|และ|ซึ่ง|โดย|มี|ตั้งแต่|อย่างน้อย|ไม่น้อยกว่า|ไม่ต่ำกว่า|ประมาณ|รวม|ราคา|จำนวน|เวลา|หลัง|ก่อน|ครั้ง|ละ|นี้|แล้ว|พร้อม|ทั้งหมด|ขึ้นไป|สูงสุด|กำหนด|ไว้|ว่า|กับ|เท่ากับ|ถึง|นับ|แต่|วัน|ปี|เดือน|บาท|[๐-๙\\d.,:/()\\-–“”\"'%]")
# of one row only one can be meant: a rule for grown-ups beside one for children is no contradiction
APART = [x.split("|") for x in (
    "เด็ก|ผู้ใหญ่|ผู้สูงอายุ|นักเรียน|นักศึกษา|คนทั่วไป|บุคคลทั่วไป|ชาวต่างชาติ|ต่างชาติ|พนักงาน|ลูกค้า|ผู้พักอาศัย|ผู้มาติดต่อ|ครู", "ชาย|หญิง", "วันธรรมดา|จันทร์ถึงศุกร์|จันทร์-ศุกร์|วันหยุด|เสาร์|อาทิตย์|นักขัตฤกษ์|เทศกาล",
    "รายวัน|รายสัปดาห์|รายเดือน|รายปี|รายครั้ง|ตลอดชีพ", "ขนาดเล็ก|ขนาดกลาง|ขนาดใหญ่|ไซซ์เล็ก|ไซซ์ใหญ่", "ลาป่วย|ลากิจ|พักร้อน|พักผ่อน|ลาคลอด|ลาบวช", "คืนช้า|เกินกำหนด|หาย|ชำรุด|เสียหาย", "ในประเทศ|ต่างประเทศ|ต่างจังหวัด|กรุงเทพ",
    "เช้า|กลางวัน|เย็น|กลางคืน|กะดึก", "ค่าน้ำ|ค่าไฟ|ค่าเช่า|ค่าส่วนกลาง|ค่าประกัน|ค่ามัดจำ|ค่าปรับ|ค่าสมัคร|ค่าเรียน|ค่าส่ง", "ด่วน|ธรรมดา", "รถยนต์|รถจักรยานยนต์|มอเตอร์ไซค์|รถบรรทุก|จักรยาน", "ใหม่|ต่ออายุ|เดิม", "เงินสด|โอน|บัตรเครดิต|ผ่อน", "ปลีก|ส่ง", "ครั้งแรก|ครั้งต่อไป|ครั้งที่สอง")]
COMMON = {"ผู้ใหญ่", "คนทั่วไป", "บุคคลทั่วไป", "พนักงาน", "ลูกค้า", "ครู", "ผู้มาติดต่อ", "วันธรรมดา", "จันทร์ถึงศุกร์", "จันทร์-ศุกร์", "อาทิตย์", "เสาร์", "รายครั้ง", "เช้า", "กลางวัน", "เย็น", "ธรรมดา", "เดิม", "ใหม่", "เงินสด", "โอน", "ปลีก", "ส่ง", "ครั้งแรก", "ในประเทศ", "หาย", "เสียหาย", "ชาย", "หญิง"}  # said in one file and not in the other, these alone make no other thing of it
NAMED = re.compile(r"(?P<w>ร้าน|บริษัท|สาขา|อาคาร|ตึก|รุ่น|ห้อง|แผนก|ฝ่าย|โรงเรียน|หอพัก|หอ|ชั้น|โซน|ทีม|ชมรม|หมู่บ้าน|จังหวัด|อำเภอ|เทศบาล|สัญญา|โครงการ|หลักสูตร|แบบ|แปลง)\s?(?:(?P<c>[ก-ฮ](?![ก-๙])|[A-Za-z]{0,6}\s?-?\d+[A-Za-z]*|[A-Za-z](?![A-Za-z]))|(?P<n>(?<=ร้าน)[ก-๙]{2,14}|(?<=บริษัท)[ก-๙]{2,14}|(?<=สาขา)[ก-๙]{2,14}|(?<=แผนก)[ก-๙]{2,14}|(?<=จังหวัด)[ก-๙]{2,14}|(?<=โรงเรียน)[ก-๙]{2,14}|(?<=หมู่บ้าน)[ก-๙]{2,14})(?=\s|$))")
PERIOD = re.compile("รายงาน|ยอดขาย|รายได้|สถิติ|ผลการ|งบการเงิน|ผลประกอบการ|สรุปยอด|สรุปผล|กำไร|รายรับ")
LINK = re.compile("(?:คือ|อยู่ที่|ตั้งอยู่ที่|จัดที่|ณ|ได้แก่|เป็นของ|ชื่อ|โดย|ติดต่อที่|ติดต่อ|ที่|เป็น)")


def content(s):
    """The words of a statement that say what it is about, in letters only."""
    return re.sub(r"\s+", " ", IDLE.sub(" ", s.translate(DIGITS))).strip()


def grams(s, n=3):
    return {w[i:i + n] for w in norm(s).split() or [norm(s)] for i in range(len(w) - n + 1)} if s else set()


class Fact:
    """One thing a file says: kind (time, money, a clock, a day ...), value, as written, the words around it, the whole statement, its place."""
    def __init__(self, kind, value, told, about, statement, place, source, limit=""):
        self.kind, self.value, self.told, self.about, self.statement, self.place, self.source, self.limit = kind, value, told, content(about), statement, place, source, limit
        self.grams = grams(self.about)


def spoken(s):
    """[(minutes of the day, as written, start)] of the times of day in a text."""
    out = [(int(m[1]) * 60 + int(m[2]), m[0].strip(), m.start(), m.end()) for m in CLOCK.finditer(s)]
    for p, f in SPOKEN:
        out += [(f(int(m[1])) * 60, m[0], m.start(), m.end()) for m in p.finditer(s) if not any(a <= m.start() < b for _, _, a, b in out) and f(int(m[1])) <= 24]
    return sorted(set(out), key=lambda x: x[2])


def facts(statement, place, source):
    """What one statement tells that can be held against another."""
    s, out = re.sub(r"\[.*?\]", " ", statement.translate(DIGITS)), []
    for minutes, told, a, b in spoken(s):
        out.append(Fact("clock", minutes, told, s[:a][-60:] + " " + s[b:][:20], statement, place, source))
    s = CLOCK.sub(" ", s)
    for m in DAY.finditer(s):
        out.append(Fact("day", (int(m[1]), month_of(m[2])), m[0], s[:m.start()] + " " + s[m.end():], statement, place, source))
    s = DAY.sub(" ", s)
    for m in re.finditer(rf"วัน({WEEKDAYS})", s):
        out.append(Fact("weekday", m[1], m[0], s[:m.start()] + " " + s[m.end():], statement, place, source))
    for f in figures(re.sub(r"(?:ปี|พ\.\s?ศ\.)?\s*(?:25|20)\d\d(?!\d|\s*(?:บาท|คน|ชิ้น))|(?:ข้อ|หมวด|มาตรา|ตาราง|หน้า|บทที่|ชั้น)\s*\d+(?:\.\d+)*", " ", flat(s))):
        after = f.clause[f.clause.find(f.n) + len(f.n):]
        big = re.match("(ล้าน|แสน|หมื่น|พัน)(?!ธุ)", after)
        kind, n = next(((k, n) for k, u, n in SCALE if u.match(after)), (None, 1))
        if big and not kind:
            kind, n = "money", {"ล้าน": 1e6, "แสน": 1e5, "หมื่น": 1e4, "พัน": 1e3}[big[1]]
        kind = kind or ("of " + (re.match("[ก-๙]{0,4}", after)[0]))
        try:
            value = float(f.n) * n
        except ValueError:
            continue
        near = f.clause.replace(f.n, " ", 1)
        if len(norm(content(near))) < 6:  # a clause that is little more than its figure: the words before it belong to it
            i = flat(s).find(f.clause)
            near = flat(s)[max(0, i - 40):i] + " " + near
        out.append(Fact(kind, value, written(statement, f.n), near, statement, place, source, f.limit))
    return out


def written(statement, n):
    """A figure as the file writes it, with its unit: 18,000 บาท."""
    for m in re.finditer(r"[\d๐-๙][\d๐-๙,]*(?:\.[\d๐-๙]+)?", statement):
        if m[0].translate(DIGITS).replace(",", "").rstrip(".") == n:
            return m[0] + re.match(r"\s*(?:%|[ก-๙]{0,12})", statement[m.end():])[0]
    return n


def same_amount(a, b):
    if a.value == b.value:
        return True
    if a.kind == "time" and isinstance(a.value, float):  # a month is 30 days to one and 31 to another, a year 12 months
        return abs(a.value - b.value) <= 0.035 * max(a.value, b.value)
    return isinstance(a.value, float) and abs(a.value - b.value) <= 1e-6 * max(abs(a.value), abs(b.value))


def names(s):
    """{kind: name} of the shops, models, buildings a text names: ร้านเอ, รุ่น A10, อาคาร ข."""
    out = {}
    for m in NAMED.finditer(s.translate(DIGITS)):
        out.setdefault(m["w"], norm(m["n"] or m["c"]))
    return out


def conditions(f):
    """The figures that say when a rule holds, before the figure itself: น้ำหนัก 1 ถึง 5 กิโลกรัม ค่าส่ง ..."""
    s = flat(f.statement)
    s = s[:max(s.find(re.sub(r"[, ]", "", f.told)[:4]), 0)]
    return {(x.kind, x.value) for x in facts(s, "", "") if x.kind != f.kind} if re.search(r"เกิน|ถึง|ตั้งแต่|กว่า|ขึ้นไป|อายุ|น้ำหนัก|ระยะทาง|เมื่อ|ถ้า|หาก", s) else set()


def two_things(a, b, question, titles):
    """Whether two statements may well be about two things: another kind of person, day or size, another shop or model, a rule beside its exception."""
    asks = question
    for row in APART:
        one, two = ({w for w in row if w in s and not any(w != o and w in o and o in s for o in row)} for s in (f.about + " " + near(f) + (" " + f.statement if f.kind == "words" else "") for f in (a, b)))
        one, two = ((some or {w for w in row if w in titles[f.source]}) for some, f in ((one, a), (two, b)))
        if one and two and not one & two or bool(one) != bool(two) and not any(w in asks for w in one | two) and not (one | two) <= COMMON:
            return True
    p, q = names(titles[a.source]), names(titles[b.source])
    if any(k in q and q[k] != v and v not in norm(titles[b.source]) and q[k] not in norm(titles[a.source]) for k, v in p.items()):
        return True
    p, q = names(a.statement), names(b.statement)
    if any(k in q and q[k] != v and v not in norm(b.statement) and q[k] not in norm(a.statement) for k, v in p.items()):
        return True
    years = [set(re.findall(r"(?<!\d)(?:25|20)\d\d(?!\d)", (titles[f.source] + " " + f.statement).translate(DIGITS))) for f in (a, b)]
    if all(years) and not years[0] & years[1] and all(PERIOD.search(titles[f.source] + f.statement) for f in (a, b)):
        return True
    if a.kind != "words":
        p, q = conditions(a), conditions(b)
        if p and q and p != q:
            return True
    m, n = (re.search(EXCEPT + "|เฉพาะ|กรณี", f.statement) for f in (a, b))
    if bool(m) != bool(n):
        with_, other = (a, b) if m else (b, a)
        rest = pieces(with_.statement[(m or n).end():])
        if rest and len(rest & pieces(other.statement)) >= 0.5 * len(rest):
            return True
    return False


def near(f):
    """The statement around a figure, as far as the next figures: what it is said of."""
    i = f.statement.translate(DIGITS).replace(",", "").find(re.match(r"[\d.:]*", f.told)[0] or f.told)
    s = f.statement.translate(DIGITS).replace(",", "")
    before = re.split(r"\d[^\d]{0,12}?\s", s[:max(i, 0)])[-1]
    return before[-40:]


def closeness(f, asked, title=""):
    return len(asked & (f.grams | grams(content(f.statement)) | grams(content(title)))) / (len(asked) or 1)


def wants(question):
    """The kinds of fact that would answer a question."""
    q = question.translate(DIGITS)
    out = set()
    for p, k in ((r"(?<!ชั่ว)โมง|ทุ่ม|เวลาไหน|เวลาใด|เวลาอะไร|ตอนไหน", "clock"), (r"กี่\s*(?:วัน|เดือน|ปี|ชั่วโมง|ชม|นาที|สัปดาห์)|นานเท่าไ|นานแค่ไหน|บ่อยแค่ไหน", "time"), ("วันที่เท่าไ|วันไหน|เมื่อไ|วันอะไร", "day"), ("วันไหน|วันอะไร", "weekday"), ("กี่บาท|ราคา|ค่า|งบ|เงิน|แพง|ถูก", "money"), ("กี่กิโล|หนัก|น้ำหนัก", "weight"), ("ร้อยละ|กี่เปอร์|%|ส่วนลด|ดอกเบี้ย", "share")):
        if re.search(p, q):
            out.add(k)
    m = re.search(r"กี่\s*([ก-๙]{2,4})", q)
    return out, m[1] if m else ""


def polar(a, b, question):
    """May in one and may not in the other, of the same act."""
    x, y = duties(flat(a)), duties(flat(b))
    if re.search(EXCEPT + "|เฉพาะ|เมื่อ|ถ้า|หาก|กรณี", a + b) or len(x) != 1 or len(y) != 1:
        return False
    return {*x, *y} in ({"may", "banned"}, {"must", "need not"}, {"must", "banned"})


def pairs(statements, question):
    """[(fact or statement, other)] that contradict each other. statements: {source: [(statement, place)]}, the closest to the question first; titles by source."""
    said, titles = statements
    asked = grams(content(re.sub("เท่าไห?ร่?|กี่|ไหม|อะไร|ไหน|ใคร|เมื่อไร", " ", question)))
    kinds, unit = wants(question)
    every = {s: [f for text, place in some for f in facts(text, place, s)] for s, some in said.items()}
    out = []
    marks = list(every)
    for i, s in enumerate(marks):
        for o in marks[i + 1:]:
            found = []
            for a in every[s]:
                for b in every[o]:
                    if a.kind != b.kind or kinds and a.kind not in kinds and not (unit and a.kind.startswith("of ") and a.kind[3:].startswith(unit[:2])):
                        continue
                    common = a.grams & b.grams
                    like = len(common) / (min(len(a.grams), len(b.grams)) or 1)
                    fits = min(closeness(a, asked, titles[s]), closeness(b, asked, titles[o]))
                    if like < 0.3 and fits < 0.45 or fits < 0.25 or len(common) < 2 and fits < 0.6:
                        continue
                    found.append((like + fits, a, b))
            agreed = {id(f) for _, a, b in found if same_amount(a, b) for f in (a, b)}
            found = [(n, a, b) for n, a, b in sorted(found, key=lambda x: -x[0]) if id(a) not in agreed and id(b) not in agreed and not two_things(a, b, question, titles)]
            if found:
                out.append(found[0][1:])
                continue
            for (x, px) in said[s][:3]:
                for (y, py) in said[o][:3]:
                    gx, gy = grams(content(x)), grams(content(y))
                    shared = gx & gy
                    if len(shared) < 3 or len(shared) < 0.4 * min(len(gx), len(gy)) or len(asked & shared) < 0.3 * len(asked):
                        continue
                    a, b = Fact("words", 0, "", x, x, px, s), Fact("words", 0, "", y, y, py, o)
                    if polar(x, y, question) and not two_things(a, b, question, titles):
                        a.told, b.told = x.strip()[:80], y.strip()[:80]
                        out.append((a, b))
                        break
                    if not re.search("ไหน|ใคร|อะไร|ใด|ชื่อ", question) or re.search(r"\d", x + y):
                        continue
                    mx, my = (list(LINK.finditer(t)) for t in (x, y))
                    ends = [(x[p.end():].strip(), y[q.end():].strip()) for p in mx for q in my if len(grams(content(x[:p.start()])) & grams(content(y[:q.start()]))) >= 0.6 * max(3, min(len(grams(content(x[:p.start()]))), len(grams(content(y[:q.start()])))))]
                    ends = [(p, q) for p, q in ends if len(norm(p)) > 2 and len(norm(q)) > 2 and len(grams(p) & grams(q)) < 0.2 * min(len(grams(p)) or 1, len(grams(q)) or 1)]
                    if ends and not two_things(a, b, question, titles):
                        a.told, b.told = (e[:60] for e in min(ends, key=lambda e: len(e[0]) + len(e[1])))
                        out.append((a, b))
                        break
                else:
                    continue
                break
    return out
