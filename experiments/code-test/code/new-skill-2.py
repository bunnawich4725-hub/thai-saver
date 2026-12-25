"""คำนวณ VAT และหารบิล (ใช้ Decimal เพื่อเลี่ยงความคลาดเคลื่อนของ float)"""
from decimal import Decimal, ROUND_HALF_UP

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def _money(value):
    """ปัดเป็น 2 ตำแหน่งแบบครึ่งปัดขึ้น"""
    return Decimal(str(value)).quantize(SATANG, rounding=ROUND_HALF_UP)


def vat(price):
    """คืนราคารวม VAT 7% ปัด 2 ตำแหน่ง"""
    return _money(Decimal(str(price)) * (1 + VAT_RATE))


def split_bill(total, n):
    """หารบิล n คน ผลรวมเท่ายอดพอดี ต่างกันไม่เกิน 1 สตางค์ (คนแรก ๆ จ่ายเศษ)"""
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    amount = Decimal(str(total))
    if amount != _money(amount):
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(amount * 100), n)
    if base < 0:
        raise ValueError("total ต้องไม่ติดลบ")
    return [Decimal(base + (i < extra)) * SATANG for i in range(n)]
