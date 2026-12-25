from decimal import ROUND_HALF_UP, Decimal

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def _round(amount):
    return amount.quantize(SATANG, rounding=ROUND_HALF_UP)


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    return _round(Decimal(str(price)) * (1 + VAT_RATE))


def split_bill(total, n):
    """หารบิลเป็น list ของ Decimal n คน ผลรวมเท่า total พอดี ต่างกันไม่เกิน 1 สตางค์

    เศษสตางค์ที่หารไม่ลงตัวจะไปอยู่กับคนแรก ๆ ในรายการ
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    total = Decimal(str(total))
    if total < 0:
        raise ValueError("total ต้องไม่ติดลบ")
    if total != _round(total):
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(total * 100), n)
    return [Decimal(base + (i < extra)) * SATANG for i in range(n)]
