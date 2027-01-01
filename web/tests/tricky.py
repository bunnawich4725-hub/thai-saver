"""Questions written to trip the core, on made-up files that the main tests do not have. Judged like suite.py.

python3 web/tests/tricky.py [--show silent,warned,refused,asked,all]"""
import collections, concurrent.futures as cf, csv, io, sys
from suite import one

H = ["สินค้า", "ผู้ขาย", "หมวด", "คงเหลือ", "ต้นทุน", "ราคาขาย"]
SHOP = [dict(zip(H, r)) for r in [
    ("นมสด", "ฟาร์มเอ", "เครื่องดื่ม", 40, 46, 60), ("นมถั่วเหลือง", "ฟาร์มบี", "เครื่องดื่ม", 31, 20, 28), ("ชาไทย", "ไร่ซี", "เครื่องดื่ม", 14, 120, 150), ("ชาเขียว", "ไร่ซี", "เครื่องดื่ม", 9, 130, 170),
    ("ไข่ไก่", "ฟาร์มเอ", "ของสด", 300, 4, 5), ("ไข่เป็ด", "ฟาร์มบี", "ของสด", 120, 5, 7), ("หมูสับ", "ฟาร์มบี", "ของสด", 12, 140, 180), ("หมูสามชั้น", "ฟาร์มเอ", "ของสด", 8, 190, 240),
    ("กุ้งแห้ง", "ไร่ซี", "ของแห้ง", 5, 400, 520), ("ปลาทู", "ฟาร์มเอ", "ของสด", 22, 30, 45), ("ปลาแห้ง", "ไร่ซี", "ของแห้ง", 17, 90, 130), ("ข้าวหอม", "ไร่ซี", "ของแห้ง", 60, 35, 48),
    ("ข้าวเหนียว", "ไร่ซี", "ของแห้ง", 45, 38, 50), ("เนยสด", "ฟาร์มเอ", "ของสด", 11, 95, 125), ("เนยถั่ว", "ฟาร์มบี", "ของแห้ง", 7, 85, 110), ("รถเข็นของเล่น", "ไร่ซี", "ของเล่น", 3, 250, 390)]]
P = ["ชื่อ", "ตำแหน่ง", "สาขา", "เงินเดือน", "โบนัส"]
PEOPLE = [dict(zip(P, r)) for r in [("ก้อง ทดลอง", "พ่อครัว", "เหนือ", 18000, 2000), ("แก้ว ทดลอง", "แม่บ้าน", "ใต้", 12000, 500), ("ดาว สมมติ", "พ่อครัว", "ใต้", 17500, 1500), ("ฟ้า สมมติ", "แคชเชียร์", "เหนือ", 13000, 800), ("ฝน ตัวอย่าง", "แคชเชียร์", "ใต้", 13500, 900), ("เมฆ ตัวอย่าง", "ผู้จัดการ", "เหนือ", 30000, 5000)]]
n = lambda *w: lambda r: any(r["สินค้า"].startswith(x) for x in w)
has = lambda *w: lambda r: all(any(x in str(v) for v in r.values()) for x in w)
left = lambda r: r["คงเหลือ"]
worth = lambda r: r["คงเหลือ"] * r["ต้นทุน"]
sale = lambda r: r["คงเหลือ"] * r["ราคาขาย"]
every = lambda r: True
ones = lambda r: 1
pay = lambda r: r["เงินเดือน"]
bonus = lambda r: r["โบนัส"]
CASES = []
for w in ("นม", "ชา", "ไข่", "หมู", "ปลา", "ข้าว", "เนย", "กุ้ง", "รถ"):  # a short word, in the ways people write it
    for t in ("เหลือ{}กี่ชิ้น", "{}เหลือเท่าไหร่", "มี{}เหลืออยู่เท่าไหร่", "ตอนนี้{}ในสต็อกมีเท่าไร", "{}ทั้งหมดเหลือเท่าไหร่", "อยากรู้ว่า{}เหลือกี่อัน", "รวม{}เหลือเท่าไหร่", "สต็อก{}", "ขอยอดคงเหลือ{}หน่อย", "{} คงเหลือ", "เหลือ{}เท่าไหร่ครับ", "จำนวน{}ที่เหลือ"):
        CASES.append((H, SHOP, t.format(w), n(w), left))
    for t in ("มูลค่าสต็อก{}เท่าไหร่", "ทุน{}รวมเท่าไหร่", "{}คิดเป็นเงินเท่าไหร่ตามต้นทุน"):
        CASES.append((H, SHOP, t.format(w), n(w), worth))
CASES += [(H, SHOP, q, p, v) for q, p, v in [
    ("นมกับชาเหลือเท่าไหร่", n("นม", "ชา"), left), ("นมฟาร์มเอเหลือเท่าไหร่", lambda r: n("นม")(r) and r["ผู้ขาย"] == "ฟาร์มเอ", left), ("คงเหลือของฟาร์มเอไม่รวมนม", lambda r: r["ผู้ขาย"] == "ฟาร์มเอ" and not n("นม")(r), left),
    ("คงเหลือยกเว้นไข่", lambda r: not n("ไข่")(r), left), ("คงเหลือทั้งหมดไม่รวมชา", lambda r: not n("ชา")(r), left), ("ไม่เอาหมู คงเหลือรวมเท่าไหร่", lambda r: not n("หมู")(r), left), ("คงเหลือของสดที่ไม่ใช่ไข่", lambda r: r["หมวด"] == "ของสด" and not n("ไข่")(r), left),
    ("ของสดเหลือเท่าไหร่", lambda r: r["หมวด"] == "ของสด", left), ("หมวดของแห้งเหลือรวมเท่าไหร่", lambda r: r["หมวด"] == "ของแห้ง", left), ("เครื่องดื่มมีกี่รายการ", lambda r: r["หมวด"] == "เครื่องดื่ม", ones), ("มีกี่รายการที่เหลือไม่ถึง 10", lambda r: r["คงเหลือ"] < 10, ones),
    ("ปลาแห้งเหลือเท่าไหร่", lambda r: r["สินค้า"] == "ปลาแห้ง", left), ("แห้งเหลือเท่าไหร่", has("แห้ง"), left), ("สดเหลือเท่าไหร่", has("สด"), left), ("เป็ดเหลือกี่ฟอง", lambda r: r["สินค้า"] == "ไข่เป็ด", left), ("ไก่เหลือกี่ตัว", lambda r: r["สินค้า"] == "ไข่ไก่", left),
    ("กาแฟเหลือกี่ถุง", None, None), ("น้ำเหลือกี่ขวด", None, None), ("เหลือน้ำกี่ขวด", None, None), ("โค้กเหลือเท่าไหร่", None, None), ("เบียร์เหลือกี่ขวด", None, None), ("ยาเหลือเท่าไหร่", None, None), ("ผักเหลือเท่าไหร่", None, None), ("เหลือถั่วเท่าไหร่", has("ถั่ว"), left),
    ("คงเหลือสาขาเหนือเท่าไหร่", None, None), ("คงเหลือเดือนมกราคม", None, None), ("คงเหลือเมื่อวานเท่าไหร่", None, None), ("คงเหลือปีที่แล้ว", None, None), ("ยอดขายเมื่อวานเท่าไหร่", None, None), ("กำไรทั้งหมดเท่าไหร่", None, None), ("มูลค่าตามราคาขายรวมเท่าไหร่", every, sale),
    ("ต้นทุนเฉลี่ยของชา", n("ชา"), lambda r: r["ต้นทุน"]), ("ต้นทุนรวมเท่าไหร่", every, worth), ("มูลค่าสต็อกของแห้ง", lambda r: r["หมวด"] == "ของแห้ง", worth), ("มูลค่าต้นทุนของไร่ซี", lambda r: r["ผู้ขาย"] == "ไร่ซี", worth),
    ("คงเหลือที่ต้นทุนเกิน 100", lambda r: r["ต้นทุน"] > 100, left), ("คงเหลือที่ต้นทุน 100 ถึง 200", lambda r: 100 <= r["ต้นทุน"] <= 200, left), ("คงเหลือของที่แพงกว่า 200 บาท", None, None), ("คงเหลือสินค้าที่ราคาต่ำกว่าร้อย", None, None),
    ("คงเหลือที่ต้นทุนเกินหนึ่งร้อย", lambda r: r["ต้นทุน"] > 100, left), ("คงเหลือ ๑๐ ตัวแรก", None, None), ("คงเหลือรวม5อันดับแรก", None, None), ("คงเหลือครึ่งหนึ่งของไข่", None, None), ("ถ้าขายไข่ไป 50 ฟองจะเหลือเท่าไหร่", None, None), ("นมสดเหลือมากกว่านมถั่วเหลืองเท่าไหร่", None, None),
    ("ฟาร์มเอหรือฟาร์มบีเหลือมากกว่ากัน", lambda r: "ฟาร์ม" in r["ผู้ขาย"], left), ("คงเหลือของฟาร์ม", lambda r: "ฟาร์ม" in r["ผู้ขาย"], left), ("เหลือเท่าไหร่", every, left), ("เหลือนมเท่าไหร่ ไม่รวมนมสด", lambda r: r["สินค้า"] == "นมถั่วเหลือง", left), ("how many milk left", None, None), ("นมสดเหลทอเท่าไหร่", lambda r: r["สินค้า"] == "นมสด", left), ("นมสตเหลือเท่าไหร่", lambda r: r["สินค้า"] == "นมสด", left)]]
CASES += [(P, PEOPLE, q, p, v) for q, p, v in [
    ("เงินเดือนรวมสาขาเหนือ", has("เหนือ"), pay), ("เงินเดือนรวมภาคใต้", has("ใต้"), pay), ("ใต้จ่ายเงินเดือนเท่าไหร่", has("ใต้"), pay), ("เงินเดือนก้อง", has("ก้อง"), pay), ("เงินเดือนฝน", has("ฝน"), pay), ("เงินเดือนฟ้ากับฝนรวมเท่าไหร่", lambda r: r["ชื่อ"][:2] in ("ฟ้", "ฝน"), pay),
    ("แก้วได้โบนัสเท่าไหร่", has("แก้ว"), bonus), ("พ่อครัวได้เงินเดือนรวมเท่าไหร่", has("พ่อครัว"), pay), ("แม่บ้านมีกี่คน", has("แม่บ้าน"), ones), ("สาขาเหนือมีกี่คน", has("เหนือ"), ones), ("ครัวเงินเดือนรวมเท่าไหร่", has("พ่อครัว"), pay), ("จ่ายเงินเดือนกับโบนัสรวมเท่าไหร่", every, lambda r: pay(r) + bonus(r)),
    ("เงินเดือนเฉลี่ยพ่อครัว", has("พ่อครัว"), pay), ("เงินเดือนรวมไม่นับผู้จัดการ", lambda r: r["ตำแหน่ง"] != "ผู้จัดการ", pay), ("เงินเดือนนัทเท่าไหร่", None, None), ("เงินเดือนเอเท่าไหร่", None, None), ("คนได้เงินเดือนเกิน 15000 มีกี่คน", lambda r: r["เงินเดือน"] > 15000, ones), ("เงินเดือนของดาวและเมฆ", lambda r: r["ชื่อ"][:2] in ("ดา", "เม"), pay)]]


def text(head, rows):
    f = io.StringIO(); csv.writer(f).writerows([head] + [[r[h] for h in head] for r in rows]); return f.getvalue()


def run(cases, name):
    asks = []
    for head, rows, q, pick, value in cases:
        want = None if pick is None else [i for i, r in enumerate(rows) if pick(r)]
        asks.append((name, "2026-12-25", text(head, rows), q, want, None if pick is None else [value(rows[i]) for i in want]))
    with cf.ProcessPoolExecutor() as ex:
        return list(ex.map(one, asks, chunksize=4))


def report(name, cases):
    show = sys.argv[sys.argv.index("--show") + 1].split(",") if "--show" in sys.argv else []
    out = run(cases, name)
    c = collections.Counter(x[1] for x in out)
    print(name, len(out), dict(c))
    for case, kind, why, r in out:
        if kind in show or "all" in show:
            print(f"{kind:8}{case[3]}   <- {why}" + (f"  [{r['scope']['label'] if r['scope'] else ''}] {'; '.join(x['title'] + ' ' + x['value'] for x in r['figures'])} {[n['text'] for n in r['notes'] if n['kind'] != 'info']}" if r else ""))
    sys.exit(bool(c["crash"]))


if __name__ == "__main__":
    report("tricky", CASES)
