"""Asks a real second AI 30 questions about made-up Word and PDF files, through thai saver only. With the word new, third or fourth: 30 other questions each (documents_key2.py and files2, and so on).

    TYPHOON_API_KEY=... python tests/typhoon/documents.py thai-saver OUT_FOLDER
Without a key nothing is sent. One request a question, up to three when the first finds nothing, and one more when the service stays silent for 30 seconds. With the word sealion or gemini that one is asked instead, with its own key. With the word nocheck the short second request about the answer is left out: the same questions with and without it tell what it is worth. The key (documents_key.py) was written before the round. Writes documents.json.
"""
import importlib, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), "scripts"), HERE]; sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
import ask, wrap
# fourth, fifth and sixth were written by a session that had not seen the word lists of the code; the fifth and the sixth are added only for their rounds
SETS = {"new": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}
N = next((SETS[x] for x in sys.argv[3:] if x in SETS), 1)
FILES = "files" + ("" if N == 1 else str(N))
if not os.path.isdir(os.path.join(HERE, FILES)):
    sys.exit(f"NOT RUN: there is no {FILES} here. Nothing was sent")
ASK = importlib.import_module("documents_key" + ("" if N == 1 else str(N))).ASK
from api import KNOWN
SERVICE = next((x for x in sys.argv[3:] if x in KNOWN), "typhoon")
wrap.CHECK = "nocheck" not in sys.argv[3:]
PAUSE = KNOWN[SERVICE]["gap"]

NO = r"ไม่มี|ไม่พบ|ไม่เจอ|ไม่ปรากฏ|ไม่ได้ระบุ|ไม่ได้บอก|หาไม่|ไม่ได้กล่าว|ไม่ทราบ"


def judge(text, want, question):
    """right, or silent: also when it says that the document does not tell though it does"""
    text = text.split("คำเตือน: ตัวเลข")[0]
    if want is None:
        return "right" if re.search(NO, text) else "silent"
    text = re.sub(r"ไม่ได้\s*(?:ระบุ|กล่าว|บอก|ใช้คำ|พูดถึง|เขียน)|ไม่(?:พบ|มีข้อมูล|เจอ)", " ", text)  # "the document does not say" is no "no" to the question
    got = wrap.numbers(text)
    held = lambda w: wrap.numbers(w) <= got if re.fullmatch(r"[\d.,]+", w) else w.replace(" ", "") in text.replace(" ", "")
    return "right" if all(any(map(held, some)) for some in want) else "silent"


def main():
    out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
    first, name = wrap.setup(["--api", SERVICE])
    if not first._key:
        print(f"NOT RUN: no key in {name}. Nothing was sent"); return 0
    os.chdir(os.path.join(HERE, FILES)); all_ = []
    for id_, file, q, want, place in ASK:
        api, _ = wrap.setup(["--api", SERVICE]); talk, lines, at = wrap.Talk(api), [], time.time()
        try:
            text, lines = wrap.respond([file, q], api, talk=talk); verdict = "no answer" if "ยังไม่ตอบ จึงแสดง" in text else judge(re.split(r"\n\nข้อความในเอกสาร \[", text)[0], want, q)
            if verdict == "silent" and "เอกสารเขียนต่อว่า" in text and judge(text, want, q) == "right":
                verdict = "right, completed"  # the AI left it out, code shows it under the quote: told apart, for the reader to judge
            if text.startswith("ยังไม่แน่ใจคำตอบนี้"):
                verdict = "right, doubted" if verdict == "right" else "wrong, warned"
        except ValueError as e:
            text, verdict = str(e), "no answer"
        cited = want is None or bool(re.search(r"หน้า\s*\d", text) if file.endswith("pdf") else re.search(place, text))
        all_.append(dict(checked=wrap.CHECK, id=id_, file=file, question=q, want=want, place=place, verdict=verdict, cited=cited, model=api.model, requests=api.asked, slow_retry=not talk.spare, why=talk.why, **api.used, seconds=round(time.time() - at, 1), whole=ask.tokens(ask.joined(ask.load(file)[0][1])), answer=text, sent=lines))
        print(id_, verdict, "cited" if cited else "NO PLACE", api.used, api.asked, "requests", "RETRY" if not talk.spare else "", all_[-1]["seconds"], "s |", q, "|", " / ".join(text.split("\n")), flush=True); time.sleep(PAUSE)
    with open(os.path.join(out, ("" if SERVICE == "typhoon" else SERVICE + "-") + ("" if wrap.CHECK else "nocheck-") + "documents" + next((f"-{w}" for w, n in SETS.items() if n == N), "") + ".json"), "w", encoding="utf-8") as f: json.dump(all_, f, ensure_ascii=False, indent=1)
    print(sum(r["verdict"] == "right" for r in all_), "right,", sum(r["cited"] for r in all_), "with their place, of", len(all_), "| first try", sum(not r["slow_retry"] and r["verdict"] != "no answer" for r in all_), "| tokens", sum(r["prompt"] + r["completion"] for r in all_), "whole files", sum(r["whole"] for r in all_))
    return 0


if __name__ == "__main__":
    sys.exit(main())
