#!/usr/bin/env python3
"""หาสินค้าที่ต้องสั่งเติมจากไฟล์สต็อก แล้วเขียนใบสั่งซื้อ

ใช้:  python3 reorder.py [ไฟล์สต็อก] [ไฟล์ผลลัพธ์]
ไม่ใส่ชื่อไฟล์ = อ่าน stock.csv เขียน order.csv
"""
import csv
import re
import sys
from decimal import Decimal

CODE, STOCK, POINT, COST = "รหัส", "คงเหลือ", "จุดสั่งซื้อ", "ราคาทุน"


def number(text, where):
    """'3,668.00' -> 3668.00, '3 ชิ้น' -> 3, ช่องที่ไม่มีตัวเลข (ว่าง, -, ข้อความ) -> 0"""
    if not re.search(r"\d", text):
        return Decimal(0)
    # ตัวเลขชุดเดียว มีหน่วยหรือ ฿ นำหน้า/ต่อท้ายได้
    match = re.fullmatch(r"[^\d.,-]*(-?[\d,]*\.?\d+)[^\d]*", text)
    if not match:
        # มีตัวเลขแต่อ่านไม่ออก: หยุดดีกว่าเดาแล้วสั่งของผิด
        sys.exit(f"{where}: อ่านตัวเลขไม่ได้ {text!r}")
    return Decimal(match[1].replace(",", ""))


def read_orders(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        col = None
        orders = []
        for row in reader:
            row = [c.strip() for c in row]
            if col is None:  # ข้ามบรรทัดชื่อรายงานจนกว่าจะเจอหัวตาราง
                if all(name in row for name in (CODE, STOCK, POINT, COST)):
                    col = {name: row.index(name) for name in row if name}
                continue
            row += [""] * (max(col.values()) + 1 - len(row))
            code = row[col[CODE]]
            # แถวสินค้าต้องมีรหัสที่มีตัวเลข เช่น P001 (ตัดแถวรวม หัวหมวด หัวตารางซ้ำ)
            if not re.fullmatch(r"[A-Za-z0-9ก-๙._/-]*\d[A-Za-z0-9ก-๙._/-]*", code):
                continue
            where = f"{path} บรรทัด {reader.line_num} ({code})"
            stock, point, cost = (number(row[col[c]], where) for c in (STOCK, POINT, COST))
            qty = 2 * point - stock
            if stock <= point and qty > 0:
                orders.append((code, qty, qty * cost))
    if col is None:
        sys.exit(f"{path}: ไม่พบหัวตารางที่มี {CODE}, {STOCK}, {POINT}, {COST}")
    return sorted(orders, key=lambda o: (-o[2], o[0]))


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "stock.csv"
    target = sys.argv[2] if len(sys.argv) > 2 else "order.csv"
    orders = read_orders(source)
    # utf-8-sig เพื่อให้ Excel แสดงภาษาไทยถูกต้อง
    with open(target, "w", encoding="utf-8-sig", newline="") as f:
        out = csv.writer(f)
        out.writerow(["รหัส", "จำนวนสั่ง", "เงิน"])
        for code, qty, money in orders:
            out.writerow([code, f"{qty.normalize():f}", f"{money:.2f}"])
    total = sum(o[2] for o in orders)
    print(f"สั่ง {len(orders)} รายการ รวม {total:,.2f} บาท -> {target}")


if __name__ == "__main__":
    main()
