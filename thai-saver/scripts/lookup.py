# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What a question wants of a table: the rows it means, the figures asked for, and the lines that go to the AI."""
import math, os, re, types
from collections import Counter
import dates, guard, units
from figures import DIGITS, NUM, few, fmt, norm, num, quiet, tokens
from marks import explained
from query import averages, counted, narrow
from reader import clean
from said import reworded, rows_told, share, stands_for
from spell import closest, perhaps, split
from table import KINDS, MADE, Raw, Table, grid, joined, size_of
from thai import NOT
from words import HUNDREDS, MONTHS, OVER_UNDER, REORDER
from worth import STOCK, pieces


WORDS = {  # question word: words to look for in field names
    "ราคา|บาท|แพง|ถูก|เท่าไ": "ราคา|price", "เหลือ|สต็?๊?[อ็]?[กค]|ใกล้หมด|มีของ|ของหมด": "คงเหลือ|เหลือ|สต|stock|qty",
    "ทุน|กำไร|margin|profit": "ทุน|cost|ส่ง", "กำไร|margin|profit": "ราคาขาย|ราคาปลีก|price",
    "ขายดี|ขายได้|ขายออก|ยอดขาย": "ขายต่อ|ยอดขาย|sold|sales", "สั่ง|เติมของ|ใกล้หมด|ของหมด": "จุดสั่ง|reorder|คงเหลือ|สต|stock"}
RANK = (r"สุด|เรียง|อันดับ|รวม|ทั้งหมด|ทุก|เฉลี่ย|กี่รายการ|กี่อย่าง|กี่ตัว|กี่แห่ง|กี่ราย|กี่คน|กี่สาขา|กี่เส้นทาง|กี่ชนิด|อะไรบ้าง|ไหนบ้าง|ตัวไหน|อันไหน|แบบไหน|รุ่นไหน|สินค้าไหน|อะไรที่|มีอะไร"
        r"|" + OVER_UNDER + r"|เกิน|ไม่ถึง|ใกล้หมด|ขายดี|บ้าง|most|least|highest|lowest|cheapest|total|average|all |which|under|over|below|above")
WHOLE = int(os.environ.get("ASK_WHOLE", 4500))  # a file this small (tokens) is sent whole
FEW = 40  # rows: up to here two AIs were tried with the whole table (35 questions, 1 Jan 2027); nothing is known of longer ones
EVERY_ROW = "every row of the file:"
STOPPED = "Nothing was added up"
BULK = r"ทุกแถว|ทีละแถว|ทุกข้อความ|ทุกรีวิว|แยกหมวด|จัดหมวด|แยกรีวิว|แยกความเห็น|ติดป้าย|แปลทุก|แปลทีละ|แต่ละแถว|classify|label|each row|every row"
OUT = r"หมดสต|ของหมด|สินค้าหมด|(?<!ทั้ง)หมด(?:แล้ว|กี่|เกลี้ยง)|(?:ไหน|อะไร|ที่|ตัว|ชิ้น|รายการ)หมด(?!อายุ)|เหลือ\s*(?:เป็น\s*)?(?:0|ศูนย์)(?![\d.,])|sold.?out|out of stock"
LIMITS = {r"ไม่เกิน|<=|≤": "<=", r"ไม่ต่ำกว่า|ไม่น้อยกว่า|ตั้งแต่|>=|≥": ">=", r"น้อยกว่า|ต่ำกว่า|ไม่ถึง|<|below|under|less than": "<", r"มากกว่า|สูงกว่า|เกิน|>|above|over|more than": ">"}
# conditions that limits() may miss: they must not be passed over in silence
CONDITION = (r"ไม่เกิน|ไม่ต่ำกว่า|ไม่น้อยกว่า|ไม่ถึง|น้อยกว่า|ต่ำกว่า|มากกว่า|สูงกว่า|เกิน|ขึ้นไป|ลงมา|ระหว่าง|หมดอายุ|วันที่|<=|>=|[<>≤≥]|(?:below|above|under|over|less than|more than|between)(?![a-z])"
             r"|(?:เดือน|ปี)\s*\d+|" + MONTHS + r"|เมื่อวาน|สัปดาห์|ไตรมาส|เดือนที่แล้ว|เดือนก่อน|ปีที่แล้ว|ปีก่อน")
# asks for one figure and for no list of rows: then the rows stay out of the answer
FIGURE_ONLY = r"รวม|เฉลี่ย|มูลค่า|กี่|นับ|ผลบวก|total|average|sum|how many|count"
LISTS = (r"อะไร|ไหน|ใด|บ้าง|ใคร|รายชื่อ|รายละเอียด|แสดง|ลิสต์|เรียง|อันดับ|สุด|สรุป|แต่ละ|แยก|แบ่ง|ทีละ|เทียบ|ต่างกัน|ทำไม|วิเคราะห์|แนะนำ|ควร|ชื่อ|ตาราง|ตรวจ|เช็[คก]|พร้อม"
         r"|which|what are|list|show|each|every|rank|compare|top|why|name")
MOST = re.compile("(?:มาก|สูง|แพง|เยอะ|นาน|หนัก|ใหญ่)\\s*(?:ที่)?สุด|highest|\\bmost\\b|largest")
LEAST = re.compile("(?:น้อย|ต่ำ|ถูก|สั้น|เบา|เล็ก)\\s*(?:ที่)?สุด|least|lowest|cheapest|fewest")


def ask_text(parts, q, room=1500):
    """The paragraphs sharing the rarest letter groups with the question."""
    k = norm(q)
    qg = {k[i:i + n] for n in (3, 4) for i in range(len(k) - n + 1)}
    docs = [norm(h + b) for h, b in parts]
    df = {g: sum(g in d for d in docs) for g in qg}
    w = {g: math.log((len(docs) + 1) / (c + 0.5)) for g, c in df.items() if c}
    score = sorted(((sum(x for g, x in w.items() if g in d) / (1 + len(d) / 4000), i) for i, d in enumerate(docs)), reverse=True)
    out, used, seen = [], 0, set()
    for s, i in score:
        h, b = parts[i]
        cost = tokens(b)
        if b in seen or (out and used + cost > room) or (out and s < score[0][0] * 0.55):
            continue
        seen.add(b)
        used += cost
        out.append((i, quiet(f"[part {i + 1}{' ' + h if h else ''}] {b}")))
        if len(out) == 6:
            break
    kind = f"{len({h for h, _ in parts})} records" if parts[0][0] == "record 1" else f"{len(parts)} parts"
    return [f"{kind}; best {len(out)} for this question:"] + [t for _, t in sorted(out)]


def ask_groups(t, q, by):
    """Figures for every value of a field, in place of long lists the reader would have to add up."""
    k, (kind, members) = norm(q), t.group(q)
    said = [f for f in dict.fromkeys([*t.fields, *t.counts]) if f in t.calc and norm(re.sub(r"\(.*", "", f)) in k]
    sums = t.formulas(q)
    if not sums and re.search("ขายได้|ยอดขาย|รายได้|มูลค่า", q) and not said:  # จังหวัดไหนขายได้เท่าไร: the money of each, not the sum of its prices
        sums = [x for x in t.worth("มูลค่ารวม" if "มูลค่า" in q else "ยอดขายรวม").sums]
    for a, b in WORDS.items():
        if not sums and re.search(a, q.lower()) and not any(re.search(b, f.lower()) for f in said):
            said += [f for f in t.numeric if re.search(b, f.lower()) and f not in said]
    said = [f for f in said if f not in t.worth(q).hide]
    out = [f"figures for the {len(members)} rows of '{kind}' only:"] if members else []
    out += t.grouped(by, (sums + [f for f in said if f not in sums] or [f for f in t.numeric if not t.worth(q).on])[:4], members or list(t.rows), mean=bool(re.search("เฉลี่ย|average", q.lower())))
    out += [f"NOT CALCULATED: {f}, because {t.why[f]}. Tell the user" for f in wanted(t, q)[1]]
    out += t.beside(q, members or list(t.rows))
    if t.part or by not in t.fields and by != t.first:  # a command would not know the period, nor the months
        return out
    return out + [f"Another figure per group: sum \"EXPR\" --by \"{by}\""]


def wanted(t, q):
    """Number fields the question is about, and those it names that can't be calculated with."""
    k = norm(q)
    said = lambda f: norm(f) in k or norm(re.sub(r"\(.*", "", f)) in k
    want = [f for f in dict.fromkeys([*t.fields, *t.counts]) if f in t.calc and said(f) and not re.search(KINDS, f.lower())]
    odd = t.odd if re.search(f"{RANK}|{FIGURE_ONLY}|เท่าไ|เท่าใด|how much", q.lower()) else ()  # a cell that is only to be told needs no number
    cannot = [f for f in t.why if said(f) and ("units" in t.why[f] or f in odd)]
    named = list(want)
    low = q.lower() if not (want or cannot) or "ขาย" in q else re.sub("เท่าไ", " ", q.lower())  # "how much" is about the price only when no field is named
    for a, b in WORDS.items():
        if re.search(a, low) and not any(re.search(b, f.lower()) for f in named):
            want += [f for f in t.numeric if re.search(b, f.lower()) and f not in want]
            cannot += [f for f in t.why if re.search(b, f.lower()) and ("units" in t.why[f] or f in odd) and f not in cannot]
    return (want or ([] if cannot else t.numeric))[:4], cannot


def limits(t, q):
    """Conditions the question writes as a field, a comparison and a number: คงเหลือไม่ถึง 10."""
    out = []
    for f in sorted(t.calc, key=len, reverse=True):
        k = re.escape(re.sub(r"\s*\(.*?\)", "", f).strip().lower())
        for m in re.finditer(rf"{k}(?:\s|ที่|รวม|เหลือ|อยู่|มี|ชิ้น|ละ)*({'|'.join(LIMITS)})\s*(หรือเท่ากับ)?\s*({NUM})(?![\d.,]*\d)\s*(%|โหล|{HUNDREDS}|เท่า|k\b)?", q.lower()):
            sign = next(v for w, v in LIMITS.items() if re.fullmatch(w, m[1]))
            if not m[4] and not any(m[0] in q.lower() and m[0] in x[1] for x in out):
                out.append((f"{f} {sign if not m[2] or '=' in sign else sign + '='} {m[3]}", m[0]))
    return out


def figure_only(q):
    return bool(re.search(FIGURE_ONLY, q.lower()) and not re.search(LISTS, q.lower()))


def ranked(x, sums, ends):
    """The totals of a column with the rows that come first and last in it; those stand on a line of their own when units differ."""
    return [sums[0] + ends] if len(sums) == 1 else sums[:-1] + [f"{x}, row by row" + ends] * bool(ends) + sums[-1:]


def facts(t, q, pool, cannot):
    """What the question asks to have worked out, done here so that nobody has to call again for it. Every line names its formula."""
    low, out, used, done, met = q.lower(), [], [], set(), []
    most = 8 if figure_only(q) else 80  # names are listed in full only when they are asked for

    def only(words, hit, cond):  # the rows a condition leaves: what is worked out after it is about them
        if re.search(rf"(?:ที่|ซึ่ง|สินค้า|ของ|รายการ|เฉพาะ)\s*(?:มี\s*)?(?:{words})", low):
            met.append((set(hit), cond))
    if re.search(OUT, low) and not t.sell(q):
        for f in [f for f in t.calc if re.search(STOCK, f.lower())][:2]:
            hit = [n for n in pool if t.num[n].get(f) == 0]
            out.append(f"{f} = 0: {len(hit)} of {len(pool)} rows" + (f": {few(hit, most)}" if hit else ""))
            only(OUT, hit, f"{f} = 0")
            used, done = used + [f], done | {f}
    if re.search(REORDER + "|จุดสั่ง|เติมของ|reorder", low):
        left, point = ([f for f in t.calc if re.search(w, f.lower())] for w in (STOCK, "จุดสั่ง|จุดเติม|ขั้นต่ำ|reorder|minimum"))
        if len(left) == len(point) == 1 and left != point:
            a, b = left[0], point[0]
            rows = [n for n in pool if a in t.num[n] and b in t.num[n]]
            hit = sorted((n for n in rows if t.num[n][a] < t.num[n][b]), key=lambda n: t.num[n][a] / t.num[n][b])
            even = [n for n in rows if t.num[n][a] == t.num[n][b]]
            show = lambda names: few((f"{n} {fmt(t.num[n][a])}/{fmt(t.num[n][b])}" for n in names), most)
            out.append(f"{a} < {b}: {len(hit)} rows" + (f", shortest first, written {a}/{b}: {show(hit)}" if hit else ""))
            out.append(f"{a} = {b}: {len(even)} rows" + (f": {show(even)}" if even else ""))
            only(REORDER, hit, f"{a} < {b}")
            used, done = used + [a, b], done | {a, b}
    m = re.search(r"(เกิน|เหลือ(?:จาก)?|ต่ำกว่า|ไม่ถึง|ขาด)\s*(?:จาก)?\s*(งบ|เป้า|แผน)", low)
    over = ""
    if m:  # spent above the budget: the figure is one column less another
        plan = [f for f in t.numeric if m[2] in f and not re.search("จริง|ใช้ไป|จ่าย|เหลือ|ส่วนต่าง", f)]
        real = [f for f in t.numeric if re.search("จริง|ใช้ไป|จ่าย|ทำได้", f) and not re.search("เหลือ|ส่วนต่าง", f)]
        if len(plan) == len(real) == 1:
            over, up = m[0], m[1] == "เกิน"
            x = f"{real[0]} - {plan[0]}" if up else f"{plan[0]} - {real[0]}"
            v, some = t.ranked(x, pool)
            hit = [(n, y) for n, y in v if y > 0]
            out.append(f"{x} above 0: {len(hit)} of {len(v)} rows" + (f", most first: {few((f'{n} {fmt(y)}' for n, y in hit), most)}" if hit else ""))
            used, done = used + some, done | set(some)
    found = limits(t, q)
    for x, _ in found:
        get, some = t.value(x)
        hit = sorted((n for n in pool if get(n)), key=lambda n: t.num[n][some[0]], reverse=">" in x)
        out.append(f"{x}: {len(hit)} rows" + (f": {few((f'{n} {fmt(t.num[n][some[0]])}' for n in hit), most)}" if hit else ""))
        used, done = used + some, done | set(some)
        only(re.escape(re.sub(r"\s*\(.*?\)", "", some[0]).strip().lower()), hit, x)
    if met:
        pool = [n for n in pool if all(n in hit for hit, _ in met)]
    sums = t.formulas(q)
    if met and pool:
        out.append(f"from here on only the {len(pool)} rows where " + " and ".join(c for _, c in met) + ":")
    for x in sums:
        v, some = t.ranked(x, pool)
        used, done = used + some, done | set(some)
        if not v:
            continue
        line, of = units.totals(t, x, v), units.of_row(t, x, [n for n, _ in v])
        ends = ""
        if re.search(r"สุด|อันดับ|เรียง|ไหน|อะไรบ้าง|most|least|top|highest|lowest|which", low) and len(v) > 1:
            m = re.search(r"(\d+)\s*(?:อันดับ|ตัว|รายการ|ชิ้น|อย่าง)|(?:อันดับ|top)\s*(\d+)", low)
            k = min(max(int(m[1] or m[2]) if m else 0, 5), 40)
            part = lambda n, y: f"{n} {fmt(y)}{of.get(n, '')} (" + ", ".join(f"{f} {fmt(t.num[n][f])}" for f in some) + ")"

            def first(rows):
                same = sum(y == rows[min(k, len(rows)) - 1][1] for _, y in rows[k:])
                return "; ".join(part(n, y) for n, y in rows[:k]) + (f"; and {same} more rows as high or low as the last one" if same else "")
            if not re.search("น้อยสุด|น้อยที่สุด|ต่ำสุด|ต่ำที่สุด|least|lowest", low) or re.search("มากสุด|มากที่สุด|สูงสุด|สูงที่สุด", low):
                ends += "; highest: " + first(v)
            if re.search("น้อยสุด|น้อยที่สุด|ต่ำสุด|ต่ำที่สุด|least|lowest", low):
                ends += "; lowest: " + first(v[::-1])
        out += ranked(x, line, ends) + ([] if of else ends_whole(t, low, v))
    for f in [f for f in cannot if f in t.mixed]:
        by = {u: [x for n, x in rows.items() if n in here] for here in [set(pool)] for u, rows in t.mixed.get(f, {}).items()}
        by = {u: v for u, v in by.items() if v}
        out.append(f"{f}, by unit: " + "; ".join(f"{len(v)} rows " + (f"in '{u}'" if u else "with no unit") + f", total {fmt(sum(v))}" for u, v in by.items()))
        size = {u: re.search(rf"(?<![\d.])(?:1\s*)?{re.escape(u)}\s*(?:ละ|=|เท่ากับ|เท่า|มี|คือ)\s*({NUM})\s*([\u0E00-\u0E7Fa-z]*)", low) for u in by if u}
        small = {u for u in by if u and not size[u]}
        base = {m[2] for m in size.values() if m}
        if any(size.values()) and len(base) == 1 and small <= base:  # every other unit is the small one or is unnamed
            all_ = sum(sum(v) * (num(size[u][1]) if size.get(u) else 1) for u, v in by.items())
            out.append(f"{f} with " + ", ".join(f"1 {u} = {m[1]}" for u, m in size.items() if m) + f", as the question says{', and rows with no unit as single pieces' if '' in by else ''}: count {sum(map(len, by.values()))}, total {fmt(all_)}")
            cannot.remove(f)
        gone = [n for known in [{n for rows in t.mixed.get(f, {}).values() for n in rows}] for n in pool if n not in known]
        if gone:
            out.append(t.gone(f, gone, pool, 12))
    rest = low.replace(over, " ") if over else low
    for _, words in found:
        rest = rest.replace(words, " ")
    missed = [m[0] for m in re.finditer(CONDITION, rest) if not any(norm(m[0]) in norm(p) for p in t.parts)]
    return out, list(dict.fromkeys(used)), done, pool, bool(met), missed


def lost(t, q, why):
    """What to say when the rows can't be told: no figure, and the words the file does have."""
    words = Counter(w for n in t.rows for w in dict.fromkeys(re.split(r"\s+", t.base.get(n, n))) if len(norm(w)) > 1)
    out = [f"NOT CALCULATED: {why}. Nothing was added up, and figures for the whole file would not answer this. If one of the words below is what the user means, ask once more with it. If the word that does not match is only a way of speaking, ask once more without it. Otherwise tell the user"]
    if not t.by_date():
        out.append("words in the names: " + few([w for w, _ in words.most_common()], 40))
    for f in t.fields:
        v = Counter(t.raw[f].values())
        if f in t.why and f not in t.mixed and len(v) <= 40 and len(v) < len(t.rows):
            out.append(f"{f}: " + few([x for x, _ in v.most_common()], 20))
    return out


def ask_table(t, q):
    q, zero, odd = explained(q.translate(DIGITS))
    whole = q
    t.told(zero, q)
    chosen = t.yes_no(q) if not re.search(BULK, q.lower()) else None
    if chosen and chosen[0]:
        keep, say, q = chosen
        first = [f"only the {len(keep)} of {len(t.rows)} rows where {say}. Every figure below is about these:"]
        t.cut(keep)
        t.asked = None, None
        return first + ask_table(t, q)
    out = averages(t, q, with_conditions(t, q), fmt)
    s = t.asked[1]
    out += guard.prices(t, whole, out, [n for n in t.rows if not s or s.stop or s.rows is None or n in s.rows], fmt) + guard.unheard(t, whole, out)
    return out + [f"NOT APPLIED: '{', '.join(dict.fromkeys(odd))}' in the question. Go by it when you answer"] if odd else out


def respelled(t, q):
    """The question with names written as the file writes them, and a line for every one that was read so."""
    said = []
    for _ in range(4):
        s = t.scope(q)
        if not s.stop or not s.pieces:
            break
        known = {}
        for n in dict.fromkeys(t.base.get(n, n) for n in t.rows):
            for w in [n, *re.split(r"[^\w\u0E00-\u0E7F.]+", n)]:
                known[w] = 1
        for f, v in t.raw.items():
            if f in t.why and f not in t.mixed:
                for c in set(v.values()):
                    for w in [c, *re.split(r"[^\w\u0E00-\u0E7F.]+", c)]:
                        known[w] = 1
        known = [w for w in known if len(w) > 2 and len(w) < 60 and not re.fullmatch(r"[\d\W]+", w)][:20000]
        for w in s.pieces:
            hit = closest(w, known)
            if not hit and len(w) < 40:
                w, hit = split(w, known) or (w, None)
            at = hit and re.search(r"[^\w\u0E00-\u0E7F]*".join(map(re.escape, w)), q.lower())
            if at:
                said.append(f"READ AS: '{q[at.start():at.end()]}' in the question as '{hit}' in the file. Say so")
                q = f"{q[:at.start()]} {hit} {q[at.end():]}"
                break
        else:
            for w in s.pieces:
                some = perhaps(w, known)
                if some:  # another name may sound almost the same, so nothing is worked out for it
                    said.append(f"CHECK: '{w}' is not in the file. The nearest name there is {' or '.join(some)}, which may be something else, so no figure is given for it. Tell the user that '{w}' was not found and ask whether {' or '.join(some)} is meant")
                    break
            break
    return q, said


def with_conditions(t, q):
    """The answer over the rows that fit the period and the ranges in the question."""
    if re.search(BULK, q.lower()):
        return answer_table(t, q)
    q, say, t.two = reworded(t, q)
    t.late, t.asked = bool(NOT.search(norm(q), 1)) and not NOT.match(norm(q)), (None, None)
    t.given, none = pieces(t, q)
    meant = None if t.given or none or t.two else stands_for(t, q)
    if meant:
        t.given, q, read_as = meant
    elif t.given:  # the pieces of all boxes: two columns together
        q, read_as = re.sub(r"กี่\s*", " รวม", q, count=1), f"READ AS: the question as {t.given}. Say so"
    elif none:
        read_as = ""
    else:
        q, read_as, none = counted(t, q)
    q, keep, lines, stop, used = narrow(t, q, [w for _, w in limits(t, q)])
    if none and t.scope(q).rows is None:
        stop = stop or none
    elif none:  # the rows of one thing are few: show them, and say what is missing
        read_as = f"CHECK: {none}. Tell the user what the figures are"
    q, read = respelled(t, q) if not stop else (q, [])
    read += say + ([read_as] if read_as else []) if not stop else []
    out = rows_told(t, q) if keep is None and not stop else None
    if out:
        return t.common + t.about() + out + say + t.warn
    out = kept_rows(t, q, keep, lines, stop, used)
    if not stop and not t.scope(q).stop:
        out += share(t, q, t.formulas(q), t.scope(q).rows, list(t.rows))
    return out + [l for l in read if l != read_as or not any(x.startswith("NOT CALCULATED: no name") or x.startswith("NO DATA") for x in out)]


def unused_line(words):
    return "CHECK: '" + "', '".join(words) + "' in the question was not used to choose rows. If it is a condition, tell the user it was not applied"


SHOWN = 3  # the highest or lowest rows, whole


def whole_rows(t, rows):
    """All that the file says of the highest or lowest rows, when they are few: who and when is asked with how much."""
    fields = [f for f in t.raw if t.why.get(f) != MADE]
    return ["its row: " + quiet("; ".join(f"{f} {v if len(v) <= 120 else v[:120] + '…'}" for f, v in [(t.first or "ชื่อ", t.base.get(n, n)), *((f, t.raw[f].get(n, "")) for f in fields)] if v and v != "(no name)")) for n in rows] if len(rows) <= SHOWN else []


def ends_whole(t, low, v):
    """The whole row of the highest and lowest of v (high to low), when the question asks for one and the first column, a date or a name on many rows, does not say which it is."""
    if len(v) < 2 or not (t.base or t.by_date()) or not (MOST.search(low) or LEAST.search(low)):
        return []
    which = [y for y, asked in ((v[0][1], MOST.search(low)), (v[-1][1], LEAST.search(low))) if asked]
    return [l for y in which for l in whole_rows(t, [n for n, x in v if x == y])]


def kept_rows(t, q, keep, lines, stop, used):
    if stop:
        return [f"NOT CALCULATED: {stop}. Nothing was added up. Tell the user"] + t.warn
    if keep is None:
        return answer_table(t, q)
    every, s = list(t.rows), t.scope(q)
    left = [n for n in every if n in keep and (s.rows is None or n in s.rows)]
    if not s.stop and not left:
        return [f"NO DATA: no row{f' for {s.said!r}' if s.said else ''} fits {'; '.join(lines)}. Nothing was added up. Tell the user"]
    said = [f"only the {len(keep)} of {len(every)} rows that fit {'; '.join(lines)}. Every figure below is about these:"]
    lost = [f"LEFT OUT: {len(gone)} of {len(every)} rows have no {'number' if f in t.calc else 'date'} in {f}, so it is not known whether they fit. Tell the user: {few(gone, 12)}"
            for f in used for gone in [[n for n in every if (f not in t.num[n] if f in t.calc else not t.dated(f, n))]] if gone]
    t.cut(keep)
    s.rows, s.each = s.rows and s.rows & set(t.rows), [x & set(t.rows) for x in s.each]
    t.asked = q, s
    return said + answer_table(t, q) + lost


def answer_table(t, q):
    by, words = t.asked_by(q)
    if by and re.search(BULK, q.lower().replace(words, " ")):
        by = None
    if not by and len(t.rows) > 30 and re.search(BULK, q.lower()):
        return [f"{len(t.rows)} rows, fields: " + ", ".join(["(first column)"] + t.fields), "ROW JOB: this is one job on every row; use the rows command, don't read the rows. Samples:"] + [t.row(n)[:200] for n in list(t.rows)[:3]]
    small = len(t.rows) <= WHOLE and tokens("\n".join(t.pack())) <= WHOLE
    exact, near, score = t.match(q)
    s, (kind, members) = t.scope(q), t.group(q)
    if s.left_out:
        exact, near = [], []
    elif exact and members:  # a name and a branch, say: the rows of both
        exact = [n for n in exact if n in s.rows] or exact
        if any(not x & set(exact) for x in s.each):  # and another name, which is not written in full
            exact = []
    stop = s.stop if not exact or NOT.search(norm(q)) else ""
    check = [f"CHECK: '{', '.join(s.odd)}' in the question was not used to choose rows. If it is a condition, tell the user it was not applied"] if s.odd and not exact else []
    if not exact and not members:
        check += [f"CHECK: '{w}' is also the name of a row here, but was read as an ordinary word, so no row was chosen by it. If the user means that row, ask once more with a word such as ของ before the name" for w in dict.fromkeys(t.alone(q).common) if any(norm(n) == w for n in t.rows)]
    if s.unused and not exact:
        check.append(unused_line(s.unused))
    top = [] if small else ([] if t.part else [f"{len(t.rows)} rows in the file; only what matches the question is below."]) + t.common + t.about() + [f"every row: {x}" for x in t.shared]
    if by and not stop:
        groups, other = ask_groups(t, q, by), t.other_group(q, words)
        if other:
            check.append(f"NOT APPLIED: '{other}' in the question is no column of the file, so the groups are by {by} only. Tell the user")
        bare = small and tokens("\n".join(t.pack())) > 200 and not wanted(t, q)[1]  # the figures answer it: the rows stay out
        if bare:
            return t.common + t.about() + groups + check + t.notes(list(t.note)[:20]) + t.warn
        return (t.pack() if small else top) + groups + check + ([] if small else t.notes(list(t.note)[:20]) + t.warn)
    rank = re.search(RANK, q.lower()) or t.part and re.search("สรุป|ภาพรวม|summar", q.lower())
    want, cannot = wanted(t, q)
    asked = t.worth(q)
    if asked.on and not t.sell(q):  # the bare sum of a column of prices would pass for the answer
        want = [f for f in want if f not in asked.hide] if any(norm(re.sub(r"\(.*", "", f)) in norm(q) for f in want) else []
    if t.given:
        want = []
    if asked.hide and not asked.on:
        want = [f for f in want if f not in asked.hide]
    pool = exact or members or list(t.rows)
    known, used, done, met, missed = [], [], set(), False, []
    if exact or members or rank or score < 0.75:
        known, used, done, pool, met, missed = facts(t, q, pool, cannot)
    if stop and (known or rank or by):
        rows = small and tokens("\n".join(t.pack())) <= 600  # rows that answer nothing are not worth sending
        return (t.pack() if rows else t.common + t.about() if small else top + (["closest names:"] + t.table(near) if near else [])) + lost(t, q, stop) + ([] if rows else t.warn)
    listed = rank and members and len(members) <= 40 and len(exact) < 2 and not met
    if (small or listed or exact) and re.search("รวม|บวก|เฉลี่ย|total|average", q.lower()):  # no adding up by eye
        more = [f for f in want if (met or f not in done) and any(f in t.num[n] for n in pool)]
        known, used = known + [l for f in more for l in units.totals(t, f, [(n, t.num[n][f]) for n in pool if f in t.num[n]])], used + more
    base = exact or members or list(t.rows)
    if known:
        known.insert(0, f"worked out from {'all ' if len(base) == len(t.rows) else 'only the '}{len(base)} rows" + ("" if len(base) == len(t.rows) else f" of '{few(dict.fromkeys(t.base.get(n, n) for n in exact), 5) if exact else kind}'") + ":")
    if missed and (known or rank):
        check.append(f"NOT APPLIED: '{', '.join(dict.fromkeys(missed))}' in the question. The totals here also cover rows that do not meet it. Use where \"COND\", or tell the user")
    cant = [f"NOT CALCULATED: {f}, because {t.why[f]}. Tell the user" for f in cannot]
    beside = t.beside(q, pool)
    brief = figure_only(q) and (known or asked.on and beside) and not (stop or missed or cannot or exact and len(exact) < 4)
    if small and brief and tokens("\n".join(t.pack())) > 200:
        small, near, exact = False, [], exact and pool
        top = t.common + t.about()
        return top + known + beside + t.unsaid(used, pool, 12, done, base) + check + t.notes([n for here in [set(pool)] for n in t.note if n in here][:20]) + t.warn
    if small:
        return t.pack() + known + beside + t.unsaid(used, pool, 12, done, base) + (cant + check if known else [c for f, c in zip(cannot, cant) if f in t.odd])
    out, shown = list(top), []
    if members:  # the kind is certain even when the rest is spelled another way
        close = [n for n in near if n in members]
        near = [n for n in members if n not in exact] if len(members) <= 12 else close or near
    told = any(norm(c)[i:i + 5] in norm(q) for c in t.common for i in range(max(0, len(norm(c)) - 4)))
    if listed:
        shown = members
        out += [f"all {len(members)} rows for '{kind}':"] + t.table(members)
    elif exact and len(exact) > 40 and known:
        shown = exact
    elif exact or near and not (known and rank and score < 0.75):
        shown = exact + near
        out += ["exact names first, then closest:" if exact and near else "" if exact else "no exact name; the file may spell it differently. Closest:"] + t.table(shown)
    out += known
    if rank and shown is not members and len(exact) < 2:
        if members and not met:
            out.append(f"figures for the {len(members)} rows of '{kind}' only:")
        less = []
        if not known and re.search("สั่ง|ใกล้หมด|ต่ำกว่า|น้อยกว่า|below|reorder|หมด", q.lower()):
            for a in want:
                for b in want:
                    if a != b and t.label[a].replace(a, "") == t.label[b].replace(b, ""):
                        get, _ = t.value(f"{a} < {b}")
                        hit = [n for n in pool if get(n)]
                        if 0 < len(hit) <= max(1, len(pool) / 2):
                            less.append(f"{a} < {b}: {len(hit)} rows: " + ", ".join(hit))
        full = not less and re.search(r"\d|เรียง|ทุก|ทั้งหมด|sort|all ", re.sub("|".join(map(re.escape, exact)) or "$^", "", q))
        for f in want:
            r, _ = t.ranked(f, pool)
            if not r:
                continue
            sums, of = units.totals(t, f, r), units.of_row(t, f, [n for n, _ in r])
            line = lambda x: "; ".join(f"{n} {fmt(y)}{of.get(n, '')}" for n, y in x)
            down = "high to low"
            if LEAST.search(q.lower()) and not re.search("มาก(?:ที่)?สุด|สูง(?:ที่)?สุด|แพง(?:ที่)?สุด|highest|most", q.lower()):
                r, down = r[::-1], "low to high"
            ends = "" if f in done or figure_only(q) else f"; {down}: " + (line(r) if len(r) <= (150 if full else 24) else line(r[:8]) + f" ... {len(r) - 16} more ... " + line(r[-8:]))
            if " more ... " in ends and r[0][1] == r[7][1]:  # the head of the list holds only some of those that are first
                ends += f". CHECK: {sum(x[1] == r[0][1] for x in r)} rows share the {'least' if down[0] == 'l' else 'most'}, {fmt(r[0][1])}: say how many, do not name these as the only ones"
            out += ranked(f, sums, ends) + ([] if of or " to " not in ends else ends_whole(t, q.lower(), r if down == "high to low" else r[::-1]))
        out += less + t.unsaid(dict.fromkeys([*want, *used]), pool, 12, done, base)
        out += t.notes([n for n in t.note if n not in shown][:20])
    else:
        out += t.unsaid(used, pool, 12, done, base)
        if not known and not exact and not told and (score < 0.75 and not members or not shown):
            names = ", ".join(members or t.rows)
            out.append(("" if shown else f"no name matches the whole question; names of kind '{kind}': " if members else "no name matches. ") + (f"All names: {names}" if tokens(names) <= 1500 else "Fields: " + ", ".join(t.fields)))
    out += beside + cant
    return [l for l in out if l] + (check if known or rank else []) + t.warn


AS_WRITTEN = "The whole file is below as it stands"  # plain writing: no figure in it was worked out by code
WHOLE_TABLE = "the whole table is below"
AS_IS = "CHECK: the headings of this table could not be read for certain"


def ask_raw(d, q):
    """A table as it stands in the file, its first rows always with it: whole when it fits, else the rows that share most with the question."""
    note = f"{AS_IS} ({d.why}), so code worked nothing out of it. Its rows are below as they stand in the file; read the headings from the first of them, and say so when they do not tell"
    text = quiet(d.text())
    if tokens(text) <= WHOLE:
        return [f"{note}; {WHOLE_TABLE}"] + text.split("\n")
    lines, k = [l for _, l in d], norm(q)
    grams = {k[i:i + 3] for i in range(len(k) - 2)}
    score = lambda l: sum(g in norm(l) for g in grams)
    used, take = 0, set(range(min(d.top, len(lines))))
    for i in sorted(range(len(lines)), key=lambda i: (-score(lines[i]), i)):
        used += tokens(lines[i])
        if used > WHOLE / 2 or not score(lines[i]):
            break
        take.add(i)
    return [note, f"INCOMPLETE: only {len(take)} of {len(lines)} rows are below, those closest to the question. Tell the user; no total or count over all rows can be told from them"] + d.titles + [quiet(lines[i]) for i in sorted(take)]


def ask_across(t, q):
    """A question with a day in it, for a table whose days stand side by side: the columns of those days for every row, or the whole table. None when the question names no day."""
    now = dates.today()
    if not t.across or not dates.atoms(q, now):
        return None
    note = "the days of this table stand side by side as columns, one row for each " + (t.first or "name")
    if tokens("\n".join(t.pack())) <= WHOLE:
        return [f"{note}; {WHOLE_TABLE}"] + t.pack()
    day = {f: next((x for part in f.split(" · ") for x in [dates.cell_date(part, now)] if x), None) for f in t.raw}
    spans = dates.periods(q, [x for x in day.values() if x], now)[1] if any(day.values()) else []
    keep = [f for f in t.raw if not day[f] or any(a <= day[f] <= b for a, b in spans)]
    if spans and any(day[f] for f in keep):
        return [note + "; below are all its rows, with the days asked for and every column that is no day", "|".join([t.first or "ชื่อ"] + keep)] + ["|".join([n] + [t.raw[f].get(n, "") for f in keep]) for n in t.rows]
    return [note, f"INCOMPLETE: the day could not be told among the headings, and the table is too long to show whole. Tell the user, and name its columns: {', '.join(list(t.raw)[:12])}"]


def titled(name, lines, many):
    return ([f"## sheet {name}"] if many else []) + lines


def named_part(t, q):
    """A joined table cut to the sheets the question names, such as one month."""
    if not isinstance(t, Table) or not t.sheetcol or t.sheetcol not in t.fields:
        return t, []
    k = norm(q)
    said = [p for p in t.parts if len(norm(p)) > 1 and re.search(re.escape(norm(p)) + (r"(?!\d)" if norm(p)[-1].isdigit() else ""), k)]
    said = [p for p in said if not any(p != o and norm(p) in norm(o) for o in said)]
    if not said or len(said) == len(t.parts):
        return t, []
    keep = [n for n in t.rows if t.rows[n].get(t.sheetcol) in said]
    t.rows, t.num = {n: t.rows[n] for n in keep}, {n: t.num[n] for n in keep}
    t.totals = [x for x in t.totals if any(x.endswith(f"{t.sheetcol} {p}") for p in said)]
    t.titles = [x for x in t.titles if any(x.startswith(f"[{p}]") for p in said)]
    return t, [f"only the sheets named in the question: {', '.join(said)} (of {len(t.parts)}: {', '.join(t.parts)})"]


def ask_one(d, q):
    if isinstance(d, Raw):
        return ask_raw(d, q)
    if isinstance(d, list):
        return [quiet(joined(d))] if tokens(joined(d)) <= 1500 else ask_text(d, q)
    d, note = named_part(d, q)
    whole = [] if note or d.common or len(d.rows) > FEW or re.search(BULK, q.lower()) else d.as_written()
    return note + (ask_across(d, q) or with_whole(ask_table(d, q), whole))


def with_whole(out, whole):
    """What is said of a small table, with the table as the file writes it in place of the rows picked from it, and without the long refusal: the AI sees every row, so it can look for itself."""
    at = next((i for i, l in enumerate(out) if l.startswith("NOT CALCULATED") and STOPPED in l), None)
    if not whole or tokens("\n".join(whole)) > WHOLE or at is None and "# START" not in out:  # the figures alone answer it
        return out
    if at is not None:  # the words of the file, offered for another try, stand in the table
        end = next((i for i in range(at + 1, len(out)) if re.match(r"[A-Z][A-Z ]+[A-Z0]\b", out[i])), len(out))
        why = out[at].split(". " + STOPPED)[0].replace("NOT CALCULATED", "NOT CALCULATED by code", 1)
        why = re.sub(r"no name or value in the file matches '(.*)'$", lambda m: "nothing matches '" + ", ".join(m[1].split(", ")[:3]) + "'", why)
        out = out[:at] + [why + ". Look in the rows; a figure of your own: say so"] + out[end:]
    if "# START" in out:
        out = out[:out.index("# START")] + out[out.index("# END") + 1:]
    return [EVERY_ROW] + whole + [l for l in out if not re.match(r"READ AS: '(.+?)' in the question as '\1' in|above the table: |total row written in the file", l)]


def touched(d, q):
    """How much a question has to do with a table: by its names, groups and headings."""
    exact, _, near = d.match(q)
    return 4 * bool(exact) + (2 * near if near >= 0.6 else 0) + 2 * bool(d.group(q)[1]) + any(len(norm(f)) > 2 and norm(f) in norm(q) for f in d.fields)


def in_time(data, q):
    """Sheets called by a month (Oct26, ต.ค. 69, Nov): those of the time the question names, if it names one, and the question without the months that chose them.

    A name that is a month and nothing else tells no year: it stands for that month in every year in question. A month that sheets of two years have chooses both."""
    now = dates.today()
    asks = dates.atoms(q, now)
    if not asks:
        return data, q
    spans, bare = {}, {}
    for n, _ in data:
        name = re.sub(r" ตาราง \d+$", "", n).strip()
        found = dates.atoms(name, now)
        some = found and dates.periods(name, [now], now)[1]
        if some and found[0][2]:
            spans[n] = some[0]
        elif len(found) == 1 and not found[0][2] and found[0][:2] == (0, len(name)):
            bare[n] = found[0][3]
        elif some:
            spans[n] = some[0]
    if len(spans) + len(bare) < 2:
        return data, q
    years = sorted({a.year for a, _ in spans.values()} | {x[2] for x in asks if x[2] and bare}) or [now.year]
    chosen, rests = set(), set()
    for y in years:
        held = {**{n: s for n, s in spans.items() if s[0].year == y}, **{n: of(y) for n, of in bare.items()}}
        rest, asked, out, _, _ = dates.periods(q, [a + (b - a) * i / 60 for a, b in held.values() for i in range(61)], now) if held else (q, [], False, "", "")
        if out:
            return data, q
        hit = {n for n in held if any(a <= held[n][1] and held[n][0] <= b for a, b in asked)}
        if hit:
            chosen |= hit
            rests.add(rest if all(any(a <= x and y_ <= b for a, b in asked) for x, y_ in (held[n] for n in hit)) else q)
    return ([(n, d) for n, d in data if n in chosen], rests.pop() if len(rests) == 1 else q) if chosen else (data, q)


def ask_many(data, q):
    """Several different tables in one file: all of them when small, else those the question touches; the rest are named."""
    if re.search(BULK, q.lower()):
        return ["ROW JOB on a file with several different sheets. Pick one with --sheet NAME (ask the user if unclear), then use the rows command:"] + [f"{n}: {len(d.rows) if isinstance(d, Table) else len(d)} rows, fields: " + (", ".join(d.fields) if isinstance(d, Table) else "one column") for n, d in data]
    if size_of(data) <= WHOLE:
        hit, rest = in_time(data, q)
        one = [d for _, d in hit if isinstance(d, Table)]
        if len(hit) < len(data) and len(one) == 1:
            return [l for n, d in data for l in titled(n, ask_one(d, rest if d is one[0] else q) if d is one[0] or isinstance(d, Raw) else d.pack() if isinstance(d, Table) else [quiet(joined(d))], True)]
        main = max((d for _, d in data if isinstance(d, Table) and d.among), key=lambda d: (touched(d, q), len(d.rows)), default=None)  # the one the question is about: its figures are worked out
        return [l for n, d in data for l in titled(n, ask_one(d, q) if isinstance(d, Raw) or d is main else d.pack() if isinstance(d, Table) else [quiet(joined(d))], True)]
    every = data
    data, q = in_time(data, q)
    k, score = norm(q), {}
    for n, d in data:
        score[n] = 3 * (len(norm(n)) > 1 and norm(n) in k) + (touched(d, q) if isinstance(d, Table) else 0)
    best = max(score.values())
    show = [n for n in score if best and score[n] >= best * 0.4] or list(score)[:3]
    wide = [n for n, d in data if n in show and isinstance(d, Table) and d.across]
    if len(wide) > 2 and dates.atoms(q, dates.today()):  # a rota for every month, and the question tells no month a sheet is called by
        return [f"INCOMPLETE: {len(wide)} sheets have days as columns and none is named in the question: {', '.join(wide)}. Ask again with --sheet NAME, or ask the user which one is meant"]
    out = [l for n, d in data if n in show for l in titled(n, ask_one(d, q), True)]
    rest = [f"{n} ({len(d.rows)} rows: {', '.join(d.fields[:8])})" if isinstance(d, Table) else f"{n} (text)" for n, d in every if n not in show]
    return out + (["SHEETS NOT SHOWN, ask again with --sheet NAME if the answer may be there: " + "; ".join(rest)] if rest else [])


def kit():
    """What paper.py needs from here."""
    def of_document(t, q):  # a table there is one of many things to send, so only a small one goes whole
        global WHOLE
        keep, WHOLE = WHOLE, min(WHOLE, 500)
        try:
            return ask_table(t, q)
        finally:
            WHOLE = keep
    return types.SimpleNamespace(tokens=tokens, clean=clean, grid=grid, ask_table=of_document, quiet=quiet, Table=Table)
