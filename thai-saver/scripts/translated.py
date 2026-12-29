#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks a translation between Thai and English by code alone: what was lost, added or turned to its opposite. No AI, no network.

translated.py SOURCE_FILE TRANSLATION_FILE     prints what is wrong or unsure
In the skill it is off. THAI_SAVER_CHECK_TRANSLATION=1 switches it on for whole-file translations.

The checks for numbers, links, code, names, invented words, a third language, phrases left in English and questions come from OpenNative by OpenNative Team
(https://github.com/Kanompung1988/OpenNative, MIT, see LICENSE-OpenNative.txt), ported to Python and changed for Thai dates, years, units and spelled numbers.
Negations, limits, exceptions, warnings and opposites are ours. The kinds follow the critical errors of the WMT21 task on translation quality. Counting negation words is known to mistake
rephrasings for faults (Tang et al., arXiv 2107.12203), so words that carry a "no" inside them (หมด, ฟรี, unlikely, without) are weighed too, and what stays open is "unsure", never passed over in silence.
"""
import functools, math, os, re, sys, unicodedata
from collections import Counter

import spell
from words import SMALL_NUMBERS, WEEKDAYS

I = re.I
THAI = re.compile("[\u0E00-\u0E7F]")
ARABIC = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
CODE = re.compile(r"```[\s\S]*?```|`[^`\n]+`")
LINK = re.compile(r"https?://[^\s<>\"')\]\u0E00-\u0E7F]+|www\.[^\s<>\"')\]\u0E00-\u0E7F]+")
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]+(?:\.[\w-]+)+", re.A)
FILE = re.compile(r"(?<![\w.])(?![\d/]+(?!\w))(?:(?:[\w@~.-]+[\\/])+[\w@*.-]+|[\w-]{2,}\.(?:[A-Za-z][A-Za-z0-9]{0,4}))(?![\w])", re.A)
IDENT = re.compile(r"\b(?:[a-z]+[A-Z]\w*|\w+_\w+)\b", re.A)
MODEL = re.compile(r"(?<![\w-])(?=[\w-]*\d)(?=[\w-]*[A-Z])(?!\d+(?:st|nd|rd|th|k|m|g|kg|mm|cm|km|ml|l|x|am|pm|h|s|min|AM|PM)\b)(?![Qq][1-4]\b)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*(?![\w-])", re.A)
PHONE = re.compile(r"(?<![\w-])\d{2,4}(?:-\d{3,4}){1,2}(?![\w-])|(?<!\d)0\d{8,9}(?!\d)", re.A)
YEARS = re.compile(r"(?:1[89]|2[0-7])\d\d-(?:1[89]|2[0-7])\d\d")


def tidy(s):
    return unicodedata.normalize("NFC", s.replace("\r\n", "\n")).replace("ํา", "ำ").replace("\u200b", "").replace("’", "'").translate(ARABIC)


def is_thai(s):
    s = LINK.sub(" ", CODE.sub(" ", s))
    return len(THAI.findall(s)) > 0.3 * max(1, len(re.findall(r"[A-Za-z\u0E00-\u0E7F]", s)))


def literals(text):
    """({what has to be repeated as it is: kind}, the text without them)."""
    found = {}

    def keep(kind):
        def one(m):
            v = m[0].strip().rstrip(".,:;!?") if kind != "code" else m[0]
            if kind == "phone" and YEARS.fullmatch(v) or kind == "file" and re.fullmatch(r"[A-Z]+(?:/[A-Z]+)+|\w+/\w+|[A-Z][a-z]+\.[A-Z][a-z]+", v):  # HIV/AIDS, and/or
                return m[0]
            if v:
                found[v] = kind
            return " \x00 "
        return one
    for kind, x in (("code", CODE), ("link", LINK), ("address", EMAIL), ("file", FILE), ("name", IDENT), ("phone", PHONE), ("name", MODEL)):
        text = x.sub(keep(kind), text)
    return found, text


# ---------------------------------------------------------------- numbers, dates, times and units

MONTHS = [("january|jan", "มกราคม|มกรา|ม\\.ค\\.?"), ("february|feb", "กุมภาพันธ์|กุมภา|ก\\.พ\\.?"), ("march|mar", "มีนาคม|มีนา|มี\\.ค\\.?"), ("april|apr", "เมษายน|เมษา|เม\\.ย\\.?"), ("may", "พฤษภาคม|พฤษภา|พ\\.ค\\.?"), ("june|jun", "มิถุนายน|มิถุนา|มิ\\.ย\\.?"),
          ("july|jul", "กรกฎาคม|กรกฎา|ก\\.ค\\.?"), ("august|aug", "สิงหาคม|สิงหา|ส\\.ค\\.?"), ("september|sept|sep", "กันยายน|กันยา|ก\\.ย\\.?"), ("october|oct", "ตุลาคม|ตุลา|ต\\.ค\\.?"), ("november|nov", "พฤศจิกายน|พฤศจิกา|พ\\.ย\\.?"), ("december|dec", "ธันวาคม|ธันวา|ธ\\.ค\\.?")]
EN_MONTH = "(?P<m>" + "|".join(a for a, _ in MONTHS) + r")\b\.?"
TH_MONTH = "(?P<m>" + "|".join(b for _, b in MONTHS) + ")"
month_no = lambda s: next(i + 1 for i, pair in enumerate(MONTHS) if any(re.fullmatch(x, s, I) for x in pair))
YEAR = r"(?:พ\.ศ\.|ค\.ศ\.|ปี)?\s*(?P<y>\d{4}|\d{2}(?!\d|[.,:]\d|\s*(?:วัน|คน|บาท|ชิ้น|ครั้ง|น\.)))?"
DATES = [re.compile(r"(?P<y>\d{4})-(?P<n>\d{1,2})-(?P<d>\d{1,2})(?!\d)"), re.compile(r"(?<![\d/])(?P<d>\d{1,2})/(?P<n>\d{1,2})/(?P<y>\d{4}|\d{2})(?![\d/])"),
         re.compile(rf"(?<!\d)(?P<d>\d{{1,2}})\s*{TH_MONTH}\s*{YEAR}"), re.compile(rf"{TH_MONTH}\s*{YEAR}"),
         re.compile(rf"\b{EN_MONTH}\s+(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(?P<y>\d{{4}}))?", I), re.compile(rf"(?<!\d)(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{EN_MONTH}(?:,?\s+(?P<y>\d{{4}}))?", I)]
MONTH_ALONE = re.compile(rf"\b(?!may\b){EN_MONTH}(?:,?\s+(?:of\s+)?(?P<y>\d{{4}}))?|(?<=\bin )(?P<m2>May)\b(?:\s+(?P<y2>\d{{4}}))?", I)
common_year = lambda y: None if not y else (y - 543 if y >= 2400 else y if y >= 1900 else y + 2500 - 543 if y >= 43 else y + 2000)


def dates(text):
    """(the dates as (year or None, month, day or None, other reading), the text without them)."""
    found = []

    def one(m):
        g = m.groupdict()
        name = g.get("m") or g.get("m2")
        y, d = common_year(int(g.get("y") or g.get("y2") or 0)), int(g["d"]) if g.get("d") else None
        n = month_no(name) if name else int(g["n"])
        if not 1 <= n <= 31 or d and not 1 <= d <= 31 or n > 12 and (d or 99) > 12:
            return m[0]
        if n > 12:
            n, d = d, n
        found.append((y, n, d, not name and "/" in m[0] and d <= 12))
        return " "
    for x in DATES + [MONTH_ALONE]:
        text = x.sub(one, text)
    return found, text


def same_date(a, b):
    y = not a[0] or not b[0] or a[0] == b[0]
    return y and ((a[1], a[2]) == (b[1], b[2]) or a[2] is None and a[1] == b[1] and b[2] is None or (a[3] or b[3]) and (a[1], a[2]) == (b[2], b[1]))


TH_NUM = {"ศูนย์": 0, "หนึ่ง": 1, "สอง": 2, "สาม(?!ารถ)": 3, "สี่": 4, "ห้า(?!ม)": 5, "หก(?!ล้ม)": 6, "เจ็ด": 7, "แปด": 8, "เก้า(?!อี้)": 9}
ONE = "(?:" + "|".join(TH_NUM) + "|เอ็ด|ยี่)"
TH_NUMBER = re.compile(rf"(?:(?P<h>{ONE})ร้อย)?(?:(?P<t>{ONE})?สิบ)?(?P<o>{ONE})?(?!ฟ้า)")
EN_NUM = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), range(21)))
EN_TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
EN_NUMBER = re.compile(rf"\b(?:(?P<t>{'|'.join(EN_TENS)})(?:[- ](?P<o>{'|'.join(list(EN_NUM)[1:10])}))?|(?P<u>{'|'.join(EN_NUM)}))\b", I)
EN_ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "once": 1, "twice": 2, "both": 2, "double": 2, "dozen": 12, "single": 1, "pair": 2}
thai_digit = lambda s: 1 if s == "เอ็ด" else 2 if s == "ยี่" else next(v for k, v in TH_NUM.items() if re.match(k, s) or k.startswith(s))
SCALE = {"ร้อย(?!ละ)|hundred": 100, "พันล้าน|billion|bn": 1e9, "พัน(?!ธ)|thousand|k": 1e3, "หมื่น": 1e4, "แสน": 1e5, "ล้าน|million|mn|m": 1e6}
TIMES = [(re.compile(r"(?<![\d.:])(?P<h>\d{1,2})(?:[:.](?P<m>\d{2}))?\s*(?P<ap>[ap])\.?m\b\.?", I), "en"), (re.compile(r"(?<![\d.:])(?P<h>\d{1,2})[.:](?P<m>\d{2})(?=\s*(?:น\.|นาฬิกา|(?:ถึง|-|–)\s*\d{1,2}[.:]\d{2}\s*(?:น\.|นาฬิกา)))\s*(?:น\.|นาฬิกา)?"), "th"),
         (re.compile(r"(?<![\d.:])(?P<h>\d{1,2}):(?P<m>\d{2})(?![\d:])"), "plain"), (re.compile(r"(?P<w>บ่าย)\s*(?P<h>\d{1,2})?\s*โมง(?P<half>ครึ่ง)?|(?<![\d.])(?P<h2>\d{1,2})\s*โมง\s*(?P<w2>เช้า|เย็น)?(?P<half2>ครึ่ง)?"), "โมง"),
         (re.compile(r"(?<![\d.])(?P<h>\d)\s*ทุ่ม(?P<half>ครึ่ง)?"), "ทุ่ม"), (re.compile(r"ตี\s*(?P<h>[1-5])(?!\d)(?P<half>ครึ่ง)?"), "ตี"), (re.compile(r"เที่ยงคืน|\bmidnight\b", I), 0), (re.compile(r"(?<!มื้อ)(?<!อาหาร)(?<!ข้าว)(?<!พัก)เที่ยง(?:วัน)?(?!คืน)(?!ตรง\s*ถึง)|\bnoon\b", I), 720)]


# สามพันสองร้อย, once its parts are digits: "~3 พัน ~200" is one figure
CHAIN = re.compile(r"(?:~?(?<!\d)(?P<n>\d+)\s*)?(?P<big>ล้าน|แสน|หมื่น|พัน(?!ธ|ล้าน))(?P<rest>(?:\s*~\d+\s*(?:แสน|หมื่น|พัน(?!ธ|ล้าน)))*(?:\s*~\d+(?!\d|\s*(?:แสน|หมื่น|พัน|ล้าน)))?)")
TENS = {"ล้าน": 10 ** 6, "แสน": 10 ** 5, "หมื่น": 10 ** 4, "พัน": 1000, "": 1}


def together(m):
    parts = [(int(m["n"] or 1), TENS[m["big"]])] + [(int(n), TENS[w]) for n, w in re.findall(r"~(\d+)\s*(แสน|หมื่น|พัน|)", m["rest"])]
    small = all(n * w < before for (_, before), (n, w) in zip(parts, parts[1:]))
    return f" ~{sum(n * w for n, w in parts)} " if len(parts) > 1 and small else m[0]


def spelled(text, thai):
    """Numbers written in words, as digits marked with ~, which need not be repeated."""
    if not thai:
        def one(m):
            v = EN_TENS[m["t"].lower()] + (EN_NUM[m["o"].lower()] if m["o"] else 0) if m["t"] else EN_NUM[m["u"].lower()]
            return f"~{v} "
        return EN_NUMBER.sub(one, text)

    def one(m):
        if not (m["h"] or m["o"] or "สิบ" in m[0]):
            return m[0]
        v = (thai_digit(m["h"]) * 100 if m["h"] else 0) + ((thai_digit(m["t"]) if m["t"] else 1) * 10 if "สิบ" in m[0] else 0) + (thai_digit(m["o"]) if m["o"] else 0)
        return f" ~{v} "
    return CHAIN.sub(together, TH_NUMBER.sub(one, text))


def clock(m):
    """Half past two, a quarter to nine: 2:30, 8:45."""
    h = int(m[3]) if m[3].isdigit() else EN_NUM.get(m[3].lower(), 0)
    if not 1 <= h <= 12:
        return m[0]
    part = 30 if m[1].lower() == "half" else 15
    return f"{h}:{part:02d}" if m[2].lower() == "past" else f"{(h - 2) % 12 + 1}:{60 - part}"


def times(text):
    """(the times as minutes and whether they may also be twelve hours later, the text without them)."""
    text = re.sub(r"(\d)\s*ทุ่ม\s*(\d{2})(?!\d)", lambda m: f"{int(m[1]) + 18}:{m[2]}", text)
    text = re.sub(r"(บ่าย|(?<!\d))\s*~?(\d{1,2})\s*โมง\s*(เย็น|เช้า)?\s*~?(\d{2})(?:\s*นาที)?(?!\d|[.,]\d|\s*[ก-๙%])", lambda m: f" {int(m[2]) + (12 if (m[1] or m[3] == 'เย็น') and int(m[2]) < 12 else 0)}:{m[4]}", text)
    text = re.sub(r"บ่าย\s*~?(\d)\s*ครึ่ง", r"บ่าย \1 โมงครึ่ง", text)
    text = re.sub(r"\b(half|(?:a )?quarter) (past|to) (\w+)\b", clock, text, flags=I)
    found = []

    def add(kind):
        def one(m):
            if isinstance(kind, int):
                found.append((kind, False)); return " "
            g = m.groupdict(); h = int(g.get("h") or g.get("h2") or 1); half = 30 if g.get("half") or g.get("half2") else int(g.get("m") or 0)
            if h > 24 or half > 59:
                return m[0]
            word = g.get("w") or g.get("w2")
            loose = kind == "plain" and h <= 12 or kind == "โมง" and not word
            if kind == "en":
                h = h % 12 + (12 if g["ap"].lower() == "p" else 0)
            elif kind == "ทุ่ม":
                h += 18
            elif word in ("บ่าย", "เย็น"):
                h += 12 if h < 12 else 0
            found.append((h % 24 * 60 + half, loose)); return " "
        return one
    for x, kind in TIMES:
        text = x.sub(add(kind), text)
    return found, text


UNITS = [  # one name for each unit, with what it is in the smallest of its kind
    ("mg", "มก\\.?|มิลลิกรัม", "mg|milligrams?", ("w", .001)), ("kg", "กก\\.?|กิโลกรัม|กิโล(?!เมตร)|โล(?![ก-๙])", "kgs?|kilograms?|kilos?", ("w", 1000)), ("g", "กรัม|ก\\.(?![ก-๙])", "g|grams?", ("w", 1)), ("ton", "ตัน", "tons?|tonnes?", ("w", 1e6)),
    ("mm", "มม\\.?|มิลลิเมตร|มิล(?!ลิ)", "mm|millimet(?:er|re)s?", ("d", 1)), ("cm", "ซม\\.?|เซนติเมตร|เซน(?!ต)", "cm|centimet(?:er|re)s?", ("d", 10)), ("km", "กม\\.?|กิโลเมตร", "km|kilomet(?:er|re)s?", ("d", 1e6)), ("m", "เมตร|ม\\.(?![ก-๙])", "m|met(?:er|re)s?", ("d", 1000)),
    ("inch", "นิ้ว", "inch(?:es)?", ("d", 25.4)), ("foot", "ฟุต(?!บอล)", "foot|feet|ft", ("d", 304.8)), ("mile", "ไมล์", "miles?", ("d", 1609344)),
    ("ml", "มล\\.?|มิลลิลิตร|ซีซี", "ml|millilit(?:er|re)s?|cc", ("v", 1)), ("l", "ลิตร|ล\\.(?![ก-๙])", "l|lit(?:er|re)s?", ("v", 1000)),
    ("second", "วินาที", "seconds?|secs?", ("t", 1)), ("minute", "นาที", "minutes?|mins?", ("t", 60)), ("hour", "ชั่วโมง|ชม\\.?", "hours?|hrs?", ("t", 3600)), ("night", "คืน(?!เงิน|สินค้า|ของ|ภายใน|ได้)", "nights?", ("n", 1)), ("day", "วัน(?!ที่|ละ)", "days?", ("t", 86400)),
    ("week", "สัปดาห์|อาทิตย์", "weeks?", ("t", 604800)), ("month", "เดือน(?!ละ)", "months?", ("mo", 1)), ("year", "ปี|ขวบ", "years?(?:[- ]old)?", ("mo", 12)),
    ("baht", "บาท|฿", "baht|thb|฿", ("baht", 1)), ("dollar", "ดอลลาร์|เหรียญ", "dollars?|usd|\\$", ("usd", 1)), ("euro", "ยูโร", "euros?|eur|€", ("eur", 1)), ("yen", "เยน", "yen|jpy|¥", ("jpy", 1)),
    ("%", "%|เปอร์เซ็นต์", "%|percent|per cent", ("%", 1)), ("celsius", "°\\s*[Cc]|องศา(?:เซลเซียส)?", "°\\s*c|degrees?(?: celsius)?", ("c", 1)), ("fahrenheit", "°\\s*[Ff]|องศาฟาเรนไฮต์", "°\\s*f|degrees fahrenheit", ("f", 1))]
KIND = {n: k for n, _, _, k in UNITS}
AFTER = {True: [(n, re.compile(rf"\s*(?:{a})")) for n, a, _, _ in UNITS], False: [(n, re.compile(rf"\s*-?(?:{b})(?![A-Za-z])", I)) for n, _, b, _ in UNITS]}
FRONT = {"$": "dollar", "฿": "baht", "€": "euro", "¥": "yen"}
VALUE = re.compile(r"(?P<soft>~)?(?<![\d.,])(?P<front>[$฿€¥]\s*)?(?P<n>\d+(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)*)(?P<ord>st|nd|rd|th)?(?![\d])", I)


def values(text, thai):
    """[(value, unit or "", soft)]: soft ones, written in words, may be left out."""
    out = []
    for m in VALUE.finditer(text):
        n = m["n"].replace(",", "")
        if n.count(".") > 1:
            out.append((n, "", False)); continue
        v, rest = float(n), text[m.end():]
        for x, by in SCALE.items():
            s = re.match(rf"\s*(?:{x})(?![A-Za-z])", rest, I)
            if s and not (s[0].strip().lower() in ("m", "k") and s[0][:1].isspace()):
                v, rest = v * by, rest[s.end():]
                break
        unit = FRONT.get((m["front"] or "").strip(), "") or next((u for u, x in AFTER[thai] if x.match(rest)), "")
        if thai and re.search(r"ร้อยละ\s*$", text[:m.start()]):
            unit = "%"
        if thai and re.match(r"\s*(?:[ก-๙]{1,9})?ครึ่ง", rest) and v == int(v):
            v += .5
        elif not thai and re.match(r"\s*(?:and a half|½)", rest):
            v += .5
        out.append((v, unit, bool(m["soft"])))
    low = text.lower()
    if not thai:
        out += [(float(EN_ORD[w]), "", True) for w in re.findall(r"[a-z]+", low) if w in EN_ORD] + [(.5, "", True)] * len(re.findall(r"\bhalf\b|½", low)) + [(.25, "", True)] * low.count("quarter")
    else:
        out += [(12.0, "", True)] * low.count("โหล") + [(1.0, "", True)] * low.count("แรก") + [(2.0, "", True)] * len(re.findall("คู่(?!มือ|แข่ง|สมรส)|ทั้งสอง", low)) + [(.5, "", True)] * low.count("ครึ่ง") + ([(1.5, "hour", True)] if "ชั่วโมงครึ่ง" in low else [])
    return out


def equal(a, b):
    """How two values fit: 2 the same, 1 the same but in another unit, 0 not. A year may be counted from Christ or from Buddha."""
    if isinstance(a[0], str) or isinstance(b[0], str):
        return 2 if a[0] == b[0] else 0
    ka, kb = KIND.get(a[1]), KIND.get(b[1])
    if ka and kb and ka[0] == kb[0] and abs(a[0] * ka[1] - b[0] * kb[1]) < 1e-6 * max(1, a[0] * ka[1]):
        return 2
    if abs(a[0] - b[0]) < 1e-9:
        return 1 if ka and kb and a[1] != b[1] and {a[1], b[1]} != {"day", "night"} else 2
    lo, hi = sorted((a[0], b[0]))
    return 2 if hi - lo == 543 and 1900 <= lo <= 2100 else 0


show = lambda v: v[0] if isinstance(v[0], str) else (f"{v[0]:,.10g}" if v[0] < 1e15 else str(v[0])) + (f" {v[1]}" if v[1] else "")


def numbers(source, result, thai, extra=("", "")):
    """Findings about figures. thai: whether the source is Thai."""
    out, sides = [], []
    for text, th in ((source, thai), (result, not thai)):
        text = re.sub(r"(?m)^\s*(?:\d{1,2}[.)]|\(\d{1,2}\)|\d{1,2}(?:\.\d{1,2}){1,3}\.?(?=\s))\s*", " ", text)
        text = re.sub(r"\b[Qq]([1-4])\b", r"\1 ", text)
        d, text = dates(text)
        c, text = times(spelled(text, th).replace("~ ", "~") if th and re.search("โมง|ทุ่ม|ตี|บ่าย", text) else text)
        c = [x for x in c]
        text = text if "~" in text else spelled(text, th)
        sides.append((d, c, values(text, th)))
    (d1, t1, v1), (d2, t2, v2) = sides
    say = lambda d: "-".join(str(x) for x in (d[2], d[1], d[0]) if x)
    for a, b, word in ((d1, d2, "lost"), (d2, d1, "not in the source")):
        left = list(b)
        for x in a:
            hit = next((y for y in left if same_date(x, y)), None)
            if hit:
                left.remove(hit)
            elif not any(same_date(x, y) for y in b) and not (x[2] and not x[0] and any(v[0] == x[2] for v in (v2 if a is d1 else v1))):
                out.append(("date", "wrong", f"{say(x)} {word}"))
    fits = lambda x, y: (x[0] - y[0]) % 1440 == 0 or (x[1] or y[1]) and (x[0] - y[0]) % 720 == 0
    for a, b, word, vs in ((t1, t2, "lost", v2), (t2, t1, "not in the source", v1)):
        for x in a:
            if not any(fits(x, y) for y in b) and not any(not isinstance(v[0], str) and v[0] in (x[0] // 60, x[0] // 60 % 12, x[0] // 60 + x[0] % 60 / 100) for v in vs):
                out.append(("time", "wrong", f"{x[0] // 60:02d}:{x[0] % 60:02d} {word}"))
    left, right = list(v1), list(v2)
    for need in (2, 1):
        for hard in (False, True):  # figures first, then those in words
            for x in list(left):
                if x[2] != hard:
                    continue
                hit = next((y for y in sorted(right, key=lambda y: y[2]) if equal(x, y) == need), None)
                if hit:
                    left.remove(x); right.remove(hit)
                    if need == 1:
                        out.append(("unit", "wrong", f"{show(x)} became {show(hit)}"))
    said, instead = ([v for v in side if v[2] and not isinstance(v[0], str) and v[0] >= 2 and not any(equal(v, y) for y in all_)] for side, all_ in ((left, v2), (right, v1)))
    if len(said) == len(instead) == 1:  # two against three: a number in words may be left out, but not become another
        out.append(("number", "wrong", f"{show(said[0])} became {show(instead[0])}"))
        left.remove(said[0]); right.remove(instead[0])
    clock = [t for t, _ in t1 + t2]
    near = re.search(r"\b(?:couple|few|several)\b", source + result, I)
    loose = re.search("ทุ่ม|โมง", source + result)
    years = {d[0] for d in d1 + d2 if d[0]}
    known = lambda v, vs: not isinstance(v[0], str) and (v[0] - 543 in years or v[0] in years or near and v[0] <= 5 or loose and v[0] <= 12) or any(equal(v, y) for y in vs) or not isinstance(v[0], str) and any(v[0] in (t // 60, t // 60 % 12) for t in clock) or any(v[0] in (d[2], d[1], d[0]) for d in d1 + d2)
    for side, all_, word in ((left, v2, "lost"), (right, v1, "not in the source")):
        for x in side:
            if known(x, all_) and not x[2]:
                continue
            if not isinstance(x[0], str) and not x[1] and x[0] in {float(n) for n in re.findall(r"\d+", extra[1 if word == "lost" else 0])}:
                continue  # the 52 of บี-52 and B-52  # said once where the other side says it twice
            if not x[2] and (word == "lost" or x[0] != 1):
                out.append(("number", "wrong", f"{show(x)} {word}"))
            elif x[2] and x[0] not in (0, 1, .5, .25) and not known(x, all_) and x[1]:
                out.append(("number", "unsure", f"{show(x)}, written in words, {word}"))
    return out


# ---------------------------------------------------------------- names and stray words

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ordinary_words.txt"), encoding="utf-8") as f:
    COMMON = {w for l in f if not l.startswith("#") for w in l.split()}
PLACES = {"cambodia": "กัมพูชา|เขมร", "burma": "พม่า|เมียนมา", "burmese": "พม่า|เมียนมา", "european": "ยุโรป", "british": "อังกฤษ|บริเตน", "britain": "อังกฤษ|บริเตน", "asian": "เอเชีย|อาเซียน", "pacific": "แปซิฟิก", "greek": "กรีก", "greece": "กรีซ|กรีก", "spanish": "สเปน", "spain": "สเปน", "italian": "อิตาลี", "dutch": "ดัตช์|เนเธอร์แลนด์|ฮอลแลนด์", "swiss": "สวิส", "egypt": "อียิปต์", "turkey": "ตุรกี|ไก่งวง", "roman": "โรม", "buddhist": "พุทธ|พระ|วัด", "christian": "คริสต์", "muslim": "มุสลิม|อิสลาม", "islamic": "อิสลาม", "bangkok": "กรุงเทพ|กทม", "phuket": "ภูเก็ต", "chiang": "เชียง", "mai": "ใหม่", "rai": "ราย", "nonthaburi": "นนทบุรี", "thailand": "ไทย|ประเทศ", "thai": "ไทย|บาท", "khon": "ขอนแก่น", "kaen": "ขอนแก่น", "korat": "โคราช|นครราชสีมา", "nakhon": "นคร", "songkhla": "สงขลา", "japan": "ญี่ปุ่น", "japanese": "ญี่ปุ่น", "china": "จีน", "chinese": "จีน", "english": "อังกฤษ", "england": "อังกฤษ", "korea": "เกาหลี", "korean": "เกาหลี", "german": "เยอรม", "germany": "เยอรมนี|เยอรมัน", "france": "ฝรั่งเศส", "french": "ฝรั่งเศส", "american": "อเมริกัน|อเมริกา|สหรัฐ", "america": "อเมริกา|สหรัฐ", "europe": "ยุโรป", "asia": "เอเชีย", "buddha": "พุทธ", "christmas": "คริสต์มาส", "songkran": "สงกรานต์", "singapore": "สิงคโปร์", "malaysia": "มาเลเซีย", "vietnam": "เวียดนาม", "laos": "ลาว", "myanmar": "พม่า|เมียนมา", "hong": "ฮ่องกง", "kong": "ฮ่องกง", "india": "อินเดีย", "russia": "รัสเซีย"}
ORDINARY = re.compile(r"(?:mon|tues|wednes|thurs|fri|satur|sun)days?|mr|mrs|ms|miss|dr|khun|company|co|ltd|limited|section|chapter|page|table|note|part|step|day|room|floor|branch|article|clause|i|i'm|i've|i'll|i'd|god|ok|internet|web|led|warning|caution|important|may|also", I)


FRONT_PART = re.compile("Bang|Ban|Chiang|Nakhon|Khon|Mae|Nong|Koh|Ko|Samut|Lat|Hua|Hat|Don|Phra|Wat|Khlong|Sam|San|Tha|New|North|South|East|West|Saint|San|Los|Port")  # says little of which place it is


def proper(english):
    """Names in an English text: words with a capital that do not begin a sentence. Those that stand together are one name: (Franklin, County, Judge)."""
    text = re.sub(r"(?m)^\s*(?:#{1,6}|[-*+]|\d+[.)])\s+", "", english)
    out = []
    for m in re.finditer(r"[A-Z][a-z]+(?:'s)?\b", text):
        before = text[:m.start()].rstrip()
        if before and (re.search(r"\b(?:Dr|Mr|Mrs|Ms|Prof|St|Mt)\.$", before) or not re.search(r"[.!?:\n\"“(|]$", before)) and text[:m.start()][-1:] != "\n":
            w = re.sub("'s$", "", m[0])
            if len(w) > 2 and w.lower() not in COMMON and not {w.lower().rstrip("s"), re.sub("ies$", "y", w.lower()), re.sub("(?:al|ary|ed|ing|ment)$", "", w.lower())} & COMMON and not ORDINARY.fullmatch(w) and not re.fullmatch(EN_MONTH, w, I):
                if out and re.fullmatch(r"(?:'s)?[ -](?:(?:of|the|and|for) )?(?:[A-Z][\w'.-]* )*", text[end:m.start()]):
                    out[-1] += (w,)
                else:
                    out.append((w,))
                end = m.end()
    return [w for w in dict.fromkeys(out) if len(re.findall(r"[A-Za-z]+", text)) < 5 or len(re.findall(r"[A-Z][a-z]+", text)) < 0.6 * len(re.findall(r"[A-Za-z]+", text))]  # a title in capitals names nothing


@functools.lru_cache(4096)
def heard(word, thai_text):
    """Whether some run of the Thai text sounds like the English word."""
    if any(word in e.split("_") and re.search(t, thai_text) for e, t in zip(PROVINCES[::2], PROVINCES[1::2])):
        return True
    if re.search(PLACES.get(word.lower(), "$^"), thai_text) or word.lower() in thai_text.lower():
        return True
    root = re.sub(r"(?<=[a-z]{4})(?:ian|an|ese|ish)$", "", word)  # Malaysian, Belgian: ชาวมาเลเซีย, ชาวเบลเยียม
    if root != word and re.search("ชาว|ภาษา|คน|ของ|สัญชาติ", thai_text) and (heard(root + "ia", thai_text) or heard(root, thai_text) or heard(root + "um", thai_text)):
        return True
    best = 0
    for run in re.findall("[\u0E00-\u0E7F]+", thai_text):
        starts = [i for i, c in enumerate(run) if c in spell.CONSONANT + "เแโใไ"]
        for i in starts:
            for n in range(3, min(15, len(run) - i) + 1):
                if i + n < len(run) and not (run[i + n] in spell.CONSONANT + "เแโใไ"):
                    continue
                best = max(best, spell.alike(word, run[i:i + n]))
                if best >= 0.78:
                    return True
    return False


# ---------------------------------------------------------------- meaning: no, limits, exceptions, warnings, opposites

def cues(*pairs):
    return [(re.compile(a, I), re.compile(b)) for a, b in pairs]


# said with a "no" that is not one, taken out before anything is counted
EMPTY = (re.compile(r"\bcan(?:'t|not) (?:agree|thank)\b.{0,12}\b(?:more|enough)\b|\bcan't wait\b|\bnon-?\s?stop\b|\bdon't forget\b|\bdo not forget\b|\bwhether or not\b|\bnot (?:only|just)\b|\botherwise\b|\bnot to mention\b|\bno problem\b|\bno doubt\b|\bno matter\b|\bNo\.\s*\d", I), re.compile("อย่าลืม|ไม่งั้น|ไม่อย่างนั้น|มิฉะนั้น|ไม่เช่นนั้น|(?<=[ก-๙])(?<!หรือ)ไม่ก็|ไม่มีที่ติ|ไม่เหมือนใคร|ไม่เพียงแค่|หรือไม่(?!ก็)|ใช่ไหม|ไม่เพียง|ไม่ใช่แค่|ไม่ว่า(?!ง|จ้าง)|ไม่กี่|ไม่นาน|ไม่ช้า|ไม่มีวันหยุด|ไม่เป็นไร|ไม่มีปัญหา|หรือไม่ก็ได้|วันเว้นวัน"))
# the same thing said with a "no" in one language and without in the other: each pair is taken out of both texts
SAME = cues((r"\b(?:hardly|barely|scarcely|seldom|rare(?:ly)?|infrequent\w*|(?<!a )(?:little|few))\b", "แทบ(?:จะ)?[ก-๙]{0,12}?(?:ไม่|มิ)|ไม่(?:ค่อย|ใคร่|บ่อย|มาก(?!กว่า))"), (r"\b(?:in|un)equal\w*|\bdisparit\w*|\buneven\w*", "ไม่เท่า(?:เทียม|กัน)(?:กัน)?|ไม่เสมอภาค"), (r"\bprevent\w*|\bstop(?:s|ped)?\b|\bkeep\w*\b|\bavoid\w*", "(?:ป้องกัน|กัน|ห้าม|ระวัง|หลีกเลี่ยง|เลี่ยง)(?:มิ|ไม่)ให้"), (r"\binfinit\w*|\bcountless\b|\binnumerable\b|\bunlimited\b|\bendless\w*", "นับไม่ถ้วน|ไม่(?:มีที่|มี)?สิ้นสุด|ไม่จำกัด|ไม่อั้น|ไม่รู้จบ"),
            (r"\bcensure\w*|\b(?:dis|mis)trust\w*|\bno[- ]confidence\b", "ไม่ไว้(?:วาง)?ใจ"), (r"\b(?:have|has|had) yet to\b|\bpending\b", "ยังไม่(?:ได้)?|ยังมิได้"), (r"\bkeep\b.{0,40}?\b(?:from|confidential|secret|private)\b|\bconfidential\w*|\banonym\w*|\bundisclosed\b", "ไม่(?:เปิดเผย|ระบุชื่อ|แพร่งพราย|บอกต่อ)"), (r"\b(?:sick|ill|unwell)\b", "ไม่(?:ค่อย)?สบาย"),
            (r"\b(?:absent|away)\b", "ไม่(?:อยู่|มา)"), (r"\bfree\b|\bcomplimentary\b", "ไม่(?:มี|เสีย|คิด|ต้องเสีย)ค่า|ไม่มีน้ำตาล|ไม่คิดเงิน"), (r"\bhat(?:e|es|ed)\b|\bdislik\w*", "ไม่ชอบ"), (r"\bvegetarian\w*|\bmeatless\b", "ไม่(?:กิน|ทาน)เนื้อ(?:สัตว์)?"), (r"\blate\b|\bmiss(?:ed)?\b", "ไม่(?:ทัน|ตรงเวลา)"), (r"\brefus\w*", "ไม่ยอม"), (r"\braw\b|\bundercooked\b", "ไม่สุก"),
            (r"\bconstant\w*|\bcontinuous\w*", "ไม่หยุด|ไม่ขาด"), (r"\bin(?:competent|competence|sufficient|adequate|secure|complete|correct|accurate|valid|capable|definite)\w*|\b(?!un)[a-z]{3,}less\b", "ไร้|ไม่(?=เพียงพอ|พอ|สามารถ|มั่นคง|ครบ|สมบูรณ์|ถูกต้อง|มีกำหนด)"))
# "not" with a word, and the word that means its opposite: not spicy, mild. A real fault says the word itself, so none is hidden by these
NOT = r"(?:\bnot|n't)(?: \w+)? "
SAME += cues((r"\bmild\b", "ไม่(?:ค่อย)?(?:เผ็ด|แรง|จัด)"), (r"\bnormal\w*|\bfine\b", "ไม่(?:มีไข้|ผิดปกติ|เป็นอะไร)"), (r"\bcheap\w*|\baffordable\b|\binexpensive\b", "ไม่แพง"), (r"\bshallow\b", "ไม่ลึก"), (NOT + r"deep\b", "(?<!ไม่)ตื้น"), (r"\bskip\w*|\bbypass\w*", "ไม่(?:จอด|หยุด|ผ่าน|แวะ)"), (r"\bleft\b|\bforgot\w*", "ไม่ได้(?:เอา|พก|หยิบ|นำ)|ลืม(?=.*ไม่)"), (r"\bquiet\w*|\bsilent\w*", "ไม่(?:ส่ง|มี)?(?:เสียง|ดัง|พูด)"), (r"\beas(?:y|ily)\b|\bsimple\b", "ไม่ยาก"), (r"\bnear\w*|\bclose\b", "ไม่ไกล"),
             (r"\bfar\b", "ไม่ใกล้"), (r"\bsafe\w*|\bharmless\b", "ไม่(?:เป็น|มี)?(?:อันตราย|เสี่ยง)"), (r"\bdangerous\b|\bhazard\w*|\brisky\b", "ไม่ปลอดภัย"), (r"\bdirty\b", "ไม่สะอาด"), (r"\bshort\b|\bbrief\w*|\bquick\w*|\bsoon\b", "ไม่(?:ยาว|นาน|ช้า)"), (r"\bsmall\b|\bmodest\w*", "ไม่(?:ใหญ่|มาก(?!กว่า))"), (r"\bsingle\b", "ไม่(?:ได้)?แต่งงาน"),
             (r"\bsame\b|\bidentical\b|\bstead\w*|\bstable\b|\bconstant\b", "ไม่(?:ต่าง|แตกต่าง|เปลี่ยน)"), (r"\bdiffer\w*|\bvar(?:y|ies|ied)\b|\bmismatch\w*", "ไม่(?:เหมือน|เท่า|ตรง)(?:กัน)?"), (r"\bbusy\b|\boccupied\b|\btaken\b|\bengaged\b", "ไม่ว่าง"), (r"\bfail\w*", "ไม่(?:ผ่าน|สำเร็จ)"), (r"\bweak\w*|\bfrail\b", "ไม่แข็งแรง"), (r"\bdry\b", "ไม่เปียก"), (r"\bempty\b|\bdeserted\b", "ไม่มี(?:คน|ใคร|ของ|อะไร)"),
             (NOT + r"(?:expensive|pricey)\b", "(?<!ไม่)ถูก"), (NOT + r"far\b", "(?<!ไม่)ใกล้"), (NOT + r"(?:hard|difficult)\b", "(?<!ไม่)ง่าย"), (NOT + r"(?:loud|noisy)\b", "เงียบ"), (NOT + r"work(?:ing)?\b", "(?<!ไม่)(?:เสีย|พัง)"), (NOT + r"(?:safe)\b", "(?<!ไม่)อันตราย"), (NOT + r"(?:clean)\b", "(?<!ไม่)สกปรก"), (NOT + r"(?:ripe)\b", "(?<!ไม่)ดิบ"), (NOT + r"(?:easy)\b", "(?<!ไม่)ยาก"), (NOT + r"(?:heavy)\b", "(?<!ไม่)เบา"), (NOT + r"(?:full)\b", "(?<!ไม่)ว่าง"))
STRONG = (re.compile(r"\b(?:not|no|never|none|nothing|nobody|nowhere|neither|nor|without|cannot|can't|\w+n't|(?:do|did|does|wo|ca|is|are|was|were|would|could|should|have|has|had)nt)\b", I), re.compile("ไม่|มิ(?=ได้|ให้|ควร|อาจ|ต้อง|ชอบ)|อย่า(?!ง)|ห้าม|ไร้|ปราศจาก|(?:^|(?<=[ (]))งด|งด(?=เว้น|ให้|รับ|จำหน่าย|ใช้|สูบ|ขาย|เข้า|บริการ|ดื่ม)"))
# words with a "no" inside: each may stand for one of the other language. The second pattern is what the word itself says there: when the other text has it, the word is used up by that
WEAK_EN = cues((r"\bun(?!it|ion|iq|der|til|less|iver|ite|ify)[a-z]{3,}|\bin(?:valid|correct|complete|accurate|active|sufficient|eligible|visible|accessible|ability|secure|capable|expensive)\w*|\bim(?:possible|passable|proper|mature)\w*|\bnon-?[a-z]{3,}|\b(?:irregular|irrelevant|irreversible|illegal|illegible)\w*|\bdis(?:allow|able|agree|connect|continu|qualif|approv|regard)\w*", "$^"),
               (r"\bfail\w*|\black\w*|\bunable\b", "ล้มเหลว|ขาดแคลน"), (r"\bmissing\b|\blos[et]s?\b|\blosing\b", "หาย|เสีย(?!ค่า|เงิน)|แพ้"), (r"\brefus\w*|\breject\w*|\bden(?:y|ie[sd])\b|\bdeclin\w*", "ปฏิเสธ|ลดลง"), (r"\bavoid\w*|\bprevent\w*|\bkeep (?:out|away|off)\b|\bbeware\b|\brefrain\w*", "หลีกเลี่ยง|ป้องกัน|พ้น"),
               (r"\bforbid\w*|\bprohibit\w*|\bbann?(?:ed)?\b", "$^"), (r"\bfree\b|\bwaive\w*|\bexempt\w*", "ฟรี|ยกเว้น|ว่าง"), (r"\bout of\b|\bsold out\b|\brun out\b|\bexpir\w*", "หมด|พ้น"), (r"\bunless\b|\bexcept\w*|\bexclud\w*|\bother than\b|\binstead\b|\brather than\b", "ยกเว้น|เว้น|นอกจาก|แทน"),
               (r"\b(?!un)[a-z]{3,}less\b", "ไร้"), (r"\bcheap\w*|\binexpensive\b", "ถูก"), (r"\btaken\b|\boccupied\b|\bbusy\b", "ยุ่ง|เต็ม"), (r"\bdoubt\w*", "สงสัย"), (r"\bhat(?:e|es|ed)\b|\bdislike\w*", "เกลียด"), (r"\bout of order\b|\bwrong\b|\bbad(?:ly)?\b|\bignor\w*", "ผิด|เสีย|แย่|เมิน"),
               (r"\bhardly\b|\bbarely\b|\brarely\b|\bseldom\b|\bfew\b|\blittle\b", "แทบ|นานๆ|น้อย"), (r"\bstop\w*\b(?! (?:at|by|in|for)\b)|\bclosed\b|\bcancel\w*|\bbroken\b|\boptional\b|\bfar from\b|\beven if\b", "หยุด|ปิด|ยกเลิก|พัง|เสีย"))
WEAK_TH = cues((r"\bout of\b|\bsold out\b|\bexpir\w*|\ball\b|\bend(?:s|ed)?\b", "หมด"), (r"\bmissing\b|\blost\b|\blos[et]s?\b|\bdisappear\w*", "หาย(?!ใจ)|สูญ"), (r"\bbroken\b|\bdamag\w*|\bout of order\b|\bpay\w*", "เสีย(?!ง|ค่า|ภาษี|เงิน)|(?<!ลำ)พัง"), (r"\brefus\w*|\breject\w*|\bden(?:y|ie[sd])\b", "ปฏิเสธ"), (r"\bfail\w*", "ล้มเหลว|พลาด|สอบตก"),
               (r"\bexcept\w*|\bunless\b|\bwaive\w*|\bexempt\w*", "ยกเว้น|เว้น(?!ระยะ|วรรค)|นอกจาก"), (r"\bclos\w*|\bshut\w*|\bturn(?:s|ed)? off\b|\bswitch(?:es|ed)? off\b|\boff\b", "(?<!เ)ปิด"), (r"\bstop\w*|\bpaus\w*|\bholiday\w*", "หยุด"), (r"\bcancel\w*|\bquit\w*", "เลิก"), (r"\bavoid\w*|\bwarning\b|\bcaution\w*|\bcareful\w*|\bbeware\b", "ระวัง|หลีกเลี่ยง"), (r"\bfree\b", "ฟรี"),
               (r"\black\w*", "ขาด(?!ทุน)"), (r"\bonly\b", "เท่านั้น|เฉพาะ"), (r"\bout of (?:the )?reach\b|\baway\b", "พ้น"), (r"\bban\w*|\bprohibit\w*|\bforbid\w*", "ต้องห้าม"))
FIGURE = re.compile(r"\d|\b(?:an?|one|two|three|four|five|six|seven|eight|nine|ten|twelve|half|dozen|hundred|thousand|million)\b|(?:" + SMALL_NUMBERS + ")|ร้อย|พัน|หมื่น|ล้าน|ครึ่ง|เดียว", I)
HARDLY = re.compile(r"\b(?:hardly|barely|scarcely|seldom|rarely)\b", I), re.compile("ไม่|แทบ|น้อย|นานๆ|นาน ๆ|เกือบ|ยาก|เพิ่ง|เฉียด")
# limits, with the "no" that belongs to them
MOST = (r"\b(?:no|not|never)\b(?: \w+){0,3} (?:(?:more|longer|later|greater|higher|heavier|older)(?= than\b)(?: than)|exceed(?:ing)?)\b|\b(?:must|may|can|should|do|does|will|shall)(?:n't| not) exceed\b|\bcannot exceed\b|\bup to\b|\bat (?:the )?most\b|\bmaximum\b|\bmax\b|\blimited to\b|\b(?:limit|cap|ceiling)s?\b|\bcapped\b|\bas (?:much|many|long|late|far) as\b(?=.{0,6}\d)|\bor (?:less|fewer|under|below|younger|earlier)\b|≤|<=", "ไม่(?:ได้|ควร|ให้|ต้อง)?เกิน|ไม่มากกว่า|ไม่สูงกว่า|สูงสุด|มากสุด|อย่างมาก(?=\\s*\\d|ไม่)|ได้ถึง|จำกัด|เพดาน|วงเงิน|เต็มที่(?=\\s*\\d)|≤")
LEAST = (r"\bat least\b|\bminimum\b|\bno (?:less|fewer|lower|younger|earlier) than\b|\bnot (?:less|fewer|lower) than\b|\bor (?:more|older|above|over|higher|longer|later)\b|\band (?:over|above|older|up)\b|≥|>=", "อย่างน้อย|ขั้นต่ำ|ไม่ต่ำกว่า|ไม่น้อยกว่า|ขึ้นไป|ครบ(?=\\s*~?\\d)|ตั้งแต่(?=\\s*~?\\d+(?![\\d.:]*\\s*(?:น\\.|ม\\.ค|ก\\.พ|มี|เม|พ\\.|มิ|ก\\.|ส\\.|ต\\.|ธ|ถึง))[^ถ]{0,12}(?:ต้อง|ลด|ได้|ส่ง))|≥")
MORE = (r"\b(?:more|greater|higher|longer|later|older|heavier) than\b|\bover(?=[ -](?:the age of )?[\d~$])|\babove\b|\bexceed\w*|\bbeyond\b", "เกิน(?!ไป)|มากกว่า|สูงกว่า|นานกว่า|กว่า(?=\\s*~?\\d)")
LESS = (r"\b(?:less|fewer|lower|shorter|younger|smaller) than\b|\bunder(?= (?:the age of )?[\d~$])|\bbelow\b", "น้อยกว่า|ต่ำกว่า|(?<!คาด)(?<!นึก)(?<!เข้า)ไม่ถึง|ไม่ครบ")
NAY = (r"\brefus\w*|\breject\w*|\bignor\w*|\bden(?:y|ied)\b|\bturned away\b|\bdisqualif\w*|\bextra\b|\bsurcharge\w*|\badditional\b", "ปฏิเสธ|ตัดสิทธิ์|(?:จ่าย|เสีย|คิด|ชำระ)(?:เงิน)?เพิ่ม")
BEFORE = (r"\bbefore\b|\buntil\b|\btill\b|\bwithin\b|\bno later than\b|\bby(?= (?:the )?(?:[\d~]|end|noon|midnight|mon|tue|wed|thu|fri|sat|sun|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|next|tomorrow|tonight))|\bdue\b|\badvance\b|\bprior\b|\bnotice\b", "ก่อน(?!หน้านี้|\\s*(?:จึง|ถึง(?:จะ)?|แล้ว))|ภายใน|จนถึง|จนกว่า|ล่วงหน้า|กำหนด|ได้ถึง|ไม่เกินวันที่")
LATER = (r"\bafter\b|\bsince\b|\bfollowing\b|\bstarting\b|\bonwards?\b|\bfrom the (?:date|day)\b|\bonce\b", "หลัง(?!คา|บ้าน)|นับจาก|นับแต่|พ้น|เป็นต้นไป|ก่อน(?=\\s*(?:จึง|ถึง(?:จะ)?|แล้ว))")
EXCEPT = (r"\bexcept\w*|\bunless\b|\bexclud\w*|\bother than\b|\bapart from\b|\baside from\b|\bnot includ\w*|\bwaive\w*|\bexempt\w*|\bbut not\b", "ยกเว้น|เว้น(?!ระยะ|วรรค)|นอก(?:เหนือ|เสีย)?จาก|ไม่รวม|ไม่นับ|เว้นแต่")
BESIDES = r"\bbesides\b|\bin addition\b|\balong with\b|\bas well as\b|\bon top of\b"
ONLY = (r"\bonly\b|\bsolely\b|\bexclusively\b|\bnothing but\b|\bjust\b|\bnot suitable\b|\bmembers-only\b", "(?<!จำนวน)(?<!ชื่อ)(?<!หน่วย)เฉพาะ(?!เจาะจง|กิจ|ตัว)|เท่านั้น|แค่(?!ไหน|ใด|นี้)|เพียง(?!ใด|พอ)|อย่างเดียว|(?:รับ|มี|ใช้|กิน|ขาย|ให้)แต่(?!ละ|ง)")
# an exception or an "only" said by what comes of it: closed on Mondays, not without a ticket, a ticket is needed. Each counts only when the source does not have the word itself
OUTCOME = [(r"\bclos(?:ed|es)\b|\bshut\b", "(?<!เ)ปิด|(?<!วัน)หยุด(?!ราชการ|นักขัต|ยาว)"), (r"\bwithout\b", "(?:โดย|หาก|ถ้า)(?:ยัง)?(?:ไม่|มิ)|ไม่มี|ปราศจาก")]
IF_NOT = "(?:ถ้า|หาก)[ก-๙ ]{0,14}?ไม่|จนกว่า|โดย(?:ไม่|มิ)"
NEEDS = (r"\bmust\b|\bneed(?:s|ed)?\b|\brequire[sd]?\b|\bunless\b|\breserved\b|\brestricted\b|\bno other\b|\bnothing else\b|\bsole\b|\bprovided\b|\bas long as\b", "ต้อง(?!การ)|จึง|ถึงจะ|ก็ต่อเมื่อ|สงวน|เว้นแต่|นอก(?:เหนือ|เสีย)?จาก|" + IF_NOT)
STRICT = r"\bonly\b|\bfirst\b|\bonce\b|\bprovided\b|\bas long as\b", "เท่านั้น|เฉพาะ|จึง|ถึงจะ|ก็ต่อเมื่อ|ก่อนแล้ว|ก่อนถึง"
UNTIL = r"\bunless\b|\bexcept\b|\buntil\b|\bwithout\b", "เว้นแต่|ยกเว้น|จนกว่า|" + "(?:ถ้า|หาก)[ก-๙ ]{0,14}?ไม่"
ELSE = r"\boutside\b|\b(?:any|every|no)(?:one|body|thing|where)? (?:else|other)\b|\bother\b|\belsewhere\b", "นอก|อื่น"
WARN = (r"\bwarning\b|\bcaution\w*|\bdanger\w*|\bbeware\b|\brisk\w*|\bcareful\w*|\bhazard\w*|\bwatch out\b|\bmind the\b|\bavoid\w*|\bunsafe\b", "คำเตือน|(?<!เฝ้า)ระวัง|อันตราย|เสี่ยง|หลีกเลี่ยง")
PERHAPS = (r"\bmay\b|\bmight\b|\bpossibl[ey]\b|\bperhaps\b|\bprobabl[ey]\b|\b(?:un)?likely\b|\bcould\b|\bcan\b|\ballowed\b|\bpermitted\b|\bable\b", "อาจ|คง(?!เหลือ|ที่)|น่าจะ|บางที|เป็นไปได้|ได้|สามารถ|มีสิทธิ")
MUST = (r"\bmust\b|\bhave to\b|\bhas to\b|\bneed(?:s|ed)?\b|\brequire\w*|\bmandatory\b|\bshall\b|\bcompulsory\b|\bshould\b", "ต้อง|บังคับ|จำเป็น|ควร")
FREE_TO = (r"\boptional\b|(?:\bnot|n't) (?:have|need) to\b|\bno\b[\w ]{0,30} (?:required|needed|necessary)\b|\bnot (?:required|necessary|needed)\b|\bneed not\b|\bno need\b|\bvoluntary\b", "หรือไม่ก็ได้|ก็ได้|ไม่จำเป็น|ไม่บังคับ|ไม่ต้อง")
OPPOSITE = [((r"\bincreas\w*|\bris(?:e|es|en|ing)\b|\brose\b|\bgr(?:ew|ow|owth|own)\w*|\bup (?:by|from)\b|\bhigher\b", "เพิ่ม(?!เติม)|สูงขึ้น|เติบโต|โตขึ้น|ปรับขึ้น"), (r"\bdecreas\w*|\bf[ae]ll(?:s|en|ing)?\b|\bdrop\w*|\bdown (?:by|from)\b|\bdeclin\w*|\breduc\w*|\blower\b|\bless\b|\bshr[aiu]nk\w*", "ลด|ตกลง|ร่วง|น้อยลง|ต่ำลง")),
            ((r"\bturn(?:s|ed|ing)? on\b|\bswitch(?:es|ed)? on\b|\bopen\w*|\benabl\w*|(?<!un)\bplug\w* in\b", "เปิด|เสียบปลั๊ก"), (r"\bturn(?:s|ed|ing)? off\b|\bswitch(?:es|ed)? off\b|\bclos\w*|\bshut\w*|\bdisabl\w*|\bunplug\w*", "(?<!เ)ปิด|ถอดปลั๊ก")),
            ((r"\binclud\w*|\bincluding\b|\bplus\b", "(?<!ไม่)(?<!ยอด)(?<!ผล)รวม(?!กัน)"), (r"\bexclud\w*|\bnot includ\w*|\bn't includ\w*|\bwithout\b|\bbefore tax\b", "ไม่รวม|ยังไม่ได้รวม|ไม่นับ|ยกเว้น")),
            ((r"\bbuy(?:s|ers?|ing)?\b|\bbought\b|\bpurchas\w*", "(?<!สั่ง)ซื้อ"), (r"\bsell(?:s|ers?|ing)?\b|\bsold\b(?! out)", "ขาย(?!หมด)")),
            ((r"\baccept\w*|\bapprov\w*", "ยอมรับ|อนุมัติ|ผ่านการอนุมัติ"), (r"\breject\w*|\brefus\w*|\bden(?:y|ied)\b", "ปฏิเสธ")),
            ((r"\bprofit\w*", "กำไร"), (r"\bloss(?:es)?\b", "ขาดทุน")), ((r"\bpass(?:es|ed)?\b", "ผ่าน"), (r"\bfail\w*", "ไม่ผ่าน|สอบตก|ล้มเหลว")),
            ((r"\b(?:tenant|renter|lessee)s?\b", "(?:ผู้|คน)เช่า"), (r"\b(?:landlord|landlady|lessor)s?\b", "ผู้ให้เช่า|เจ้าของ(?:บ้าน|ห้อง|หอ|ที่)")), ((r"\bemployers?\b", "นายจ้าง"), (r"\bemployees?\b|\bworkers?\b|\bstaff\b", "ลูกจ้าง|พนักงาน|คนงาน")),
            ((r"\bimport\w*(?<!ant)(?<!ance)", "นำเข้า"), (r"\bexport\w*", "ส่งออก")), ((r"\bleft\b", "ซ้าย"), (r"\bright\b", "ขวา")), ((r"\bpush\w*", "ผลัก|ดัน"), (r"\bpull\w*", "ดึง")),
            ((r"\bmornings?\b", "เช้า"), (r"\bevenings?\b", "ตอนเย็น|ช่วงเย็น|เย็นวัน|เย็นนี้|ค่ำ")), ((r"\bfirst\b", "แรก"), (r"\blast\b", "สุดท้าย")), ((r"\b(?:men|man|males?|boys?)\b", "ผู้ชาย|เพศชาย|เด็กชาย"), (r"\b(?:women|woman|females?|girls?)\b", "ผู้หญิง|เพศหญิง|เด็กหญิง|สตรี")),
            ((r"\badults?\b", "ผู้ใหญ่"), (r"\bchild(?:ren)?\b|\bkids?\b", "เด็ก")), ((r"\bsenders?\b", "ผู้ส่ง"), (r"\breceivers?\b|\brecipients?\b", "ผู้รับ")), ((r"\binside\b|\bindoors?\b", "ข้างใน|ด้านใน|ในร่ม|ภายในอาคาร"), (r"\boutside\b|\boutdoors?\b", "ข้างนอก|ด้านนอก|กลางแจ้ง|ภายนอกอาคาร"))]
ASKS = re.compile("ไหม(?!้)|มั้ย|มั๊ย|หรือเปล่า|รึเปล่า|หรือยัง|รึยัง|หรือไม่(?!ก็)(?=\\s|$|[?.])|ใช่หรือไม่")
ASKS_TOO = re.compile("เท่าไ|กี่|ไหน|อย่างไร|ยังไง|ทำไม|เมื่อไ|อะไร|ใคร|เหตุใด|(?<!แต่อย่าง)ใด(?!ๆ| ๆ)")


# ---------------------------------------------------------------- closed lists: one of them in the place of another is a fault, one that is only left out is not

DAY = "จันทร์ อังคาร พุธ(?!ท) พฤหัส ศุกร์ เสาร์ อาทิตย์(?!ละ|หน้า|ที่|นี้|ก่อน)".split()
SHARE_OF = {  # what a rate is for: the period in English, in Thai
    "hour": (r"hour|hr", "ชั่วโมง|ชม\\."), "day": (r"day", "วัน"), "week": (r"week", "สัปดาห์|อาทิตย์"), "month": (r"month", "เดือน"), "year": (r"year", "ปี")}
LY = {"hour": "hourly", "day": "daily|everyday", "week": "weekly", "month": "monthly", "year": "yearly|annual(?:ly)?|per annum"}
ALTERNATE = (r"\bevery (?:other|second) day\b|\b(?:on )?alternate days\b", "วันเว้นวัน")
PROVINCES = """Amnat_Charoen อำนาจเจริญ Ang_Thong อ่างทอง Bangkok กรุงเทพ|กทม Bueng_Kan บึงกาฬ Buriram บุรีรัมย์ Chachoengsao ฉะเชิงเทรา|แปดริ้ว Chai_Nat ชัยนาท Chaiyaphum ชัยภูมิ Chanthaburi จันทบุรี
Chiang_Mai เชียงใหม่ Chiang_Rai เชียงราย Chonburi|Chon_Buri ชลบุรี Chumphon ชุมพร Kalasin กาฬสินธุ์ Kamphaeng_Phet กำแพงเพชร Kanchanaburi กาญจนบุรี Khon_Kaen ขอนแก่น Krabi กระบี่ Lampang ลำปาง Lamphun ลำพูน
Loei จังหวัดเลย|จ\\.เลย|เมืองเลย Lopburi|Lop_Buri ลพบุรี Mae_Hong_Son แม่ฮ่องสอน Maha_Sarakham มหาสารคาม Mukdahan มุกดาหาร Nakhon_Nayok นครนายก Nakhon_Pathom นครปฐม Nakhon_Phanom นครพนม Nakhon_Ratchasima|Korat นครราชสีมา|โคราช
Nakhon_Sawan นครสวรรค์ Nakhon_Si_Thammarat นครศรีธรรมราช Nan จังหวัดน่าน|จ\\.น่าน|เมืองน่าน Narathiwat นราธิวาส Nong_Bua_Lamphu หนองบัวลำภู Nong_Khai หนองคาย Nonthaburi นนทบุรี|เมืองนนท์ Pathum_Thani ปทุมธานี Pattani ปัตตานี
Phang_Nga พังงา Phatthalung พัทลุง Phayao พะเยา Phetchabun เพชรบูรณ์ Phetchaburi เพชรบุรี Phichit พิจิตร Phitsanulok พิษณุโลก Phrae จังหวัดแพร่|จ\\.แพร่|เมืองแพร่ Ayutthaya อยุธยา Phuket ภูเก็ต Prachinburi ปราจีนบุรี Prachuap ประจวบ
Ranong ระนอง Ratchaburi ราชบุรี Rayong ระยอง Roi_Et ร้อยเอ็ด Sa_Kaeo สระแก้ว Sakon_Nakhon สกลนคร Samut_Prakan สมุทรปราการ|ปากน้ำ Samut_Sakhon สมุทรสาคร|มหาชัย Samut_Songkhram สมุทรสงคราม Saraburi สระบุรี Satun สตูล Sing_Buri สิงห์บุรี
Sisaket|Si_Sa_Ket ศรีสะเกษ Songkhla สงขลา Sukhothai สุโขทัย Suphan_Buri|Suphanburi สุพรรณ Surat_Thani สุราษฎร์ Surin สุรินทร์ Tak จังหวัดตาก|จ\\.ตาก|เมืองตาก Trang ตรัง Trat ตราด Ubon อุบล Udon อุดร Uthai_Thani อุทัยธานี Uttaradit อุตรดิตถ์ Yala ยะลา Yasothon ยโสธร
Pattaya พัทยา Hua_Hin หัวหิน Hat_Yai หาดใหญ่ Mae_Sot แม่สอด""".split()
paint = lambda th: rf"(?:สี|ไฟ|เส้น)\s*(?:{th})"
CLOSED = {  # kind: [(name, the English pattern, whether capitals count, the Thai pattern)]
    "day": [(e, rf"\b{e}(?:s|'s)?\b|\b{e[:3]}\b", True, rf"(?:วัน|(?<=[ถงะ,\s])|^){t}") for e, t in zip("Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(), DAY)],
    "unit": [("°C", r"celsius|centigrade|°\s*c\b|\bdeg(?:rees)? c\b", False, "เซลเซียส|°\\s*[Cc]|องศาซี"), ("°F", r"fahrenheit|°\s*f\b|\bdeg(?:rees)? f\b", False, "ฟาเรนไฮต์|ฟาเรนไฮท์|°\\s*[Ff]")],
    "measure": [("teaspoon", r"\bteaspoon\w*|\btsps?\b", False, "ช้อนชา"), ("tablespoon", r"\btablespoon\w*|\btbsps?\b", False, "ช้อนโต๊ะ"), ("cup", r"\bcups?\b", False, "ถ้วย"), ("glass", r"\bglass(?:es)?(?= of)", False, "แก้ว"), ("bottle", r"\bbottles?\b", False, "ขวด"), ("drop", r"\bdrops?(?= of)|(?<=\d )drops?\b", False, "หยด")],
    "share": [("half", r"\bhalf\b|\bhalves\b", False, "ครึ่ง"), ("a third", r"\b(?:an?|one|two)[ -]thirds?\b", False, "(?:หนึ่ง|สอง|[12๑๒])\\s*(?:ใน|ส่วน)\\s*(?:สาม|[3๓])"), ("a quarter", r"\b(?:an?|one|three)[ -]quarters?\b(?! (?:past|to)\b)", False, "(?:หนึ่ง|สาม|[13๑๓])\\s*(?:ใน|ส่วน)\\s*(?:สี่|[4๔])")],
    "colour": [(e, rf"\b{e}\b", False, paint(t)) for e, t in (("red", "แดง"), ("green", "เขียว"), ("blue", "ฟ้า|น้ำเงิน"), ("yellow", "เหลือง"), ("black", "ดำ(?!เนิน)"), ("white", "ขาว"), ("orange", "ส้ม|แสด"), ("pink", "ชมพู"), ("purple|violet", "ม่วง"), ("gr[ae]y", "เทา"), ("brown", "น้ำตาล"))],
    "period": [("every other day", ALTERNATE[0], False, ALTERNATE[1])] + [(n, rf"\b(?:an?|per|each|every) (?:{e})\b|/\s?(?:{e})\b|\b(?:{LY[n]})\b", False, rf"(?:ต่อ|ราย|ทุก|/)\s*(?:{t})(?!{WEEKDAYS}|ที่|หยุด|เว้น|นี้|หน้า)|(?:{t})\s*ละ") for n, (e, t) in SHARE_OF.items()],
    "place": [(e.replace("_", " "), rf"\b(?:{e.replace('_', ' ')})\b", True, t) for e, t in zip(PROVINCES[::2], PROVINCES[1::2])]}
CLOSED = {kind: [(n, re.compile(e, 0 if caps else I), re.compile(t)) for n, e, caps, t in some] for kind, some in CLOSED.items()}


def swapped(en, th, thai):
    """Findings for a day, a colour, a small measure, a period or a province that stands where another one should."""
    out = []
    for kind, some in CLOSED.items():
        one, two = en, th
        a, b = [], []
        for n, e, t in some:
            if e.search(one):
                a.append(n)
            if t.search(two):
                b.append(n)
            if n == "every other day":  # not the "day" of every other day too
                one, two = e.sub(" ", one), t.sub(" ", two)
        gone, new = [n for n in a if n not in b], [n for n in b if n not in a]
        if gone and new:
            gone, new = (new, gone) if thai else (gone, new)
            out.append((kind, "wrong", f"{', '.join(gone)} became {', '.join(new)}"))
    return out


THINGS = [("price", "ราคา"), ("sales", "ยอดขาย"), ("temperature", "อุณหภูมิ"), ("humidity", "ความชื้น"), ("cost|expense", "ต้นทุน|ค่าใช้จ่าย"), ("profit", "กำไร"), ("income|revenue", "รายได้"), ("demand", "ความต้องการ|อุปสงค์"), ("supply", "อุปทาน"), ("import", "นำเข้า"), ("export", "ส่งออก"), ("breakfast", "อาหารเช้า"), ("lunch", "อาหารกลางวัน|มื้อเที่ยง"),
          ("dinner", "อาหารเย็น|มื้อเย็น"), ("tax|vat", "ภาษี|แวต"), ("internet|wi-?fi", "อินเทอร์เน็ต|อินเตอร์เน็ต|ไวไฟ|เน็ต"), ("parking", "ที่จอดรถ|จอดรถ"), ("delivery|shipping", "ค่าส่ง|จัดส่ง|ขนส่ง"), ("service", "บริการ"), ("insurance", "ประกัน"), ("installation", "ติดตั้ง"), ("batter(?:y|ies)", "แบตเตอรี่|ถ่าน"), ("water", "ค่าน้ำ|น้ำ(?!มัน)"), ("electricity|power", "ค่าไฟ|ไฟฟ้า"),
          ("fuel|gas(?:oline)?", "น้ำมัน"), ("rent", "ค่าเช่า"), ("wages?|salar(?:y|ies)|pay", "ค่าแรง|ค่าจ้าง|เงินเดือน"), ("interest", "ดอกเบี้ย"), ("speed", "ความเร็ว"), ("pressure", "ความดัน"), ("weight", "น้ำหนัก"), ("flights?|airfare", "ตั๋วเครื่องบิน|เที่ยวบิน"), ("meals?|food", "อาหาร"), ("drinks?", "เครื่องดื่ม"), ("deposit", "มัดจำ"), ("children", "เด็ก"), ("adults?", "ผู้ใหญ่"), ("quality", "คุณภาพ"), ("quantity|volume", "ปริมาณ|จำนวน")]
GO_UP = (r"\bincreas\w*|\bris(?:e|es|en|ing)\b|\brose\b|\bgr[eo]w\w*|\bup\b|\bhigher\b|\bgain\w*|\bclimb\w*", "เพิ่ม(?!เติม)|สูงขึ้น|แพงขึ้น|ดีขึ้น|มากขึ้น|โตขึ้น")
GO_DOWN = (r"\bdecreas\w*|\bfall(?:s|en|ing)?\b|\bfell\b|\bdropp?(?:s|ed|ing)?\b|\bdown\b|\blower\w*|\bdeclin\w*|\breduc\w*|\bshr[aiu]nk\w*", "ลดลง|ต่ำลง|ถูกลง|น้อยลง|แย่ลง|หดตัว")
INSIDE = (r"(?<!not )(?<!n't )\binclud\w*", "(?<!ไม่)(?<!ยัง)รวม(?!ถึง|กัน)")
OUTSIDE = (r"\bexclud\w*|\bnot includ\w*|n't includ\w*|\bextra\b", "ไม่(?:ได้)?รวม|ยังไม่รวม|แยกต่างหาก")


def turned(en, th):
    """Findings for a sentence that says one thing of one matter and the opposite of another, when the two have changed places."""
    out = []
    for one, other, what in ((GO_UP, GO_DOWN, "up and down"), (INSIDE, OUTSIDE, "included and not included")):
        at = [[[m.start() for m in re.finditer(x[i], text, I)] for x in (one, other)] for i, text in enumerate((en, th))]
        if [len(x) for side in at for x in side] != [1, 1, 1, 1]:
            continue
        same = (at[0][0] < at[0][1]) == (at[1][0] < at[1][1])
        seen = [(a.start(), b.start()) for e, t in THINGS for a, b in [(re.search(rf"\b(?:{e})s?\b", en, I), re.search(t, th))] if a and b]
        if len(seen) == 2:
            if (seen[0][0] < seen[1][0]) == (seen[0][1] < seen[1][1]) != same:
                out.append(("opposite", "wrong", f"{what} have changed places"))
        elif not same:
            out.append(("opposite", "unsure", f"{what} stand the other way round"))
    return out


PARTIES = [("tenant|renter|lessee", "ผู้เช่า|คนเช่า"), ("landlord|landlady|lessor", "ผู้ให้เช่า|เจ้าของ(?:บ้าน|ห้อง|หอ)"), ("employer", "นายจ้าง"), ("employee|worker", "ลูกจ้าง|พนักงาน|คนงาน"), ("buyer|purchaser", "ผู้ซื้อ|คนซื้อ"), ("seller|vendor", "ผู้ขาย|คนขาย"), ("lender", "ผู้ให้กู้"), ("borrower", "ผู้กู้"), ("teacher", "ครู"), ("student|pupil", "นักเรียน|ลูกศิษย์")]


def parties(en, th):
    """Whether two parties have changed places: one opens the English, the other the Thai, and both texts name both. A passive or a "from" may turn the order round, so then nothing is said."""
    if re.search(r"\bby\b|\bfrom\b|\breceiv\w*|\bgets?\b", en, I) or re.search("ถูก|โดย|จาก|ได้รับ", th):
        return False
    here = lambda n: (re.match(rf"\s*(?:the |an? |each |every )?(?:{PARTIES[n][0]})s?\b(?!')", en, I), re.match(rf"\s*(?:{PARTIES[n][1]})", th))
    for a in range(0, len(PARTIES), 2):
        (e1, t1), (e2, t2) = here(a), here(a + 1)
        if (e1 and t2 or e2 and t1) and all(re.search(rf"\b(?:{PARTIES[n][0]})s?\b", en, I) and re.search(PARTIES[n][1], th) for n in (a, a + 1)):
            return True
    return False


def both(pair, en, th):
    """How often each side says it: (in the English, in the Thai)."""
    return len(re.findall(pair[0], en, I)), len(re.findall(pair[1], th))


def meaning(source, result, thai):
    """Findings about what a sentence says yes or no to. Works on one line of the source and its line in the result."""
    out = []
    en, th = (result, source) if thai else (source, result)
    whole = en, th
    en, th = EMPTY[0].sub(" ", en), EMPTY[1].sub(" ", th)
    for a, b in SAME:
        n = min(len(a.findall(en)), len(b.findall(th)))
        if n:
            en, th = a.sub(" ", en, count=n), b.sub(" ", th, count=n)
    first = (lambda e, t: (t, e)) if thai else (lambda e, t: (e, t))  # (in the source, in the result)
    out += swapped(*whole, thai) + turned(*whole)
    # limits
    en_, th_ = en, th
    say = {}
    for name, pair in (("most", MOST), ("least", LEAST), ("less", LESS), ("more", MORE)):
        say[name] = both(pair, en_, th_)
        en_, th_ = re.sub(pair[0], " ", en_, flags=I), re.sub(pair[1], " ", th_)
    up, down = first(*(say["least"][i] + say["more"][i] for i in (0, 1))), first(*(say["most"][i] + say["less"][i] for i in (0, 1)))
    against = bool(up[0] and not down[0] and down[1] and not up[1] or down[0] and not up[0] and up[1] and not down[1])
    # at most 7 kg, and: over 7 kg is not accepted. The other direction with one more "no" says the same
    refused = [len(re.findall(NAY[0], en_, I)) + len(STRONG[0].findall(en_)), len(re.findall(NAY[1], th_)) + len(STRONG[1].findall(th_))]
    round_about = against and abs(refused[0] - refused[1]) == 1
    if round_about:
        pass
    elif against:
        out.append(("limit", "wrong", "an upper limit became a lower one" if down[0] else "a lower limit became an upper one"))
    elif (up[0] or down[0]) and not up[1] and not down[1]:
        when = first(*both(BEFORE, en, th))
        if FIGURE.search(source) and not when[1] and not (first(*both(EXCEPT, en, th))[1]):
            out.append(("limit", "unsure", "the source gives a limit and the translation shows none"))
    b, a = first(*both(BEFORE, en, th)), first(*both(LATER, en, th))
    if b[0] and not a[0] and a[1] and not b[1] or a[0] and not b[0] and b[1] and not a[1]:
        out.append(("limit", "wrong", "before and after are changed round"))
    # no
    strong = [len(STRONG[0].findall(en_)), len(STRONG[1].findall(th_))]
    weak = [sum(len(x.findall(en_)) for x, own in WEAK_EN if not own.search(th_)), sum(len(x.findall(th_)) for own, x in WEAK_TH if not own.search(en_))]
    s, w = first(*strong), first(*weak)
    x = first(*both(EXCEPT, en, th))
    o = first(*both(ONLY, re.sub(r"(?i)\bjust\b", " ", en) if not thai else en, th))  # just now, just show it: seldom a limit
    if round_about and abs(s[0] - s[1]) == 1:
        s = s[0], s[0]
    # a "no" and an opposite undo each other: not closed yet, still open. The same for a no with its condition: not unless damaged, only if damaged; and for two: no entry without a ticket, a ticket is needed
    flips = [n for n, (one, other) in enumerate(OPPOSITE) for a, b in [(first(*both(one, en, th)), first(*both(other, en, th)))] if a[0] and not b[0] and b[1] and not a[1] or b[0] and not a[0] and a[1] and not b[1]]
    more, less = (0, 1) if s[0] > s[1] else (1, 0)
    texts, has = (en, th) if not thai else (th, en), lambda pair, side: re.search(first(*pair)[side], texts[side], I)
    if flips and x[0] and o[1] and not o[0] or abs(s[0] - s[1]) == 1 and (flips or has(UNTIL, more) and has(STRICT, less)) or abs(s[0] - s[1]) == 2 and (has(STRICT, less) or has(MUST, less)):
        s, w, x, o, flips = (0, 0), (0, 0), (x[0], max(x)), (o[0], max(o)), []
    elif o[0] and not o[1] and s[1] == s[0] + 1 and has(ELSE, 1):  # only in Bangkok, and: not outside Bangkok
        s, o = (0, 0), (1, 1)
    if s[0] > s[1] + w[1]:
        out.append(("negation", "wrong" if not s[1] and not w[1] else "unsure", 'a "not" of the source is gone'))
    elif s[0] and s[0] + w[0] > s[1] + w[1] + 0:
        out.append(("negation", "unsure", 'the source says "not" more often than the translation'))
    elif s[1] > s[0] + w[0]:
        out.append(("negation", "wrong" if not s[0] and not w[0] else "unsure", 'the translation has a "not" that the source does not have'))
    if not thai and HARDLY[0].search(source) and not HARDLY[1].search(result):
        out.append(("negation", "unsure", '"hardly" or "rarely" of the source is gone'))
    # exceptions, only, warnings
    x = x[0], x[1] + len(re.findall(BESIDES if thai else IF_NOT, result, I))
    if x[0] > x[1]:
        came = any(re.search(first(*pair)[1], result, I) and not re.search(first(*pair)[0], source, I) for pair in OUTCOME)
        if came or has((r"\bbut\b|\bhowever\b|\bwhile\b", "แต่(?!ละ)|(?:^|(?<=\\s))ส่วน"), 1):
            x = x[0], x[0]
    if x[0] > x[1]:
        out.append(("exception", "wrong" if not x[1] and not (s[1] > s[0]) else "unsure", "an exception of the source is gone"))
    if o[0] and re.search(first(*NEEDS)[1], result, I) and not re.search(first(*MUST)[0], source, I):
        o = o[0], o[0]
    if o[0] and not o[1] and not x[1] and not (re.search(r"\blimited to\b|\bone\b|\bsingle\b" if thai else "เดียว(?!กัน)", result, I)):
        out.append(("limit", "unsure", '"only" of the source is gone'))
    v = first(*both(WARN, en, th))
    if v[0] and not v[1] and not s[1] > s[0]:
        out.append(("warning", "wrong", "a warning of the source is gone"))
    # may and must
    m, p, f = first(*both(MUST, en, th)), first(*both(PERHAPS, en, th)), first(*both(FREE_TO, *whole))
    if p[0] and not p[1] and not s[1] and not w[1] and re.search(r"\bmay\b|\bmight\b|\bpossibl|\bperhaps\b|\bprobabl|\blikely\b|อาจ|น่าจะ|บางที", en if not thai else th, I):
        out.append(("certainty", "unsure", "what the source calls possible is said as certain"))
    duty = first(bool(re.search(r"\b(?:must|shall|ha(?:ve|s) to)\b", en, I)), bool(re.search("ต้อง(?!การ)", th)))
    leave = first(bool(re.search(r"\b(?:may|might)\b", en)), bool(re.search("อาจ(?!ารย์|ิ|อง)", th)))
    if duty[0] and not m[1] and leave[1] and not leave[0] and not has(STRICT, 1) and not has(UNTIL, 1):
        out.append(("must", "wrong", "what the source demands is only possible in the translation"))
    elif leave[0] and not m[0] and duty[1] and not p[1] and not s[0]:
        out.append(("must", "unsure", "what the source leaves open is demanded in the translation"))
    if m[0] and not m[1] and (f[1] and not f[0]):
        out.append(("must", "wrong", "what the source demands is left open in the translation"))
    if f[0] and not f[1] and (m[1] or re.search(r"\bmust(?: not|n't)\b|\bmay not\b|\bcannot\b" if thai else "ห้าม|ต้องไม่", result, I)):
        out.append(("must", "wrong", "what the source leaves open is demanded in the translation"))
    # opposites
    if flips and s[0] == s[1]:
        out.append(("opposite", "wrong", "a word became its opposite, such as more and less or on and off"))
    if parties(*whole):
        out.append(("opposite", "wrong", "the two parties have changed places"))
    # questions
    asks = "?" in source if not thai else bool(ASKS.search(source) and "ไม่ว่า" not in source or "?" in source)
    if asks:
        ok = "?" in result or thai and re.search(r"(?:^|[.!,]\s+)(?:please |so |and |or )?(?:can|could|would|will|do|does|did|are|is|was|were|have|has|may|shall|should|what|where|when|who|why|how|which)\b(?! (?:not|n't))", result, I) or bool(not thai and (ASKS.search(result) or ASKS_TOO.search(result)))
        if not ok:
            out.append(("question", "wrong", "a question of the source is a statement in the translation"))
    elif thai and ASKS_TOO.search(source) and re.search("^\\s*(?:ใคร|ทำไม)|(?:เท่าไร|เท่าไหร่|อะไร|ที่ไหน|เมื่อไร|เมื่อไหร่|ยังไง|อย่างไร|กี่[ก-๙]{1,6})\\s*(?:ครับ|คะ|ค่ะ)?\\s*$", source) and "?" not in result and not re.search(r"\b(?:what|which|who|whom|whose|when|where|why|how)\b", result, I):
        out.append(("question", "unsure", "the source seems to ask, the translation does not"))
    return out


def words(source, result, thai):
    """Findings about names, words from nowhere and text left as it was."""
    out = []
    _, a = literals(source)
    _, b = literals(result)
    if not thai:
        own = set(re.findall(r"[a-z]+", source.lower()))
        for n in proper(a):
            if not any(heard(w, b) for w in n) or len(n) > 1 and FRONT_PART.fullmatch(n[0]) and not all(heard(w, b) for w in n[1:]):
                out.append(("name", "unsure", f"'{' '.join(n)}' is not found in the translation, in English or by its sound"))
        for w in dict.fromkeys(re.findall(r"[A-Za-z]{3,}", b)):
            if not any(o.startswith(w.lower()[:max(3, -(-len(w) * 6 // 10))]) for o in own) and w.lower() not in source.lower():
                out.append(("word", "unsure", f"'{w}' has no source"))
        left = re.search(r"[A-Za-z][\w'-]*(?:[ ,]+[A-Za-z][\w'-]*){3,}", re.sub(r"\"[^\"\n]*\"|“[^”\n]*”", " ", b))
        if left and left[0] in a and not re.fullmatch(r"(?:[A-Z][\w'-]*[ ,]*)+", left[0]):
            out.append(("left as it was", "wrong", f"'{left[0][:60]}' was not translated"))
    else:
        for n in proper(b):
            if not any(w in source or heard(w, a) for w in n) or len(n) > 1 and FRONT_PART.fullmatch(n[0]) and not all(w in source or heard(w, a) for w in n[1:]):
                out.append(("name", "unsure", f"'{' '.join(n)}' is not found in the source by its sound"))
        for w in dict.fromkeys(re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", a)):
            if re.search("[A-Z]", w) and w.lower() not in result.lower():
                out.append(("name", "unsure", f"'{w}' is not found in the translation"))
        left = re.search("[\u0E00-\u0E7F]{4,}", re.sub(r"\"[^\"\n]*\"|“[^”\n]*”|\([^)\n]*\)", " ", b))
        if left:
            out.append(("left as it was", "wrong", f"'{left[0][:60]}' was not translated"))
    others = re.findall(r"[^\W\d_]+", re.sub("[\u0E00-\u0E7F]+", " ", b))
    for w in dict.fromkeys(others):
        if re.search(r"[^\x00-\u024F]|[ăđơưĂĐƠƯ\u1EA0-\u1EF9]", w) and w not in source:
            out.append(("third language", "wrong", f"'{w}' is neither Thai nor English"))
    return out


def lines_of(text):
    return [l for l in text.split("\n") if l.strip()]


def aligned(one, two):
    """(pairs of lines, lines of one with no partner) when lines were lost, lined up by their figures, their Latin words and their length; None when that does not come out clearly.
    A line that was written together with its neighbour is not lost: then the pair holds both."""
    size = lambda l: max(1, len(re.findall(r"[A-Za-z\d\u0E01-\u0E30\u0E32\u0E33\u0E40-\u0E46]", l)))
    marks = lambda l: Counter(re.findall(r"\d+|[A-Za-z]{2,}", l.translate(ARABIC)))
    digits = lambda c: {k for k in c if k.isdigit()}
    a, b = [(size(l), marks(l)) for l in one], [(size(l), marks(l)) for l in two]
    usual = sorted(y[0] / x[0] for x, y in zip(a, b))[len(b) // 2]
    def fit(x, y):
        same, other = len(digits(x[1]) & digits(y[1])), len(digits(x[1]) ^ digits(y[1]))
        far = abs(math.log(y[0] / x[0] / usual))
        return 1 + 3 * same + min(2, sum((x[1] & y[1]).values()) - same) - 1.5 * other - min(3, 1.5 * far)
    best = [[0.0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            best[i][j] = max(best[i - 1][j - 1] + fit(a[i - 1], b[j - 1]), best[i - 1][j], best[i][j - 1])
    pairs, alone, i, j = [], [], len(a), len(b)
    while i and j:
        if best[i][j] == best[i - 1][j - 1] + fit(a[i - 1], b[j - 1]):
            i, j = i - 1, j - 1
            pairs.append([[i], j])
        elif best[i][j] == best[i - 1][j]:
            i -= 1
            alone.append(i)
        else:
            return None
    alone += range(i)
    if j or len(alone) != len(a) - len(b):
        return None
    for k in sorted(alone):
        for p in pairs:
            if k + 1 == p[0][0] or k - 1 == p[0][-1]:
                whole = sum(a[x][0] for x in [*p[0], k])
                if abs(math.log(b[p[1]][0] / whole / usual)) < abs(math.log(b[p[1]][0] / sum(a[x][0] for x in p[0]) / usual)) and b[p[1]][0] / whole / usual > 0.6:
                    p[0] = sorted([*p[0], k])
                    alone.remove(k)
                    break
    return [("\n".join(one[x] for x in xs), two[y]) for xs, y in reversed(pairs)], [one[k] for k in sorted(alone)]


def roman(text):
    """World War II, Super Bowl XLIX: the figure that Thai writes there. Not the XL of a shirt."""
    worth = dict(zip("IVXL", (1, 5, 10, 50)))
    def value(m):
        v = [worth[c] for c in m[0]]
        return str(sum(-x if x < max(v[i:]) else x for i, x in enumerate(v)))
    return re.sub(r"(?<=[A-Z][a-z]{2} |[a-z]{3} )(?:XL|L?X{0,3})(?:IX|IV|V?I{0,3})\b(?<=[IVXL]{2})(?<!XL)(?<!XX)(?<!XXX)(?![a-z'-])", value, text)


def check(source, result, names=()):
    """[(kind, "wrong" or "unsure", what, the line of the source)] for a translation between Thai and English. names: words the translation has to repeat as they are, or by their sound."""
    source, result = tidy(source), tidy(result)
    thai, out = is_thai(source), []
    share = [len(THAI.findall(x)) / max(1, len(re.findall(r"[A-Za-z\u0E00-\u0E7F]", x))) for x in (source, result)]
    if max(share) > 0.05 and min(share) < 0.02:
        thai = share[0] > share[1]  # Thai full of English names
    if not source.strip():
        return []
    if not result.strip():
        return [("part missing", "wrong", "the translation is empty", source.strip()[:80])]
    if (thai == is_thai(result) and not (max(share) > 0.05 and min(share) < 0.02)) and len(re.findall(r"[A-Za-z\u0E00-\u0E7F]", LINK.sub("", CODE.sub("", source)))) > 8:
        return [("left as it was", "wrong", "source and translation are in the same language", source.strip()[:80])]
    bare = lambda t: re.sub(r"(?m)^```[\s\S]*?^```", " ", t)
    for what, x in (("headings", r"(?m)^#{1,6} "), ("list items", r"(?m)^\s*(?:[-*+]|\d{1,2}[.)]) ")):
        a, b = len(re.findall(x, bare(source))), len(re.findall(x, bare(result)))
        if a > b:
            out.append(("part missing", "wrong", f"{a} {what} in the source, {b} in the translation", ""))
    had, have = literals(source)[0], literals(result)[0]
    for v, kind in had.items():
        whole = re.search(rf"(?<![A-Za-z0-9-]){re.escape(v)}(?![A-Za-z0-9])", result, I if kind == "name" else 0) if kind in ("name", "phone") else v in result
        if not whole:
            tail = re.findall(r"\d+", v)
            soft = kind == "name" and tail and all(t in result for t in tail) and not any(re.findall(r"\d+", h) != tail and re.match(re.escape(re.split(r"\d", v)[0]), h, I) for h in have)
            out.append((kind, "unsure" if soft and not any(k == "name" for k in have.values()) else "wrong", f"'{v[:80]}' is gone", ""))
    for v, kind in have.items():
        if v not in had and kind in ("link", "address", "phone") and v not in source:
            out.append((kind, "wrong", f"'{v[:80]}' is not in the source", ""))
    for n in names:
        if n in source and n not in result and not (THAI.search(n) and not THAI.search(result) and any(spell.alike(n, w) >= 0.78 for w in re.findall(r"[A-Za-z]+", result))) and not (not THAI.search(n) and heard(n, result)):
            out.append(("name", "wrong", f"'{n}' is gone", ""))
    one, two = lines_of(source), lines_of(result)
    line_up = aligned(one, two) if len(two) < len(one) and len(one) * len(two) <= 250000 else None
    if len(one) == len(two):
        pairs = list(zip(one, two))
    elif line_up:
        pairs, alone = line_up
        out += [("part missing", "wrong", "this line of the source has nothing in the translation", l.strip()[:80]) for l in alone]
    else:
        pairs = [(source, result)]
        if len(two) < len(one):
            out.append(("part missing", "unsure", f"{len(one)} lines in the source, {len(two)} in the translation", ""))
    for a, b in pairs:
        x, y = literals(a)[1], literals(b)[1]
        x, y = x.replace("\x00", " "), y.replace("\x00", " ")
        size = lambda t: len(re.findall(r"[A-Za-z\d\u0E01-\u0E30\u0E32\u0E33\u0E40-\u0E46]", t))
        found = numbers(*((x, roman(y)) if thai else (roman(x), y)), thai, (" ".join(literals(a)[0]), " ".join(literals(b)[0]))) + words(a, b, thai) + meaning(x, y, thai)
        if size(x) >= 40 and size(y) < size(x) * (0.5 if thai else 0.38):
            found.append(("part missing", "unsure", "the translation is much shorter than its source"))
        elif size(x) >= 12 and size(y) > size(x) * 3 + 20:
            found.append(("added", "unsure", "the translation is much longer than its source"))
        out += [(*f, a.strip()[:80]) for f in found]
    return list(dict.fromkeys(out))


KINDS = {"date": "วันที่", "day": "วันในสัปดาห์", "measure": "หน่วยตวง", "colour": "สี", "share": "สัดส่วน", "period": "ต่อวัน ต่อเดือน หรือต่อปี", "place": "จังหวัดหรือเมือง", "time": "เวลา", "number": "ตัวเลข", "unit": "หน่วย", "name": "ชื่อ", "code": "โค้ด", "link": "ลิงก์", "address": "อีเมล", "file": "ชื่อไฟล์", "phone": "เบอร์โทร", "word": "คำที่ไม่มีในต้นฉบับ", "third language": "ภาษาอื่นปน", "left as it was": "ยังไม่แปล",
         "negation": "คำว่าไม่", "limit": "ขอบเขตหรือเงื่อนไข", "exception": "ข้อยกเว้น", "warning": "คำเตือน", "certainty": "ความแน่นอน", "must": "ข้อบังคับ", "opposite": "ความหมายตรงข้าม", "question": "คำถาม", "part missing": "เนื้อหาหาย", "added": "เนื้อหาเกิน"}


def report(pairs, wrongs=8, doubts=3):
    """What the checks find in [(source, translation)], as lines for the AI that answers. A fault is shown with its line; of what is only unsure a few are."""
    try:
        found = list(dict.fromkeys(f for a, b in pairs for f in check(a, b)))
    except Exception as e:  # the translation is done and paid for: it has to come out
        return [f"TRANSLATION: could not be checked by code ({type(e).__name__}). Say that the figures and names were not compared"]
    sure, unsure = [f for f in found if f[1] == "wrong"], [f for f in found if f[1] != "wrong"]
    if not found:
        return ["TRANSLATION checked by code: no fault found in numbers, names, links, limits or negations. Style and finer meaning were not checked"]
    show = lambda f: f"- {KINDS.get(f[0], f[0])}: {f[2]}" + (f" | {f[3]}" if f[3] else "")
    out = [f"TRANSLATION checked by code: {len(sure)} likely faults, {len(unsure)} places it is not sure of. Tell the user to look at these lines of the source; code can be wrong about them"]
    out += [show(f) for f in sure[:wrongs]] + ([f"- and {len(sure) - wrongs} more likely faults"] if len(sure) > wrongs else [])
    return out + (["not sure:"] + [show(f) for f in unsure[:doubts]] if unsure else []) + ([f"- and {len(unsure) - doubts} more"] if len(unsure) > doubts else [])


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr):
        x.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    a, b = (open(p, encoding="utf-8-sig").read() for p in sys.argv[1:])
    print("\n".join(report([(a, b)])))
