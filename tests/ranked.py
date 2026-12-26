# -*- coding: utf-8 -*-
"""Which passages of a Word or PDF file stand closest to a question, the closest first. For measuring; the skill does not use it.

    python3 tests/ranked.py thai-saver FILE QUESTION [N] [--json]
N passages (5 when not given; 0 for all). --json: [{"rank", "score", "place", "headings", "pages", "table", "text"}], text in full.
In a program: import ranked; ranked.passages(FILE, QUESTION, N). A question that names a place by number (ข้อ 12, หน้า 5) gives that place in its own order, score 0.
"""
import json, os, sys


def passages(file, question, n=5):
    import ask, paper
    doc = ask.load(file)[0][1]
    pool, named = paper.asked_place(doc, question)
    if named:
        found = [(0, p) for p in pool or []]
    else:
        found = paper.order(doc, question)[2]
    return [{"rank": i + 1, "score": round(s, 2), "place": doc.place(p), "headings": list(p.heads), "pages": [p.first, p.last], "table": p.rows is not None, "text": doc.words(p)} for i, (s, p) in enumerate(found[:n or None])]


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
    for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
    words = [w for w in sys.argv[2:] if w != "--json"]
    out = passages(words[0], words[1], int(words[2]) if len(words) > 2 else 5)
    print(json.dumps(out, ensure_ascii=False, indent=1) if "--json" in sys.argv else "\n".join(f"{r['rank']}. {r['score']} [{r['place']}] {' '.join(r['text'].split())[:160]}" for r in out))
