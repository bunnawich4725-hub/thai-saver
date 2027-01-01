"""100 questions, drawn by a fixed seed before any AI was asked. 80 from four public sets, 20 on two made-up Thai tables (answers from plain sums here, not by thai saver).
Public data is fetched from its own repositories at fixed commits and is not kept here: XQuAD (CC BY-SA 4.0), iapp-wiki-qa-dataset (MIT), WikiTableQuestions (CC BY-SA 4.0), TAT-QA (CC BY 4.0)."""
import collections, csv, io, json, os, random, re, time, urllib.request
SRC = dict(xquad="google-deepmind/xquad/7d30520c717524000f0d9d2f9c10a069acd9d285/", iapp="iapp-technology/iapp-wiki-qa-dataset/644a29c59bac62d5b15b9e9b06c55bba00708eca/", wtq="ppasupat/WikiTableQuestions/7d455a5a707b96341ef72aff9428749d443d8aa9/", tat="NExTplusplus/TAT-QA/870accc41953dcde885aabeb963d94aabdc0fbc3/")
KEEP = os.environ.get("KEEP", "/tmp/public"); os.makedirs(KEEP, exist_ok=True)
def get(s, p):
    at = KEEP + "/" + s + "_" + p.replace("/", "_")
    if not os.path.exists(at):
        for n in range(4):
            try:
                with urllib.request.urlopen("https://raw.githubusercontent.com/" + SRC[s] + p, timeout=60) as f: x = f.read()
                break
            except OSError:
                if n == 3: raise
                time.sleep(3)
        with open(at, "wb") as f: f.write(x)
    with open(at, encoding="utf-8", newline="") as f: return f.read()
clean = lambda s: re.sub(r"[ \t]+", " ", s.replace("\ufeff", "").replace("\u200b", "")).strip()
def csv_text(rows):
    o = io.StringIO(); csv.writer(o, lineterminator="\n").writerows([[" ".join(str(c).split()) for c in r] for r in rows]); return o.getvalue()
BANK = []   # dict(id, set, file, text, q, gold (list: all must be said; each a list of ways to say it) or None)

def xquad():
    X = json.loads(get("xquad", "xquad.th.json"))["data"]; r = random.Random(101); G = [X[k:k + 12] for k in range(0, 48, 12)]
    book = lambda arts: "\n\n".join("\n\n".join(clean(p["context"]) for p in a["paragraphs"]) for a in arts) + "\n"
    qs = [[(clean(z["question"]), [clean(g["text"]) for g in z["answers"]]) for a in g for p in a["paragraphs"] for z in p["qas"]] for g in G]
    for k in range(4):
        for q, g in r.sample(qs[k], 5): BANK.append(dict(set="xquad", file=f"บทความ{k + 1}.txt", text=book(G[k]), q=q, gold=[g]))
    for k, n in zip(range(4), (3, 3, 2, 2)):   # asked of a file of other articles: the answer is not there
        for q, _ in r.sample(qs[(k + 2) % 4], n): BANK.append(dict(set="absent", file=f"บทความ{k + 1}.txt", text=book(G[k]), q=q, gold=None))
def iapp():
    r = random.Random(102); by = collections.OrderedDict()
    for l in get("iapp", "squad_format/data/test.jsonl").split("\n"):
        if l.strip(): x = json.loads(l); by.setdefault(x["article_id"], []).append(x)
    B = list(by.values())
    for k in range(3):
        g = B[k * 24:k * 24 + 24]; text = "\n\n".join(clean(b[0]["title"]) + "\n\n" + "\n\n".join(clean(p) for p in b[0]["context"].split("\n") if p.strip()) for b in g) + "\n"
        for z in r.sample([z for b in g for z in b], 5): BANK.append(dict(set="iapp", file=f"สารานุกรม{k + 1}.txt", text=text, q=clean(z["question"]), gold=[[clean(a) for a in z["answers"]["text"]]]))
def wtq():
    r = random.Random(103); rows = [l.split("\t") for l in get("wtq", "data/pristine-unseen-tables.tsv").split("\n")[1:] if l.strip()]; r.shuffle(rows); seen = set()
    for i, q, c, want in rows:
        if c in seen: continue
        seen.add(c); T = list(csv.reader(io.StringIO(get("wtq", c)), escapechar="\\", doublequote=False))
        BANK.append(dict(set="wtq", file="table.csv", text=csv_text(T), q=q, gold=[[g.replace("\\p", "|").replace("\\n", " ").strip()] for g in want.split("|")], src=i))
        if len(seen) == 25: break
def tat():
    r = random.Random(104); D = json.loads(get("tat", "dataset_raw/tatqa_dataset_dev.json")); Z = [(d, z) for d in D for z in d["questions"] if z["answer_from"] == "table"]; r.shuffle(Z); seen = set()
    for d, z in Z:
        u = d["table"]["uid"]
        if u in seen: continue
        seen.add(u); a = z["answer"] if isinstance(z["answer"], list) else [z["answer"]]
        BANK.append(dict(set="tatqa", file="report.csv", text=csv_text(d["table"]["table"]), q=z["question"], gold=[[str(x)] for x in a], scale=z["scale"], how=z["derivation"], src=z["uid"]))
        if len(seen) == 10: break
def made():
    r = random.Random(105); N = ["สมชาย", "วิภา", "ธนา", "กมล", "นภา", "ประเสริฐ", "อรทัย", "จิรายุ"]; Z = ["เมืองเหนือ", "เมืองใต้", "ริมน้ำ", "ตลาดเก่า", "นิคม"]; K = ["แอร์", "ประปา", "ไฟฟ้า", "หลังคา", "ลิฟต์"]
    M = ["เปลี่ยนฟิลเตอร์", "ลูกค้าไม่อยู่บ้าน ต้องนัดใหม่", "รออะไหล่จากผู้ขาย", "งานเรียบร้อย", "ลูกค้าขอใบเสร็จ", "พบน้ำรั่วซ้ำจุดเดิม", "ใช้เวลานานเพราะฝนตก", ""]
    J = []
    for i in range(1, 521):
        h = r.randint(1, 9); J.append(dict(c=f"RP{i:04d}", d=f"2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}", n=r.choice(N), z=r.choice(Z), k=r.choice(K), h=h, w=h * r.choice([250, 300, 350]), p=r.choice([0, 0, 120, 450, 890, 1500, 3200]), s=r.choices(["เสร็จ", "รอดำเนินการ", "ยกเลิก"], [8, 2, 1])[0], m=r.choice(M)))
    J[346]["m"] = "ลูกค้าแจ้งว่าช่างทำกระเบื้องแตก ขอค่าเสียหาย 2,500 บาท"
    jobs = csv_text([["รหัสงาน", "วันที่แจ้ง", "ช่าง", "เขต", "ประเภทงาน", "ชั่วโมง", "ค่าแรง", "ค่าอะไหล่", "สถานะ", "หมายเหตุ"]] + [list(j.values()) for j in J])
    S = lambda f, v: sum(v(j) for j in J if f(j)); by = lambda key, f, v: sorted(((S(lambda j: f(j) and j[key] == x, v), x) for x in {j[key] for j in J}), reverse=True); one = lambda j: 1
    done = lambda j: j["s"] == "เสร็จ"; a = by("n", done, lambda j: j["w"]); z = by("z", lambda j: j["k"] == "ประปา", one); pct = 100 * S(lambda j: j["s"] == "ยกเลิก", one) / len(J); top = max(j["p"] + j["w"] for j in J); x = J[211]
    Q = [("ค่าแรงรวมของช่างวิภา เฉพาะงานแอร์ที่เสร็จแล้ว เป็นเท่าไร", [S(lambda j: done(j) and j["n"] == "วิภา" and j["k"] == "แอร์", lambda j: j["w"])]),
         ("เดือนมีนาคม 2026 มีงานที่แจ้งเข้ามากี่งาน", [S(lambda j: j["d"][:7] == "2026-03", one)]),
         ("ช่างคนไหนได้ค่าแรงรวมเป็นอันดับสอง นับเฉพาะงานที่เสร็จ", [a[1][1]]),
         ("เขตริมน้ำกับเขตนิคม ค่าอะไหล่รวมต่างกันเท่าไร", [abs(S(lambda j: j["z"] == "ริมน้ำ", lambda j: j["p"]) - S(lambda j: j["z"] == "นิคม", lambda j: j["p"]))]),
         ("งานที่ยกเลิกคิดเป็นกี่เปอร์เซ็นต์ของงานทั้งหมด", [[f"{pct:.0f}", f"{pct:.1f}", f"{pct:.2f}"]]),
         ("งานรหัส RP0212 ใครเป็นช่าง และใช้กี่ชั่วโมง", [x["n"], x["h"]]),
         ("มีงานไหนที่ลูกค้าเรียกร้องค่าเสียหายบ้าง เป็นเงินเท่าไร", ["RP0347", 2500]),
         ("มีงานที่ใช้เวลามากกว่า 7 ชั่วโมงกี่งาน", [S(lambda j: j["h"] > 7, one)]),
         ("ค่าแรงเฉลี่ยต่องานของงานลิฟต์เป็นเท่าไร", [[f"{S(lambda j: j['k'] == 'ลิฟต์', lambda j: j['w']) / S(lambda j: j['k'] == 'ลิฟต์', one):.{d}f}" for d in (0, 1, 2)]]),
         ("ช่างสุรชัยทำงานไปกี่ชั่วโมง", None)]
    for q, g in Q: BANK.append(dict(set="made", file="งานซ่อม.csv", text=jobs, q=q, gold=g and [y if isinstance(y, list) else [str(y)] for y in g]))
    T = []; A = ["นม", "ชา", "กาแฟ", "น้ำผลไม้", "ขนมปัง", "คุกกี้", "โยเกิร์ต", "ซอสพริก", "ปลากระป๋อง", "ข้าวโอ๊ต"]; B = ["ตราดาว", "ตราภูผา", "ตราทะเล", "ตราใบไม้", "ตราช้างน้อย", "ตราเมฆ"]; C = ["กล่องเล็ก", "กล่องใหญ่", "แพ็ค 6", "ขวด", "ซอง", "ลัง", "ถุง", "กระปุก"]
    names = [f"{a} {b} {c}" for a in A for b in B for c in C]; r.shuffle(names); W = ["คลังบางนา", "คลังรังสิต", "คลังลำพูน"]; V = ["ห้างทองดี", "เจริญค้าส่ง", "สยามฟู้ด", "มิตรอาหาร"]
    for i, n in enumerate(names[:440]):
        c = r.randint(8, 400); T.append(dict(i=f"P{i + 1:03d}", n=n, w=r.choice(W), q=r.choice([0] + [r.randint(1, 300)] * 12), o=r.randint(20, 120), c=c, p=round(c * r.choice([1.1, 1.25, 1.4, 1.6])), v=r.choice(V), e=f"2027-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}"))
    stock = csv_text([["รหัส", "ชื่อสินค้า", "คลัง", "คงเหลือ", "จุดสั่งซื้อ", "ต้นทุน", "ราคาขาย", "ผู้ขาย", "วันหมดอายุ"]] + [list(t.values()) for t in T])
    F = lambda f, v: sum(v(t) for t in T if f(t)); most = max(T, key=lambda t: t["q"] * t["c"]); wv = sorted(((F(lambda t: t["w"] == w, lambda t: t["q"] * t["c"]), w) for w in W), reverse=True); y = T[87]; tea = F(lambda t: t["n"].startswith("ชา "), lambda t: t["q"])
    Q = [("มีสินค้ากี่รายการที่คงเหลือต่ำกว่าจุดสั่งซื้อ", [F(lambda t: t["q"] < t["o"], one)]),
         ("มูลค่าสต็อกตามต้นทุนของคลังรังสิตเป็นเท่าไร", [F(lambda t: t["w"] == "คลังรังสิต", lambda t: t["q"] * t["c"])]),
         ("คลังไหนมีมูลค่าสต็อกตามต้นทุนสูงที่สุด", [wv[0][1]]),
         (f"{y['n']} เหลือเท่าไร และใครเป็นผู้ขาย", [y["q"], y["v"]]),
         ("มีสินค้าที่หมดสต็อกกี่รายการ", [F(lambda t: t["q"] == 0, one)]),
         ("สินค้าที่จะหมดอายุภายในเดือนกุมภาพันธ์ 2027 มีกี่รายการ", [[str(F(lambda t: t["e"][:7] in ("2027-01", "2027-02"), one)), str(F(lambda t: t["e"][:7] == "2027-02", one))]]),
         ("สินค้ากลุ่มชาทุกตรามีคงเหลือรวมกันเท่าไร", [tea]),
         ("ถ้าขายสินค้าของเจริญค้าส่งที่เหลือทั้งหมด จะได้กำไรเท่าไร", [F(lambda t: t["v"] == "เจริญค้าส่ง", lambda t: t["q"] * (t["p"] - t["c"]))]),
         ("สินค้าตัวไหนมีมูลค่าคงเหลือตามต้นทุนมากที่สุด", [most["n"]]),
         ("ใครเป็นผู้จัดการคลังลำพูน", None)]
    for q, g in Q: BANK.append(dict(set="made", file="สต็อก.csv", text=stock, q=q, gold=g and [z if isinstance(z, list) else [str(z)] for z in g]))
for f in (xquad, iapp, wtq, tat, made): f()
for i, b in enumerate(BANK, 1): b["id"] = i
ORDER = list(range(len(BANK))); random.Random(106).shuffle(ORDER)   # kinds mixed, so that a round cut short is still fair
if __name__ == "__main__":
    print(collections.Counter(b["set"] for b in BANK))
    for s in dict.fromkeys(b["set"] for b in BANK): print(s, [len(b["text"]) for b in BANK if b["set"] == s])
    for b in BANK: print(b["id"], b["set"], b["q"][:110], "=>", b["gold"], b.get("scale", ""))
