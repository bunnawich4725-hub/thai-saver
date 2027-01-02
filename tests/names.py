#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A word that fits several values of a file (สมชาย, when there are two) on the web page. names.py SKILL_FOLDER

It is never added up untold: the page asks which one, and each answer gives the figure worked out here from the rows. Written before the code that it looks at."""
import csv, json, os, random, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(ROOT, "web"), os.path.join(SKILL, "scripts")]
os.environ["ASK_TODAY"] = "2027-01-02"
import bridge
# (heading, values: the word, those that have it, others)
WORDS = [("พนักงาน", "สมชาย", ["สมชาย ใจดี", "สมชาย แซ่ลิ้ม"], ["วิภา ทองคำ", "อนันต์ สุขสม"]), ("ลูกค้า", "มาลี", ["มาลี รุ่งเรือง", "มาลี ศรีสุข", "ร้าน มาลี"], ["บริษัท ก้าวหน้า", "ครัวคุณต้อย"]),
         ("สินค้า", "ยางใน", ["ยางใน 17", "ยางใน 18", "ยางใน วีออส", "ยางใน ซิตี้", "ยางใน เล็ก"], ["โซ่ 428", "น้ำมัน 4T"]), ("สาขา", "เมือง", ["เมือง ตรัง", "เมือง กระบี่"], ["หาดใหญ่", "พัทลุง"])]
SAY = [("รวมยอดของ{w}", 0, "sum"), ("{w}มีกี่รายการ", 0, "count"), ("รวมยอดไม่รวม{w}", 1, "sum"), ("รวมยอดของ{w}และ{o}", 2, "sum"), ("ยอดเฉลี่ยของ{w}", 0, "mean"), ("ช่วยรวมยอด{f}{w}หน่อยครับ", 0, "sum"),
       ("รวมยอดของ{w}แยกรายเดือน", 0, "sum")]


def call(what, *given):
    return json.loads(bridge.call(what, json.dumps(given, ensure_ascii=False)))


def figure(rows, op):
    return len(rows) if op == "count" else sum(rows) / (len(rows) if op == "mean" else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bad, good, r = [], 0, random.Random(41)
    for f, w, held, others in WORDS:
        rows = [(f"{r.randint(1, 28)}/{r.randint(1, 4)}/2569", v, r.randint(1, 900)) for v in held + others for _ in range(r.randint(3, 9))]
        r.shuffle(rows)
        path = os.path.join(tempfile.mkdtemp(), "a.csv")
        with open(path, "w", encoding="utf-8-sig", newline="") as out:
            csv.writer(out).writerows([["วันที่", f, "ยอด"], *rows])
        call("open", path)
        for say, kind, op in SAY:
            q = say.format(w=w, o=others[0], f=f)
            got = call("read", q).get("ok", {})
            names = {o["label"]: o for o in got.get("options", [])}
            if "ask" not in got or not all(any(v in k for k in names) for v in held):
                bad.append(f"{q}: not asked back, {json.dumps(got, ensure_ascii=False)[:160]}")
                continue
            for pick in [*held, None]:  # each of them, then all
                o = next((o for k, o in names.items() if (pick in k if pick else o["mean"].get("every"))), None)
                back = call("read", q, {got["ask"]: o["mean"]}).get("ok", {}) if o else {}
                if "c" not in back:
                    bad.append(f"{q}: {pick or 'all'} answered, still asked: {json.dumps(back, ensure_ascii=False)[:160]}")
                    continue
                a, some = call("ask", back["c"]), {pick} if pick else set(held)
                want = [x for _, v, x in rows if (v not in some if kind == 1 else v in some or kind == 2 and v == others[0])]
                y = float(a["ok"]["parts"][0]["value"].replace(",", "")) if "ok" in a else None
                if y is None or abs(y - figure(want, op)) > 0.006:
                    bad.append(f"{q}: {pick or 'all'}: {y}, not {figure(want, op)}")
                elif pick and kind != 1 and not any(pick in s for s in a["ok"]["says"]):
                    bad.append(f"{q}: the name {pick} is not told")
                else:
                    good += 1
        q = f"รวมยอดแยกตาม{f} เฉพาะ{w}"  # each stands on a line of its own: nothing to ask
        got = call("read", q).get("ok", {})
        if "c" not in got or {g["name"] for g in call("ask", got["c"])["ok"]["groups"]} != set(held):
            bad.append(f"{q}: {json.dumps(got, ensure_ascii=False)[:160]}")
    # a whole value that stands inside others too is taken, and the others are told
    path = os.path.join(tempfile.mkdtemp(), "b.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as out:
        csv.writer(out).writerows([["สาขา", "ยอด"], ["ตรัง", 5], ["ตรัง สอง", 7], ["กระบี่", 9]])
    call("open", path)
    got = call("read", "รวมยอดของตรัง")["ok"]
    if "c" not in got or call("ask", got["c"])["ok"]["parts"][0]["value"] != "5" or "ตรัง สอง" not in " ".join(got["told"]):
        bad.append(f"ตรัง: {got}")
    print("\n".join(bad[:12]))
    print(f"names: {good} right, {len(bad)} wrong")
    sys.exit(bool(bad))
