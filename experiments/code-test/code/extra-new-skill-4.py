from decimal import ROUND_HALF_UP, Decimal

SATANG = Decimal("0.01")
VAT_RATE = Decimal("0.07")


def _money(value):
    """แปลงเป็น Decimal ปัดครึ่งขึ้นเป็น 2 ตำแหน่ง (ผ่าน str เพื่อเลี่ยงความคลาดเคลื่อนของ float)"""
    return Decimal(str(value)).quantize(SATANG, rounding=ROUND_HALF_UP)


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ทศนิยม 2 ตำแหน่ง"""
    return _money(Decimal(str(price)) * (1 + VAT_RATE))


def split_bill(total, n):
    """หารบิลเป็น list ของ Decimal n คน ผลรวมเท่า total พอดี ต่างกันไม่เกิน 1 สตางค์

    คนแรก ๆ ในรายการจะเป็นผู้จ่ายเศษสตางค์ที่เหลือ
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    amount = _money(total)
    if amount != Decimal(str(total)):
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    if amount < 0:
        raise ValueError("total ต้องไม่ติดลบ")
    base, extra = divmod(int(amount * 100), n)
    return [(base + (i < extra)) * SATANG for i in range(n)]
