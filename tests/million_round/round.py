"""One question about one made-up .txt of a million tokens, asked of Gemini three ways: what 2.0 sends, what the trial version sends, the whole file.
Allowed by the owner on 1 Jan 2027: three questions, each once, no second try. Not for main.   python round.py OUT"""
import json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request, zipfile
import big
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True); sys.stdout.reconfigure(encoding="utf-8")
M = "gemini-3.5-flash-lite"; BASE = os.environ.get("BASE", "https://generativelanguage.googleapis.com"); Q = "ลาป่วยกี่วันต้องมีใบรับรองแพทย์"; PAUSE = int(os.environ.get("PAUSE", "70"))
def call(what, text):
    r = urllib.request.Request(f"{BASE}/v1beta/models/{M}:{what}", json.dumps({"contents": [{"role": "user", "parts": [{"text": text}]}]}).encode(), {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]}); t = time.time()
    try:
        with urllib.request.urlopen(r, timeout=900) as f: x = json.load(f)
    except urllib.error.HTTPError as e: x = {"error": e.code, "said": e.read().decode("utf-8", "replace")[:3000]}
    except OSError as e: x = {"error": str(e)}
    return x, time.time() - t
count = lambda s: call("countTokens", s)[0].get("totalTokens", 0)
n = 1000; k = count(big.book(n, n // 2))
for _ in range(3):
    if not k: sys.exit("no count: nothing asked")
    n = round(n * 1_000_000 / k); text = big.book(n, n // 2); k = count(text)
    if 990_000 <= k <= 1_010_000: break
print(f"FILE {n} clauses, {len(text):,} characters, {len(text.encode()):,} bytes, {k:,} tokens, answer in clause {n // 2}", flush=True)
if not 950_000 <= k <= 1_035_000: sys.exit("size not right: nothing asked")
home = tempfile.mkdtemp(); work = tempfile.mkdtemp(); path = os.path.join(work, "ระเบียบ.txt")
with open(path, "w", encoding="utf-8") as f: f.write(text)
say = {}
for v in ("old", "new"):
    zipfile.ZipFile(f"{HERE}/{v}.zip").extractall(f"{home}/{v}"); s = f"{home}/{v}/thai-saver"; t = time.time()
    got = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import ask; sys.stdout.reconfigure(encoding='utf-8'); sys.stdout.write(ask.answer([sys.argv[2], sys.argv[3]]))", s + "/scripts", "ระเบียบ.txt", Q], cwd=work, env={k: x for k, x in {**os.environ, "HOME": f"{home}/{v}", "PYTHONUTF8": "1"}.items() if k != "GEMINI_API_KEY"}, capture_output=True, encoding="utf-8", check=True).stdout
    with open(s + "/COMMAND-gemini.toml", encoding="utf-8") as f: form = re.search(r"prompt\s*=\s*'''\n(.*?)'''", f.read(), re.S)[1]
    say[v] = (form.replace("{{args}}", Q).replace("!{{RUN}}", got), time.time() - t)
    print(v, "code took", round(time.time() - t, 1), "s; holds the answer:", "3 วันทำงาน" in got, flush=True)
say["raw"] = (f"{text}\n\nตอบคำถามจากเอกสารข้างบนเป็นภาษาไทย บอกข้อที่ใช้: {Q}", 0)
for v in ("old", "new", "raw"):
    if v == "raw": time.sleep(PAUSE)
    x, took = call("generateContent", say[v][0])   # once, whatever comes back
    with open(f"{OUT}/{v}.json", "w", encoding="utf-8") as f: json.dump(x, f, ensure_ascii=False)
    a = "".join(p.get("text", "") for c in x.get("candidates", []) for p in c.get("content", {}).get("parts", []))
    print(f"\n=== {v}: AI {took:.1f} s, code {say[v][1]:.1f} s, right words {'3 วัน' in a}, right clause {str(n // 2) in a}\nanswer: {a}\nusage {json.dumps(x.get('usageMetadata'))} {json.dumps({k: x[k] for k in ('error', 'said') if k in x}, ensure_ascii=False)}", flush=True)
