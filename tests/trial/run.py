"""90 public questions on small tables, each asked three ways (ways.py). Everything it prints is sealed by the workflow. A question is sent again only when the service gave no answer (429, 5xx), at most twice."""
import hashlib, json, os, random, subprocess, sys, tempfile, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.stdout.reconfigure(encoding="utf-8")
KEY = os.environ.pop("KEY", "").strip(); BASE = os.environ.get("BASE") or "https://generativelanguage.googleapis.com"; GAP = float(os.environ.get("GAP", "4.6")); WAIT = float(os.environ.get("WAIT", "45"))
if not KEY: sys.exit("no key: nothing asked")
data = os.path.join(tempfile.mkdtemp(), "q.json"); subprocess.run([sys.executable, os.path.join(HERE, "make.py"), data], check=True)
raw = open(data, "rb").read()
if hashlib.sha256(raw).hexdigest() != "fcf3aa83d4d267c0a8737b8d792b73d76c1cb990228dfe1b14e835e28533c17e": sys.exit("not the locked questions: nothing asked")
import ways
ASK = {(i, w): p for i, b in enumerate(json.loads(raw)) for w, p in ways.prompts(b).items()}
mark = hashlib.sha256(json.dumps([[i, w, p] for (i, w), p in sorted(ASK.items())], ensure_ascii=False).encode()).hexdigest()
print("PROMPTS", len(ASK), mark)
if mark != open(os.path.join(HERE, "prompts.sha256")).read().strip(): sys.exit("not the prompts that were looked at: nothing asked")


def call(path, body=None):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "User-Agent": "thai-saver", "x-goog-api-key": KEY})
    try:
        with urllib.request.urlopen(r, timeout=120) as f: return json.load(f)
    except urllib.error.HTTPError as e: return {"error": e.code, "said": e.read().decode("utf-8", "replace")[:1200].replace(KEY, "***")}
    except OSError as e: return {"error": "no answer", "said": str(e)[:300]}


M = next(n for n in (m["name"].split("/")[-1] for m in call("/v1beta/models?pageSize=200")["models"]) if hashlib.sha256(n.encode()).hexdigest() == "37a58c167b3b8f674049d3c259bacf074a8d47c406de12f2ca2ece97e0cf658a")
ids = list(range(90)); random.Random(3).shuffle(ids); W = ["raw", "new", "short"]; failed = 0
turns = [(i, W[(k + j) % 3]) for k, i in enumerate(ids) for j in range(3)]
for i, w in turns[int(os.environ.get("FROM", "0")):]:
    for tries in (1, 2, 3):
        t = time.time(); x = call(f"/v1beta/models/{M}:generateContent", {"contents": [{"role": "user", "parts": [{"text": ASK[i, w]}]}]}); took = time.time() - t; u = x.get("usageMetadata", {})
        a = "".join(p.get("text", "") for c in x.get("candidates", []) for p in c.get("content", {}).get("parts", []) if not p.get("thought")); day = "PerDay" in x.get("said", "")
        if a or day or x.get("error") not in (429, 500, 502, 503, 504, "no answer"): break
        time.sleep(WAIT)
    print("ROW " + json.dumps(dict(id=i, way=w, tries=tries, tokens_in=u.get("promptTokenCount", 0), tokens_out=u.get("candidatesTokenCount", 0), tokens_think=u.get("thoughtsTokenCount", 0), ai_s=round(took, 1), error=x.get("error"), said=x.get("said", "")[:300], answer=a), ensure_ascii=False), flush=True)
    failed = 0 if a else failed + 1
    if day or failed > 3: sys.exit("STOPPED: quota of the day, or four in a row without an answer")
    time.sleep(max(0, GAP - took))
print("END")
