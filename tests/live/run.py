"""One live round: thirty made-up questions, one made-up text translated, one summarised. One try each; stops before 45 requests or 85,000 tokens. The log is sealed."""
import json, os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "server"), os.path.join(ROOT, "thai-saver", "scripts")]
os.environ["THAI_SAVER_CACHE"] = "0"
import ais, api, job, made
from table import load
MODEL, MOST, TOKENS = "qwen4-35b-a3b", 45, 85000
api.WAITS = ()
one = api.Api("https://api.apexie.online/v1", MODEL, 32000, os.environ.get("THAI_SAVER_AI_KEY", "").strip(), {"chat_template_kwargs": {"enable_thinking": False}}, think=1000, gap=3, each=api.MEASURED)
plain, lock = one.call, threading.Lock()
def call(*a, **k):
    with lock:
        if one.asked >= MOST or sum(one.used.values()) >= TOKENS: raise ValueError("the limit of this round is reached")
        return plain(*a, **k)
one.call = call
def tried(f):
    had, start = dict(one.used), time.time()
    try: out = {"as": f()}
    except ais.Unread as e: out = {"as": None, "no": "unread: " + str(e)}
    except Exception as e: out = {"as": None, "no": f"{type(e).__name__}: {one.clean(e)}"[:400]}
    return {**out, "seconds": round(time.time() - start, 1), "sent": one.used["prompt"] - had["prompt"], "got": one.used["completion"] - had["completion"]}
if "localhost" not in one.url and "127.0.0.1" not in one.url:  # free of charge at this moment, or nothing is asked
    import urllib.request
    with urllib.request.urlopen(urllib.request.Request(one.url + "/models", headers={"Authorization": "Bearer " + one._key, "User-Agent": "thai-saver"}), timeout=30) as f:
        free = [m["id"] for m in json.load(f)["data"] if m.get("is_free") is True]
    if MODEL not in free: sys.exit(f"{MODEL} is not free now: {free}")
kinds = dict(zip(made.HEAD, ["date", "text", "text", "text", "text", "number", "number", "number", "text"]))
answers = []
for q, _ in made.ASK:
    a = tried(lambda: ais.read(one, q, list(kinds.items()), "2027-01-02"))
    a["told"] = ais.differs(q, a["as"]) if a["as"] else []
    answers.append(a)
    if len(answers) == 3 and not any(x["as"] for x in answers): break  # it does not work at all: no more is asked
    time.sleep(1)
out = {"answers": answers}
if any(x["as"] for x in answers):
    job.API = one
    at = tempfile.mkdtemp()
    for name, kind in (("story.txt", "th"), ("rules.txt", "summary")):
        p = os.path.join(at, name)
        with open(os.path.join(HERE, name), encoding="utf-8") as f, open(p, "w", encoding="utf-8") as g:
            text = f.read(); g.write(text)
        def whole():
            lines = job.translate(p, text, "แปลเป็นภาษาไทยทั้งไฟล์", False) if kind == "th" else job.job(p, load(p), "สรุปทั้งไฟล์", ask_big=False)
            new = [x for x in os.listdir(at) if x.startswith(name[:5] + "-") and x.endswith(".md")]
            with open(os.path.join(at, new[0]), encoding="utf-8") as f: return {"lines": lines, "result": f.read()}
        out[kind] = tried(whole)
out["asked"], out["used"] = one.asked, one.used
print(json.dumps(out, ensure_ascii=False, indent=1))
