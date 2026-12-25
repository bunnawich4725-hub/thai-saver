"""An average per day, month, branch or glass is the total over their number, not the average of the rows."""
import datetime, os, random
os.environ["ASK_TODAY"] = "2026-12-25"
R = random.Random(5)
D = [datetime.date(2026, 9, 1) + datetime.timedelta(R.randrange(100)) for _ in range(300)]
ROWS = [(d, R.choice(["สยาม", "อารีย์", "บางนา"]), R.randint(1, 9), R.choice([55, 65, 130, 520])) for d in D]
FILE = "วันที่,สาขา,แก้ว,ยอดขาย\n" + "\n".join(f"{d.day}/{d.month}/{d.year + 543},{b},{g},{s}" for d, b, g, s in ROWS)
PLAIN = "สาขา,แก้ว,ยอดขาย\n" + "\n".join(f"{b}{i},{g},{s}" for i, (d, b, g, s) in enumerate(ROWS))
FIELD = "สินค้า,ขายต่อเดือน,วันที่\n" + "\n".join(f"ของ{i},{g},1/9/2569" for i, (d, b, g, s) in enumerate(ROWS))
f = lambda x: f"{x:,.2f}".rstrip("0").rstrip(".")
def per(key, value, rows=ROWS): return "= " + f(round(sum(map(value, rows)) / len({key(r) for r in rows}), 2))
S, G = (lambda r: r[3]), (lambda r: r[2])
day, month, nov, siam = (lambda r: r[0]), (lambda r: (r[0].year, r[0].month)), [r for r in ROWS if r[0].month == 11], [r for r in ROWS if r[1] == "สยาม"]
T = [("ยอดขายเฉลี่ยต่อวัน", per(day, S)), ("ยอดขายเฉลี่ยวันละเท่าไหร่", per(day, S)), ("เฉลี่ยแล้วขายได้วันละเท่าไหร่ ยอดขาย", per(day, S)), ("ยอดขายเฉลี่ยต่อเดือน", per(month, S)), ("ยอดขายเฉลี่ยเดือนละกี่บาท", per(month, S)), ("แก้วเฉลี่ยต่อวัน เดือน พ.ย. 2569", per(day, G, nov)), ("ยอดขายเฉลี่ยต่อสาขา", per(lambda r: r[1], S)), ("ยอดขายเฉลี่ยต่อแก้ว", "= " + f(round(sum(map(S, ROWS)) / sum(map(G, ROWS)), 2))), ("ยอดขายเฉลี่ยต่อวันของสาขาสยาม", per(day, S, siam))]
SETS = []
CHECKS = [("average: " + q, {"a.csv": FILE}, "a.csv " + q, (), lambda o, w=w: w + ")" in o.replace(",", ",") or w + ";" in o or w + "\n" in o or w + " " in o) for q, w in T] + [
    ("average: per bill is per row", {"a.csv": FILE}, "a.csv ยอดขายเฉลี่ยต่อบิล", (), lambda o: "average " + f(round(sum(map(S, ROWS)) / 300, 2)) in o),
    ("average: no dates, so not per day", {"a.csv": PLAIN}, "a.csv ยอดขายเฉลี่ยต่อวัน", (), lambda o: "NOT APPLIED" in o and "per row" in o),
    ("average: a field that is itself per month", {"a.csv": FIELD}, "a.csv ขายต่อเดือนเฉลี่ยเท่าไหร่", (), lambda o: "NOT APPLIED" not in o and " per เดือน" not in o),
    ("average: per month for every branch is not passed over", {"a.csv": FILE}, "a.csv ยอดขายเฉลี่ยต่อเดือนแยกตามสาขา", (), lambda o: "NOT APPLIED" in o and "average per row" in o)]
