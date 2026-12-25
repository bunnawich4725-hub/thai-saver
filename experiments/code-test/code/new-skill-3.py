from decimal import Decimal, ROUND_HALF_UP

SATANG = Decimal("0.01")
VAT_RATE = Decimal("0.07")


def _money(value):
    """แปลงเป็น Decimal ผ่าน str เพื่อเลี่ยงความคลาดเคลื่อนของ float แล้วปัดครึ่งขึ้นเป็น 2 ตำแหน่ง"""
    return Decimal(str(value)).quantize(SATANG, rounding=ROUND_HALF_UP)


def vat(price):
    """คืนราคารวม VAT 7% ปัดเป็น 2 ตำแหน่ง (Decimal)"""
    return _money(Decimal(str(price)) * (1 + VAT_RATE))


def split_bill(total, n):
    """หารบิลให้ n คน คืน list ของ Decimal ที่ผลรวมเท่ากับ total พอดี

    แต่ละคนต่างกันไม่เกิน 1 สตางค์ โดยคนแรก ๆ รับเศษสตางค์ไป
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    amount = Decimal(str(total))
    if amount != _money(amount):
        raise ValueError("total ต้องละเอียดไม่เกิน 2 ตำแหน่งทศนิยม")
    base, extra = divmod(int(amount * 100), n)
    if base < 0:
        raise ValueError("total ต้องไม่ติดลบ")
    return [Decimal(base + (i < extra)) * SATANG for i in range(n)]
