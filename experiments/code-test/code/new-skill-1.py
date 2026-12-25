from decimal import Decimal, ROUND_HALF_UP

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def _money(value):
    """แปลงเป็น Decimal ผ่าน str เพื่อเลี่ยงความคลาดเคลื่อนของ float"""
    return Decimal(str(value))


def vat(price):
    """คืนราคารวม VAT 7% ปัดครึ่งขึ้นเป็น 2 ตำแหน่ง"""
    return (_money(price) * (1 + VAT_RATE)).quantize(SATANG, rounding=ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิล n คน คืน list ที่ผลรวมเท่า total พอดี และต่างกันไม่เกิน 1 สตางค์

    เศษสตางค์กระจายให้คนแรก ๆ คนละ 1 สตางค์
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    satang = _money(total) * 100
    if satang < 0 or satang != satang.to_integral_value():
        raise ValueError("total ต้องไม่ติดลบ และมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(satang), n)
    return [(Decimal(base + (i < extra)) / 100).quantize(SATANG) for i in range(n)]
