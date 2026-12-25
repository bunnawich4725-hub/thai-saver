from decimal import ROUND_HALF_UP, Decimal

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ปัดครึ่งขึ้นที่ 2 ตำแหน่ง"""
    # แปลงผ่าน str เพื่อไม่ให้ความคลาดเคลื่อนของ float ติดมาด้วย
    return (Decimal(str(price)) * (1 + VAT_RATE)).quantize(SATANG, ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิล n คน คืน list ของ Decimal ที่รวมกันเท่ากับ total พอดี

    เศษสตางค์ที่หารไม่ลงตัวจะกระจายให้คนแรก ๆ คนละ 1 สตางค์
    """
    if n < 1:
        raise ValueError("จำนวนคนต้องมีอย่างน้อย 1 คน")
    satang = Decimal(str(total)) * 100
    if satang != int(satang):
        raise ValueError("ยอดบิลต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")

    base, extra = divmod(int(satang), n)
    return [(base + (i < extra)) * SATANG for i in range(n)]
