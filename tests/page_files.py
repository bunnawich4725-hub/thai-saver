#!/usr/bin/env python3
"""Made-up files for tests/page_all.js, and what each question must give, worked out here from the rows by other code. page_files.py OUT. LibreOffice, where it is there, makes .xls and .ods of the same rows."""
import csv, json, os, random, shutil, subprocess, sys
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True); r = random.Random(11)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "web"), os.path.join(HERE, "..", "thai-saver", "scripts")]
import take
HEAD = ["วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาขาย", "ต้นทุน", "ค่าส่ง", "สถานะ"]
rows = [[f"{r.randint(1, 28)}/{r.randint(1, 3)}/2569", r.choice(("ตรัง", "กระบี่", "ภูเก็ต")), r.choice(("ชาเย็น", "หมูปิ้ง", "ส้มตำ")), r.randint(1, 20), r.choice((30, 45, 60)), r.choice((12, 20)), r.randint(5, 50), r.choice(("ส่งแล้ว",) * 5 + ("ยกเลิก",))] for _ in range(240)]
for name, sep in (("shop.csv", ","), ("shop.tsv", "\t")):
    with open(os.path.join(out, name), "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=sep).writerows([HEAD, *rows])
with open(os.path.join(out, "thai874.csv"), "w", encoding="cp874", newline="") as f:
    csv.writer(f).writerows([HEAD, *rows])
with open(os.path.join(out, "shop.xlsx"), "wb") as f:
    f.write(take.book([("ขาย", [12] * 8, [HEAD, *rows])]))
shutil.copy(os.path.join(out, "shop.xlsx"), os.path.join(out, "shop.xlsm"))
if shutil.which("soffice"):
    for kind in ("xls", "ods"):
        subprocess.run(["soffice", "--headless", "--convert-to", kind, "--outdir", out, os.path.join(out, "shop.xlsx")], capture_output=True, timeout=120)
for name, raw in (("empty.csv", b""), ("broken.xlsx", b"PK\3\4zzzz"), ("broken.pdf", b"%PDF-1.4 zz"), ("photo.jpg", b"\xff\xd8\xff"), ("old.doc", b"\xd0\xcf\x11\xe0")):
    with open(os.path.join(out, name), "wb") as f:
        f.write(raw)
S = lambda f, some=rows: sum(f(x) for x in some)
at = lambda k, v: [x for x in rows if x[k] == v]
say = lambda v: f"{round(v, 2):,.2f}".rstrip("0").rstrip(".") if v % 1 else f"{int(v):,}"
qty, fee, gain = (lambda x: x[3]), (lambda x: x[6]), (lambda x: (x[4] - x[5]) * x[3])
by = lambda f, k: {v: S(f, at(k, v)) for v in sorted({x[k] for x in rows})}
shop = by(qty, 1); best, least = max(shop, key=shop.get), min(shop, key=shop.get); month = lambda m: [x for x in rows if x[0].split("/")[1] == str(m)]
kept = [x for x in rows if x[7] != "ยกเลิก"]
want = [
    ["รวมจำนวน", [S(qty)]], ["จำนวนเฉลี่ย", [S(qty) / len(rows)]], ["จำนวนสูงสุด", [max(map(qty, rows))]], ["ค่าส่งต่ำสุด", [min(map(fee, rows))]],
    ["มีกี่รายการ", [len(rows)]], ["มีกี่รายการของตรัง", [len(at(1, "ตรัง"))]], ["มีสินค้ากี่ชนิด", [3]],
    ["รวมจำนวนแยกตามสาขา", [S(qty), *shop.values()]], ["สาขาไหนจำนวนมากที่สุด", [best, shop[best]]], ["สาขาไหนจำนวนน้อยที่สุด", [least, shop[least]]],
    ["รวมจำนวนของตรัง", [shop["ตรัง"]]], ["รวมจำนวนเดือนกุมภาพันธ์", [S(qty, month(2))]], ["รวมจำนวน ไม่รวมยกเลิก", [S(qty, kept)]], ["รวมจำนวนแยกรายเดือน", [S(qty, month(m)) for m in (1, 2, 3)]],
    ["ราคาขายคูณจำนวนรวมเท่าไร", [S(lambda x: x[3] * x[4])]], ["กำไรรวมเท่าไร", [S(gain), "ค่าส่ง"]], ["กำไรแยกตามสาขา", list(by(gain, 1).values())],
    ["รวมจำนวนแยกตามสาขาและสินค้า", [S(qty, [x for x in rows if x[1] == a and x[2] == b]) for a in ("ตรัง", "ภูเก็ต") for b in ("ชาเย็น", "ส้มตำ")]],
    ["จำนวนรวมและค่าส่งรวม", [S(qty), S(fee)]], ["จำนวนรวมของตรังต่างจากกระบี่เท่าไร", [abs(shop["ตรัง"] - shop["กระบี่"])]], ["จำนวนรวมของตรัง และค่าส่งรวมของกระบี่", [S(fee, at(1, "กระบี่"))]],
]
json.dump({"ask": [[q, [x if isinstance(x, str) else say(x) for x in w]] for q, w in want], "qty": say(S(qty)), "fee": say(S(fee)), "trang": say(shop["ตรัง"]), "rows": len(rows), "trangRows": len(at(1, "ตรัง")), "mean": say(S(qty) / len(rows)), "goods": [say(x) for x in by(qty, 2).values()]}, open(os.path.join(out, "want.json"), "w"), ensure_ascii=False)
