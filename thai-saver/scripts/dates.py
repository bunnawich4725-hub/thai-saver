# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Dates as Thai files and Thai questions write them. Plain rules, no model: 5/12/2569, 5 ธ.ค. 69, เดือนที่แล้ว, ไตรมาส 3."""
import calendar, datetime, os, re
from words import JOINS, MONTHS

D = datetime.date
FULL = "มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม".split()
LOOSE = MONTHS.split("|")
SHORT = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()
ENGLISH = "january february march april may june july august september october november december".split()
_dots = lambda s: r"\.\s?".join(map(re.escape, s.rstrip(".").split("."))) + r"\.?"
# a loose name such as กันยา is also a person's name: it counts only after เดือน, a day, or before a year
MONTH = "(?:" + "|".join([*FULL, "กรกฏาคม", *map(_dots, SHORT), *(rf"(?<=เดือน){x}|(?<=เดือน ){x}|(?<=\d ){x}|{x}(?=\s*(?:ปี\s*)?(?:25|20)?\d\d(?!\d))" for x in LOOSE),
                         *(rf"(?<![a-z]){x[:3]}(?:{x[3:]})?\.?(?![a-z])" for x in ENGLISH)]) + ")"
NOT_YEAR = r"(?!\s*(?:อันดับ|ชิ้น|รายการ|ตัว|บาท|คน|วัน|เดือน|อัน|กล่อง|%|[/.,:]\d|\d))"
YEAR = rf"(?:\s*(?:ปี|พ\.?\s?ศ\.?|ค\.?\s?ศ\.?|/|,)?)*\s*'?(?P<{{0}}>(?:25|20|19)\d\d(?!\d)|\d\d{NOT_YEAR}|ปี(?:ที่แล้ว|ก่อน|นี้))"
JOIN = r"\s*(?:จนถึง|ถึง|-|–|—|to|until)\s*(?:สิ้น)?(?:วันที่|เดือน)?\s*"


def today():
    x = os.environ.get("ASK_TODAY")
    return D.fromisoformat(x) if x else D.today()


def month_of(text):
    k = re.sub(r"[\s.]", "", text.lower())
    for i in range(12):
        if k in (FULL[i], LOOSE[i], SHORT[i].replace(".", ""), ENGLISH[i], ENGLISH[i][:3]) or i == 6 and k == "กรกฏาคม":
            return i + 1


def year_of(text, now):
    """2569, 2026 and 69 alike; two digits are the year nearest to now, in either calendar."""
    if text.startswith("ปี"):
        return now.year - (text != "ปีนี้")
    y = int(text)
    if y >= 2400:
        return y - 543
    if y >= 1900:
        return y
    near = min((2000 + y, 1957 + y), key=lambda x: abs(x - now.year))
    return near if abs(near - now.year) <= 12 else None


def make(y, m, d):
    try:
        return D(y, m, d)
    except (TypeError, ValueError):
        return None


def cell_date(text, now, american=False):
    """The date one cell holds, or None. A time after it is ignored."""
    s = re.sub(r"[T\s]+\d{1,2}[:.]\d\d(?:[:.]\d\d)?(?:\.\d+)?\s*(?:น\.?|am|pm|z)?$", "", text.strip(), flags=re.I)
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return make(year_of(m[1], now), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d\d)", s)
    if m:
        a, b = int(m[1]), int(m[2])
        return make(year_of(m[3], now), *((a, b) if american else (b, a)))
    m = re.fullmatch(rf"(?:วันที่\s*)?(\d{{1,2}})[\s-]*([^\d\s-][^\d]*?)[\s-]*(?:พ\.?ศ\.?|ค\.?ศ\.?)?\s*'?(\d{{4}}|\d\d)", s)
    return make(year_of(m[3], now), month_of(m[2]) or 0, int(m[1])) if m else None


def column(cells, now):
    """{row: date} when nearly every filled cell of a column is a date, else None."""
    cells = {n: v for n, v in cells.items() if v.strip() not in ("", "-")}
    some = list(cells.values())[:200]
    if not some or sum(cell_date(v, now) is not None or cell_date(v, now, True) is not None for v in some) < len(some) * 0.8:
        return None
    flip = any(cell_date(v, now) is None and cell_date(v, now, True) for v in cells.values()) and not any(cell_date(v, now) and cell_date(v, now, True) is None for v in cells.values())
    out = {n: cell_date(v, now, flip) for n, v in cells.items()}
    good = {n: d for n, d in out.items() if d}
    return good if len(good) >= len(cells) * 0.8 else None


def last(y, m):
    return D(y, m, calendar.monthrange(y, m)[1])


def months(y, a, b):
    return D(y, a, 1), last(y, b)


def shift(d, k):
    y, m = divmod(d.year * 12 + d.month - 1 + k, 12)
    return y, m + 1


def thai(d):
    return f"{d.day}/{d.month}/{d.year + 543}"


def atoms(q, now):
    """Every period the question names: (start, end, year or None, function from a year to (first day, last day))."""
    out = []

    def add(m, year, of):
        if m and not any(a < m.end() and m.start() < b for a, b, _, _ in out):
            out.append((m.start(), m.end(), year, of))
    def scan(pattern, year, of):
        for m in re.finditer(pattern, q, flags=re.I):
            y = year(m)
            try:
                if y is False or None in (of(m)(y or 2024) or (None,)):
                    continue
            except (TypeError, ValueError):
                continue
            add(m, y, of(m))
    got = lambda name: lambda m: year_of(m[name], now) or False if m[name] else None
    fixed = lambda a, b: lambda m: lambda y: (a, b)
    here = lambda m: now.year
    day = lambda y, m, d: (lambda x: (x, x) if x else None)(make(y, m, d))
    Y = YEAR.format("y")
    quarter = {"แรก": 1, "หนึ่ง": 1, "สอง": 2, "สาม": 3, "สี่": 4, "สุดท้าย": 4}
    scan(rf"(?:ไตรมาส\s*(?:ที่\s*)?|(?<![a-z0-9])q)(?P<k>[1-4](?!\d)|{'|'.join(quarter)})(?:\s*ของ)?(?:{Y})?", got("y"), lambda m: (lambda k: lambda y: months(y, 3 * k - 2, 3 * k))(quarter.get(m["k"]) or int(m["k"])))
    scan(r"(?P<y>\d{4})-(?P<m>\d{1,2})-(?P<d>\d{1,2})(?!\d)", got("y"), lambda m: lambda y: day(y, int(m["m"]), int(m["d"])))
    scan(r"(?<![\d/])(?P<d>\d{1,2})[/.-](?P<m>\d{1,2})[/.-](?P<y>\d{4}|\d\d)(?![\d/])", got("y"), lambda m: lambda y: day(y, int(m["m"]), int(m["d"])))
    scan(rf"(?<!\d)(?P<a>\d{{1,2}}){JOIN}(?P<b>\d{{1,2}})\s*(?:เดือน)?\s*(?P<m>{MONTH})(?:{Y})?", got("y"), lambda m: lambda y: (make(y, month_of(m["m"]), int(m["a"])), make(y, month_of(m["m"]), int(m["b"]))))
    scan(rf"(?<!\d)(?P<d>\d{{1,2}})\s*(?:เดือน)?\s*(?P<m>{MONTH})(?:{Y})?", got("y"), lambda m: lambda y: day(y, month_of(m["m"]), int(m["d"])))
    scan(rf"(?:เดือน\s*)?(?P<m>{MONTH})(?:{Y})?", got("y"), lambda m: lambda y: months(y, month_of(m["m"]), month_of(m["m"])))
    scan(rf"เดือน\s*(?:ที่\s*)?(?P<a>1[0-2]|0?[1-9]){JOIN}(?P<b>1[0-2]|0?[1-9])(?![\d/.-])(?!\s*(?:เดือน|{MONTH}))(?:{Y})?", got("y"), lambda m: lambda y: months(y, int(m["a"]), int(m["b"])))
    scan(rf"เดือน\s*(?:ที่\s*)?(?P<m>1[0-2]|0?[1-9])(?!\d)(?!\s*เดือน)(?:{Y})?", got("y"), lambda m: lambda y: months(y, int(m["m"]), int(m["m"])))
    scan(r"(?<![\d/])(?P<m>1[0-2]|0?[1-9])/(?P<y>(?:25|20)\d\d)(?![\d/])", got("y"), lambda m: lambda y: months(y, int(m["m"]), int(m["m"])))
    scan(rf"ครึ่ง(?:ปี)?\s*(?P<k>แรก|หลัง)(?:\s*ของ)?(?:{Y})?", got("y"), lambda m: lambda y: months(y, *((1, 6) if m["k"] == "แรก" else (7, 12))))
    first = lambda y, m: (D(y, m, 1), last(y, m))
    ago = r"(?:ที่แล้ว|ก่อนหน้า|ก่อน|ที่ผ่านมา|ล่าสุด)"
    scan(r"(?:ย้อนหลัง|ช่วง)?\s*(?P<k>\d{1,3})\s*วัน(?:ที่ผ่านมา|ล่าสุด|ที่แล้ว|ย้อนหลัง|หลังสุด)|ย้อนหลัง\s*(?P<j>\d{1,3})\s*วัน", here, lambda m: lambda y: (now - datetime.timedelta(int(m["k"] or m["j"]) - 1), now))
    scan(r"(?:ย้อนหลัง)?\s*(?P<k>\d{1,2})\s*เดือน(?:ที่ผ่านมา|ล่าสุด|ที่แล้ว|ย้อนหลัง|หลังสุด)|ย้อนหลัง\s*(?P<j>\d{1,2})\s*เดือน", here, lambda m: lambda y: (lambda a: (D(*a, min(now.day, last(*a).day)) + datetime.timedelta(1), now))(shift(now, -int(m["k"] or m["j"]))))
    scan(rf"(?:วัน)?ปีใหม่(?:{Y})?", got("y"), lambda m: lambda y: day(y, 1, 1))
    scan(rf"ต้นปี(?:{Y}|\s*(?P<z>นี้))", lambda m: now.year if m["z"] else got("y")(m), lambda m: lambda y: day(y, 1, 1))
    scan(rf"สิ้นปี(?:{Y}|\s*(?P<z>นี้))", lambda m: now.year if m["z"] else got("y")(m), lambda m: lambda y: day(y, 12, 31))
    week = now - datetime.timedelta(now.weekday())
    for words, a, b in [("เดือนนี้", *first(now.year, now.month)), (f"เดือน{ago}", *first(*shift(now, -1))), ("ปีนี้", *months(now.year, 1, 12)), (f"ปี{ago}", *months(now.year - 1, 1, 12)),
                        ("ไตรมาสนี้", *months(now.year, (now.month - 1) // 3 * 3 + 1, (now.month - 1) // 3 * 3 + 3)),
                        ("(?:สัปดาห์|อาทิตย์)นี้", week, week + datetime.timedelta(6)), (f"(?:สัปดาห์|อาทิตย์){ago}", week - datetime.timedelta(7), week - datetime.timedelta(1)),
                        ("เมื่อวานซืน(?:นี้)?", now - datetime.timedelta(2), now - datetime.timedelta(2)), ("เมื่อวาน(?:นี้)?", now - datetime.timedelta(1), now - datetime.timedelta(1)), ("วันนี้", now, now)]:
        scan(words, here, fixed(a, b))
    q3, y3 = divmod((now.month - 1) // 3 + 3, 4)[::-1], now.year - ((now.month - 1) // 3 == 0)
    scan(f"ไตรมาส{ago}", here, fixed(*months(y3, 3 * q3[0] + 1, 3 * q3[0] + 3)))
    scan(rf"(?:ทั้ง)?(?:ปี|พ\.\s?ศ\.|ค\.\s?ศ\.)\s*(?:พ\.?\s?ศ\.?|ค\.?\s?ศ\.?)?\s*(?P<y>(?:25|20|19)\d\d(?!\d)|\d\d{NOT_YEAR})", got("y"), lambda m: lambda y: months(y, 1, 12))
    return sorted(out, key=lambda x: x[0])


BEFORE = r"(?P<w>ตั้งแต่|นับแต่|นับจาก|เริ่มจาก|ภายหลัง|หลังจาก|หลัง|ก่อนหน้า|ก่อน|จนถึง|ไม่เกิน|ภายใน|ถึง|ระหว่าง|จาก|ยกเว้น|ไม่รวม|ไม่นับ|ไม่ใช่|ไม่เอา|since|after|before|until|from|between|in|during)?\s*(?:ช่วง|ของ|ใน|วันที่|สิ้น|\s)*$"


def periods(q, days, now):
    """What the question says about dates: (rest of the question, [(first, last)], left out?, its words, why it can't be told).

    days: every date of the file's column, which settles the year when the question names none."""
    q = re.sub(r"(?:เทศกาล)?(?:สงกรานต์|ตรุษจีน|วันแม่|วันพ่อ|ลอยกระทง|คริสต์มาส)\s*(?=(?:วันที่\s*)?\d{1,2}\s*(?:-|–|ถึง|[ก-ฮ]))", " ", q)  # the days that follow say when
    found = atoms(q, now)
    if not found:
        return q, [], False, "", ""
    groups = [[found[0]]]
    for x in found[1:]:
        gap = q[groups[-1][-1][1]:x[0]]
        lead = re.search(r"ระหว่าง[^\d]{0,12}$", q[:groups[-1][0][0]])
        if len(groups[-1]) == 1 and (re.fullmatch(JOIN, gap) or lead and re.fullmatch(r"\s*(?:กับ|และ|and)\s*(?:วันที่|เดือน)?\s*", gap)):
            groups[-1].append(x)
        else:
            groups.append([x])
    spans, out, cut = [], [], []
    for g in groups:
        w = re.search(BEFORE, q[:g[0][0]], flags=re.I)
        after = re.match(r"\s*(?:เป็นต้นไป|เป็นต้นมา|ขึ้นไป|onwards?)", q[g[-1][1]:])
        a, b = g[0][0] if not w else w.start(), g[-1][1] + (after.end() if after else 0)
        words, w = " ".join(q[a:b].split()), (w["w"] or "").lower() if w else ""
        said = [x[2] for x in g if x[2]]
        inside = lambda y, z: (g[0][3](g[0][2] or y)[0], g[-1][3](g[-1][2] or z)[1])

        def reach(y, z):
            lo, hi = inside(y, z)
            if len(g) == 1:
                one = datetime.timedelta(1)
                if not after and w in ("ตั้งแต่", "นับแต่", "นับจาก", "เริ่มจาก", "since", "from", "จาก") and re.match(rf"(?:เดือน\s*(?:ที่\s*)?)?\d{{1,2}}{JOIN}\d{{1,2}}(?![\d/-])", q[g[0][0]:g[0][1]]):
                    return lo, hi  # ตั้งแต่วันที่ 5 ถึง 20 พ.ย. has its end
                if after or w in ("ตั้งแต่", "นับแต่", "นับจาก", "เริ่มจาก", "since", "from", "จาก"):
                    return lo, D.max
                if w in ("หลัง", "หลังจาก", "ภายหลัง", "after"):
                    return hi + one, D.max
                if w in ("ก่อน", "ก่อนหน้า", "before"):
                    return D.min, lo - one
                if w in ("จนถึง", "ถึง", "ไม่เกิน", "until"):
                    return D.min, hi
            return lo, hi
        try:
            if said:
                y = said[0] if g[0][2] else said[-1]
                z = said[-1]
                if not g[0][2] and inside(y, z)[0] > inside(y, z)[1]:
                    y -= 1  # ธ.ค. ถึง ม.ค. 2569
                ways = [reach(y, z)]
            else:
                ways = []
                for y in sorted({d.year for d in days}):
                    lo, hi = inside(y, y)
                    if lo > hi:
                        lo, hi = inside(y, y + 1)
                    if any(lo <= d <= hi for d in days):
                        ways.append(reach(y, y + (inside(y, y)[0] > inside(y, y)[1])))
        except (TypeError, ValueError):
            return q, [], False, words, f"'{words}' is not a date that exists"
        if len(ways) > 1:
            years = ", ".join(str(y + 543) for y in sorted({lo.year if lo != D.min else hi.year for lo, hi in ways}))
            return q, [], False, words, f"the question says '{words}' without a year, and the file has it in more than one: {years}. Ask which year, or ask again with one"
        if ways and ways[0][0] > ways[0][1]:
            return q, [], False, words, f"'{words}' ends before it begins"
        if not ways:
            return q, [], False, words, f"no row is dated {words}; the dates in the file run from {thai(min(days))} to {thai(max(days))}"
        spans.append(ways[0])
        out.append(w in ("ยกเว้น", "ไม่รวม", "ไม่นับ", "ไม่ใช่", "ไม่เอา"))
        cut.append((a, b, words))
    if len(set(out)) > 1:
        return q, [], False, cut[0][2], "one period is kept and another left out: ask for them one at a time"
    for i in range(1, len(cut)):
        if not re.fullmatch(r"\s*(?:" + JOINS + r"|เทียบกับ|and|or|vs\.?|[,&+/])\s*", q[cut[i - 1][1]:cut[i][0]]):
            both = max(spans[i - 1][0], spans[i][0]), min(spans[i - 1][1], spans[i][1])
            if both[0] > both[1] or len(cut) > 2:
                return q, [], False, cut[i][2], f"'{cut[i - 1][2]}' and '{cut[i][2]}' are two periods, and it is not clear how they go together: ask for them one at a time"
            spans = [both]
    rest = q
    for a, b, _ in reversed(cut):
        rest = rest[:a] + " " + rest[b:]
    return rest, spans, out[0], ", ".join(x for _, _, x in cut), ""
