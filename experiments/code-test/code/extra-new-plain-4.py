from decimal import ROUND_HALF_UP, Decimal

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def _dec(value):
    # ผ่าน str เพื่อให้ float เช่น 0.1 กลายเป็น 0.1 พอดี
    return Decimal(str(value))


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    return (_dec(price) * (1 + VAT_RATE)).quantize(SATANG, ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิลเป็น list ของ Decimal n คน ผลรวมเท่า total พอดี

    เศษสตางค์กระจายให้คนแรก ๆ คนละ 1 สตางค์
    """
    if n < 1:
        raise ValueError("n ต้องมีค่าอย่างน้อย 1")
    satang = _dec(total) * 100
    if satang != satang.to_integral_value():
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(satang), n)
    return [(base + (i < extra)) * SATANG for i in range(n)]
