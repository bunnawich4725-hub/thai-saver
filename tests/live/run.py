"""One live round: thirty made-up questions, one made-up text translated, one summarised. One try each; stops before 45 requests or 85,000 tokens. The log is sealed."""
import json, os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "server"), os.path.join(ROOT, "thai-saver", "scripts")]
os.environ["THAI_SAVER_CACHE"] = "0"
import ais, api, job, made
from table import load
MOST, TOKENS = 50, 85000
api.WAITS, slept = (), [0]
def nap(s): slept[0] += s; time.sleep(s)
one = api.known("gemini"); one.sleep = nap
plain, lock = one.call, threading.Lock()
def call(*a, **k):
    with lock:
        if one.asked >= MOST or sum(one.used.values()) >= TOKENS: raise ValueError("the limit of this round is reached")
        return plain(*a, **k)
one.call = call
def tried(f):
    was = slept[0]
    had, start = dict(one.used), time.time()
    try: out = {"as": f()}
    except ais.Unread as e: out = {"as": None, "no": "unread: " + str(e)}
    except Exception as e: out = {"as": None, "no": f"{type(e).__name__}: {one.clean(e)}"[:400]}
    return {**out, "seconds": round(time.time() - start - (slept[0] - was), 1), "sent": one.used["prompt"] - had["prompt"], "got": one.used["completion"] - had["completion"]}
kinds = dict(zip(made.HEAD, ["date", "text", "text", "text", "text", "number", "number", "number", "text"]))
import first_words
now, answers, second = ais.READ, [], []
for words, some, got in ((first_words.READ, made.ASK, answers), (now, made.ASK2, second)):  # each set with the words it had before
    ais.READ = words
    for q, _ in some:
        a = tried(lambda: ais.read(one, q, list(kinds.items()), "2027-01-02"))
        got.append(a)
        if len(answers) == 3 and not any(x["as"] for x in answers) and all("Unread" not in str(x) and "unread" not in x["no"] for x in answers): sys.exit(json.dumps(answers, ensure_ascii=False))
out = {"answers": answers, "second": second}
if any(x["as"] for x in answers):
    job.API = one
    at = tempfile.mkdtemp()
    for name, kind in (("story.txt", "th"), ("rules.txt", "summary")):
        p = os.path.join(at, name)
        with open(os.path.join(HERE, name), encoding="utf-8") as f, open(p, "w", encoding="utf-8") as g:
            text = f.read(); g.write(text)
        if kind == "summary" and one.usual: (one.model, one.more), one.reads = one.usual, {}  # a job of its own in the service
        def whole():
            lines = job.translate(p, text, "แปลเป็นภาษาไทยทั้งไฟล์", False) if kind == "th" else job.job(p, load(p), "สรุปทั้งไฟล์", ask_big=False)
            new = [x for x in os.listdir(at) if x.startswith(name[:5] + "-") and x.endswith(".md")]
            with open(os.path.join(at, new[0]), encoding="utf-8") as f: return {"lines": lines, "result": f.read()}
        out[kind] = tried(whole)
out["asked"], out["used"] = one.asked, one.used
out['model'] = one.model
print(json.dumps(out, ensure_ascii=False, indent=1))
