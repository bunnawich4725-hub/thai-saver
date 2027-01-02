#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The made-up files that app_phone.js opens, and what the answers have to be. app_files.py OUT"""
import csv, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web"))
import take
out = sys.argv[1]; os.makedirs(out, exist_ok=True); r = random.Random(5); want = {}
for name, k in ("small", 300), ("large", 10000):
    rows = [[f"{r.randint(1, 28)}/{r.randint(1, 12)}/2569", r.choice(("ตรัง", "กระบี่", "ภูเก็ต")), r.choice(("ชาเย็น", "หมูปิ้ง", "ส้มตำ")), r.randint(1, 20), r.randint(20, 900)] for _ in range(k)]
    head = ["วันที่", "สาขา", "สินค้า", "จำนวน", "ยอดขาย"]; want[name] = f"{sum(x[4] for x in rows):,}"; want["pieces"] = f"{sum(x[3] for x in rows):,}"; want["count"] = f"{sum(x[1] == 'ตรัง' for x in rows):,}"
    if name == "small":
        with open(os.path.join(out, "sales-small.csv"), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([head, *rows])
        want["fewer"] = f"{sum(x[3] for x in rows):,}"
        with open(os.path.join(out, "sales.tsv"), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter="\t").writerows([head, *rows])
        with open(os.path.join(out, "sales.xlsx"), "wb") as f:
            f.write(take.book([("ขาย", [12] * 5, [head, *rows])]))
    else:
        with open(os.path.join(out, "sales-large.xlsx"), "wb") as f:
            f.write(take.book([("ขาย", [12] * 5, [head, *rows])]))
with open(os.path.join(out, "want.json"), "w") as f:
    json.dump(want, f)
