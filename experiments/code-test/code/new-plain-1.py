from decimal import Decimal, ROUND_HALF_UP

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def _to_decimal(value):
    # ผ่าน str เพื่อให้ float เช่น 1.1 เป็น 1.1 พอดี ไม่ใช่ 1.100000000000000088...
    return Decimal(str(value))


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ทศนิยม 2 ตำแหน่ง (ครึ่งสตางค์ปัดขึ้น)"""
    return (_to_decimal(price) * (1 + VAT_RATE)).quantize(SATANG, ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิลให้ n คน คืน list ของ Decimal ที่รวมกันเท่ากับ total พอดี

    แต่ละคนต่างกันไม่เกิน 1 สตางค์ โดยเศษสตางค์จะตกกับคนแรก ๆ ใน list
    """
    if n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    satang = _to_decimal(total) * 100
    if satang != satang.to_integral_value():
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(satang), n)
    return [Decimal(base + (i < extra)) / 100 for i in range(n)]
