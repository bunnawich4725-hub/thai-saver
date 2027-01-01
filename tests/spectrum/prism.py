"""ต้นแบบทดลอง "ปริซึม": ถามหลายไฟล์ในครั้งเดียว ไม่ได้อยู่ในรุ่นหลัก ไม่ใช้ AI ไม่ใช้เน็ต
ใช้: python3 prism.py โฟลเดอร์สคริปต์ของthai-saver ไฟล์1 ไฟล์2 ... -- "คำถาม // ขอ=ยอดขาย แยก=สาขา"
สี = ชื่อไฟล์ เก็บเป็นคอลัมน์ในโค้ด  แสงขาว = ตารางรวม  ด่าน = เงื่อนไขทั่วไป 3 ข้อ ไม่ดูคำในคำถาม"""
import sys, os, csv, re, tempfile, contextlib
from collections import Counter
sys.dont_write_bytecode = True
TAG = "ไฟล์ต้นทาง"

def gates(got):
    """got: [(ชื่อไฟล์, [Sheet])] คืน (รวมไม่ได้เพราะ, ต้องบอก)"""
    from figures import norm
    stop, tell = [], []
    for n, s in got:
        if len(s) != 1 or not s[0].head:
            stop.append(f"{n}: has {len(s)} tables or no clear heading")
    if stop: return stop, tell
    # 1 ชนิดเดียวกัน: หัวคอลัมน์ชุดเดียวกันทุกไฟล์ (ลำดับต่างได้) หน่วยในหัวจึงต้องตรงด้วย
    heads = {n: {norm(h): h for h in s[0].head} for n, s in got}
    every = set().union(*heads.values())
    for n, h in heads.items():
        gone = [next(x[k] for x in heads.values() if k in x) for k in every - set(h)]
        if gone: stop.append(f"{n}: no column {', '.join(sorted(gone))}")
    titles = {n: " ".join(s[0].titles) for n, s in got}
    scale = {n: tuple(sorted(set(re.findall(r"พันบาท|หมื่นบาท|แสนบาท|ล้านบาท|ดอลลาร์|USD|thousand|million", t)))) for n, t in titles.items()}
    if len(set(scale.values())) > 1: stop.append("the titles name different money units: " + "; ".join(f"{n}: {' '.join(v) or '-'}" for n, v in scale.items()))
    if stop: return stop, tell
    # 2 ไม่ทับกัน: แถวที่เหมือนกันทุกช่องต้องไม่อยู่สองไฟล์
    order = sorted(every)
    bags = {n: Counter(tuple(norm(r[[norm(x) for x in s[0].head].index(k)]) for k in order) for r in s[0].rows) for n, s in got}
    names = list(bags)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            same = sum((bags[a] & bags[b]).values()); small = min(sum(bags[a].values()), sum(bags[b].values()))
            if same and same >= 0.5 * small: stop.append(f"{a} and {b}: {same} of {small} rows are the same")
            elif same: tell.append(f"{a} and {b} share {same} equal rows; counted in both")
    return stop, tell

def white(got, path):
    head = got[0][1][0].head
    from figures import norm
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow([TAG] + head)
        for n, (s,) in got:
            mine = [norm(x) for x in s.head]; at = [mine.index(norm(h)) if norm(h) in mine else None for h in head]  # ไม่มีด่าน: คอลัมน์ที่ขาดเป็นช่องว่าง เหมือน union ทั่วไป
            w.writerows([n] + ['' if i is None else r[i] for i in at] for r in s.rows)

def ask_many(scripts, files, words, gate=True):
    sys.path.insert(0, scripts) if scripts not in sys.path else None
    import reader, ask
    got = [(os.path.splitext(os.path.basename(p))[0], reader.tables(p)) for p in files]
    count = ["SPECTRUM of %d files, rows: %s" % (len(got), "; ".join(f"{n} {sum(len(s.rows) for s in ss)}" for n, ss in got))]
    warn = [f"{n}: {w}" for n, ss in got for s in ss for w in s.warn]
    stop, tell = gates(got) if gate else ([], [])
    if stop:  # แยกสี: ตอบทีละไฟล์ ไม่ให้ยอดรวม
        out = [count[0], "NOT ADDED UP across files, tell the user why: " + "; ".join(stop)]
        for p in files:
            out += ask.answer([p] + words).splitlines()
        return "\n".join(out)
    d = tempfile.mkdtemp(); p = os.path.join(d, "รวม.csv"); white(got, p)
    out = ask.answer([p] + words).splitlines()[1:]
    return "\n".join(count + out + tell + warn)

if __name__ == "__main__":
    i = sys.argv.index("--")
    print(ask_many(sys.argv[1], sys.argv[2:i], " ".join(sys.argv[i + 1:]).split()))
