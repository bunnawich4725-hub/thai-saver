# -*- coding: utf-8 -*-
"""A thing asked for by its number (ห้องหมายเลข 17) in long documents: python3 tests/numbered.py thai-saver. No network, no AI."""
import os, re, sys, tempfile, zipfile
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
os.environ["THAI_SAVER_CACHE"] = "0"
import ask, paper
ok = bad = 0; os.chdir(tempfile.mkdtemp()); N = [0]
THAI = str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:500])


def doc(parts):
    """A Word file of (heading, paragraph)."""
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'; N[0] += 1; f = f"d{N[0]}.docx"
    p = lambda x, s="": f'<w:p>{s and f"<w:pPr><w:pStyle w:val={chr(34)}{s}{chr(34)}/></w:pPr>"}<w:r><w:t>{x}</w:t></w:r></w:p>'
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("word/document.xml", f'<w:document {W}><w:body>{"".join(p(h, "H1") + p(b) for h, b in parts)}</w:body></w:document>')
        z.writestr("word/styles.xml", f'<w:styles {W}><w:style w:type="paragraph" w:styleId="H1"><w:name w:val="heading 1"/></w:style></w:styles>')
    return f


def found(f, q, want): return want in ask.answer([f, q])


def rank(f, q, want):
    d = ask.load(f)[0][1]; return next((i for i, (_, p) in enumerate(paper.order(d, q)[2]) if want in p.text), 999)


FILL = " ผู้ใช้ต้องแจ้งเจ้าหน้าที่ก่อนเข้าใช้และดูแลความสะอาดตามที่หน่วยงานประกาศไว้" * 5
hours = lambda i: i * 7 % 23 + 1
for name, form, head in (("หมายเลข", "ห้องประชุมหมายเลข {i} จองได้ครั้งละ {h} ชั่วโมง", "หมวด {i}"), ("ห้อง", "ห้อง {i} จองได้ครั้งละ {h} ชั่วโมง", "เรื่องที่ {k}"), ("แบบ", "ใบสมัครแบบ {i} ใช้เวลาตรวจ {h} ชั่วโมง", "เรื่องที่ {k}"), ("ช่อง", "ช่องบริการ {i} เปิดวันละ {h} ชั่วโมง", "เรื่องที่ {k}"), ("Thai digits", "ห้องประชุมหมายเลข {ti} จองได้ครั้งละ {h} ชั่วโมง", "หมวด {k}")):
    say = lambda i: form.format(i=i, h=hours(i), ti=str(i).translate(THAI)); f = doc([(head.format(i=i, k=240 - i), say(i) + FILL) for i in range(1, 121)])
    ask_ = lambda i: say(i).split(" จอง")[0].split(" ใช้เวลา")[0].split(" เปิด")[0]
    for style in (str, lambda s: s.translate(THAI)):
        hits = [i for i in range(1, 121) if rank(f, style(ask_(i)) + " กี่ชั่วโมง", say(i)) == 0]; t(f"{name}: the very passage comes first, whatever the digits", len(hits) == 120, (len(hits), [i for i in range(1, 121) if i not in hits][:10]))
    t(f"{name}: and is sent", all(found(f, ask_(i) + " กี่ชั่วโมง", say(i)) for i in (2, 17, 60, 119)))
ROOM = doc([(f"เรื่องที่ {i}", x + FILL) for i, x in enumerate(["ห้อง 170 จองได้ 2 ชั่วโมง", "ห้อง 1.7 จองได้ 3 ชั่วโมง", "ห้อง 2017 จองได้ 4 ชั่วโมง", "ห้อง 1/17 จองได้ 5 ชั่วโมง", "ห้อง 1,017 จองได้ 6 ชั่วโมง", "ห้อง B17 จองได้ 7 ชั่วโมง", "ห้อง 17 จองได้ 8 ชั่วโมง"] + [f"ห้อง {n} จองได้ 9 ชั่วโมง" for n in range(300, 400)])])
t("17 is not 170, 1.7, 2017, 1/17, 1,017 or B17", rank(ROOM, "ห้อง 17 จองได้กี่ชั่วโมง", "ห้อง 17 จองได้ 8") == 0); t("1/17 is found too", rank(ROOM, "ห้อง 1/17 จองได้กี่ชั่วโมง", "ห้อง 1/17 ") == 0); t("ห้องที่ 17, ห้องเบอร์ 17", all(rank(ROOM, q, "ห้อง 17 ") == 0 for q in ("ห้องที่ 17 จองได้กี่ชั่วโมง", "ห้องเบอร์ 17 จองได้กี่ชั่วโมง"))); t("the number alone", rank(ROOM, "17 จองได้กี่ชั่วโมง", "ห้อง 17 ") < 2)
# numbers that name nothing: the passage about the matter stays first, though others hold that number as a name
OTHER = [(f"ห้องประชุม {i}", f"ห้อง {i} อยู่ชั้น {i % 9 + 1} ติดต่อผู้ดูแลหมายเลข {i}" + FILL) for i in range(1, 100)]
RULES = [("การลา", "พนักงานลากิจได้ปีละ 6 วัน ลาติดกันเกิน 3 วันต้องแนบเอกสาร" + FILL), ("เบี้ยเลี้ยง", "เบี้ยเลี้ยงเดินทางวันละ 350 บาท ค่าที่พักไม่เกิน 1,200 บาท" + FILL), ("งบประมาณ", "งบประมาณปี 2570 เพิ่มขึ้นร้อยละ 5 จากปี 2569" + FILL), ("อายุผู้สมัคร", "ผู้สมัครต้องมีอายุ 18 ปีขึ้นไป" + FILL), ("เวลาทำการ", "เปิดทำการเวลา 08.30 น. ปิดเวลา 17.00 น. หยุดวันที่ 31 ธันวาคม" + FILL)]
f = doc(OTHER[:50] + RULES + OTHER[50:])
for q, want in {"ลากิจติดกัน 3 วันต้องแนบเอกสารไหม": "ลากิจ", "ลากิจ 4 วันได้ไหม": "ลากิจ", "เบี้ยเลี้ยงเดินทาง 5 วันได้เท่าไหร่": "เบี้ยเลี้ยง", "ไปต่างจังหวัด 2 คน เบี้ยเลี้ยงเท่าไหร่": "เบี้ยเลี้ยง", "งบประมาณปี 70 เพิ่มกี่เปอร์เซ็นต์": "งบประมาณ", "งบประมาณปี 2570 เพิ่มเท่าไหร่": "งบประมาณ", "อายุ 17 สมัครได้ไหม": "ผู้สมัคร", "ผู้สมัครอายุ 20 ปีได้ไหม": "ผู้สมัคร", "ค่าที่พัก 90 บาทเบิกได้ไหม": "ค่าที่พัก", "ปิดทำการ 5 โมงเย็นใช่ไหม": "ปิดเวลา", "วันที่ 31 ธันวาคมเปิดทำการไหม": "31 ธันวาคม", "การลามีกี่ข้อ": "ลากิจ"}.items(): t("a count, a year, an amount or a date is no name: " + q, rank(f, q, want) == 0, ask.answer([f, q])[:300])
t("a number with its name wins over the same number as an amount", rank(doc(OTHER + [("ค่าปรับ", "คืนช้าปรับครั้งละ 42 บาท" + FILL)]), "ห้อง 42 อยู่ชั้นไหน", "ห้อง 42 ") == 0)
for q in ("อายุ 16 เรียนได้ยัง", "ต่ำกว่า 5.5 ต้องใส่อะไร", "ปี 2570 เพิ่มไหม", "พ.ศ. 2569", "ราคา 90 ได้ไหม", "ไม่เกิน 20 ใช่ไหม", "3 วัน", "๓ วัน", "วันที่ 5 เปิดไหม", "12 ธ.ค.", "1,200 บาท", "ร้อยละ 5", "ห้องมี 4 เตียง", "แบบ 3 วัน"): t("names nothing: " + q, not paper.named_numbers(q), paper.named_numbers(q))
for q, n in {"ห้อง 17 คนละกี่บาท": "17", "ห้อง17ว่างไหม": "17", "แบบ ๓ ใช้ทำอะไร": "3", "งวดที่ 3 จ่ายเท่าไร": "3", "สัญญาเลขที่ 14/2569 หมดเมื่อไหร่": "14/2569", "ห้อง 2501 อยู่ชั้นไหน": "2501"}.items(): t("names a thing: " + q, [x[0] for x in paper.named_numbers(q)] == [n], paper.named_numbers(q))
# not there
say = lambda i: f"ห้องประชุมหมายเลข {i} จองได้ครั้งละ {hours(i)} ชั่วโมง"; LONG = doc([(f"หมวด {i}", say(i) + FILL) for i in range(1, 121)]); SMALL = doc([(f"หมวด {i}", say(i)) for i in range(1, 9)])
for f, n in ((LONG, 500), (SMALL, 99)):
    out = ask.answer([f, f"ห้องประชุมหมายเลข {n} จองได้กี่ชั่วโมง"]); t(f"no such number ({n}): said", f"CHECK: 'หมายเลข {n}' is not in the document" in out, out[:400])
    out = ask.answer([f, "ห้องประชุมหมายเลข 7 จองได้กี่ชั่วโมง"]); t("one that is there: nothing is said", "is not in the document" not in out, out[:300])
for q in ("ห้องประชุมจองได้ 99 ชั่วโมงไหม", "จองห้องประชุมปี 2599 ได้ไหม", "มีห้องประชุม 500 ห้องใช่ไหม"): t("a count or a year that is not there is no missing name: " + q, "the numbers it has there" not in ask.answer([LONG, q]), ask.answer([LONG, q])[:300])
# the number of an item that is no heading but stands in a sentence: never "there is no such item"
RULES = [("ระเบียบ", f"ข้อ {i} เรื่องลำดับ {i} ให้ถือปฏิบัติตามประกาศของสำนักงานในปีนั้น" + FILL) for i in range(1, 60)]
SAID = RULES[:30] + [("ผลการประชุม", "ที่ประชุมเห็นชอบมติย่อยข้อ ๒.๓ ให้เบิกค่าพาหนะได้คนละ 740 บาท" + FILL), ("บันทึก", "บันทึกท้ายข้อ 71 กำหนดให้ส่งรายงานทุกสองเดือน" + FILL)] + RULES[30:]
for f in (doc(SAID), doc([(h, b.replace(FILL, "")) for h, b in SAID])):
    for q, want in (("ข้อ2.3 ให้เบิกได้เท่าไหร่", "740 บาท"), ("ข้อ ๒.๓ ว่ายังไง", "740 บาท"), ("ข้อที่ 2.3 เรื่องอะไร", "740 บาท"), ("ข้อ 71 ว่าอย่างไร", "ทุกสองเดือน")):
        out = ask.answer([f, q]); t("in a sentence: " + q, want in out and "NO DATA" not in out and "CHECK: no heading or item is numbered" in out, out[:300])
    for q in ("ข้อ 2.4 ว่ายังไง", "ข้อ 74 ว่ายังไง", "ข้อ 7100 ว่ายังไง"): out = ask.answer([f, q]); t("nowhere: still said, " + q, out.split("\n")[1].startswith("NO DATA: there is no"), out[:300])
    out = ask.answer([f, "ข้อ 7 ว่าอย่างไร"]); t("an item of its own is still that item", "เรื่องลำดับ 7 " in out and "CHECK: no heading" not in out, out[:300])
f = doc([(f"หมวด {i} เรื่องที่ {i}", "ข้อความของหมวดนี้" + FILL) for i in range(1, 9)] + [("บทส่งท้าย", "เนื้อหาเดิมของหมวด 12 ยกไปไว้ในคู่มือฉบับสีฟ้า" + FILL)])
out = ask.answer([f, "หมวด 12 ว่าด้วยอะไร"]); t("a chapter that only a sentence names", "คู่มือฉบับสีฟ้า" in out and "NO DATA" not in out, out[:300])
out = ask.answer([f, "หมวด 13 ว่าด้วยอะไร"]); t("a chapter that nothing names", "NO DATA: there is no" in out, out[:300])
print("numbers", ok, "ok", bad, "bad"); sys.exit(bool(bad))
