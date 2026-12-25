from decimal import ROUND_HALF_UP, Decimal

VAT_RATE = Decimal("0.07")
SATANG = Decimal("0.01")


def vat(price):
    """คืนราคารวม VAT 7% เป็น Decimal ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    # แปลงผ่าน str เพื่อไม่ให้ความคลาดเคลื่อนของ float ติดมาด้วย
    gross = Decimal(str(price)) * (1 + VAT_RATE)
    return gross.quantize(SATANG, rounding=ROUND_HALF_UP)


def split_bill(total, n):
    """หารบิลให้ n คน คืน list ของ Decimal ที่รวมกันเท่ากับ total พอดี

    เศษสตางค์ที่หารไม่ลงตัวจะเฉลี่ยให้คนแรกๆ คนละ 1 สตางค์
    """
    if n < 1:
        raise ValueError("n ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    satang = Decimal(str(total)) * 100
    if satang != int(satang):
        raise ValueError("total ต้องมีทศนิยมไม่เกิน 2 ตำแหน่ง")
    base, extra = divmod(int(satang), n)
    return [(base + (i < extra)) * SATANG for i in range(n)]
