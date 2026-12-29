# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# -*- coding: utf-8 -*-
"""Whether two files say different things about what is asked, told before an AI answers: 30 days in one and 45 in the other.

First the statements closest to the question in each file, then each held against those of the other files (as CLASH does for policies, arXiv
2611.36774: first the pairs, then a look at each; most of its false finds were a rule beside its exception, or two rules for two things). An older
edition, a draft or a cancelled one is no contradiction but outdated: the answer goes by the one in force, and both are named (the kinds of conflict of
arXiv 2506.08500). One amount in other units or digits is one amount. What may be about two things is not told.
"""
import os
import re

from dates import month_of
from figures import DIGITS, norm
from several import PERIOD
from turned import EXCEPT, duties, figures, flat, pieces
from words import MONTHS, WEEKDAYS

# (what is measured, the unit as written, how many of the smallest one it is)
SCALE = [(k, re.compile(u), n) for k, u, n in (
    ("time", "นาที", 1), ("time", "ชั่วโมง|ชม", 60), ("time", "วัน(?!ที่|" + WEEKDAYS + ")|คืน(?!เงิน|ของ)", 1440), ("time", "สัปดาห์|อาทิตย์", 10080), ("time", "เดือน", 43200), ("time", "ปี", 525600),
    ("money", "ล้านบาท", 1e6), ("money", "แสนบาท", 1e5), ("money", "หมื่นบาท", 1e4), ("money", "พันบาท", 1e3), ("money", "บาท|฿", 1), ("share", "%", 1),
    ("weight", "กิโลกรัม|กก|กิโล(?!เมตร)|โล(?!เมตร)", 1000), ("weight", "กรัม", 1), ("weight", "ตัน", 1e6), ("length", "กิโลเมตร|กม", 1e5), ("length", "ตารางเมตร|ตร", 1), ("length", "เมตร", 100), ("length", "เซน|ซม", 1), ("length", "มิลลิเมตร|มม", 0.1),
    ("volume", "มิลลิลิตร|มล", 1), ("volume", "ลิตร", 1000))]
CLOCK = re.compile(r"(?<!\d)([01]?\d|2[0-4])[.:]([0-5]\d)\s*(?:น\.?|นาฬิกา)?(?!\d|\s*(?:บาท|ล้าน|%|กิโล|กก|เมตร))")
HOURS = {w: n for n, w in enumerate("หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า สิบ สิบเอ็ด".split(), 1)}
HOUR = r"(\d{1,2}|" + "|".join(sorted(HOURS, key=len, reverse=True)) + r")\s*"
SPOKEN = [(re.compile(a + r"(ครึ่ง)?"), f) for a, f in (
    ("เที่ยงคืน()", lambda h: 24), (HOUR + "โมงเช้า", lambda h: h), ("บ่าย" + HOUR + "(?:โมง)?", lambda h: h + 12), ("บ่ายโมง()", lambda h: 13), (HOUR + "ทุ่ม", lambda h: h + 18), ("ตี" + HOUR, lambda h: h), (HOUR + "โมงเย็น", lambda h: h + 12), (HOUR + r"(?:นาฬิกา|น\.)", lambda h: h), ("เที่ยง()(?!ว|ง)", lambda h: 12))]
PORTION = {"volume", "weight", "length", "money"}
LONG, MANY = 400, 12  # letters of a statement, and facts of a file, that are looked at
PHONE = re.compile(r"(?<!\d)0\d{1,2}[- ]?\d{3}[- ]?\d{3,4}(?!\d)|[\w.+-]+@[\w-]+\.[\w.]+")
NO_AMOUNT = {"clock", "day", "weekday", "contact", "cell"}
DAY = re.compile(rf"(?<!\d)(\d{{1,2}})\s*({MONTHS})[ก-๙]*")
IDLE = re.compile("ได้|ให้|จะ|ของ|ที่|จาก|ภายใน|ไม่เกิน|อยู่|เป็น|คือ|ต้อง|สามารถ|ทุก|ต่อ|ใน|และ|ซึ่ง|โดย|มี|ตั้งแต่|อย่างน้อย|ไม่น้อยกว่า|ไม่ต่ำกว่า|ประมาณ|รวม|ราคา|จำนวน|เวลา|หลัง|ก่อน|ครั้ง|ละ|นี้|แล้ว|พร้อม|ทั้งหมด|ขึ้นไป|สูงสุด|กำหนด|ไว้|ว่า|กับ|เท่ากับ|ถึง|นับ|แต่|วัน|(?<!เ)ปี|เดือน|บาท|[๐-๙\\d.,:/()\\-–“”\"'%]")
# of one row only one can be meant: a rule for grown-ups beside one for children is no contradiction
APART = [x.split("|") for x in (
    "เด็ก|ผู้ใหญ่|ผู้สูงอายุ|นักเรียน|นักศึกษา|คนทั่วไป|บุคคลทั่วไป|ชาวต่างชาติ|ต่างชาติ|พนักงาน|ลูกค้า|ผู้พักอาศัย|ผู้มาติดต่อ|ครู", "ชาย|หญิง", "วันธรรมดา|จันทร์ถึงศุกร์|จันทร์-ศุกร์|วันหยุด|เสาร์|อาทิตย์|นักขัตฤกษ์|เทศกาล",
    "รายวัน|รายสัปดาห์|รายเดือน|รายปี|รายครั้ง|ตลอดชีพ", "ขนาดเล็ก|ขนาดกลาง|ขนาดใหญ่|ไซซ์เล็ก|ไซซ์ใหญ่", "ลาป่วย|ลากิจ|พักร้อน|พักผ่อน|ลาคลอด|ลาบวช", "คืนช้า|เกินกำหนด|หาย|ชำรุด|เสียหาย", "ในประเทศ|ต่างประเทศ|ต่างจังหวัด|กรุงเทพ",
    "เช้า|กลางวัน|เย็น|กลางคืน|กะดึก", "ค่าน้ำ|ค่าไฟ|ค่าเช่า|ค่าส่วนกลาง|ค่าประกัน|ค่ามัดจำ|ค่าปรับ|ค่าสมัคร|ค่าเรียน|ค่าส่ง", "ด่วน|ธรรมดา", "รถยนต์|รถจักรยานยนต์|มอเตอร์ไซค์|รถบรรทุก|จักรยาน", "ใหม่|ต่ออายุ|เดิม", "เงินสด|โอน|บัตรเครดิต|ผ่อน", "ปลีก|ส่ง", "ครั้งแรก|ครั้งต่อไป|ครั้งที่สอง")]
COMMON = {"ผู้ใหญ่", "คนทั่วไป", "บุคคลทั่วไป", "พนักงาน", "ลูกค้า", "ครู", "ผู้มาติดต่อ", "วันธรรมดา", "จันทร์ถึงศุกร์", "จันทร์-ศุกร์", "อาทิตย์", "เสาร์", "รายครั้ง", "เช้า", "กลางวัน", "เย็น", "ธรรมดา", "เดิม", "ใหม่", "เงินสด", "โอน", "ปลีก", "ส่ง", "ครั้งแรก", "ในประเทศ", "หาย", "เสียหาย", "ชาย", "หญิง"}  # said in one file and not in the other, these alone make no other thing of it
OWNER = re.compile("(คลินิก|โรงพยาบาล|โรงแรม|รีสอร์ต|รีสอร์ท|ร้าน|บริษัท|ห้างหุ้นส่วน|แบบบ้าน|หมู่บ้าน|คอนโด|หอพัก|ธนาคาร|มหาวิทยาลัย|โรงเรียน|วิทยาลัย|สหกรณ์|ฟิตเนส|สถานี|สาขา|วัด|อู่|สนาม|ตลาด|พิพิธภัณฑ์|ห้องสมุด|สวน|เทศบาล|อบต|ศูนย์)([ก-๙A-Za-z]+)")
PAPERS = "ประกาศ|ราคา|ระเบียบ|คู่มือ|ฉบับ|ปี|ที่|เดือน|แจ้ง|โปร|ข้อมูล|รายการ|เรื่อง|ค่า|นี้|ของ|เปิด|ปิด|และ|ใน|เพื่อ|ต้อง|ให้"
NAMED = re.compile(r"(?P<w>ร้าน|บริษัท|สาขา|อาคาร|ตึก|รุ่น|ห้อง|แผนก|ฝ่าย|โรงเรียน|หอพัก|หอ|ชั้น|โซน|ทีม|ชมรม|หมู่บ้าน|จังหวัด|อำเภอ|เทศบาล|สัญญา|โครงการ|หลักสูตร|แบบ|แปลง)\s?(?:(?P<c>[ก-ฮ](?![ก-๙])|[A-Za-z]{0,6}\s?-?\d+[A-Za-z]*|[A-Za-z](?![A-Za-z]))|(?P<n>(?<=ร้าน)[ก-๙]{2,14}|(?<=บริษัท)[ก-๙]{2,14}|(?<=สาขา)[ก-๙]{2,14}|(?<=แผนก)[ก-๙]{2,14}|(?<=จังหวัด)[ก-๙]{2,14}|(?<=โรงเรียน)[ก-๙]{2,14}|(?<=หมู่บ้าน)[ก-๙]{2,14})(?=\s|$))")
BOTH = re.compile(r"เทียบ|(?:ต่าง|เหมือน)กัน(?!.*(?:ไฟล์|เอกสาร|ฉบับ))|แต่ละ(?!วัน|เดือน|ปี|ไฟล์|เอกสาร|ฉบับ)|ไหน(?:ถูก|แพง|ดี|มาก|น้อย|เร็ว)|กว่า(?:กัน)?(?!.*ไฟล์)")
ASKING = "เท่าไห?ร่?|เท่าใด|กี่|ไหม|อะไร|ไหน|ใคร|เมื่อไร|บ้าง|ยังไง|อย่างไร|บ่อยแค่ไหน|นานแค่ไหน|ตรง|หนึ่ง"
TITLE = "^(?:นาย|นางสาว|นาง|คุณ|ดร\\.|ครู|อาจารย์|หน้า|ที่|ณ)"
LINK = re.compile("(?:คือ|อยู่ที่|ตั้งอยู่ที่|จัดที่|ณ|ได้แก่|เป็นของ|ชื่อ|โดย|ติดต่อที่|ติดต่อ|ที่|เป็น)")


def content(s):
    """The words of a statement that say what it is about, in letters only."""
    return re.sub(r"\s+", " ", IDLE.sub(" ", s.translate(DIGITS))).strip()


def grams(s, n=3):
    return {w[i:i + n] for w in norm(s).split() or [norm(s)] for i in range(len(w) - n + 1)} if s else set()


class Fact:
    """One thing a file says: kind (time, money, a clock, a day ...), value, as written, the words around it, the whole statement, its place."""
    def __init__(self, kind, value, told, about, statement, place, source, limit="", n=""):
        self.n = n or told  # the figure alone, as it stands there
        self.kind, self.value, self.told, self.about, self.statement, self.place, self.source, self.limit = kind, value, told, content(about), statement, place, source, limit
        self.grams = grams(self.about)


def spoken(s):
    """[(minutes of the day, as written, start)] of the times of day in a text."""
    out = [(int(m[1]) * 60 + int(m[2]), m[0].strip(), m.start(), m.end()) for m in CLOCK.finditer(s)]
    for p, f in SPOKEN:
        for m in p.finditer(s):
            h = f(HOURS.get(m[1]) or int(m[1] or 0))
            if h <= 24 and not any(a <= m.start() < b for _, _, a, b in out):
                out.append((h * 60 + 30 * bool(m[2]), m[0], m.start(), m.end()))
    return sorted(set(out), key=lambda x: x[2])


def facts(statement, place, source):
    """What one statement tells that can be held against another."""
    s, out = re.sub(r"\[.*?\]", " ", statement.translate(DIGITS)), []
    m = re.match("(.+) = (.+)", s)
    if m and not re.search(r"\d", m[2]) and not re.search(rf"^(?:วัน)?(?:{WEEKDAYS})", m[2]):  # a cell of a table that holds words
        return [Fact("cell", norm(m[2]), around(statement, 0, len(statement)), m[1], statement, place, source)]
    s = s.replace(" = ", " ")
    for m in PHONE.finditer(s):
        out.append(Fact("contact", re.sub("[- ]", "", m[0]).lower(), around(s, m.start(), m.end()), s[:m.start()], statement, place, source))
    s = PHONE.sub(" ", s)
    for minutes, told, a, b in spoken(s):
        out.append(Fact("clock", minutes, around(s, a, b), s[:a][-60:] + " " + s[b:][:20], statement, place, source))
    s = CLOCK.sub(" ", s)
    for m in DAY.finditer(s):
        out.append(Fact("day", (int(m[1]), month_of(m[2])), around(s, m.start(), m.end()), s[:m.start()] + " " + s[m.end():], statement, place, source))
    s = DAY.sub(" ", s)
    for m in re.finditer(rf"วัน\s*({WEEKDAYS})", s):
        out.append(Fact("weekday", m[1], around(s, m.start(), m.end()), s[:m.start()] + " " + s[m.end():], statement, place, source))
    for f in figures(re.sub(r"(?:ปี|พ\.\s?ศ\.)?\s*(?:25|20)\d\d(?!\d|\s*(?:บาท|คน|ชิ้น))|(?:ข้อ|หมวด|มาตรา|ตาราง|(?<!ล่วง)(?<!ด้าน)หน้า|บทที่|ชั้น)\s*\d+(?:\.\d+)*", " ", flat(re.sub(r"ที่\s*\d+\s*/\s*\d+", " ", s)))):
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
        out.append(Fact(kind, value, written(statement, f.n), near, statement, place, source, f.limit, f.n))
    for m, f in ((re.search(r"ต่อ\s*([ก-๙]{0,10}?)\s*$", s[:s.find(b.n, s.find(a.n) + len(a.n))]), (a, b)) for a, b in zip(out, out[1:]) if a.kind in PORTION and b.kind in PORTION):
        if m and f[1].value:  # 20 มิลลิลิตร ต่อน้ำ 20 ลิตร: what counts is the share
            f[0].kind, f[0].value = f"{f[0].kind} for {f[1].kind}", round(f[0].value / f[1].value, 9)
            out.remove(f[1])
            break
    return out


def around(statement, a, b, most=80):
    """The words of the file around a figure, cut only at spaces."""
    left, right = statement.rfind(" ", 0, max(a - 30, 0)) + 1 if a > 30 else 0, statement.find(" ", b + 14)
    right = len(statement) if right < 0 or len(statement) - left <= most else right
    return " ".join(statement[left:right].split())[:most + 40]


def written(statement, n):
    """A figure as the file writes it, with the words beside it: ค่าจ้าง 18,000 บาท."""
    for m in re.finditer(r"[\d๐-๙][\d๐-๙,]*(?:\.[\d๐-๙]+)?", statement):
        if m[0].translate(DIGITS).replace(",", "").rstrip(".") == n:
            return around(statement, m.start(), m.end())
    return n


def same_amount(a, b):
    if a.value == b.value:
        return True
    if "of " in (a.kind, b.kind) and a.n == b.n:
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


def other_owner(x, y):
    """Whether two titles name two shops, clinics, houses: คลินิกทันตกรรมยิ้มสวย and คลินิกทันตกรรมฟันดี."""
    m, n = OWNER.search(x), OWNER.search(y)
    if not m or not n or m[1] != n[1]:
        return False
    a, b = m[2], n[2]
    i = len(os.path.commonprefix([a, b]))
    a, b = a[i:], b[i:]
    return len(a) > 1 and len(b) > 1 and not re.match(PAPERS, a) and not re.match(PAPERS, b)


def conditions(f):
    """The figures that say when a rule holds, before the figure itself: น้ำหนัก 1 ถึง 5 กิโลกรัม ค่าส่ง ..."""
    s = flat(f.statement)
    s = s[:max(s.find(f.n), 0)]
    return {(x.kind, x.value) for x in facts(s, "", "") if x.kind != f.kind and x.kind not in NO_AMOUNT} if re.search(r"เกิน|ถึง|ตั้งแต่|กว่า|ขึ้นไป|อายุ|น้ำหนัก|ระยะทาง|เมื่อ|ถ้า|หาก", s) else set()


def two_things(a, b, question, titles):
    """Whether two statements may well be about two things: another kind of person, day or size, another shop or model, a rule beside its exception."""
    asks = question
    for row in APART:
        if (a.kind in ("day", "weekday") or b.kind in ("day", "weekday") or "วันอะไร" in question) and "วันหยุด" in row:
            continue
        one, two = ({w for w in row if w in s and not any(w != o and w in o and o in s for o in row)} for s in (f.about + " " + near(f) + (" " + f.statement if f.kind == "words" else "") for f in (a, b)))
        if "ใหม่" not in row:  # in the name of a file it says which edition it is
            one, two = ((some or {w for w in row if w in titles[f.source]}) for some, f in ((one, a), (two, b)))
        if one and two and not one & two or bool(one) != bool(two) and not any(w in asks for w in one | two) and not (one | two) <= COMMON:
            return True
    p, q = names(titles[a.source]), names(titles[b.source])
    if any(k in q and q[k] != v and v not in norm(titles[b.source]) and q[k] not in norm(titles[a.source]) for k, v in p.items()):
        return True
    if other_owner(titles[a.source].split("\n")[0], titles[b.source].split("\n")[0]):
        return True
    p, q = names(a.statement), names(b.statement)
    if any(k in q and q[k] != v and v not in norm(b.statement) and q[k] not in norm(a.statement) for k, v in p.items()):
        return True
    years = [set(re.findall(r"(?<!\d)(?:25|20)\d\d(?!\d)", (titles[f.source] + " " + f.statement).translate(DIGITS))) for f in (a, b)]
    if all(years) and not years[0] & years[1] and all(PERIOD.search(titles[f.source] + f.statement) for f in (a, b)):
        return True
    if a.kind not in ("words", "cell"):
        p, q = conditions(a), conditions(b)
        if p and q and p != q:
            return True
    m, n = (re.search(EXCEPT + "|เฉพาะ|กรณี|(?:^|\\s)(?:ใน|ช่วง|ระหว่าง)(?:ช่วง|เดือน|วัน|เทศกาล|ปี|ฤดู|กรณี)[ก-๙]+", f.statement) for f in (a, b))
    if bool(m) != bool(n):
        with_, other = (a, b) if m else (b, a)
        rest = pieces(with_.statement[(m or n).end():])
        if rest and len(rest & pieces(other.statement)) >= 0.5 * len(rest):
            return True
    return False


def near(f):
    """The statement around a figure, as far as the next figures: what it is said of."""
    i = f.statement.translate(DIGITS).replace(",", "").find(f.n)
    s = f.statement.translate(DIGITS).replace(",", "")
    before = re.split(r"\d[^\d]{0,12}?\s", s[:max(i, 0)])[-1]
    return before[-40:]


def closeness(f, asked, title=""):
    return len(asked & (f.grams | grams(content(f.statement)) | grams(content(title)))) / (len(asked) or 1)


def wants(question):
    """The kinds of fact that would answer a question."""
    q = question.translate(DIGITS)
    out = set()
    for p, k in ((r"(?<!ชั่ว)โมง|ทุ่ม|เวลาไหน|เวลาใด|เวลาอะไร|ตอนไหน", "clock"), (r"กี่\s*(?:วัน|เดือน|ปี|ชั่วโมง|ชม|นาที|สัปดาห์)|นานเท่าไ|นานแค่ไหน|บ่อยแค่ไหน", "time"), ("วันที่เท่าไ|วันไหน|เมื่อไ|วันอะไร", "day"), ("วันไหน|วันอะไร", "weekday"), ("กี่บาท|ราคา|ค่า|งบ|เงิน|แพง", "money"), ("เบอร์|โทร|อีเมล|ติดต่อ", "contact"), ("ใคร|อะไร|ไหน|ใด", "cell"), ("กี่กิโล|หนัก|น้ำหนัก", "weight"), ("ร้อยละ|กี่เปอร์|%|ส่วนลด|ดอกเบี้ย|มัดจำ|ค่าปรับ|ค่าคอม", "share")):
        if re.search(p, q):
            out.add(k)
    m = re.search(r"กี่\s*([ก-๙]{2,4})", q)
    if m:
        out |= {k for k, u, _ in SCALE if u.match(q[m.start(1):])}
    return out, m[1] if m else ""


def polar(a, b, question):
    """May in one and may not in the other, of the same act."""
    x, y = duties(flat(a)), duties(flat(b))
    if re.search(EXCEPT + "|เฉพาะ|เมื่อ|ถ้า|หาก|กรณี", a + b) or len(x) != 1 or len(y) != 1:
        return False
    return {*x, *y} in ({"may", "banned"}, {"must", "need not"}, {"must", "banned"})


def comparable(a, b):
    """Of one kind; a bare figure of a table (ราคา 60) may be held against one with a unit."""
    return a.kind == b.kind or "of " in (a.kind, b.kind) and not {a.kind, b.kind} & NO_AMOUNT


def pairs(statements, question):
    """[(fact, other)] that contradict each other. statements: ({source: [(statement, place)]}, the closest to the question first; {source: title})."""
    said, titles = statements
    if BOTH.search(question):
        return []  # what each of them has is asked: that they differ is the answer
    asked = grams(content(re.sub(ASKING, " ", question)))
    kinds, unit = wants(question)
    every = {s: [f for text, place in some for f in facts(text[:LONG], place, s)] for s, some in said.items()}
    rate = {id(f): len(asked & (f.grams | grams(content(titles[s])))) / (len(asked) or 1) for s, some in every.items() for f in some}
    whole = {id(f): closeness(f, asked, titles[s]) for s, some in every.items() for f in some}
    # only what is nearly as close to the question as the closest statement of all: beside the point, two files may count anything
    best = max([*whole.values()] + [len(asked & grams(content(x))) / (len(asked) or 1) for some in said.values() for x, _ in some], default=0)
    fits = lambda f: f.kind.split(" for ")[0] in kinds or unit and f.kind.startswith("of ") and f.kind[3:].startswith(unit[:2]) or f.kind == "of " and not kinds & NO_AMOUNT
    for s, some in every.items():
        some = [f for f in some if whole[id(f)] >= max(0.5 * best, 0.25) and (fits(f) if kinds or unit else True)]
        top = max([rate[id(f)] for f in some], default=0)
        every[s] = sorted((f for f in some if rate[id(f)] >= 0.75 * top), key=lambda f: -rate[id(f)])[:MANY]
    out, marks = [], list(every)
    for i, s in enumerate(marks):
        for o in marks[i + 1:]:
            found = []
            for a in every[s]:
                for b in every[o]:
                    if not comparable(a, b):
                        continue
                    common = a.grams & b.grams
                    like, near_ = len(common) / (min(len(a.grams), len(b.grams)) or 1), min(rate[id(a)], rate[id(b)])
                    if like < 0.3 and near_ < 0.45 or not fits(a) and near_ < 0.5:
                        continue
                    found.append((like + near_, a, b))
            agreed = {id(f) for _, a, b in found if same_amount(a, b) for f in (a, b)}
            found = [(n, a, b) for n, a, b in sorted(found, key=lambda x: -x[0]) if id(a) not in agreed and id(b) not in agreed and not two_things(a, b, question, titles)]
            if found:
                out.append(found[0][1:])
            elif not agreed:
                out += worded(said[s][:3], said[o][:3], s, o, asked, question, titles)
    return out


def worded(first, second, s, o, asked, question, titles):
    """The one pair of statements that contradict each other without a figure: may and may not, or another name or place."""
    for x, px in first:
        for y, py in second:
            gx, gy = grams(content(x)), grams(content(y))
            shared = gx & gy
            if len(shared) < 3 or len(shared) < 0.4 * min(len(gx), len(gy)) or len(asked & shared) < 0.3 * len(asked):
                continue
            a, b = Fact("words", 0, around(x, 0, len(x)), x, x, px, s), Fact("words", 0, around(y, 0, len(y)), y, y, py, o)
            if two_things(a, b, question, titles):
                continue
            if polar(x, y, question):
                return [(a, b)]
            if re.search("ไหน|ใคร|อะไร|ใด|ชื่อ", question) and other_end(x, y):
                return [(a, b)]
    return []


def other_end(x, y):
    """Whether two statements begin alike and name another person or place after คือ, ที่ ..."""
    for p in LINK.finditer(x):
        for q in LINK.finditer(y):
            gx, gy = grams(content(x[:p.start()])), grams(content(y[:q.start()]))
            e, f = (re.sub(TITLE, "", t.strip()) for t in (x[p.end():], y[q.end():]))
            if len(gx & gy) >= 0.6 * max(3, min(len(gx), len(gy))) and len(norm(e)) > 1 and len(norm(f)) > 1:
                bare, digits = (lambda t: re.sub(r"\d", "", norm(t))), lambda t: re.findall(r"\d+", norm(t))
                if bare(e) == bare(f) and digits(e) and digits(f) and digits(e) != digits(f):
                    return True  # ประตู 1 and ประตู 4
                g, h = grams(norm(e), 2), grams(norm(f), 2)
                if len(g & h) < 0.34 * min(len(g) or 1, len(h) or 1) and not norm(e).startswith(norm(f)[:4]):
                    return True
                if len(g & h) >= 0.34 * min(len(g) or 1, len(h) or 1):
                    return False
    return False
