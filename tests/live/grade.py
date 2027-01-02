"""grade.py [answers.json]: what the page does with each question alone, or with the plainer words of an AI, against the locked answers."""
import csv, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "web"), os.path.join(ROOT, "server"), os.path.join(ROOT, "thai-saver", "scripts")]
os.environ["ASK_TODAY"] = "2027-01-02"
import ais, bridge, made, plainer
call = lambda what, *g: json.loads(bridge.call(what, json.dumps(g, ensure_ascii=False)))
path = os.path.join(tempfile.mkdtemp(), "ขาย.csv")
with open(path, "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows([made.HEAD] + made.ROWS)
call("open", path)
MONTH = {"07": "ก.ค.", "08": "ส.ค.", "09": "ก.ย.", "10": "ต.ค.", "11": "พ.ย.", "12": "ธ.ค."}
def page(q):
    a = call("read", q, {})
    if "c" not in a.get("ok", {}): return "asked back", a.get("no") or a["ok"].get("say", ""), ""
    b = call("ask", a["ok"]["c"]); notes = a["ok"]["told"] + [f"ไม่ได้ใช้ {w}" for w in a["ok"]["unused"]]
    if "no" in b: return "refused", b["no"], ""
    r = b["ok"]; names = r.get("first") or []
    return "figure", (names, [p["value"] for p in r["parts"]], r["title"], r["says"], r.get("by")), notes
def right(want, got):
    names, parts, *_ = got
    if want is None: return False
    if isinstance(want, str): return len(names) == 1 and (names[0] == want or MONTH.get(want, "-") in names[0])
    return not names and any(p and abs(float(p.replace(",", "")) - want) < 0.006 for p in parts)
if __name__ == "__main__":
    given = json.load(open(sys.argv[1], encoding="utf-8")) if len(sys.argv) > 1 else None
    count, ASK = {}, made.ASK3 if 'third' in sys.argv else made.ASK2 if 'second' in sys.argv else made.ASK
    for i, (q, want) in enumerate(ASK):
        x = given[i].get("as") if given else q
        if x is None: kind, got, notes = "AI gave none", given[i].get("no"), ""
        else: kind, got, notes = page(x)
        mark = "right" if kind == "figure" and right(want, got) else "WRONG" if kind == "figure" else "right (none)" if want is None else kind
        count[mark] = count.get(mark, 0) + 1
        print(f"{i + 1:2} {mark:13} {q} => {x if given else ''} | {got} | want {want} | {notes} TOLD {(ais.differs(q, x) + plainer.lost(bridge.OPENED, q, x)) if given and x else ''}")
    print(count)
