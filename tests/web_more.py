#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The web page, questions that need more than one column, one grouping, one figure or one table. web_more.py SKILL_FOLDER

Each figure is worked out here from the rows, by other code. Written before the code that it looks at. What can't be told for certain has to be asked back."""
import csv, io, json, os, random, re, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(ROOT, "web"), os.path.join(SKILL, "scripts"), os.path.join(ROOT, "tests")]
os.environ["ASK_TODAY"] = "2027-01-02"
import bridge, take
good, bad = 0, []
TMP = tempfile.mkdtemp()
MONTH = ["ม.ค. 2569", "ก.พ. 2569", "มี.ค. 2569"]


def call(what, *given):
    return json.loads(bridge.call(what, json.dumps(given, ensure_ascii=False)))


def t(name, ok, seen=""):
    global good
    if ok:
        good += 1
    else:
        bad.append(f"{name} | {str(seen)[:600]}")


def write(name, head, rows):
    path = os.path.join(TMP, name)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([head, *rows])
    return path


num = lambda s: None if s is None else float(s.replace(",", ""))
same = lambda a, b: a is b or a is not None and b is not None and abs(a - b) < 0.006
add = lambda v: (lambda v: sum(v) if v else None)([x for x in v if x is not None])


def by(rows, *keys):
    out = {}
    for r in rows:
        out.setdefault(tuple(k(r) for k in keys), []).append(r)
    return out


def answer(q, given=None):
    """(the question as read, its answer) or (what was asked back, None)."""
    a = call("read", q, given or {})
    if "no" in a or "ask" in a["ok"] or "split" in a["ok"]:
        return a.get("ok", a), None
    b = call("ask", a["ok"]["c"])
    return a["ok"], b.get("ok", b)


def figures(r):
    return [num(p["value"]) for x in [r, *r.get("more", [])] for p in x["parts"]]


def groups(r, k=0):
    g = ([r] + r.get("more", []))[k]["groups"]
    return {(x["a"], x["b"]) if "b" in x else (x["name"],): num(x["parts"][0]["value"]) for x in g}


def alike(a, b):
    return set(a) == set(b) and all(same(a[k], b[k]) for k in b)


def expect(q, want, by_=None, given=None):
    """want: the figures in their order; by_: [{group: figure}] for each of them."""
    c, r = answer(q, given)
    if r is None or "no" in r:
        t(q, False, c if r is None else r)
        return {"told": []}, {"title": "", "notes": []}
    ok = len(figures(r)) == len(want) and all(map(same, figures(r), want))
    t(q, ok, (figures(r), want, r.get("title"), r.get("says")))
    for k, g in enumerate(by_ or []):
        t(f"{q}: groups {k}", alike(groups(r, k), g), (groups(r, k), g))
    return c, r


def asks(q, word="", given=None):
    c, r = answer(q, given)
    t(f"{q}: asked back, not worked out", r is None and word in json.dumps(c, ensure_ascii=False), (c, r and figures(r)))
    return c


def xlsx(name, sheets):
    path = os.path.join(TMP, name)
    with open(path, "wb") as f:
        f.write(take.book([(n, [12] * len(rows[0]), rows) for n, rows in sheets]))
    return path


def sales(r):
    A, B, C = ("ตรัง", "กระบี่", "ภูเก็ต"), ("ชาเย็น", "หมูปิ้ง", "ส้มตำ"), (1, 2, 3)
    return [dict(d=f"{r.randint(1, 28)}/{m}/2569", m=MONTH[m - 1], s=r.choice(A), g=r.choice(B), n=None if r.random() < .06 else r.randint(1, 20), p=r.choice((30, 45.5, 60)), c=None if r.random() < .06 else r.choice((12, 20.25, 70)), x=r.randint(5, 40)) for m in (r.choice(C) for _ in range(60))]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    txt = lambda x: "" if x is None else x
    for seed in range(4):
        r = random.Random(seed); rows = sales(r)
        call("open", write("ร้าน.csv", ["วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาขาย", "ต้นทุน", "ค่าส่ง"], [[a["d"], a["s"], a["g"], txt(a["n"]), a["p"], txt(a["c"]), a["x"]] for a in rows]))
        profit = lambda a: None if a["n"] is None or a["c"] is None else (a["p"] - a["c"]) * a["n"]
        qty = lambda a: a["n"]
        shop, month, goods = (lambda a: a["s"]), (lambda a: a["m"]), (lambda a: a["g"])
        of = lambda f, some=rows: add(map(f, some))
        cut = lambda f, *k, some=rows: {g: of(f, x) for g, x in by(some, *k).items()}
        # ---- profit: the price and the cost of one piece, times the pieces
        for q in ("กำไรรวมเท่าไร", "กำไรทั้งหมดเท่าไหร่", "ขอกำไรรวมหน่อยครับ"):
            c, a = expect(q, [of(profit)]) or (None, None)
            t(f"{q}: what it was made of is said", a and all(w in a["title"] for w in ("ราคาขาย", "ต้นทุน", "จำนวน")), a and a["title"])
            t(f"{q}: rows without a cost are told", a and (all(x["c"] is not None for x in rows) or any("ต้นทุน" in n and "ไม่มีตัวเลข" in n for n in a["notes"])), a and a["notes"])
            t(f"{q}: another expense that was not taken off is told", a and any("ค่าส่ง" in n for n in a["notes"] + c["told"]), a and a["notes"])
        expect("กำไรแยกตามสาขา", [of(profit)], [cut(profit, shop)])
        expect("กำไรของตรังแยกรายเดือน", [of(profit, [a for a in rows if a["s"] == "ตรัง"])], [cut(profit, month, some=[a for a in rows if a["s"] == "ตรัง"])])
        c, a = expect("สาขาไหนกำไรมากที่สุด", [of(profit)]) or (None, None)
        best = cut(profit, shop); t("which shop has the most profit", a and a["first"] == [max(best, key=best.get)[0]], a and a.get("first"))
        # ---- a difference that is spelled out
        c = asks("ราคาขายลบต้นทุน", "จำนวน")
        unit = next((o["mean"] for o in c.get("options", []) if "จำนวน" not in o["label"]), None); whole = next((o["mean"] for o in c.get("options", []) if "จำนวน" in o["label"]), None)
        t("ราคาขายลบต้นทุน: of one piece or of all", unit and whole, c)
        if unit and whole:
            expect("ราคาขายลบต้นทุน", [of(profit)], given={c["ask"]: whole})
            expect("ราคาขายลบต้นทุน", [of(lambda a: None if a["c"] is None else a["p"] - a["c"])], given={c["ask"]: unit})
        # ---- two groupings
        two = cut(qty, shop, month)
        for q in ("รวมจำนวนแยกตามสาขาและเดือน", "รวมจำนวนแยกตามสาขา แยกรายเดือน", "จำนวนรวมตามสาขากับเดือน"):
            expect(q, [of(qty)], [two])
        expect("กำไรแยกตามเดือนและสินค้า", [of(profit)], [cut(profit, month, goods)])
        expect("มีกี่รายการแยกตามสินค้าและสาขา", [len(rows)], [{k: len(v) for k, v in by(rows, goods, shop).items()}])
        c, a = answer("รวมจำนวนแยกตามสาขาและเดือน")
        t("the sum of each first group", a and alike({(x["name"],): num(x["parts"][0]["value"]) for x in a["outer"]}, cut(qty, shop)), a and a.get("outer"))
        c, a = answer("แต่ละเดือนสาขาไหนจำนวนรวมมากที่สุด")
        want = {}
        for (m, s), v in cut(qty, month, shop).items():
            want.setdefault(m, {})[s] = v or 0
        t("the most within each month", a and {(x["a"], x["b"]) for x in a["groups"] if x.get("top")} == {(m, s) for m, v in want.items() for s, y in v.items() if y == max(v.values())}, a and [(x["a"], x["b"], x.get("top")) for x in a["groups"]] or c)
        asks("รวมจำนวนแยกตามสาขา สินค้า และเดือน")
        # ---- several figures
        v = [a["n"] for a in rows if a["n"] is not None]
        expect("รวมจำนวนและรวมค่าส่ง", [sum(v), of(lambda a: a["x"])])
        expect("รวมจำนวนและค่าส่ง แยกตามสาขา", [sum(v), of(lambda a: a["x"])], [cut(qty, shop), cut(lambda a: a["x"], shop)])
        expect("จำนวนสูงสุดและต่ำสุด", [max(v), min(v)])
        expect("จำนวนรวมและเฉลี่ย", [sum(v), sum(v) / len(v)])
        expect("จำนวนรวมกับค่าส่งเฉลี่ย", [sum(v), sum(a["x"] for a in rows) / len(rows)])
        expect("รวมจำนวนและเฉลี่ยค่าส่ง", [sum(v), sum(a["x"] for a in rows) / len(rows)])
        expect("มีกี่รายการ และจำนวนรวมเท่าไร", [len(rows), sum(v)])
        expect("จำนวนรวมและกำไรรวม แยกตามเดือน", [sum(v), of(profit)], [cut(qty, month), cut(profit, month)])
        expect("จำนวนรวม ค่าส่งรวม และกำไรรวม", [sum(v), of(lambda a: a["x"]), of(profit)])
        money = of(lambda a: None if a["n"] is None else a["n"] * a["p"])
        expect("รวมจำนวนและยอดขาย", [sum(v), money])
        expect("ยอดขายและกำไร", [money, of(profit)])
        # ---- one against the other
        for q in ("จำนวนรวมของตรังต่างจากกระบี่เท่าไร", "เทียบจำนวนรวมตรังกับกระบี่"):
            some = [a for a in rows if a["s"] in ("ตรัง", "กระบี่")]; g = cut(qty, shop, some=some)
            c, a = expect(q, [of(qty, some)], [g]) or (None, None)
            t(f"{q}: the difference", a and same(num(a["gap"]["value"]), abs(g["ตรัง",] - g["กระบี่",])), a and a.get("gap"))
        # ---- figures that each have a condition of their own are two questions, never one sum of both
        c, a = answer("จำนวนรวมของตรัง และค่าส่งรวมของกระบี่")
        t("two figures, each with its own shop", a is None and len(c.get("split", [])) == 2, (c, a and figures(a)))
        got = [answer(q)[1] for q in c.get("split", [])]
        t("each part has its own answer", all(got) and [figures(x)[0] for x in got] == [of(qty, [a for a in rows if a["s"] == "ตรัง"]), of(lambda a: a["x"], [a for a in rows if a["s"] == "กระบี่"])], [x and figures(x) for x in got])
        # ---- the rows and the workbook of several figures
        c, a = answer("รวมจำนวนและรวมค่าส่ง"); b = call("workbook", "รวมจำนวนและรวมค่าส่ง", "ร้าน.csv", [])
        import base64
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(b["ok"]["file"]))) if "ok" in b else None
        one = z and z.read("xl/worksheets/sheet1.xml").decode()
        t("the workbook has a formula for each figure, with the same value", one and [float(x) for x in re.findall(r"<f>[^<]+</f><v>([^<]+)</v>", one)] == [sum(v), of(lambda a: a["x"])], b.get("no") or one)
        c, a = answer("กำไรแยกตามสาขาและเดือน"); b = call("workbook", "x", "ร้าน.csv", [])
        t("the workbook of two groupings", "ok" in b, b)
        call("ask", c.get("c") or {}); n_ = call("near", 1000, 1).get("ok", {"sum": None, "rows": []})
        n_["sum"] = n_["sum"] or "0"
        t("the rows give the figure again", same(num(n_["sum"]), of(profit)) and same(sum(num(x["value"]) for x in n_["rows"] if x.get("on")), of(profit)), n_["sum"])
    # ---- sums of a row: no quantity to multiply by
    import papers  # what an AI would count for a text, kept under what two of them did count (33 and 40, 102 and 86)
    for text, least in (("14. การลาป่วย\nพนักงานลาป่วยได้ตามจริง ถ้าลาป่วยตั้งแต่ 3 วันทำงานขึ้นไป ต้องยื่นใบรับรองแพทย์\n", 33), ("วันที่,สาขา,สินค้า,จำนวน,ราคาต่อหน่วย,ยอดขาย\n24/1/2569,ตรัง,ขนมปัง,32,60,1920\n20/1/2569,ตรัง,นมสด,23,45,1035\n10/3/2569,ตรัง,ขนมปัง,39,80,3120\n", 86)):
        t("tokens of a text: not over what was counted, not far under", .5 * least < papers.weigh(text) <= least, papers.weigh(text))
    rows = [("ตรัง", 500, 200, 20), ("กระบี่", 300, 350, 10), ("ตรัง", 120, 20, 30)]
    call("open", write("บัญชี.csv", ["สาขา", "รายรับ", "รายจ่าย", "ค่าส่ง"], rows))
    for q in ("รายรับลบรายจ่าย", "รายรับหักรายจ่าย", "ผลต่างรายรับกับรายจ่าย", "กำไรรวม", "รายรับ - รายจ่าย", "รายรับมากกว่ารายจ่ายเท่าไร"):
        expect(q, [350])
    expect("รายรับลบรายจ่ายลบค่าส่ง", [290]); expect("รายจ่ายบวกค่าส่ง", [630]); expect("รายรับลบรายจ่ายเฉลี่ย", [350 / 3]); expect("รายรับลบรายจ่าย แยกตามสาขา", [350], [{("ตรัง",): 400, ("กระบี่",): -50}])
    expect("รวมรายรับ รายจ่าย และค่าส่ง", [920, 570, 60])
    asks("รายรับ รายจ่าย รวมกันเท่าไร")
    asks("สาขาที่รายรับมากกว่ารายจ่าย")
    # ---- typed in ways that were wrong or silent when they were first tried
    rows = [("1/1/2569", "ตรัง", "ชาเย็น", 3, 30, 12, 5), ("2/1/2569", "กระบี่", "หมูปิ้ง", 5, 20, 9, 6), ("3/2/2569", "ตรัง", "หมูปิ้ง", 2, 20, 9, 7), ("4/2/2569", "ภูเก็ต", "ชาเย็น", 4, 30, 12, 8), ("9/3/2569", "กระบี่", "ชาเย็น", 1, 30, 12, 8)]
    call("open", write("เล็ก.csv", ["วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาขาย", "ต้นทุน", "ค่าส่ง"], rows))
    asks("กำไรกี่เปอร์เซ็นต์", "ร้อยละ"); asks("ยอดขายกี่ชิ้น", "จำนวน")
    c, a = expect("กำไรหักค่าส่ง", [187]); t("a cost that was taken off is not told as left", not any("ยังไม่ได้หัก" in x for x in c["told"]), c["told"])
    expect("ขายได้กี่ชิ้นและได้เงินเท่าไร", [15, 380]); expect("ยอดขายและกำไร", [380, 221])
    c = asks("สรุปยอดขาย ต้นทุน และกำไร", "ต้นทุน"); expect("สรุปยอดขาย ต้นทุน และกำไร", [380, 159, 221], given={c["ask"]: c["options"][0]["mean"]})
    c, a = expect("ยอดขายเดือนมกราคมต่างจากกุมภาพันธ์เท่าไร", [350]); t("two months against each other", a.get("gap") == {"value": "30", "more": "ม.ค. 2569", "less": "ก.พ. 2569"}, a.get("gap"))
    c, a = answer("รวมจำนวนตรังและรวมจำนวนกระบี่"); t("one sum of two shops is never given for two sums", c.get("split") == ["รวมจำนวนตรัง", "รวมจำนวนกระบี่"], c)
    expect("รวมจำนวนตรังและกระบี่", [11]); expect("กำไรต่อสาขาต่อเดือน", [221])
    # ---- what can't be worked out is told
    call("open", write("ไม่มีทุน.csv", ["สินค้า", "จำนวน", "ราคาขาย"], [("ก", 1, 20), ("ข", 2, 30)]))
    asks("กำไรรวมเท่าไร", "ต้นทุน")
    call("open", write("คนละเงิน.csv", ["สินค้า", "ยอดขาย (บาท)", "ต้นทุน (USD)"], [("กา", 100, 2), ("ขา", 200, 3)]))
    c, a = answer("กำไรรวมเท่าไร"); t("baht less dollars is refused", a is None or "no" in a, (c, a))
    call("open", write("ปน.csv", ["สินค้า", "จำนวน", "ราคาขาย", "ต้นทุนรวม"], [("กา", 2, 100, 50), ("ขา", 3, 200, 90)]))
    c = asks("กำไรรวมเท่าไร", "ต้นทุนรวม")
    some = [answer("กำไรรวมเท่าไร", {c["ask"]: o["mean"]})[1] for o in c.get("options", [])]
    t("a price of one piece and a cost of the row: the right way is among the choices", any(x and "parts" in x and figures(x) == [660] for x in some), c)
    call("open", write("มีกำไร.csv", ["สาขา", "รายรับ", "รายจ่าย", "กำไร"], [("ตรัง", 500, 200, 290), ("กระบี่", 90, 20, 60)]))
    expect("กำไรรวมเท่าไร", [350])
    # ---- two tables
    r = random.Random(9); price = {f"A{i:02}": (10 * i + 5, 4 * i + 1, r.choice(("เครื่องดื่ม", "ของทอด"))) for i in range(1, 9)}
    sold = [(f"{r.randint(1, 28)}/{r.randint(1, 3)}/2569", r.choice(("ตรัง", "กระบี่")), r.choice([*price, "A99"]), r.randint(1, 9)) for _ in range(50)]
    two = [("ขาย", [["วันที่", "สาขา", "รหัสสินค้า", "จำนวน"], *sold]), ("สินค้า", [["รหัสสินค้า", "ราคาขาย", "ต้นทุน", "หมวด"], *[(k, *v) for k, v in price.items()]])]
    of = lambda f, some=sold: sum(f(x) for x in some if x[2] in price)
    for how in ("sheets", "files"):
        a = call("open", xlsx("สองชีต.xlsx", two)) if how == "sheets" else call("open", [write(f"{n}.csv", x[0], x[1:]) for n, x in two])
        t(f"{how}: both open", "ok" in a, a)
        t(f"{how}: a column of the one table stays a question to it", (answer("รวมจำนวนเท่าไร")[1] or {}).get("parts", [{}])[0].get("value") == str(sum(x[3] for x in sold)), answer("รวมจำนวนเท่าไร"))
        c, a = expect("ยอดขายรวมเท่าไร", [of(lambda x: x[3] * price[x[2]][0])]) or (None, None)
        t(f"{how}: the codes that the other table lacks are told", a and any("A99" in n for n in a["notes"]), a and a["notes"])
        t(f"{how}: that two tables were put together is told", a and any("รหัสสินค้า" in n for n in a["notes"]), a and a["notes"])
        expect("กำไรรวมแยกตามหมวด", [of(lambda x: x[3] * (price[x[2]][0] - price[x[2]][1]))], None)
        expect("จำนวนรวมของเครื่องดื่ม", [of(lambda x: x[3] * (price[x[2]][2] == "เครื่องดื่ม"))])
        expect("จำนวนรวมของเครื่องดื่มสาขาตรัง", [of(lambda x: x[3] * (price[x[2]][2] == "เครื่องดื่ม" and x[1] == "ตรัง"))])
        link = next((i for i in range(6) if "ok" in call("ask", {"table": i, "op": "count", "col": None, "where": [{"col": "สาขา", "how": "in", "values": ["ตรัง"]}, {"col": "หมวด", "how": "in", "values": ["ของทอด"]}]})), None)
        t(f"{how}: a price that comes back with every row is never added up", link is not None and "no" in call("ask", {"table": link, "op": "sum", "col": "ราคาขาย", "where": []}), link)
    twice = [two[0], ("สินค้า", [*two[1][1], ["A01", 999, 1, "ของทอด"]])]
    call("open", xlsx("รหัสซ้ำ.xlsx", twice)); c, a = answer("ยอดขายรวมเท่าไร")
    t("a code with two prices: no figure", a is None or "no" in a, (c, a and a.get("parts")))
    print("\n".join(bad[:25])); print(f"more: {good} right, {len(bad)} wrong"); sys.exit(bool(bad))
