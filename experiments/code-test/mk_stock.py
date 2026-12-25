"""สร้างไฟล์สต็อกสมมติ 150 รายการ: python mk_stock.py SEED OUT.csv (มีข้อมูลไม่เรียบร้อยแบบไฟล์จริงปนอยู่)"""
import csv, random, sys

seed, out = int(sys.argv[1]), sys.argv[2]
r = random.Random(seed)
kinds = {"เครื่องมือ": ["ค้อน", "ไขควง", "ประแจ", "คีม", "สว่าน"], "ไฟฟ้า": ["หลอดไฟ LED", "ปลั๊กราง", "สายไฟ", "เบรกเกอร์", "สวิตช์"],
         "ประปา": ["ท่อ PVC", "ข้อต่อ", "ก๊อกน้ำ", "วาล์ว", "เทปพันเกลียว"], "สี": ["สีน้ำ", "สีน้ำมัน", "แปรงทาสี", "ลูกกลิ้ง", "ทินเนอร์"]}
rows, i = [], 0
for cat, names in kinds.items():
    for n in names:
        for size in ["เล็ก", "กลาง", "ใหญ่", "จัมโบ้", "ประหยัด", "พิเศษ", "มาตรฐาน", "ชุดคู่"][: 8 if len(rows) < 80 else 7]:
            if len(rows) == 150:
                break
            i += 1
            point = r.randint(5, 40)
            cost = r.choice([r.randint(15, 900), r.randint(1000, 4800)]) + r.choice([0, 0.5, 0.25])
            rows.append([f"P{i:03}", f"{n} รุ่น{size}", cat, str(r.randint(0, point * 4)), str(point), f"{cost:,.2f}", f"{cost * 1.4:,.2f}", r.choice(["ช่างไทย", "รวมช่าง", "เมืองทอง"])])
deep = r.sample(range(35, 145), 9)  # แถวแปลกอยู่ลึก ดูแค่หัวไฟล์จะไม่เห็น
for k in deep[:3]:
    rows[k][3] = f"{r.randint(1, 4)} ชิ้น"
for k in deep[3:6]:
    rows[k][3] = "-"
for k in deep[6:]:
    rows[k][3] = ""
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["รายงานสต็อกร้านฮาร์ดแวร์ (ข้อมูลสมมติ)"] + [""] * 7)
    w.writerow(["รหัส", "ชื่อสินค้า", "หมวด", "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน", "ราคาขาย", "ผู้ขาย"])
    w.writerows(rows)
    w.writerow(["", "รวมทั้งหมด", "", f"{sum(int(x[3]) for x in rows if x[3].isdigit()):,}", "", "", "", ""])
