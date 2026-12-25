"""สร้างใบสั่งเติมสินค้าจากไฟล์สต็อก

วิธีใช้: python3 reorder.py [ไฟล์สต็อก] [ไฟล์ผลลัพธ์]
ถ้าไม่ระบุ จะอ่าน stock.csv และเขียน order.csv
"""
import csv
import re
import sys
from decimal import Decimal

COLUMNS = ("รหัส", "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน")
CODE = re.compile(r"[A-Za-z]+-?\d+")  # รหัสสินค้า เช่น P001
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def to_number(text):
    """'1,469.00' -> 1469.00, '3 ชิ้น' -> 3, '-' หรือช่องว่าง -> 0"""
    found = NUMBER.search(text.replace(",", ""))
    return Decimal(found.group()) if found else Decimal(0)


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "stock.csv"
    target = sys.argv[2] if len(sys.argv) > 2 else "order.csv"

    with open(source, encoding="utf-8-sig", newline="") as f:
        rows = [[cell.strip() for cell in row] for row in csv.reader(f)]

    # หาแถวหัวตารางจากชื่อคอลัมน์ จึงไม่ขึ้นกับจำนวนบรรทัดหัวรายงานหรือลำดับคอลัมน์
    start = next((i for i, r in enumerate(rows) if set(COLUMNS) <= set(r)), None)
    if start is None:
        sys.exit(f"ไม่พบหัวตารางที่มีคอลัมน์ {', '.join(COLUMNS)} ใน {source}")
    positions = [rows[start].index(name) for name in COLUMNS]

    orders = []
    for row in rows[start + 1:]:
        if not any(row):
            continue
        row += [""] * (len(rows[start]) - len(row))
        code, *cells = (row[p] for p in positions)
        if not CODE.fullmatch(code):
            print("ข้ามแถวที่ไม่ใช่สินค้า:", ",".join(row), file=sys.stderr)
            continue
        stock, point, cost = map(to_number, cells)
        quantity = 2 * point - stock
        if stock <= point and quantity > 0:
            orders.append((code, quantity, quantity * cost))

    orders.sort(key=lambda o: (-o[2], o[0]))

    # utf-8-sig เพื่อให้ Excel แสดงภาษาไทยถูกต้อง
    with open(target, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["รหัส", "จำนวนสั่ง", "เงิน"])
        for code, quantity, money in orders:
            writer.writerow([code, f"{quantity:f}", f"{money:.2f}"])

    total = sum(o[2] for o in orders)
    print(f"สั่ง {len(orders)} รายการ รวม {total:,.2f} บาท -> {target}")


if __name__ == "__main__":
    main()
