"""Conditions on a field that counts days or months, next to periods of the calendar. SETS as in totals.py; the answers are worked out from the rows."""
HEAD = ["วันที่เช่า", "ผู้เช่า", "อุปกรณ์", "จำนวนวัน", "ค่าเช่า"]
ROWS = [dict(zip(HEAD, r)) for r in [("2026-11-02", "ร้านก้อง", "เต็นท์ใหญ่", 3, 900), ("2026-11-05", "คุณแจน", "เตาแก๊ส", 5, 600), ("2026-11-09", "ร้านก้อง", "เต็นท์เล็ก", 8, 1600),
                                     ("2026-12-01", "คุณโต", "โคมไฟ", 10, 500), ("2026-12-03", "คุณแจน", "เต็นท์ใหญ่", 5, 1500), ("2026-12-12", "คุณนก", "เก้าอี้ชุด", 2, 300)]]
rent = lambda r: r["ค่าเช่า"]
long = lambda f: lambda r: f(r["จำนวนวัน"])
GARAGES = [dict(zip(["ชื่ออู่", "จังหวัด", "ช่องซ่อม", "รถให้ยืม"], r)) for r in [("อู่ลุงจำลอง", "ระยอง", 5, "มี"), ("คาร์แคร์ตัวอย่าง", "ระยอง", 6, "ไม่มี"), ("ศูนย์สีสมมติ", "ระยอง", 8, "มี"), ("อู่ทะเลสาบ", "สงขลา", 11, "มี"), ("ช่างแดงสมมติ", "อุดรธานี", 7, "ไม่มี")]]
bays = lambda r: r["ช่องซ่อม"]
SETS = [("days", HEAD, ROWS, [
    ("ค่าเช่ารวมของรายการที่เช่า 5 วันขึ้นไป", long(lambda d: d >= 5), rent), ("ค่าเช่ารวมที่เช่าไม่ถึง 5 วัน", long(lambda d: d < 5), rent), ("รวมค่าเช่าที่จำนวนวัน 8 วันขึ้นไป", long(lambda d: d >= 8), rent),
    ("ค่าเช่ารวมที่เช่า 3 ถึง 8 วัน", long(lambda d: 3 <= d <= 8), rent), ("ค่าเช่ารวมของเต็นท์ใหญ่ที่เช่าเกิน 3 วัน", lambda r: r["อุปกรณ์"] == "เต็นท์ใหญ่" and r["จำนวนวัน"] > 3, rent),
    ("ค่าเช่ารวมเดือน พ.ย. 69 ที่เช่าเกิน 4 วัน", lambda r: r["วันที่เช่า"][:7] == "2026-11" and r["จำนวนวัน"] > 4, rent), ("ค่าเช่ารวมวันที่ 5 พ.ย. 69", lambda r: r["วันที่เช่า"] == "2026-11-05", rent)]),
    ("noun", ["ชื่ออู่", "จังหวัด", "ช่องซ่อม", "รถให้ยืม"], GARAGES, [
    ("จำนวนช่องซ่อมรวมของอู่ในระยอง", lambda r: r["จังหวัด"] == "ระยอง", bays), ("ช่องซ่อมรวมของทุกอู่", lambda r: True, bays), ("ช่องซ่อมรวมของอู่ลุงจำลอง", lambda r: r["ชื่ออู่"] == "อู่ลุงจำลอง", bays),
    ("ช่องซ่อมรวมของอู่ที่มีรถให้ยืม", lambda r: r["รถให้ยืม"] == "มี", bays), ("ช่องซ่อมรวมของอู่ที่ไม่มีรถให้ยืม", lambda r: r["รถให้ยืม"] == "ไม่มี", bays), ("ช่องซ่อมรวมของอู่ในระยองที่มีรถให้ยืม", lambda r: r["จังหวัด"] == "ระยอง" and r["รถให้ยืม"] == "มี", bays)])]
f = "วันที่เช่า,จำนวนวัน,ค่าเช่า\n2026-11-02,3,900\n2026-12-01,10,500\n2026-12-12,2,300\n"
rate = "สินค้า,ขายต่อเดือน,ราคา\nก,3,900\nข,10,500\nค,2,300\n"
PLAN = "ลำดับ,โครงการ,กอง,งบประมาณ,ใช้จริง\n" + "\n".join(f"{i},งาน{n},{g},{b},{u}" for i, (n, g, b, u) in enumerate([("ถนน", "กองช่าง", 500, 650), ("สวน", "กองช่าง", 300, 280), ("เสียงตามสาย", "สำนักปลัด", 200, 210)] + [(f"ย่อย{k}", "กองคลัง", 100 + k, 90 + k) for k in range(250)], 1)) + "\n"
CHECKS = [
    ("above the budget: one column less the other", {"p.csv": PLAN}, "p.csv โครงการไหนเกินงบมากที่สุด", (), lambda o: "ใช้จริง - งบประมาณ above 0: 2 of 253 rows" in o and "most first: งานถนน 150" in o and "NOT APPLIED" not in o),
    ("a running number is no figure", {"p.csv": PLAN}, "p.csv โครงการไหนใช้จริงน้อยที่สุด", (), lambda o: "ลำดับ: count" not in o and "low to high: งานย่อย0 90" in o),
    ("every department leaves no row out", {"p.csv": PLAN}, "p.csv ใช้จริงรวมทุกกองเท่าไร", (), lambda o: "253|54,765" in o),
    ("every department, when only some names hold the word", {"s.csv": "ครุภัณฑ์,จำนวน\n" + "\n".join(f"{k} {g},{n}" for k in ("เครื่องพิมพ์", "พัดลม") for g, n in (("กองคลัง", 1), ("กองช่าง", 13), ("สำนักปลัด", 8))) + "\n" + "".join(f"ของ{i} กองคลัง,{i}\n" for i in range(400))}, "s.csv เครื่องพิมพ์รวมทุกกองมีกี่เครื่อง", (), lambda o: "total 22" in o),
    ("how many places in one province", {"a.csv": "ชื่ออู่,จังหวัด,ช่องซ่อม\nอู่ก้อง,ระยอง,5\nศูนย์สี,ระยอง,8\nอู่ทะเล,สงขลา,11\n" + "".join(f"อู่ที่{i},ตราด,{i}\n" for i in range(400))}, "a.csv อู่ในระยองมีกี่แห่ง", (), lambda o: "NOT CALCULATED" not in o and "all 2 rows" in o or "2 rows" in o),
    ("the last five days are a period", {"a.csv": f}, "a.csv ค่าเช่ารวม 5 วันที่ผ่านมา", (), lambda o: "จำนวนวัน >" not in o and "จำนวนวัน <" not in o),
    ("within the last 30 days starts 30 days ago", {"a.csv": f}, "a.csv ค่าเช่ารวมไม่เกิน 30 วันที่ผ่านมา", (), lambda o: "until" not in o),
    ("a rate per month counts no months", {"a.csv": rate}, "a.csv ราคารวม 3 เดือนขึ้นไป", (), lambda o: "ขายต่อเดือน >=" not in o),
]
