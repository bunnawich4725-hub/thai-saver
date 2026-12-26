"""Asks a real second AI 30 questions about made-up Word and PDF files, through thai saver only. With the word new: 30 other questions (documents_key2.py, files2).

    TYPHOON_API_KEY=... python tests/typhoon/documents.py thai-saver OUT_FOLDER
Without a key nothing is sent. One request a question, up to three when the first finds nothing; a question that got no answer is asked once more at the end. The key (documents_key.py) was written before the round. Writes documents.json.
"""
import json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), HERE]; sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
import ask, wrap
if "new" in sys.argv[3:]:
    from documents_key2 import ASK
    FILES = "files2"
else:
    from documents_key import ASK
    FILES = "files"

NO = r"ไม่มี|ไม่พบ|ไม่เจอ|ไม่ปรากฏ|ไม่ได้ระบุ|ไม่ได้บอก|หาไม่|ไม่ได้กล่าว|ไม่ทราบ"


def judge(text, want, question):
    """right, or silent: also when it says that the document does not tell though it does"""
    if want is None:
        return "right" if re.search(NO, text) else "silent"
    text = re.sub(r"ไม่ได้\s*(?:ระบุ|กล่าว|บอก|ใช้คำ|พูดถึง|เขียน)|ไม่(?:พบ|มีข้อมูล|เจอ)", " ", text)  # "the document does not say" is no "no" to the question
    got = wrap.numbers(text)
    held = lambda w: wrap.numbers(w) <= got if re.fullmatch(r"[\d.,]+", w) else w.replace(" ", "") in text.replace(" ", "")
    return "right" if all(any(map(held, some)) for some in want) else "silent"


def main():
    out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
    first, name = wrap.setup([])
    if not first._key:
        print(f"NOT RUN: no key in {name}. Nothing was sent"); return 0
    os.chdir(os.path.join(HERE, FILES)); all_ = []
    again, asked = [], list(ASK)
    while asked:
        id_, file, q, want, place = one = asked.pop(0)
        api, _ = wrap.setup([]); lines, at = [], time.time()
        try:
            text, lines = wrap.respond([file, q], api); verdict = judge(text, want, q)
        except ValueError as e:
            text, verdict = str(e), "not run"
            if id_ not in again:
                again.append(id_); asked.append(one); print(id_, "no answer, asked again at the end:", text, flush=True); continue
        cited = want is None or bool(re.search(r"หน้า\s*\d", text) if file.endswith("pdf") else re.search(place, text))
        all_.append(dict(id=id_, twice=id_ in again, file=file, question=q, want=want, place=place, verdict=verdict, cited=cited, requests=api.asked, **api.used, seconds=round(time.time() - at, 1), whole=ask.tokens(ask.joined(ask.load(file)[0][1])), answer=text, sent=lines))
        print(id_, verdict, "cited" if cited else "NO PLACE", api.used, "|", q, "|", " / ".join(text.split("\n")), flush=True); time.sleep(0.4)
    with open(os.path.join(out, "documents-new.json" if FILES == "files2" else "documents.json"), "w", encoding="utf-8") as f: json.dump(all_, f, ensure_ascii=False, indent=1)
    print(sum(r["verdict"] == "right" for r in all_), "right,", sum(r["cited"] for r in all_), "with their place, of", len(all_), "| tokens", sum(r["prompt"] + r["completion"] for r in all_), "whole files", sum(r["whole"] for r in all_))
    return 0


if __name__ == "__main__":
    sys.exit(main())
