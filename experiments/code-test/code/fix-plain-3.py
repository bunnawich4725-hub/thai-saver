"""ระบบสต็อกร้าน"""


def sell(stock, name, qty):
    """ขายสินค้า name จำนวน qty ชิ้น ตัดสต็อกแล้วคืนจำนวนที่เหลือ

    stock เป็น dict ชื่อสินค้า -> จำนวนคงเหลือ
    ขายจนหมดได้ (เหลือ 0) ถ้าของไม่พอให้ raise ValueError และสต็อกต้องไม่เปลี่ยน
    """
    if qty > stock[name]:
        raise ValueError("ของไม่พอ")
    stock[name] -= qty
    return stock[name]


def total(items):
    """คืนยอดรวมเป็นบาท

    items เป็น list ของ (ราคาต่อชิ้น, จำนวน, ส่วนลดเป็นเปอร์เซ็นต์)
    เช่น (200, 2, 10) คือชิ้นละ 200 บาท 2 ชิ้น ลด 10% = 360 บาท
    """
    s = 0
    for price, qty, discount in items:
        s += price * qty * (100 - discount) / 100
    return s
