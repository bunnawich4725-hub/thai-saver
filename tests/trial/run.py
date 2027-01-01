"""The same public texts through two versions. What comes back is printed sealed. At most CAP requests in all, whatever happens.
Texts: a novel of 1865 (public domain), a public parallel corpus of scripture, and the Kubernetes documentation (CC BY 4.0, The Kubernetes Authors)."""
import glob, hashlib, io, json, os, subprocess, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); CAP = 20
KEY = os.environ.get("KEY", "").strip()
CHILD = r'''
import io, json, os, sys, threading, time, urllib.request
scripts, way, path, task, log, CAP = sys.argv[1:6] + [int(sys.argv[6])]
sys.path.insert(0, scripts); sys.stdout.reconfigure(encoding="utf-8")
import api, hashlib, job, ask
lock, real = threading.Lock(), urllib.request.build_opener
def rows(): return open(log, encoding="utf-8").read().splitlines() if os.path.exists(log) else []
class Counted:
    def __init__(self, *a): self.inner = real(*a)
    def open(self, req, timeout=None):
        with lock:
            old = [json.loads(r) for r in rows()]
            n = sum(r["kind"] == "ask" for r in old)
            ends = [r for r in old if r["kind"] == "end"]
            if n >= CAP: raise OSError("the cap is reached")
            if len(ends) >= 4 and all(r["status"] != 200 for r in ends[-4:]): raise OSError("four failures in a row: stopped")
            b = json.loads(req.data)
            put(dict(kind="ask", n=n + 1, way=way, file=os.path.basename(path), system=b["messages"][0]["content"], prompt=b["messages"][1]["content"]))
        t = time.time()
        try:
            with self.inner.open(req, timeout=timeout) as f: raw = f.read()
        except urllib.error.HTTPError as e:
            said = e.read(); put2(dict(kind="end", n=n + 1, status=e.code, said=said.decode("utf-8", "replace")[:800].replace(os.environ["K"], "***"), s=round(time.time() - t, 1)))
            e.read = io.BytesIO(said).read; raise
        except OSError as e:
            put2(dict(kind="end", n=n + 1, status=0, said=str(e)[:300], s=round(time.time() - t, 1))); raise
        x = json.loads(raw); c = (x.get("choices") or [{}])[0]
        put2(dict(kind="end", n=n + 1, status=200, usage=x.get("usage"), finish=c.get("finish_reason"), said=(c.get("message") or {}).get("content"), s=round(time.time() - t, 1)))
        return io.BytesIO(raw)
def put(r):
    with open(log, "a", encoding="utf-8") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
def put2(r):
    with lock: put(r)
urllib.request.build_opener = Counted
api.WAITS = (20,)
one = next(k for k in api.KNOWN if hashlib.sha256(k.encode()).hexdigest() == "5d72436256ada53828b51895a94bb8489e9f1ac4fe937a8024ef1594e7045ff6")
os.environ[api.KNOWN[one]["key"]] = os.environ["K"]
if os.environ.get("STAND"): api.KNOWN[one].update(url=os.environ["STAND"], gap=0)
job.API = api.known(one)
try: print("\n".join(map(str, job.job(path, ask.load(path), task, ask_big=False))))
except Exception as e: print("FAILED", type(e).__name__, str(e)[:400].replace(os.environ["K"], "***"))
'''
if not KEY: sys.exit("no key: nothing asked")
base = tempfile.mkdtemp(); log = base + "/log.jsonl"
zipfile.ZipFile(HERE + "/old.zip").extractall(base + "/old"); zipfile.ZipFile(HERE + "/new.zip").extractall(base + "/new")
old, new = base + "/old/thai-saver/scripts", base + "/new/thai-saver/scripts"
env = {k: v for k, v in os.environ.items() if k != "KEY"}; env.update(K=KEY, PYTHONUTF8="1")
for name, (task, lines) in json.load(open(HERE + "/texts.json", encoding="utf-8")).items():
    for way, scripts in (("old", old), ("new", new)):
        here = f"{base}/{way}-work"; os.makedirs(here, exist_ok=True); os.makedirs(here + "/home", exist_ok=True)
        with open(f"{here}/{name}", "w", encoding="utf-8", newline="") as f: f.write("\n".join(lines) + "\n")
        t = time.time()
        r = subprocess.run([sys.executable, "-c", CHILD, scripts, way, name, task, log, str(CAP)], cwd=here, env={**env, "HOME": here + "/home"}, capture_output=True, encoding="utf-8")
        print("JOB " + json.dumps(dict(way=way, file=name, s=round(time.time() - t, 1), told=r.stdout[:6000], err=r.stderr[-1500:].replace(KEY, "***")), ensure_ascii=False), flush=True)
        for p in glob.glob(f"{here}/*แปล*"): print("OUT " + json.dumps(dict(way=way, file=name, name=os.path.basename(p), text=open(p, encoding="utf-8").read()), ensure_ascii=False)); os.rename(p, p + ".done")
if os.path.exists(log): print("\n".join("LOG " + r for r in open(log, encoding="utf-8").read().splitlines()))
