# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A Word or PDF file for the web page: the three passages closest to a question, each with its page and clause, and the page around one. Nothing here is an answer, and the page says so: no AI reads them.

The file is read and the passages are put in order by the code of the skill (build.py, paper.py)."""
import copy, re

import build, paper

OPEN = (".pdf", ".docx")
DOC = {}  # paper: the open document
MOST, ROOM = 3, 240  # passages shown, and letters of one on its card
BUT = re.compile(r"เว้นแต่|ยกเว้น|ทั้งนี้|อย่างไรก็ตาม|เว้นเสียแต่|แต่ไม่รวม|except|unless", re.I)
SAYS = [  # (what the skill tells its AI, the same for a person)
    (r"is a scan: its (\d+)", "ไฟล์นี้เป็นภาพสแกนทั้ง {1} หน้า ไม่มีตัวหนังสือให้อ่าน ใช้ไฟล์ที่ส่งออกจากโปรแกรมต้นทาง หรือไฟล์ Word แทน"),
    (r"letters in .* can't be read", "ไฟล์นี้ไม่บอกว่ารูปตัวอักษรไหนคือตัวอะไร อ่านแล้วจะเพี้ยน จึงไม่ได้อ่าน ลองส่งออกเป็น PDF ใหม่ หรือใช้ไฟล์ Word แทน"),
    (r"is locked \(encrypted\)", "ไฟล์นี้ติดรหัสผ่านหรือล็อกไว้ ให้เปิดแล้วพิมพ์เป็น PDF ใหม่ก่อน ถ้ามีสิทธิ์ทำได้"),
    (r"is not a PDF|no pages that can be read|not a readable Word", "ไฟล์นี้เสียหาย หรือไม่ใช่ไฟล์ชนิดที่ชื่อบอก ลองเปิดในโปรแกรมเดิมแล้วบันทึกใหม่"),
    (r"holds no text", "ไฟล์นี้ไม่มีตัวหนังสือ ถ้าเป็นภาพสแกนยังอ่านไม่ได้"),
    (r"pages (.+) of \d+ are pictures or scans", "หน้า {1} เป็นภาพหรือสแกน อ่านข้อความในหน้านั้นไม่ได้ จึงค้นไม่เจอ"),
    (r"some letters on pages (.+) could not be read", "หน้า {1} มีตัวอักษรที่อ่านไม่ออก แสดงเป็น \ufffd"),
    (r"text of pages (.+) was made by a scanner", "ข้อความหน้า {1} มาจากเครื่องสแกนอ่านให้ ซึ่งอ่านภาษาไทยผิดได้ ควรเทียบตัวเลขกับหน้าจริง"),
    (r"pages (.+) are damaged or too heavy", "หน้า {1} เสียหรือซับซ้อนเกินไป ข้อความอาจไม่ครบ"),
    (r"stored some Thai marks wrongly \((\d+)", "สระหรือวรรณยุกต์ผิดที่ {1} แห่ง มาจากโปรแกรมที่สร้างไฟล์ ควรตรวจชื่อเฉพาะกับหน้าจริง"),
    (r"page (\d+) begins with a line that may belong", "ต้นหน้า {1} มีบรรทัดที่อาจเป็นส่วนของตารางหน้าก่อน"),
]


class Refused(Exception):
    pass


def thai(line):
    for pattern, say in SAYS:
        m = re.search(pattern, line)
        if m:
            return re.sub(r"\{(\d)\}", lambda k: m[int(k[1])], say).replace(" and ", " และอีก ").replace(" more", " หน้า")
    return "หมายเหตุจากโปรแกรม: " + line


def weigh(text):
    """About how many tokens an AI counts in a text, kept low on purpose. Fitted to what one AI counted in made-up Thai files (countTokens, 1 Jan 2027) and to the public tokenizer of another:
    on the 24 texts that both counted it was never above the lower of the two (documents 0.9 of it, tables 0.7; of the higher one 0.6 to 0.9)."""
    n = lambda p: len(re.findall(p, text))
    th, digit, latin, space = n("[\u0e00-\u0e7f]"), n("[0-9]"), n("[A-Za-z]"), n(r"\s")
    return round(.33 * th + .45 * digit + .2 * latin + .3 * space + .85 * (len(text) - th - digit - latin - space))


def open_paper(path):
    DOC.clear()
    with open(path, "rb") as f:
        raw = f.read()
    if not raw.strip():
        raise Refused("ไฟล์นี้ว่างเปล่า ไม่มีข้อมูลข้างใน")
    if raw[:4] == b"\xd0\xcf\x11\xe0" and "EncryptedPackage".encode("utf-16-le") in raw:
        raise Refused("ไฟล์นี้ติดรหัสผ่าน ให้เปิดใน Word แล้วเอารหัสออก จากนั้นเลือกไฟล์ใหม่")
    if path.endswith(".docx") and raw[:4] == b"%PDF":
        raise Refused("ไฟล์นี้เป็น PDF ที่เปลี่ยนชื่อมา ให้เปลี่ยนท้ายชื่อเป็น .pdf แล้วเลือกใหม่")
    try:
        doc = build.read(path)
    except MemoryError:
        raise
    except Exception as e:
        why = thai(str(e))
        raise Refused(why if not why.startswith("หมายเหตุ") else "ไฟล์นี้เสียหาย หรืออ่านไม่ได้ ลองเปิดในโปรแกรมเดิมแล้วบันทึกใหม่")
    DOC["paper"], DOC["spans"] = doc, spans(doc)
    return {"weight": weigh("\n".join(p.text or "\n".join(",".join(str(c) for c in r) for r in p.rows or []) for p in doc.parts)), "paper": {"pages": max(0, doc.count or 0), "parts": len(doc.parts), "warn": [thai(w) for w in doc.warn], "heads": list(DOC["spans"])[:30]}}


BARE = re.compile(r"(บทที่|บท|หมวดที่|หมวด|ส่วนที่|ตอนที่|ภาคผนวก|ภาคที่|ภาค|chapter|part|appendix)\s*(\d+|[ก-ฮ]|[A-Z]|[IVX]+)(?![\w\u0e00-\u0e7f])[.:]?", re.I)


def spans(doc):
    """{heading as it is shown: the parts under it}, in the order of the document. A heading that is a number alone (บทที่ 1) goes with the heading after it, which is its name."""
    outline, under, k = doc.outline, {}, 0
    for p in doc.parts:  # which heading each part stands under, going forward only
        if p.heads:
            k = next((i for i in range(k, len(outline)) if outline[i][1] == p.heads[-1]), k)
            if outline and outline[k][1] == p.heads[-1]:
                under.setdefault(k, []).append(p)
    out, skip = {}, -1
    for i, (level, h, _) in enumerate(outline):
        if i == skip:
            continue
        bare, name = BARE.fullmatch(h.strip()), h.strip()
        if bare and i + 1 < len(outline) and not BARE.match(outline[i + 1][1]):
            skip, name = i + 1, f"{name} {outline[i + 1][1].strip()}"
        if bare and not (i + 2 < len(outline) and outline[i + 2][0] > level):  # up to the next of its kind, where the file gives all its headings one rank
            end = next((j for j in range(i + 1, len(outline)) if outline[j][0] < level or (m := BARE.match(outline[j][1].strip())) and m[1] == bare[1]), len(outline))
        else:
            end = next((j for j in range(i + 1, len(outline)) if outline[j][0] <= level and j != skip), len(outline))
        some = [p for j in range(i, end) for p in under.get(j, [])]
        if some and len(some) > len(out.get(name, [])):  # of a name that stands twice, as in a table of contents, the one with the text
            out[name] = some
    return out


def headed(q, named=""):
    """(the heading that is asked for by its own words, or by its kind and number, the parts under it)."""
    q = q.strip()
    if q in DOC["spans"]:
        return q, DOC["spans"][q]
    want = BARE.fullmatch(build.arabic(named).strip()) if named else None
    for h, some in DOC["spans"].items():
        m = want and BARE.match(build.arabic(h))
        if m and (m[1].lower(), m[2]) == (want[1].lower(), want[2]):
            return h, some
    return "", None


def excerpt(text, runs):
    """(what of a long passage goes on its card, was it cut, is an exception left out): the stretch that holds most of the question, cut at spaces."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= ROOM:
        return text, False, False
    low, starts = text.lower(), [0] + [m.end() for m in re.finditer(r" ", text)]
    best, at = -1, 0
    for s in starts:
        k = sum(len(g) for g in runs if g in low[s:s + ROOM])
        if k > best * 1.15 + (s > 0):  # the beginning, unless another stretch holds clearly more
            best, at = k, s
    end = min(len(text), at + ROOM)
    if end < len(text):
        end = max(text.rfind(" ", at + ROOM // 2, end), 0) or end
    rest = text[:at] + "\n" + text[end:]
    return ("…" if at else "") + text[at:end].strip() + ("…" if end < len(text) else ""), True, bool(BUT.search(rest))


def absent(q, every):
    """Words of the question that the document has only in part, or as chance pieces of two or three letters: ค่าปรับ, where it has ค่าธรรมเนียม and ได้รับ. paper.unknown() counts such pieces as found."""
    out = []
    for w in re.split(r"[\s,/()\"“”]+", paper.ASKING.sub(" ", q)):
        n = paper.norm(w)
        seen = [False] * len(n)
        for i in range(len(n) - 3):
            if n[i:i + 4] in every:
                seen[i:i + 4] = [True] * 4
        if len(n) >= 4 and re.search("[ก-๙]", n) and sum(seen) < len(n) * 0.62:  # เงินปันผล, where it has เงินประกัน, is .56
            out.append(w)
    return out


def places(q):
    if "paper" not in DOC:
        raise Refused("ยังไม่ได้เปิดเอกสาร")
    doc, notes = DOC["paper"], []
    paged = copy.copy(doc)  # the lines at the head and the foot of every page stand on no page of their own, and asked_place() stumbles over them
    paged.parts = [p for p in doc.parts if p.first] if doc.count and doc.count > 0 else doc.parts
    pool, named = paper.asked_place(paged, q)
    whole, under = headed(q, re.split(r":", named)[0] if pool is None and named else "")
    said = re.split(r":", named)[0] if pool is None and under else named
    if under:
        pool, named = under, whole
    if pool is None and named:
        what = re.split(r":", named)[0]
        there = f" เอกสารนี้มี {doc.count} หน้า" if "pages" in named and doc.count else ""
        return {"found": [], "more": 0, "named": "", "notes": [f"ไม่พบ {what} ในเอกสารนี้{there}"]}
    rest, every, ranked, _ = paper.order(doc, q, None, pool or doc.parts)
    lost = paper.unknown(doc, rest, every)
    part = [w for w in absent(rest, every) if w not in lost]
    if pool:  # a page or a clause that was named: what stands there, in the order of the document unless more is asked of it
        asks = q.strip() != named and len(paper.norm(paper.ASKING.sub("", build.arabic(q).replace(said, "").replace("มี", "").replace("ว่า", "")))) > 3
        some = [p for s, p in ranked] if asks and len(pool) > MOST else list(pool)
    else:
        good = {id(p) for s, p in ranked if s > 0}
        some = [p for _, p in paper.look(doc, ranked, rest) if id(p) in good]
    if not some:
        return {"found": [], "more": 0, "named": "", "notes": ["ไม่พบส่วนที่ใกล้กับคำถามในเอกสารนี้ เอกสารอาจใช้คำอื่น ลองถามด้วยคำที่น่าจะอยู่ในเอกสาร"]}
    if lost and not pool:
        notes.append(f"เอกสารไม่ได้ใช้คำว่า '{', '.join(lost)}' ส่วนข้างล่างอาจไม่ใช่เรื่องที่ถาม")
    elif part and not pool:
        notes.append(f"เอกสารไม่มีคำว่า '{', '.join(part)}' ตรงๆ อ่านดูก่อนว่าส่วนข้างล่างใช่เรื่องที่ถามไหม")
    for line in paper.missing_number(doc, q):
        m = re.match(r"CHECK: '(.+?)'", line)
        notes.append(f"ไม่พบ {m[1]} ในเอกสารนี้ ส่วนข้างล่างเป็นของเลขอื่น" if m else thai(line))
    if q.strip() not in {h for _, h, _ in doc.outline} and q.strip() not in DOC["spans"] and (paper.FIGURE.search(re.sub("กี่", "", q)) or paper.WHOLE.search(q)):  # a heading of the document asks for that part of it, whatever words are in it
        notes.append("ยังรวม นับ จัดอันดับ หรือสรุปจากเอกสารไม่ได้ แสดงได้แค่ส่วนที่ใกล้คำถาม อาจมีที่อื่นอีก")
    runs = paper.grams(re.sub(r"\s+", "", paper.ASKING.sub(" ", rest))) | {w for w in paper.ASKING.sub(" ", rest).lower().split() if len(w) > 1}
    out = []
    for p in some[:MOST]:
        if p.rows is None:
            (words, cut, but), lines = excerpt(p.text, runs if not pool or asks else set()), None  # a part asked for by its name is shown from its beginning
        else:  # a table: its heading row and the rows that hold most of the question, in their order
            weigh = [sum(len(g) for g in runs if g in paper.norm("|".join(r))) for r in p.rows]
            top = sorted(sorted(range(1, len(p.rows)), key=lambda k: -weigh[k])[:3])
            words, lines, cut, but = p.title or "ตาราง", [p.rows[0]] + [p.rows[k] for k in top], len(p.rows) > 4, False
        out.append({"id": doc.parts.index(p), "place": f"{doc.pages(p.first, p.last)} {p.clause}".strip() if p.clause else doc.place(p), "clause": build.arabic(p.clause), "words": words, "cut": cut, "but": but, "rows": lines, "all": len(p.rows) - 1 if p.rows else 0})
    return {"found": out, "more": max(0, len(some) - MOST) if pool else 0, "named": named if pool else "", "notes": list(dict.fromkeys(notes))}


def whole():
    """All the words of the document, in their order, with the rows of its tables."""
    if "paper" not in DOC:
        raise Refused("ยังไม่ได้เปิดเอกสาร")
    return "\n".join(p.text if p.rows is None else "\n".join([p.title or ""] + [" | ".join(str(c) for c in r) for r in p.rows]).strip() for p in DOC["paper"].parts)


def around(i, beside=3):
    """The page a passage stands on, or what stands before and after it in a file without pages: {where, parts: [{text | rows, place, on}]}."""
    if "paper" not in DOC:
        raise Refused("ยังไม่ได้เปิดเอกสาร")
    doc = DOC["paper"]
    it = doc.parts[int(i)]
    if it.first:
        some = [(k, p) for k, p in enumerate(doc.parts) if p.first and p.first <= it.last and p.last >= it.first]
        where = doc.pages(it.first, it.last)
    else:
        some = list(enumerate(doc.parts))[max(0, int(i) - beside):int(i) + beside + 1]
        where = ""
    out, heads = [], None
    for k, p in some:
        h = [x for x in p.heads if x]
        out.append({"on": k == int(i), "head": h[-1] if h and h[-1] != heads else "", "text": p.text if p.rows is None else p.title, "rows": p.rows[:60] if p.rows is not None else None, "left": max(0, len(p.rows) - 60) if p.rows is not None else 0})
        heads = h[-1] if h else None
    return {"where": where, "place": doc.place(it), "parts": out}
