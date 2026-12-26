"""The last look at the lines of a table before they go out. It goes by the columns and by what was done with the rows, not by how the question is worded:
a sum of prices never passes for money, and a word that leaves something out never passes unheard."""
import re

from words import OVER_UNDER
from worth import worth

OUT = re.compile(r"ยกเว้น|นอกจาก|เว้นแต่|ตัด(?=.*ออก)|หัก|ไม่(?!เกิน|ถึง|" + OVER_UNDER + r"|แพงกว่า|ถูกกว่า|เท่ากับ|ทราบ|รู้|แน่ใจ|ต้อง|ตรง|(?:นับ|เอา)?(?:ซ้ำ|คำอธิบาย|รายละเอียด|ทศนิยม|เศษ)|ใช่เหรอ|ใช่หรือ)[ก-๙]{0,3}|\b(?:except|excluding|exclude|without|not)\b")
IDLE = r"(?:หรือ|ใช่|ได้|ไหม)ไม่(?=\s|$|คะ|ครับ)"


def money(t):
    """{a column of prices beside a quantity: the formula that gives money, or "" when it is not certain which quantity}."""
    w = worth(t, "มูลค่ารวม")
    if not w.hide or not (w.sums or re.search("more than one column could be the quantity|may count something else|different things|not told whether", " ".join(x for x in w.says if isinstance(x, str)))):
        return {}
    times = next((x.split(" * ", 1)[1] for x in w.sums if " * " in x), "")
    return {f: f"{f} * {times}" if times else "" for f in w.hide} if times or not w.sums else {}


def prices(t, q, out, rows, fmt):
    """A line for every bare price whose total, average or order goes out."""
    of, more = money(t), []
    for f, formula in of.items():
        hit = next((m for l in out for m in [re.match(rf"{re.escape(f)}: count ([\d,]+), total", l)] if m), None)
        if not hit or any(l.startswith(formula + ":") for l in out if formula):
            continue
        v = [y for _, y in t.ranked(formula, rows)[0]] if formula and re.sub(r"\s*\(.*?\)", "", f).strip().lower() not in q.lower() else []  # a question that names the price itself gets the short line
        same = v and f"{len(v):,}" == hit[1]
        more.append(f"CHECK: '{f}' is the price of one, not money. " + (f"{formula} over the same rows: total {fmt(sum(v))}, average {fmt(sum(v) / len(v))}" if same else f"For money use sum \"{formula}\"" if formula else "It is not certain which column tells how many"))
    return more


def unheard(t, q, out):
    """NOT APPLIED for a word that leaves something out, when figures go out and nothing was left out of them."""
    figures = any(re.search(r": count [\d,]+, total|^\(all\)\||: [\d,]+ rows", l) for l in out)
    if not figures or t.asked[1] and t.asked[1].left_out or any(re.match("NOT CALCULATED|NO DATA|NOT APPLIED", l) or "left out of the figure" in l or l.startswith("only the") and ("where" in l or " not " in l) for l in out):
        return []
    k = re.sub(IDLE, " ", q.lower())
    for w in sorted({str(x).lower() for x in [t.first, *t.raw, *t.rows, *(v for f in t.raw if f not in t.calc for v in set(t.raw[f].values()))] if x and OUT.search(str(x).lower())}, key=len, reverse=True):
        k = k.replace(w, " ")
    m = OUT.search(k)
    if not m or m[0].startswith("หัก") and any(re.match(r"[^:]* - [^:]*: count", l) for l in out):
        return []
    return [f"NOT APPLIED: '{m[0]}' in the question. Nothing was left out of the figures here. Ask again naming the rows to keep, or tell the user"]
