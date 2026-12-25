"""หาสินค้าที่ต้องสั่งเติมจากไฟล์สต็อก

ใช้: python3 reorder.py [ไฟล์สต็อก] [ไฟล์ผลลัพธ์]
ไม่ระบุ = stock.csv และ order.csv
"""
import csv
import re
import sys
from decimal import Decimal

CODE, NAME = "รหัส", "ชื่อสินค้า"
STOCK, POINT, COST = "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน"
NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def to_number(text):
    """'1,469.00' -> 1469.00, '3 ชิ้น' -> 3, ว่างหรือ '-' -> 0"""
    match = NUMBER.search(text)
    return Decimal(match.group().replace(",", "")) if match else Decimal(0)


def read_products(path):
    """คืนเฉพาะแถวสินค้า โดยหาแถวหัวตารางจากชื่อคอลัมน์"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [[cell.strip() for cell in row] for row in csv.reader(f)]
    needed = {CODE, NAME, STOCK, POINT, COST}
    start = next((i for i, row in enumerate(rows) if needed <= set(row)), None)
    if start is None:
        sys.exit(f"ไม่พบหัวตารางที่มีคอลัมน์ครบใน {path}: {', '.join(sorted(needed))}")
    header = rows[start]
    for row in rows[start + 1:]:
        item = dict(zip(header, row + [""] * (len(header) - len(row))))
        # สินค้าต้องมีชื่อ และรหัสที่มีตัวเลข (ตัดแถวรวม หัวซ้ำ แถวว่าง)
        if item[NAME] and re.search(r"\d", item[CODE]):
            yield item


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "stock.csv"
    target = sys.argv[2] if len(sys.argv) > 2 else "order.csv"

    orders = []
    for item in read_products(source):
        stock, point = to_number(item[STOCK]), to_number(item[POINT])
        quantity = 2 * point - stock
        if stock <= point and quantity > 0:
            orders.append((item[CODE], quantity, quantity * to_number(item[COST])))
    orders.sort(key=lambda order: (-order[2], order[0]))

    # utf-8-sig เพื่อให้ Excel แสดงภาษาไทยถูกต้อง
    with open(target, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([CODE, "จำนวนสั่ง", "เงิน"])
        for code, quantity, money in orders:
            writer.writerow([code, f"{quantity:f}", f"{money:.2f}"])

    total = sum(money for _, _, money in orders)
    print(f"สั่ง {len(orders)} รายการ รวม {total:,.2f} บาท -> {target}")


if __name__ == "__main__":
    main()
