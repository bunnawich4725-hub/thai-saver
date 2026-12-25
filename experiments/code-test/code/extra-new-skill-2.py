from decimal import Decimal, ROUND_HALF_UP

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def _money(value):
    """แปลงเป็น Decimal ปัดครึ่งขึ้นที่ 2 ตำแหน่ง (ผ่าน str เพื่อเลี่ยงความคลาดเคลื่อนของ float)"""
    return Decimal(str(value)).quantize(SATANG, rounding=ROUND_HALF_UP)


def vat(price):
    """คืนราคารวม VAT 7% ปัด 2 ตำแหน่ง"""
    return _money(Decimal(str(price)) * (1 + VAT_RATE))


def split_bill(total, n):
    """หารบิลเป็น list n คน ผลรวมเท่ายอดพอดี ต่างกันไม่เกิน 1 สตางค์

    เศษสตางค์จะตกกับคนแรก ๆ ใน list
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    amount = Decimal(str(total))
    if amount != _money(amount):
        raise ValueError("total ต้องละเอียดไม่เกิน 2 ตำแหน่งทศนิยม")
    base, extra = divmod(int(amount * 100), n)
    if base < 0:
        raise ValueError("total ต้องไม่ติดลบ")
    return [Decimal(base + (i < extra)) / 100 for i in range(n)]
