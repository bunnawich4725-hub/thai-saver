"""หาสินค้าที่ต้องสั่งเติมจากรายงานสต็อก

ใช้: python3 reorder.py [ไฟล์สต็อก] [ไฟล์ผลลัพธ์]
ไม่ระบุ = stock.csv และ order.csv
"""
import csv
import re
import sys
from decimal import Decimal

CODE, STOCK, POINT, COST = "รหัส", "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน"


def number(text):
    """'1,234.50' -> 1234.50, '3 ชิ้น' -> 3, ช่องว่างหรือ '-' -> 0"""
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", text)
    return Decimal(m.group().replace(",", "")) if m else Decimal(0)


def read_products(path):
    """คืนแถวสินค้าเป็น dict โดยหาแถวหัวตารางจากชื่อคอลัมน์"""
    header = None
    products = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            cells = [c.strip() for c in row]
            if {CODE, STOCK, POINT, COST} <= set(cells):
                header = cells
            elif header:
                item = dict(zip(header, cells))
                # รหัสสินค้ามีตัวเลขเสมอ แถวรวม/หมายเหตุ/แถวว่างไม่มี
                if re.search(r"\d", item.get(CODE, "")):
                    products.append(item)
                elif any(cells):
                    print("ข้ามแถวที่ไม่ใช่สินค้า:", ",".join(cells), file=sys.stderr)
    if header is None:
        sys.exit(f"ไม่พบหัวตารางที่มี {CODE}, {STOCK}, {POINT}, {COST} ใน {path}")
    return products


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "stock.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else "order.csv"

    orders = []
    for p in read_products(src):
        stock, point, cost = (number(p.get(c, "")) for c in (STOCK, POINT, COST))
        qty = 2 * point - stock
        if stock <= point and qty > 0:
            if cost == 0:
                print(f"เตือน: {p[CODE]} ไม่มีราคาทุน เงินจึงเป็น 0", file=sys.stderr)
            orders.append((p[CODE], qty, qty * cost))
    orders.sort(key=lambda o: (-o[2], o[0]))

    # utf-8-sig เพื่อให้ Excel เปิดภาษาไทยได้ถูกต้อง
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["รหัส", "จำนวนสั่ง", "เงิน"])
        w.writerows((code, f"{qty:f}", f"{money:.2f}") for code, qty, money in orders)

    print(f"สั่ง {len(orders)} รายการ รวม {sum(o[2] for o in orders):,.2f} บาท -> {dst}")


if __name__ == "__main__":
    main()
