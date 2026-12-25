"""คำนวณ VAT และหารบิล โดยใช้ Decimal เพื่อให้ยอดเงินตรงถึงสตางค์"""

from decimal import ROUND_HALF_UP, Decimal

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def vat(price):
    """คืนราคารวม VAT 7% ปัดครึ่งขึ้นเป็นทศนิยม 2 ตำแหน่ง (Decimal)"""
    # แปลงผ่าน str เพื่อไม่ให้ความคลาดเคลื่อนของ float ติดมาด้วย
    total = Decimal(str(price)) * (1 + VAT_RATE)
    return total.quantize(SATANG, rounding=ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิล n คน คืน list ของ Decimal ที่รวมกันเท่ากับ total พอดี

    เศษสตางค์ที่หารไม่ลงตัวจะกระจายให้คนแรก ๆ คนละ 1 สตางค์
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    amount = Decimal(str(total))
    if amount < 0:
        raise ValueError("total ต้องไม่ติดลบ")
    satang = int(amount * 100)
    if satang != amount * 100:
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")

    base, extra = divmod(satang, n)
    return [(base + (i < extra)) * SATANG for i in range(n)]
