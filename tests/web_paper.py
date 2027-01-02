#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A Word or PDF file on the web page: the three passages closest to a question, never called the answer. web_paper.py SKILL_FOLDER

The contract is made up, and the questions are in the words of someone who has not read it. Written before the code that it looks at; no rule was made for a question here."""
import json, os, re, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(ROOT, "web"), os.path.join(SKILL, "scripts")]
os.environ["ASK_TODAY"] = "2027-01-02"
import bridge, papers
CLAUSES = [
    "ผู้ให้เช่าตกลงให้เช่าอาคารพาณิชย์สองชั้นเลขที่ 88/5 พร้อมที่ดินด้านหน้า เพื่อใช้เปิดร้านขายอาหารเท่านั้น",
    "สัญญานี้มีกำหนดสามปี นับแต่วันที่ 1 มีนาคม 2569 ถึงวันที่ 28 กุมภาพันธ์ 2572",
    "ผู้เช่าตกลงชำระค่าเช่าเดือนละ 18,000 บาท ภายในวันที่ 5 ของทุกเดือน โดยโอนเข้าบัญชีของผู้ให้เช่า",
    "ในวันทำสัญญาผู้เช่าได้วางเงินประกันไว้ 54,000 บาท ผู้ให้เช่าจะคืนให้ภายใน 45 วันหลังส่งมอบอาคารคืน เมื่อหักค่าเสียหายแล้ว",
    "ถ้าผู้เช่าชำระค่าเช่าล่าช้า ต้องเสียค่าปรับวันละ 200 บาท จนกว่าจะชำระครบ",
    "ผู้เช่าเป็นผู้จ่ายค่าน้ำประปาและค่าไฟฟ้าตามมิเตอร์ ส่วนผู้ให้เช่าเป็นผู้จ่ายภาษีที่ดินและสิ่งปลูกสร้าง",
    "ผู้เช่าจะนำอาคารไปให้ผู้อื่นเช่าช่วงไม่ได้ เว้นแต่ได้รับความยินยอมเป็นหนังสือจากผู้ให้เช่าก่อน",
    "ผู้เช่าจะต่อเติมหรือเจาะผนังไม่ได้ ถ้ามิได้รับอนุญาตเป็นลายลักษณ์อักษร สิ่งที่ต่อเติมแล้วให้ตกเป็นของผู้ให้เช่า",
    "การซ่อมแซมเล็กน้อยไม่เกินครั้งละ 1,500 บาท เป็นหน้าที่ของผู้เช่า ส่วนหลังคาและโครงสร้างเป็นหน้าที่ของผู้ให้เช่า",
    "ห้ามเลี้ยงสัตว์ทุกชนิดในอาคาร ยกเว้นปลาสวยงามในตู้ที่มีขนาดไม่เกินหนึ่งเมตร",
    "ผู้เช่าต้องทำประกันอัคคีภัยวงเงินไม่น้อยกว่า 2,000,000 บาท และส่งสำเนากรมธรรม์ให้ผู้ให้เช่าทุกปี",
    "ห้ามทำเสียงดังเกินควรระหว่างเวลา 22.00 น. ถึง 06.00 น.",
    "ผู้ให้เช่ามีสิทธิเข้าตรวจอาคารได้ โดยต้องบอกผู้เช่าล่วงหน้าไม่น้อยกว่า 24 ชั่วโมง",
    "ผู้เช่าจอดรถได้สองคันบริเวณด้านหน้าอาคาร ห้ามจอดขวางทางเข้าออกของเพื่อนบ้าน",
    "ผู้เช่าติดป้ายชื่อร้านได้ขนาดไม่เกิน 3 ตารางเมตร และเป็นผู้เสียภาษีป้ายเอง",
    "ผู้เช่าต้องนำขยะไปทิ้งที่จุดรวมของเทศบาลทุกวัน และล้างบ่อดักไขมันอย่างน้อยเดือนละครั้ง",
    "หากผู้เช่าประสงค์จะต่ออายุสัญญา ให้แจ้งเป็นหนังสือก่อนครบกำหนดไม่น้อยกว่า 90 วัน และค่าเช่าใหม่จะเพิ่มไม่เกินร้อยละ 10",
    "ฝ่ายใดประสงค์จะบอกเลิกสัญญาก่อนครบกำหนด ต้องแจ้งเป็นหนังสือให้อีกฝ่ายทราบล่วงหน้าไม่น้อยกว่า 60 วัน",
    "ถ้าผู้เช่าค้างชำระค่าเช่าสองเดือนติดต่อกัน ผู้ให้เช่ามีสิทธิบอกเลิกสัญญาได้ทันทีและริบเงินประกัน",
    "เมื่อสัญญาสิ้นสุด ผู้เช่าต้องขนย้ายทรัพย์สินออกและคืนกุญแจภายใน 7 วัน",
    "หากเกิดน้ำท่วม ไฟไหม้ หรือเหตุสุดวิสัยจนใช้อาคารไม่ได้ ให้งดเก็บค่าเช่าตลอดเวลาที่ใช้ไม่ได้",
    "นายสมมติ ใจงาม ลงนามเป็นผู้ค้ำประกัน และรับผิดร่วมกับผู้เช่าในวงเงินไม่เกิน 100,000 บาท",
    "หนังสือบอกกล่าวให้ส่งทางไปรษณีย์ลงทะเบียนตามที่อยู่ในสัญญา และถือว่าได้รับแล้วเมื่อพ้นห้าวัน",
    "ข้อพิพาทจากสัญญานี้ให้ฟ้องต่อศาลจังหวัดตรัง"]
ASKS = [("ยกเลิกสัญญาต้องแจ้งกี่วัน", 18), ("ค่าเช่าเดือนละเท่าไหร่", 3), ("จ่ายช้าโดนปรับเท่าไหร่", 5), ("ได้เงินประกันคืนเมื่อไหร่", 4), ("สัญญาหมดวันไหน", 2), ("เลี้ยงแมวได้ไหม", 10),
        ("เจาะผนังแขวนทีวีได้ไหม", 8), ("หลังคารั่วใครซ่อม", 9), ("ให้เพื่อนเช่าต่อได้ไหม", 7), ("ค่าน้ำค่าไฟใครจ่าย", 6), ("ภาษีที่ดินใครจ่าย", 6), ("จอดรถได้กี่คัน", 14), ("เปิดเพลงดังตอนดึกได้ไหม", 12),
        ("เจ้าของเข้ามาดูตึกได้ตอนไหน", 13), ("ป้ายร้านใหญ่ได้แค่ไหน", 15), ("ต่อสัญญาต้องบอกล่วงหน้ากี่วัน", 17), ("ต่อสัญญาแล้วค่าเช่าขึ้นเท่าไหร่", 17), ("ค้างค่าเช่ากี่เดือนถึงโดนไล่ออก", 19), ("น้ำท่วมต้องจ่ายค่าเช่าไหม", 21),
        ("ใครค้ำประกัน", 22), ("ต้องขนของออกภายในกี่วัน", 20), ("ทำประกันไฟไหม้วงเงินเท่าไร", 11), ("ขยะทิ้งที่ไหน", 16), ("ฟ้องร้องกันที่ศาลไหน", 24), ("ส่งหนังสือแจ้งทางไหน", 23), ("ใช้ตึกทำอะไรได้บ้าง", 1), ("บ่อดักไขมันล้างบ่อยแค่ไหน", 16),
        ("คืนกุญแจภายในกี่วัน", 20), ("ค้ำประกันรับผิดไม่เกินเท่าไหร่", 22), ("ข้อ 12 ว่าอย่างไร", 12)]
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
bad = good = 0


def call(what, *given):
    return json.loads(bridge.call(what, json.dumps(given, ensure_ascii=False)))


def t(name, ok, seen=""):
    global bad, good
    good, bad = good + bool(ok), bad + (not ok)
    if not ok:
        print("FAILED", name, "|", str(seen)[:500])


def docx(path, paras):
    p = lambda x: f"<w:p><w:r><w:t>{x}</w:t></w:r></w:p>"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/></Types>')
        z.writestr("word/document.xml", f"<w:document {W}><w:body>{''.join(map(p, paras))}</w:body></w:document>")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = tempfile.mkdtemp(); f = os.path.join(d, "สัญญาเช่า.docx")
    docx(f, ["สัญญาเช่าอาคาร"] + [f"ข้อ {i} {x}" for i, x in enumerate(CLAUSES, 1)])
    a = call("open", f)
    t("it opens as a document", a.get("ok", {}).get("paper"), a)
    first, missed = 0, []
    for q, n in ASKS:
        r = call("places", q).get("ok", {"found": []})
        on = [x["clause"] for x in r["found"]]
        t("at most three, each with its place and its own words", 0 < len(on) <= 3 and all(x["place"] and re.sub(r"\s", "", x["words"].strip("…")) in re.sub(r"\s", "", f"ข้อ {x['clause'][4:]} {CLAUSES[int(x['clause'][4:]) - 1]}") for x in r["found"]), (q, r))
        first += on[:1] == [f"ข้อ {n}"]
        missed += [] if f"ข้อ {n}" in on else [(q, n, on)]
    print(f"{len(ASKS)} questions: the clause is the first in {first}, among the three in {len(ASKS) - len(missed)}", missed)
    t("the clause is among the three in 9 of 10", len(missed) <= len(ASKS) // 10, missed)
    for q in ("ค่าเดินทางไปราชการ", "โบนัสประจำปี", "วันลาพักร้อน", "เบี้ยขยัน", "ค่าตอบแทนกรรมการ", "เงินปันผล", "เงินเดือนพนักงาน", "ดอกเบี้ยเงินกู้"):
        r = call("places", q)["ok"]
        t("a word that the document does not have is told", not r["found"] or any("คำว่า" in n for n in r["notes"]), (q, r))
    r = call("places", "ข้อ 40 ว่าอย่างไร")["ok"]
    t("a clause that is not there is told, and no other is given for it", not r["found"] and r["notes"] and "ข้อ 40" in r["notes"][0], r)
    r = call("places", "zzqx wwkk")["ok"]
    t("nothing like it: none is given", not r["found"] and r["notes"], r)
    r = call("places", "สระว่ายน้ำเปิดกี่โมง")["ok"]
    t("a word that the document does not have is told", any("สระว่ายน้ำ" in x for x in r["notes"]), r)
    r = call("places", "รวมเงินทั้งหมดที่ต้องจ่าย")["ok"]
    t("a sum over a document is not worked out, and that is told", any("ไม่ได้" in x and "รวม" in x for x in r["notes"]), r)
    r = call("places", "เลี้ยงแมวได้ไหม")["ok"]
    page = call("around", next(x["id"] for x in r["found"] if x["clause"] == "ข้อ 10"))["ok"]
    t("around a passage: all of it is there, lit, among its neighbours", sum(x["on"] for x in page["parts"]) == 1 and CLAUSES[9] in next(x["text"] for x in page["parts"] if x["on"]) and len(page["parts"]) > 2, page)
    # a long clause is cut for the card, and an exception that was cut off is told
    docx(f, ["ข้อ 1 " + "ผู้เช่าเลี้ยงสัตว์ในอาคารไม่ได้ " + "และต้องดูแลความสะอาดของพื้นที่ส่วนกลางอยู่เสมอ " * 12 + "เว้นแต่ได้รับอนุญาตเป็นหนังสือ"] + [f"ข้อ {i} {x}" for i, x in enumerate(CLAUSES[1:9], 2)])
    call("open", f); r = call("places", "เลี้ยงสัตว์ได้ไหม")["ok"]["found"][0]
    t("a cut passage says so, and tells of an exception left out", r["cut"] and r["words"].endswith("…") and r["but"], r)
    # headings: what is offered must be found, and a number alone goes with its name
    import build, papers
    b = [(1, "คู่มือ", ""), (1, "บทที่ 1", ""), (1, "ภาพรวม", "นิยามของเรื่องนี้"), (1, "บทที่ 2", ""), (1, "วิศวกรรมข้อมูล", "การเตรียมข้อมูล"), (1, "ตัวอย่าง", "ตัวอย่างข้อมูล"), (1, "บทความท้ายเล่ม", "เรื่องอื่น")]
    doc = build.Paper("x", [build.Part((h,), x, None, 0, 0, "") for _, h, x in b if x], [(k, h, 0) for k, h, _ in b], [], 0)
    papers.DOC.update(paper=doc, spans=papers.spans(doc))
    t("a chapter goes with its name", "บทที่ 1 ภาพรวม" in papers.DOC["spans"] and "บทที่ 2 วิศวกรรมข้อมูล" in papers.DOC["spans"] and "บทความท้ายเล่ม" in papers.DOC["spans"], list(papers.DOC["spans"]))
    for h in papers.DOC["spans"]:
        r = papers.places(h); t(f"the heading {h} finds its part", r["found"] and r["named"] == h and not r["notes"], r)
    for q, word in (("บทที่ 1", "นิยาม"), ("บทที่ ๒ มีอะไร", "การเตรียม")):
        r = papers.places(q); t(q, r["found"] and word in r["found"][0]["words"], r)
    r = papers.places("บทที่ 9"); t("a chapter that is not there is told", not r["found"] and "ไม่พบ" in r["notes"][0], r)
    for name, pages in (("bylaw-chrome.pdf", 1), ("handbook-chrome.pdf", 1)):
        a = call("open", os.path.join(ROOT, "tests", "docs", "files", name))
        t(name + " opens with its pages", a.get("ok", {}).get("paper", {}).get("pages", 0) >= pages, a)
        r = call("places", "ค่าปรับเท่าไร")["ok"]
        t(name + " says the page of each", r["found"] and all(re.search(r"หน้า \d", x["place"]) for x in r["found"]), r)
    t("no line for the AI is left in English", not [w for w in a["ok"]["paper"]["warn"] if re.search("Tell the user|WARNING|CHECK", w)], a)
    t("a question on a table is refused while a document is open", "no" in call("rows", "used"))
    for name, raw, word in (("x.pdf", b"", "ว่าง"), ("x.pdf", b"PK\3\4zzzz", "เสียหาย"), ("x.docx", b"%PDF-1.4 zz", "PDF"), ("x.docx", b"zzzz", "เสียหาย"), ("x.docx", b"\xd0\xcf\x11\xe0" + "EncryptedPackage".encode("utf-16-le"), "รหัสผ่าน")):
        g = os.path.join(d, name); open(g, "wb").write(raw); a = call("open", g)
        t(f"{name} {raw[:6]} is refused in Thai", word in a.get("no", ""), a)
    print(f"{good} right, {bad} wrong"); sys.exit(bad > 0)
