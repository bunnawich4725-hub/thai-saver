from decimal import Decimal, ROUND_HALF_UP

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ปัดครึ่งขึ้นที่ 2 ตำแหน่ง"""
    # แปลงผ่าน str เพื่อไม่ให้ความคลาดเคลื่อนของ float ติดมาด้วย
    total = Decimal(str(price)) * (1 + VAT_RATE)
    return total.quantize(SATANG, rounding=ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิลเป็น list ของ Decimal n คน ผลรวมเท่ากับ total พอดี

    เศษสตางค์ที่หารไม่ลงตัวจะบวกให้คนแรก ๆ คนละ 1 สตางค์
    """
    if n < 1:
        raise ValueError("n ต้องมีอย่างน้อย 1 คน")
    satang = Decimal(str(total)) * 100
    if satang != int(satang):
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(satang), n)
    return [(base + (i < extra)) * SATANG for i in range(n)]
