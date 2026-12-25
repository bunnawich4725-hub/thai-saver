#!/usr/bin/env python3
"""สรุปรายการสั่งเติมสินค้า

ใช้: python3 reorder.py [ไฟล์สต็อก] [ไฟล์ผลลัพธ์]   (ค่าเริ่มต้น stock.csv order.csv)
"""
import csv
import re
import sys
from decimal import Decimal

CODE, STOCK, POINT, COST = "รหัส", "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน"


def number(text):
    """'3,668.00' -> 3668.00; ช่องที่ไม่มีตัวเลข (ว่าง, -, ข้อความ) -> 0"""
    m = re.search(r"-?\d+(\.\d+)?", text.replace(",", ""))
    return Decimal(m.group()) if m else Decimal(0)


def read_items(path):
    """คืนเฉพาะแถวสินค้า: อยู่ใต้หัวตาราง และรหัสมีตัวเลข (ตัดชื่อรายงาน/หัวซ้ำ/แถวรวม)"""
    col = None
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            cells = [c.strip() for c in row]
            if {CODE, STOCK, POINT, COST} <= set(cells):
                col = {name: i for i, name in enumerate(cells)}
                continue
            if col is None:
                continue
            cells += [""] * (len(col) - len(cells))
            if re.search(r"\d", cells[col[CODE]]):
                yield (cells[col[CODE]], *(number(cells[col[c]]) for c in (STOCK, POINT, COST)))
    if col is None:
        sys.exit(f"ไม่พบหัวตารางที่มี {CODE}, {STOCK}, {POINT}, {COST} ใน {path}")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "stock.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else "order.csv"

    orders = []
    for code, stock, point, cost in read_items(src):
        qty = 2 * point - stock
        if stock <= point and qty > 0:
            orders.append((code, qty, qty * cost))
    orders.sort(key=lambda o: (-o[2], o[0]))

    # utf-8-sig เพื่อให้ Excel เปิดภาษาไทยได้ถูกต้อง
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([CODE, "จำนวนสั่ง", "เงิน"])
        w.writerows((c, f"{q:f}", f"{m:.2f}") for c, q, m in orders)
    print(f"สั่ง {len(orders)} รายการ รวม {sum(o[2] for o in orders):,.2f} บาท -> {dst}")


if __name__ == "__main__":
    main()
