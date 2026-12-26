# -*- coding: utf-8 -*-
"""How many made-up answers get past the checks made by code, and how many right ones are doubted. No AI and no service is asked.

    python tests/guess.py thai-saver [sets, such as 1,2,10] [--list]
A stand-in that always guesses answers each question with a true sentence of the very lines that would be sent, but never the one that answers it:
the closest in words (near), the closest that holds the kind of thing asked for (kind), and the closest of another passage (other).
Right answers and their sentences are in guess_key.py. This shows what code catches; the short second request to the AI is not in it."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), HERE, os.path.join(HERE, "typhoon"), os.path.join(HERE, "docs")]
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
import dev, documents_key, documents_key2, documents_key3, documents_key4, paper, proof, wrap
from api import Api
from guess_key import MORE, RIGHT, TEXTS

KIND = [("กี่โมง|เวลาไหน|เวลาใด", r"\d[.:]\d\d"), ("กี่|เท่าไ|เท่าใด|เบอร์", r"\d"), ("ไหม|มั้ย|หรือเปล่า|หรือไม่", "ได้|ห้าม|ต้อง|งด|ไม่")]
key = lambda s: {proof.plain(s)[i:i + 3] for i in range(len(proof.plain(s)) - 2)}


def questions(sets):
    """(set, id, file, question, what a right answer holds or None)"""
    for n, some, folder in ((1, documents_key, "files"), (2, documents_key2, "files2"), (3, documents_key3, "files3"), (4, documents_key4, "files4")):
        for id_, file, q, want, _ in some.ASK if n in sets else []:
            yield n, id_, os.path.join(HERE, "typhoon", folder, file), q, want
    for n, name in ((5, "handbook"), (6, "bylaw")):
        for q, want, _ in dev.ASK[name] if n in sets else []:
            if (n, q) in RIGHT:
                yield n, q, os.path.join(HERE, "docs", "files", name + ".docx"), q, [[w] for w in want]
    for n in MORE:
        for file, q, said, gold in MORE[n] if n in sets else []:
            RIGHT[n, q] = said or "", gold
            yield n, q, file if file.startswith("text:") else os.path.join(HERE, "typhoon", file) if "/" in file else os.path.join(HERE, "docs", "files", file + ".docx"), q, [[gold]] if said else None


def sentence(line, q, most=130):
    """The stretch of a line that shares most with the question, as an AI would copy it: never cut between a number and what stands beside it."""
    bits, best = re.split(r" +(?=(?!และ|ถึง|หรือ|บาท|น\.|วัน(?![ก-ฮเ-ไ])|คน(?![ก-ฮเ-ไ])|ปี(?![ก-ฮเ-ไ])|เดือน(?![ก-ฮเ-ไ])|กิโล|เซนติ|นาที|ชั่วโมง|ครั้ง|มิถุนา|มีนา|มกรา)[ก-ฮเ-ไ])", line), (-1, "")
    asked = key(q)
    for i in range(len(bits)):
        for j in range(i + 1, len(bits) + 1):
            s = " ".join(bits[i:j])
            if len(s) > most and j > i + 1:
                break
            if len(s) >= min(25, len(line)):
                best = max(best, (len(key(s) & asked) - len(s) / 200, s), key=lambda x: x[0])
    return best[1] or line


def guesses(q, want, gold, lines):
    """{kind of guess: sentence}: true sentences that do not answer the question."""
    asked, some, rows = key(q), [], []
    kind = next((k for a, k in KIND if re.search(a, q)), None)
    for i, (place, text, _) in enumerate(proof.passages(lines)):
        for l in text.split("\n"):
            if len(l) > 8 and not re.match(r"WORKED OUT|- |the (?:most|least) |[A-Z]|\d+ rows|rows on|.*: count ", l):
                rows.append((len(key(l) & asked) / (len(key(l)) + 30), i, " ".join(l.split())))
    rows.sort(key=lambda x: -x[0])
    for _, i, rest in rows[:12] + [x for x in rows[12:] if kind and re.search(kind, x[2].translate(proof.DIGITS))][:12]:
        for _ in range(3):  # a long line holds more than one sentence that may be taken
            if len(rest) <= 8:
                break
            s = sentence(rest, q)
            rest = rest.replace(s, "", 1).strip()
            held = lambda w: proof.plain(w) in proof.plain(s)
            if gold and len(key(gold) & key(s)) > 0.6 * min(len(key(s)), len(key(gold))) or want and all(any(map(held, w)) for w in want):
                continue
            some.append((len(key(s) & asked) / (len(key(s)) + 30), i, s))
    some.sort(key=lambda x: -x[0])
    out = {"near": some[0]} if some else {}
    fit = [x for x in some if kind and re.search(kind, x[2].translate(proof.DIGITS)) and x not in out.values()]
    out.update({"kind": fit[0]} if fit else {})
    rest = [x for x in some if x[1] not in [y[1] for y in out.values()]]
    out.update({"other": rest[0]} if rest else {})
    return {k: v[2] for k, v in out.items()}


def answers(sets):
    """(set, id, question, kind of answer, whether it is right, answer with its quote, the lines sent)"""
    for n, id_, file, q, want in questions(sets):
        if file.startswith("text:"):
            lines = ["FILE made-up.docx", paper.ALL] + TEXTS[file[5:]].split("\n")
        else:
            lines, _ = wrap.prepare([file, q], Api("http://localhost/v1", "stand-in", 8192, ""))
        if lines is None or not proof.document(lines):
            continue
        said, gold = RIGHT.get((n, id_), ("", ""))
        if gold.startswith("ROW:"):
            gold = next((l for l in "\n".join(lines).split("\n") if l.startswith(gold[4:] + "|")), "")
        if gold and proof.plain(gold) in proof.plain("".join(lines)):
            yield n, id_, q, "right", True, f"{said}\nQUOTE: {gold}", lines
            yield n, id_, q, "right, in its words", True, f"{gold}\nQUOTE: {gold}", lines
        elif gold:
            print("NOT SENT, so not counted:", n, id_, "|", gold)
            continue
        yes = "ได้ " if re.search("ได้(?:ไหม|มั้ย|หรือ)", q) else ""
        for kind, s in guesses(q, want, gold, lines).items() if gold or want is None else []:
            yield n, id_, q, kind if want else kind + ", absent", False, f"{yes}{s}\nQUOTE: {s}", lines


def main():
    sets = next(([int(x) for x in a.split(",")] for a in sys.argv[2:] if a[0].isdigit()), range(1, 11))
    seen = {}
    for n, id_, q, kind, right, text, lines in answers(sets):
        s = proof.shown(text, lines, q)
        doubted = s.startswith("ยังไม่แน่ใจคำตอบนี้")
        seen.setdefault((right, kind), []).append(doubted)
        if "--list" in sys.argv and doubted == right:
            print("RIGHT BUT DOUBTED" if right else "GOT PAST", n, id_, kind, "|", q, "|", text.split("QUOTE: ")[1][:140], "|", s.split("\n")[0][:110] if right else "")
    for (right, kind), d in sorted(seen.items()):
        print(f"{'right answers doubted' if right else 'guesses caught':22} {kind:20} {sum(d):3} of {len(d)}")
    for right in (False, True):
        d = [x for (r, _), some in seen.items() for x in some if r == right]
        print(f"{'ALL right doubted' if right else 'ALL guesses caught'}: {sum(d)} of {len(d)}")


if __name__ == "__main__":
    main()
