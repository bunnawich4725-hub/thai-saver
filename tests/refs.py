"""Is a number behind หน้า, ข้อ, ตาราง, บท, หมวด a place in the document, or a figure that has to be checked? refs.py SKILL_FOLDER [--aside]
Wrong figures behind longer words (ล่วงหน้า 60 วัน) must raise a doubt; real references must raise none. Every third case is held aside: only counted."""
import os, random, sys
sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); import proof
aside, bad, count = "--aside" in sys.argv, [], {}
THAI = str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")


def doubted(source, answer, question):
    lines = ["FILE x.docx", "The parts closest to the question.", "", f"[ข้อ 4] {source}"]
    return bool(proof.doubts(answer, [source], lines, question)[0]), proof.shown(f'{answer}\nQUOTE: {source}', lines, question).startswith("ยังไม่แน่ใจ")


def case(k, group, source, answer, question, want):
    if (k % 3 == 2) != aside and k >= 0 or k < 0 and aside: return
    a, b = doubted(source, answer, question); ok = a == b == want
    n = count.setdefault(group, [0, 0]); n[0] += ok; n[1] += 1
    if not ok: bad.append(f"{group}: {answer}")


# the table of the report the user sent, and the 24 of the review
for w in ("ล่วงหน้า", "ก่อนหน้า"):
    s = f"บริษัทต้องแจ้ง{w} 30 วัน"
    for a in (" 60 วัน", "60 วัน", " ๖๐ วัน", " 60-90 วัน"): case(-1, "report", s, f"บริษัทต้องแจ้ง{w}{a}", "ต้องแจ้งก่อนกี่วัน", True)
    case(-1, "report", s, s, "ต้องแจ้งก่อนกี่วัน", False)
s = "บริษัทต้องแจ้งล่วงหน้า 30 วัน"
for a in ("แจ้งล่วงหน้า 30 วัน (หน้า 60)", "แจ้งล่วงหน้า 30 วัน (หน้า 12)", "ตามข้อ 4 ต้องแจ้งล่วงหน้า 30 วัน", "ดูหน้า 12-13 แจ้งล่วงหน้า 30 วัน", "ในหน้า 12 แจ้งล่วงหน้า 30 วัน"): case(-1, "report", s, a, "ต้องแจ้งก่อนกี่วัน", False)
case(-1, "report", "พนักงานขายหน้าร้าน 3 คน พนักงานข้างหน้า 5 คน", "พนักงานข้างหน้า 8 คน", "พนักงานข้างหน้ากี่คน", True)
case(-1, "report", "หัวข้อย่อย 3 ชุด ค่าปรับหัวข้อ 200 บาท", "ค่าปรับหัวข้อ 500 บาท", "ค่าปรับหัวข้อกี่บาท", True)
case(-1, "report", "ห้องกว้าง 40 ตารางเมตร เช่าได้ 30 วัน", "เช่าได้ 45 วัน ห้องกว้าง 40 ตารางเมตร", "เช่าได้กี่วัน", True)

# figures behind words that end in หน้า, ข้อ, ตาราง, บท, หมวด, ส่วนที่
FIGURES = [("ต้องจองล่วงหน้า", "วัน"), ("ชำระก่อนหน้า", "ชั่วโมง"), ("มีเก้าอี้ด้านหน้า", "ตัว"), ("ที่จอดข้างหน้า", "คัน"), ("จ่ายต่อหน้า", "บาท"), ("ค่าถ่ายเอกสารต่อหน้า", "บาท"), ("เดือนหน้า", "ครั้ง"), ("ปีหน้า", "บาท"), ("สัปดาห์หน้าหยุด อาทิตย์หน้า", "วัน"), ("ยางล้อหน้า", "เส้น"), ("เบาะหน้า", "ที่นั่ง"), ("ห้องหัวหน้า", "ห้อง"), ("ค่าทำใบหน้า", "บาท"),
           ("งวดหน้า", "บาท"), ("รอบหน้ารับ คราวหน้า", "คน"), ("คะแนนทุกข้อ", "คะแนน"), ("ปรับรายข้อ", "บาท"), ("ผิดหลายข้อ", "ครั้ง"), ("ข้อสอบแต่ละข้อ", "นาที"), ("ค่าหัวข้อ", "บาท"), ("งานตามตาราง", "ชั่วโมง"), ("พักนอกตาราง", "นาที"), ("เรียนจบบท", "ชั่วโมง"), ("ค่าเขียนบท", "บาท"), ("ท่องทุกบท", "รอบ"), ("งบทุกหมวด", "บาท"),
           ("ของแต่ละหมวด", "ชิ้น"), ("เงินส่วนที่", "บาท"), ("ลดได้หลายหมวด", "บาท"), ("ค่าปรับผิดนัดหน้า", "บาท"), ("หน้า", "บาท"), ("ข้อ", "คะแนน"), ("ตาราง", "นาที"), ("ดูแลด้านบนหน้า", "คน"), ("ข้อมูลทุกหน้า", "บรรทัด")]
k = 0
for i, (w, u) in enumerate(FIGURES):
    a, b = 20 + i, 71 + i
    for form in (f" {b} {u}", f"{b} {u}", f" {str(b).translate(THAI)} {u}", f" {b}{u}", f" {b}-{b + 5} {u}", f" {b},000 {u}" if u == "บาท" else f" {b} {u} ครับ"):
        k += 1; case(k, "wrong figure", f"ระเบียบกำหนดว่า {w} {a} {u}", f"{w}{form}", f"{w}กี่{u}", True)
    k += 1; case(k, "right figure", f"ระเบียบกำหนดว่า {w} {a} {u}", f"{w} {a} {u}", f"{w}กี่{u}", False)
# places
s = "พนักงานลาพักได้ปีละ 6 วัน"; right = "ลาพักได้ปีละ 6 วัน"
for i, w in enumerate(("หน้า", "ข้อ", "ตาราง", "ตารางที่", "บท", "บทที่", "หมวด", "ส่วนที่", "หัวข้อ")):
    n = 12 + i
    for form in (f"ตาม{w} {n} {right}", f"ใน{w} {n} {right}", f"{right} ({w} {n})", f"{right} ดู{w} {n}", f"{w} {n} {right}", f"{right} อ้างอิง{w} {n}", f"{right} ตามที่ระบุไว้ใน{w} {str(n).translate(THAI)}", f"{right} อยู่ที่{w} {n}-{n + 1}", f"{w} {n} วันลาพักร้อน {right}", f"{right} จาก{w} {n}", f"{right} ({w}{n})", f"{right} ตามระเบียบ{w} {n}.2", f"{right} ดูข้อ 4 และ{w} {n}", f"{right} ตามสัญญา{w} {n}", f"{right} หมวด 3 {w} {n}", f"{right} และอยู่บน{w} {n}", f"{right} รายละเอียด{w} {n}", f"{right} ท้าย{w} {n}."):
        k += 1; case(k, "place", s, form, "ลาพักได้กี่วัน", False)
# in a question: which part of the document is asked for, or none
import tempfile, zipfile, ask, paper
para = lambda t: f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>"
with tempfile.TemporaryDirectory() as d:
    with zipfile.ZipFile(os.path.join(d, "a.docx"), "w") as z:
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + "".join(para(f"ข้อ {i} เรื่องที่ {i}") + para(f"รายละเอียดเรื่องที่ {i} ต้องเก็บเอกสารไว้ {i + 3} ปี") for i in range(1, 31)) + "</w:body></w:document>")
    doc = ask.load(os.path.join(d, "a.docx"))[0][1]
    paged = ask.load(os.path.join(d, "a.docx"))[0][1]; paged.count = 9
    for i, p in enumerate(paged.parts): p.first = p.last = 1 + i * 9 // len(paged.parts)
    for q, named in [(f"{a}ข้อ {n}{b}", f"ข้อ {n}") for n in (5, 12) for a, b in (("", " ว่าอย่างไร"), ("สรุป", ""), ("ขอ", " หน่อย"), ("ใน", " เก็บเอกสารกี่ปี"), ("อธิบาย", ""), ("ตาม", " ต้องทำอะไร"), ("", " วันที่เริ่มนับคือวันไหน"), ("ช่วยแปล", ""))] + [(q, "") for q in ("ผิดหลายข้อ 5 ครั้งโดนอะไร", "แก้หัวข้อ 3 ครั้งได้ไหม", "จ่ายค่าหัวข้อ 5 บาทได้ไหม", "ตอบผิดทุกข้อ 5 คะแนนหายไหม", "ทำบางข้อ 7 นาทีทันไหม", "ข้อสอบรายข้อ 9 นาทีพอไหม")]:
        k += 1
        if (k % 3 == 2) == aside:
            hit, said = paper.asked_place(doc, q); ok = bool(hit) == bool(named) and (not named or [p.clause for p in hit][:1] == [named]) and bool(named or not said)
            n = count.setdefault("asked", [0, 0]); n[0] += ok; n[1] += 1; bad += [] if ok else [f"asked: {q} {said}"]
    for q, named in [("จองล่วงหน้า 5 วันได้ไหม", ""), ("จองล่วงหน้า 60 วันได้ไหม", ""), ("แจ้งก่อนหน้า 3 วันพอไหม", ""), ("เดือนหน้า 5 วันแรกหยุดไหม", ""), ("ค่าถ่ายต่อหน้า 5 บาทใช่ไหม", ""), ("ล้อหน้า 2 เส้นราคาเท่าไร", ""), ("หน้า 5 มีอะไร", "x"), ("สรุปหน้า 2-3", "x"), ("ในหน้า 7 พูดเรื่องอะไร", "x"), ("หน้าที่ 4 ว่าอะไร", "x"), ("page 6", "x"), ("หน้า 60 มีอะไร", "none")]:
        k += 1
        if (k % 3 == 2) == aside:
            hit, said = paper.asked_place(paged, q); ok = not said if not named else bool(said) and (hit is None) == (named == "none")
            n = count.setdefault("asked", [0, 0]); n[0] += ok; n[1] += 1; bad += [] if ok else [f"asked: {q} {said}"]
for b in [] if aside else bad: print("BAD", b)
print("held aside" if aside else "refs", " ".join(f"{g}: {a}/{b}" for g, (a, b) in count.items()), "|", sum(a for a, _ in count.values()), "ok", len(bad), "bad"); sys.exit(bool(bad))
