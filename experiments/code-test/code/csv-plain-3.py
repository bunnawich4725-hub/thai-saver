"""หาสินค้าที่ต้องสั่งเติมจากไฟล์สต็อก แล้วเขียนใบสั่งซื้อ

วิธีใช้: python3 reorder.py [ไฟล์สต็อก] [ไฟล์ผลลัพธ์]
ค่าเริ่มต้น: stock.csv order.csv
"""
import csv
import re
import sys
from decimal import Decimal

COLUMNS = ("รหัส", "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน")
NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
CODE = re.compile(r"[A-Za-z0-9._/-]*\d[A-Za-z0-9._/-]*")  # เช่น P001


def number(text):
    """'1,234.50' -> 1234.50, '3 ชิ้น' -> 3, ไม่มีตัวเลข ('-', ว่าง) -> 0"""
    m = NUMBER.search(text)
    return Decimal(m.group().replace(",", "")) if m else Decimal(0)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "stock.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else "order.csv"

    with open(src, encoding="utf-8-sig", newline="") as f:
        rows = [[c.strip() for c in row] for row in csv.reader(f)]

    # หาแถวหัวตารางจากชื่อคอลัมน์ ไม่ยึดเลขบรรทัดหรือลำดับคอลัมน์
    head = next((i for i, r in enumerate(rows) if set(COLUMNS) <= set(r)), None)
    if head is None:
        sys.exit(f"ไม่พบหัวตารางที่มีคอลัมน์ {', '.join(COLUMNS)} ใน {src}")
    where = [rows[head].index(name) for name in COLUMNS]

    orders, products = [], 0
    for row in rows[head + 1:]:
        if not any(row):
            continue
        row += [""] * (len(rows[head]) - len(row))
        code, stock, point, cost = (row[i] for i in where)
        if not CODE.fullmatch(code):
            print("ข้ามแถวที่ไม่ใช่สินค้า:", ",".join(row), file=sys.stderr)
            continue
        products += 1
        stock, point, cost = number(stock), number(point), number(cost)
        qty = 2 * point - stock
        if stock <= point and qty > 0:
            orders.append((code, qty, qty * cost))

    orders.sort(key=lambda o: (-o[2], o[0]))

    # utf-8-sig เพื่อให้ Excel แสดงภาษาไทยถูกต้อง
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        out = csv.writer(f)
        out.writerow(["รหัส", "จำนวนสั่ง", "เงิน"])
        out.writerows((c, f"{q:f}", f"{m:.2f}") for c, q, m in orders)

    total = sum(m for _, _, m in orders)
    print(f"สินค้า {products} รายการ ต้องสั่ง {len(orders)} รายการ รวม {total:,.2f} บาท -> {dst}")


if __name__ == "__main__":
    main()
