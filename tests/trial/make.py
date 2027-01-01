"""Locked small tables for step 2: 60 WikiTableQuestions and 30 TAT-QA tables, none of them in the round of 100. Public data, kept out of the repository."""
import sys, json, random, csv, io
import bank
from bank import get, csv_text
used = {b["src"] for b in bank.BANK if "src" in b}; old = {b["text"] for b in bank.BANK}
r = random.Random(70103); out = []; seen = set()
rows = [l.split("\t") for l in get("wtq", "data/pristine-unseen-tables.tsv").split("\n")[1:] if l.strip()]; r.shuffle(rows)
for i, q, c, want in rows:
    if c in seen: continue
    seen.add(c); text = csv_text(list(csv.reader(io.StringIO(get("wtq", c)), escapechar="\\", doublequote=False)))
    if text in old: continue
    out.append(dict(set="wtq", src=i, text=text, q=q, gold=want.split("|")))
    if len(out) == 60: break
D = json.loads(get("tat", "dataset_raw/tatqa_dataset_dev.json")); Z = [(d, z) for d in D for z in d["questions"] if z["answer_from"] == "table"]; r.shuffle(Z); seen = set()
for d, z in Z:
    text = csv_text(d["table"]["table"])
    if d["table"]["uid"] in seen or text in old: continue
    seen.add(d["table"]["uid"]); a = z["answer"] if isinstance(z["answer"], list) else [z["answer"]]
    out.append(dict(set="tatqa", src=z["uid"], text=text, q=z["question"], gold=[str(x) for x in a], scale=z["scale"]))
    if len(out) == 90: break
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False); print(len(out))
