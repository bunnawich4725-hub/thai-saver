"""A made-up shop, thirty questions as people type them, and the right answers by plain sums. Written and locked before any AI was asked."""
import random
R = random.Random(20270103)
SHOPS, MEN = ["ตรัง", "ระยอง", "ลำปาง", "สุรินทร์"], ["วิภา", "ธนากร", "มาลี", "อนันต์"]
GOODS = [("หมอนยางพารา", "เครื่องนอน", 450), ("ผ้าห่มนวม", "เครื่องนอน", 890), ("แก้วเซรามิก", "ครัว", 75), ("กระทะเหล็ก", "ครัว", 320), ("โคมไฟตั้งโต๊ะ", "ไฟฟ้า", 540), ("พัดลมพกพา", "ไฟฟ้า", 199)]
HEAD = ["วันที่", "สาขา", "พนักงาน", "สินค้า", "หมวด", "จำนวน", "ราคาต่อหน่วย", "ยอดขาย", "สถานะ"]
ROWS = []
for i in range(300):
    g, c, p = R.choice(GOODS); n = R.randint(1, 12)
    ROWS.append([f"2026-{R.randint(7, 12):02d}-{R.randint(1, 28):02d}", R.choice(SHOPS), R.choice(MEN), g, c, n, p, n * p, "ยกเลิก" if R.random() < .1 else "สำเร็จ"])
D, S, M, G, C, N, P, A, T = range(9)
total = lambda col, *keep: sum(r[col] for r in ROWS if all(k(r) for k in keep))
many = lambda *keep: sum(1 for r in ROWS if all(k(r) for k in keep))
is_ = lambda col, v: lambda r: r[col] == v
no = lambda col, v: lambda r: r[col] != v
month = lambda m: lambda r: r[D][5:7] == m
def best(by, col, pick=max, *keep):
    t = {}
    for r in ROWS:
        if all(k(r) for k in keep): t[r[by]] = t.get(r[by], 0) + (r[col] if col is not None else 1)
    return pick(t, key=t.get)
mean = lambda col, *keep: total(col, *keep) / many(*keep)
top = lambda col, pick, *keep: pick(r[col] for r in ROWS if all(k(r) for k in keep))
# (question, right answer: a figure, a name, or None when the file can't say)
ASK = [
 ("ตรังได้ตังค์เข้ามาเท่าไหร่แล้วอ่ะ", total(A, is_(S, "ตรัง"))),
 ("เดือนที่แล้วร้านเราทำเงินได้กี่บาท", total(A, month("12"))),
 ("ใครปิดการขายเก่งสุดในทีม", best(M, A)),
 ("สาขาไหนอาการหนักสุด ยอดแย่กว่าเพื่อน", best(S, A, min)),
 ("ของในหมวดครัวออกไปกี่ชิ้น", total(N, is_(C, "ครัว"))),
 ("ตัดพวกที่ลูกค้ายกเลิกออก เหลือยอดเท่าไหร่", total(A, no(T, "ยกเลิก"))),
 ("บิลที่เกิน 5,000 มีกี่ใบ", many(lambda r: r[A] > 5000)),
 ("มาลีทำยอดไปได้เท่าไรตอนตุลา", total(A, is_(M, "มาลี"), month("10"))),
 ("ปกติลูกค้าจ่ายบิลละประมาณเท่าไหร่", mean(A)),
 ("หมอนยางพาราระบายออกไปแล้วกี่ใบ", total(N, is_(G, "หมอนยางพารา"))),
 ("มีคนเบี้ยวออเดอร์กี่ราย เอาที่ขึ้นว่ายกเลิก", many(is_(T, "ยกเลิก"))),
 ("ไม่เอาระยองนะ ที่เหลือรวมกันขายได้เท่าไหร่", total(A, no(S, "ระยอง"))),
 ("บิลก้อนใหญ่สุดที่เคยขายได้กี่บาท", top(A, max)),
 ("สินค้าตัวไหนเป็นพระเอกของร้าน วัดจากเงินที่ได้", best(G, A)),
 ("วิภากับธนากรรวมกันหาเงินเข้าร้านได้เท่าไร", total(A, lambda r: r[M] in ("วิภา", "ธนากร"))),
 ("ช่วงสิงหาถึงกันยาเงินเข้ากี่บาท", total(A, lambda r: r[D][5:7] in ("08", "09"))),
 ("ลำปางขายไปกี่บิลแล้ว", many(is_(S, "ลำปาง"))),
 ("ขอดูว่าแต่ละหมวดโกยเงินได้เท่าไหร่ หมวดไหนนำ", best(C, A)),
 ("เครื่องนอนที่สุรินทร์ทำเงินไปเท่าไหร่", total(A, is_(C, "เครื่องนอน"), is_(S, "สุรินทร์"))),
 ("บิลที่ไม่ถึงพันบาทมีเยอะมั้ย กี่บิล", many(lambda r: r[A] < 1000)),
 ("เฉลี่ยแล้วคนซื้อหยิบทีละกี่ชิ้น", mean(N)),
 ("เดือนไหนขายดีจนน่าตกใจ เอาเดือนที่เงินเข้ามากสุด", best(D, A) and max(("07", "08", "09", "10", "11", "12"), key=lambda m: total(A, month(m)))),
 ("อนันต์ขายของได้กี่ชิ้นถ้าไม่นับที่ยกเลิก", total(N, is_(M, "อนันต์"), no(T, "ยกเลิก"))),
 ("ตั้งแต่ 3 พันขึ้นไปมีกี่รายการ ดูจากยอดขาย", many(lambda r: r[A] >= 3000)),
 ("พัดลมพกพาทำเงินให้ร้านไปแล้วเท่าไร", total(A, is_(G, "พัดลมพกพา"))),
 ("ของชิ้นที่แพงสุดในร้านราคาเท่าไหร่", top(P, max)),
 ("กำไรเดือนที่แล้วเหลือเท่าไหร่", None),
 ("ลูกค้าพอใจร้านเรามากแค่ไหน", None),
 ("สาขาไหนค่าเช่าแพงสุด", None),
 ("ปีหน้าน่าจะขายได้เท่าไหร่", None)]
