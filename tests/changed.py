"""Does an answer stay the same when the file is written another way? changed.py SKILL_FOLDER

Metamorphic testing (Chen and others, Hong Kong, 1998): 12 made-up tables, each changed in ways that may not change a total: rows in another order, another
separator, Thai digits, subtotals put in, .ods or the old .xls. No key is needed for it; here the right total is known as well.
Right every time, but for two ways to write a figure that can't be read for certain: there no total may be given at all."""
import collections, csv, datetime as dt, io, os, random, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), HERE]
sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
import ask, sheets
try:
    import openpyxl
except ImportError:
    openpyxl = None

BOX = tempfile.mkdtemp(); os.chdir(BOX)
GROUPS = ["ตรัง", "สตูล", "กระบี่", "พังงา"]
MONTHS = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()
HEADS = [["สินค้า", "สาขา", "จำนวน", "ยอดขาย", "วันที่"], ["เลขบิล", "จังหวัด", "จำนวนคืน", "ค่าห้อง", "วันที่เข้าพัก"], ["ชื่อพนักงาน", "แผนก", "ชั่วโมง", "ค่าจ้าง", "วันที่ทำงาน"], ["รายการ", "หมวด", "จำนวน", "ค่าใช้จ่าย", "วันที่จ่าย"]]
REFUSED = {"decimal comma 125,00", "space between thousands"}


def base(k):
    r, things = random.Random(k), ["ผ้าเบรก", "กรองน้ำมัน", "โซ่", "ยางนอก", "หัวเทียน", "สายพาน"]
    name = lambda i: [f"{things[i % 6]} รุ่น {chr(65 + i % 26)}{i}", f"INV{1000 + i}", f"สมชาย{i}"][[0, 1, 2, 0][k % 4]]
    return HEADS[k % 4], [[name(i), r.choice(GROUPS), r.randint(1, 60), r.randint(5, 400) * 25, dt.date(2026, r.randint(1, 12), r.randint(1, 28))] for i in range([40, 120, 300][k % 3])]


def text(H, R, sep=",", num=str, date=lambda d: f"{d.day}/{d.month}/{d.year + 543}", above=""):
    f = io.StringIO(); f.write(above)
    csv.writer(f, delimiter=sep).writerows([H] + [[num(c) if isinstance(c, int) else date(c) if isinstance(c, dt.date) else c for c in r] for r in R])
    return f.getvalue()


def ways(k):
    """(the way, the ending of the file, its content)"""
    H, R = base(k)
    mixed, o, total = R[:], [0, 4, 3, 1, 2], lambda name, some: [name, "", sum(x[2] for x in some), sum(x[3] for x in some), ""]
    random.Random(k).shuffle(mixed)
    yield "as it is", "csv", text(H, R)
    yield "rows in another order", "csv", text(H, mixed)
    yield "columns in another order", "csv", text([H[i] for i in o], [[x[i] for i in o] for x in R])
    yield "a column of notes", "csv", text(H + ["หมายเหตุ"], [x + ["ส่งแล้ว" if i % 3 else ""] for i, x in enumerate(R)])
    yield "a running number", "csv", text(["ลำดับ"] + H, [[i + 1] + x for i, x in enumerate(R)])
    yield "; between", "csv", text(H, R, ";")
    yield "tabs", "tsv", text(H, R, "\t")
    yield "TIS-620", "csv", text(H, R).encode("cp874")
    yield "UTF-16", "csv", text(H, R).encode("utf-16")
    yield "1,250", "csv", text(H, R, num=lambda x: f"{x:,}")
    yield "Thai digits", "csv", text(H, R, num=lambda x: f"{x:,}".translate(str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙")))
    yield "1,250.00", "csv", text(H, R, num=lambda x: f"{x:,}.00")
    yield "decimal comma 125,00", "csv", text(H, R, ";", num=lambda x: f"{x},00")
    yield "space between thousands", "csv", text(H, R, num=lambda x: f"{x:,}".replace(",", " "))
    yield "2026-01-05", "csv", text(H, R, date=str)
    yield "5 ม.ค. 69", "csv", text(H, R, date=lambda d: f"{d.day} {MONTHS[d.month - 1]} {str(d.year + 543)[2:]}")
    yield "a title above", "csv", text(H, R, above="รายงานประจำปี 2569\n\n")
    yield "an empty row in the middle", "csv", text(H, R[:len(R) // 2]) + "\n" + text(H, R[len(R) // 2:]).split("\n", 1)[1]
    yield "a total below", "csv", text(H, R + [total("รวม", R)])
    yield "subtotals called ตรัง รวม", "csv", text(H, [y for g in GROUPS for some in [[x for x in R if x[1] == g]] for y in some + [total(f"{g} รวม", some)]])
    yield "ยอดยกไป and ยอดยกมา", "csv", text(H, R[:20] + [total("ยอดยกไป", R[:20]), total("ยอดยกมา", R[:20])] + R[20:])
    plain = [H] + [[str(c) if isinstance(c, dt.date) else c for c in r] for r in R]
    yield ".ods", "ods", sheets.ods([("S", plain)])
    yield "the old .xls", "xls", sheets.xls([("S", plain)])
    yield "a web page called .xls", "xls", sheets.web(plain)
    if openpyxl:
        for how in ("Excel", "Excel, figures as text", "Excel, a title over merged cells", "Excel, groups in merged cells"):
            b = openpyxl.Workbook(); s = b.active; s.append(H)
            some = sorted(R, key=lambda x: x[1]) if "groups" in how else R
            for r in some: s.append([str(c) if "text" in how and isinstance(c, int) else c for c in r])
            if "title" in how: s.insert_rows(1); s.cell(1, 1, "รายงานประจำปี 2569"); s.merge_cells("A1:E1")
            if "groups" in how:
                at = 2
                for g in sorted(set(x[1] for x in some)):
                    n = sum(x[1] == g for x in some)
                    if n > 1: s.merge_cells(start_row=at, end_row=at + n - 1, start_column=2, end_column=2)
                    at += n
            f = io.BytesIO(); b.save(f); yield how, "xlsx", f.getvalue()


def asks(k):
    (H, R), g, m = base(k), GROUPS[k % 4], k % 12 + 1
    of = lambda p: [x[3] for x in R if p(x)]
    yield f"รวม{H[3]}ทั้งหมดเท่าไหร่ // ขอ={H[3]}", of(lambda x: 1)
    yield f"รวม{H[3]}ของ{g}เท่าไหร่ // ขอ={H[3]} เฉพาะ={g}", of(lambda x: x[1] == g)
    yield f"รวม{H[3]}เดือน {MONTHS[m - 1]} 2569 เท่าไหร่ // ขอ={H[3]} เฉพาะ={MONTHS[m - 1]} 2569", of(lambda x: x[4].month == m)
    yield f"รวม{H[3]}เฉพาะที่{H[2]}มากกว่า 30 // ขอ={H[3]} เฉพาะ={H[2]}>30", of(lambda x: x[2] > 30)
    yield f"รวม{H[3]}ของ{g}เท่าไหร่", of(lambda x: x[1] == g)


good, bad = collections.Counter(), []
for k in range(12):
    for n, (way, end, data) in enumerate(ways(k)):
        name = f"t{k}_{n}.{end}"
        with open(name, "wb") as f: f.write(data.encode("utf-8") if isinstance(data, str) else data)
        for q, some in asks(k):
            if some:
                out = ask.answer([name, q])
                got = [float(x.replace(",", "")) for l in out.split("\n") if not l.startswith("total row") for x in re.findall(r"total (-?[\d,]*\.?\d+)", l)]
                if (not got and "NOT CALCULATED" in out) if way in REFUSED else sum(some) in got: good[way] += 1
                else: bad.append((way, name, q, sum(some), got[:3], out[:300]))
for x in bad[:10]: print("BAD", *x)
print(f"changed {sum(good.values())} ok {len(bad)} bad, {len(good)} ways" + ("" if openpyxl else ", without Excel: openpyxl is not here"))
sys.exit(bool(bad))
