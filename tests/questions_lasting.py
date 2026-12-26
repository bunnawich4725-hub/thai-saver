"""Conditions on a field that counts days or months, next to periods of the calendar. SETS as in totals.py; the answers are worked out from the rows."""
HEAD = ["วันที่เช่า", "ผู้เช่า", "อุปกรณ์", "จำนวนวัน", "ค่าเช่า"]
ROWS = [dict(zip(HEAD, r)) for r in [("2026-11-02", "ร้านก้อง", "เต็นท์ใหญ่", 3, 900), ("2026-11-05", "คุณแจน", "เตาแก๊ส", 5, 600), ("2026-11-09", "ร้านก้อง", "เต็นท์เล็ก", 8, 1600),
                                     ("2026-12-01", "คุณโต", "โคมไฟ", 10, 500), ("2026-12-03", "คุณแจน", "เต็นท์ใหญ่", 5, 1500), ("2026-12-12", "คุณนก", "เก้าอี้ชุด", 2, 300)]]
rent = lambda r: r["ค่าเช่า"]
long = lambda f: lambda r: f(r["จำนวนวัน"])
SETS = [("days", HEAD, ROWS, [
    ("ค่าเช่ารวมของรายการที่เช่า 5 วันขึ้นไป", long(lambda d: d >= 5), rent), ("ค่าเช่ารวมที่เช่าไม่ถึง 5 วัน", long(lambda d: d < 5), rent), ("รวมค่าเช่าที่จำนวนวัน 8 วันขึ้นไป", long(lambda d: d >= 8), rent),
    ("ค่าเช่ารวมที่เช่า 3 ถึง 8 วัน", long(lambda d: 3 <= d <= 8), rent), ("ค่าเช่ารวมของเต็นท์ใหญ่ที่เช่าเกิน 3 วัน", lambda r: r["อุปกรณ์"] == "เต็นท์ใหญ่" and r["จำนวนวัน"] > 3, rent),
    ("ค่าเช่ารวมเดือน พ.ย. 69 ที่เช่าเกิน 4 วัน", lambda r: r["วันที่เช่า"][:7] == "2026-11" and r["จำนวนวัน"] > 4, rent), ("ค่าเช่ารวมวันที่ 5 พ.ย. 69", lambda r: r["วันที่เช่า"] == "2026-11-05", rent)])]
f = "วันที่เช่า,จำนวนวัน,ค่าเช่า\n2026-11-02,3,900\n2026-12-01,10,500\n2026-12-12,2,300\n"
rate = "สินค้า,ขายต่อเดือน,ราคา\nก,3,900\nข,10,500\nค,2,300\n"
CHECKS = [
    ("the last five days are a period", {"a.csv": f}, "a.csv ค่าเช่ารวม 5 วันที่ผ่านมา", (), lambda o: "จำนวนวัน >" not in o and "จำนวนวัน <" not in o),
    ("within the last 30 days starts 30 days ago", {"a.csv": f}, "a.csv ค่าเช่ารวมไม่เกิน 30 วันที่ผ่านมา", (), lambda o: "until" not in o),
    ("a rate per month counts no months", {"a.csv": rate}, "a.csv ราคารวม 3 เดือนขึ้นไป", (), lambda o: "ขายต่อเดือน >=" not in o),
]
