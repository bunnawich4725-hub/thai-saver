# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Numbers and text as they go in and out: Thai digits, a cell as a number, how a figure is written, how many tokens a text costs, the log of that."""
import datetime, functools, json, os, re, unicodedata
from words import HUNDREDS


NUM = r"-?\d[\d,]*(?:\.\d+)?"
# the skill's own lines start with these; a line of the file that does gets a mark in front
OURS = re.compile(r"(?m)^(?=[ \t]*(?:FILES?|HELP|REQUEST|CHECK|UNIT|WARNING|INCOMPLETE|BIG FILE|NO DATA|NO FIGURE|READ AS|ROW JOB|JOB DONE|LEFT OUT|COUNTED AS 0|SHEETS NOT|SAME SHEET|CURRENCIES DIFFER|UNITS DIFFER|NOT [A-Z]{2,})\b)")


def tokens(s):  # fitted to measured counts; Thai letters cost about three times Latin ones
    th = len(re.findall(r"[\u0E00-\u0E7F]", s))
    return round(th * 1.19 + (len(s) - th) * 0.37)


def num(s):
    return float(s.replace(",", ""))


def grouped(s):
    """Do its commas part thousands? 1,250 does, and 12,34,567; 12,50 does not: it may be twelve and a half, or two numbers."""
    return "," not in s or bool(re.fullmatch(r"\D*\d+(?:,\d\d\d?)*,\d{3}(?:\.\d+)?\D*", s))


# a figure written in a way that cannot be read for certain: 125,00 or 12 500
UNSURE = re.compile(r"[฿$€£¥(\s-]*(?:\d[\d,]*,\d[\d,]*(?:\.\d+)?|\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?)[\s)]*(?:฿|บาท|บ\.)?")


GONE = {"หมด", "ของหมด", "สินค้าหมด", "หมดแล้ว", "หมดสต็อก", "หมดสต๊อก", "soldout", "outofstock"}
NONE = {"", "na", "nan", "null", "none", "nil", "ไม่มี", "ไม่มีข้อมูล", "ไม่ระบุ", "ไม่ทราบ", "ยังไม่ระบุ"}  # norm() turns - and ? into ""
BEHIND = "-"  # 200- is 200 baht in a shop and minus 200 in many programs: the whole column tells, see table.figures
BAHT, MONEY = {"฿", "บาท", "บ.", "บ", "thb", "baht", ".-", BEHIND}, "฿$€£¥"
# next to a bare number these change what it means, so "24" and "2 โหล" are never added up
SCALE = r"โหล|คู่|กุรุส|ลัง|กล่อง|แพ็?[คก]|ห่อ|มัด|พาเลท|กระสอบ|" + HUNDREDS + r"|%|เปอร์เซ็นต์|^k$|^m$|dozen|pair|box|pack|case|carton|percent|thousand|million"
ONE = {"ชิ้น", "อัน", "ตัว", "pcs", "pcs.", "pc", "pc.", "piece", "pieces"}  # words for one single piece: these count alike


@functools.lru_cache(1 << 16)  # the same few texts stand in most cells of a large file
def cell(text, sold_out=False):
    """What one cell holds: ("number", value, unit; BEHIND for a bare 200-), ("zero",), ("none",) when nothing was filled in, or ("words",)."""
    k = norm(text)
    if k in GONE:
        return ("zero",) if sold_out else ("none",)
    if k in NONE or text.startswith("#"):
        return ("none",)
    if re.fullmatch(rf"[฿]?\(\d[\d,]*(?:\.\d+)?\)", text) and grouped(text):  # (500) in accounts is minus 500
        return "number", -num(text.strip("฿()")), ""
    m = re.fullmatch(rf"([^\d\s-]*)\s*({NUM})\s*(\D*)", text)
    if not m or not grouped(m[2]) or m[1].lower() not in ("", "thb") and m[1] not in MONEY:
        return ("words",)
    unit = m[3].strip().lower()
    if unit and unit not in BAHT and not re.search(r"[^\W\d_]|%", unit):
        return ("words",)  # a range, a + or a bracket
    front = "บาท" if m[1].lower() in ("฿", "thb") else m[1]
    if unit == BEHIND and not front:
        return "number", num(m[2]), BEHIND
    unit = "บาท" if unit in BAHT else unit
    return "number", num(m[2]), front if unit in ("", front) else f"{front} {unit}".strip()


def few(names, n=30):
    names = list(names)
    return ", ".join(names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def quiet(text):
    """Text of the file, so that none of its lines looks like an order of the skill."""
    return OURS.sub("› ", text)


def fmt(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def log(**x):
    """Off unless THAI_SAVER_LOG=1: one line per question in thai-saver-log.jsonl in the current folder. What takes long to count is given as a function."""
    if os.environ.get("THAI_SAVER_LOG") == "1":
        with open("thai-saver-log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), **{k: v() if callable(v) else v for k, v in x.items()}}, ensure_ascii=False) + "\n")


DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")


@functools.lru_cache(400_000)  # the same names are compared many times
def norm(s):
    return re.sub(r"[^\w\u0E00-\u0E7F]+", "", unicodedata.normalize("NFC", s).lower().replace("ํา", "ำ")).translate(DIGITS)
