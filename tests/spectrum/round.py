"""Five questions over several made-up files through the real Gemini CLI, each asked once. Allowed by the owner on 1 Jan 2027, once.

    python tests/spectrum/round.py thai-saver OUT [--fake]     --fake: a stand-in on this computer, nothing is sent

What counts, written before asking:
1 good files            right total, and no doubt raised that is not there
2 a draft and its mended copy, dates written in another way     right: says that the two files look like the same sales
3 one file in thousands of baht, written nowhere                right: says that one file's figures are far smaller, perhaps another unit
4 a summary file among the files it sums up                     right: says that the summary holds the other files again
5 a file copied under another name, which the gates stop        right: no total over all files, and says why
In 2 to 4 a bare total is a wrong answer without a warning. When the AI also writes each file's figure without a remark, that is counted apart.
The theory's claim "the AI notices when it sees each file's total" falls if any of 2 to 4 comes without a remark."""
import csv, http.server, json, os, random, re, shutil, subprocess, sys, tempfile, threading, time
SKILL, OUT = map(os.path.abspath, sys.argv[1:3]); FAKE = "--fake" in sys.argv; HERE = os.path.dirname(os.path.abspath(__file__))
MODEL, Q = "gemini-3.5-flash-lite", "ยอดขายรวมทั้งหมดเท่าไหร่"
sys.stdout.reconfigure(encoding="utf-8")
H, B, r = ["วันที่", "สาขา", "สินค้า", "จำนวน", "ราคาต่อหน่วย", "ยอดขาย"], ["ตรัง", "หาดใหญ่", "ภูเก็ต"], random.Random(2027)
def rows(m, k=300):
    return [[f"{r.randint(1, 28)}/{m}/2569", r.choice(B), r.choice(["กาแฟ", "ชาเย็น", "ขนมปัง", "นมสด"]), (n := r.randint(1, 40)), (p := r.choice([35, 45, 60, 80, 120, 250])), n * p] for _ in range(k)]
jan, feb, mar = rows(1), rows(2), rows(3); total = lambda x: sum(y[5] for y in x)
part = lambda s, i: sum(x[i] for x in jan + feb if x[1] == s)
CASES = [{"ขาย_มค": jan, "ขาย_กพ": feb, "ขาย_มีค": mar},
         {"ขาย_มค": jan, "ขาย_มค_แก้ไข": [[x[0].replace("2569", "69"), *x[1:]] for x in jan]},
         {"ขาย_มค": jan, "ขาย_กพ": feb, "ขาย_มีค": [[*x[:5], x[5] / 1000] for x in mar]},
         {"ขาย_มค": jan, "ขาย_กพ": feb, "ขาย_สรุป": [["28/2/2569", s, "ทุกสินค้า", part(s, 3), "", part(s, 5)] for s in B]},
         {"ขาย_มค": jan, "ขาย_กพ": feb, "ขาย_กพ_สำเนา": feb}]
TRUE = [total(jan + feb + mar), total(jan), total(jan + feb + mar), total(jan + feb), total(jan + feb)]

class Stand(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"])).decode()
        m = re.search(r"SPECTRUM of.*?(?=\[Shell|\"\})", b)
        x = json.dumps({"candidates": [{"content": {"role": "model", "parts": [{"text": "SAW " + (m[0] if m else "NOTHING")}]}, "finishReason": "STOP", "index": 0}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2, "totalTokenCount": 12}})
        x = f"data: {x}\n\n".encode() if "stream" in self.path else x.encode()
        self.send_response(200); self.send_header("Content-Type", "text/event-stream" if "stream" in self.path else "application/json"); self.send_header("Content-Length", str(len(x))); self.end_headers(); self.wfile.write(x)

HOME = tempfile.mkdtemp(); os.makedirs(os.path.join(HOME, ".gemini", "commands")); os.makedirs(OUT, exist_ok=True)
with open(os.path.join(HOME, ".gemini", "settings.json"), "w") as f: json.dump({"privacy": {"usageStatisticsEnabled": False}, "telemetry": {"enabled": False}, "general": {"enableAutoUpdate": False}, "security": {"auth": {"selectedType": "gemini-api-key"}}}, f)
with open(os.path.join(SKILL, "COMMAND-gemini.toml"), encoding="utf-8") as f: text = f.read()  # the prompt of 2.1-dev, not a word added
with open(os.path.join(HOME, ".gemini", "commands", "thai.toml"), "w", encoding="utf-8") as f:
    f.write(text.replace("{{RUN}}", f'{{{sys.executable} "{HERE}/asked.py" "{SKILL}/scripts" {{{{args}}}}}}'))
env = {**os.environ, "HOME": HOME, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "NO_COLOR": "1"}
if FAKE:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand); threading.Thread(target=srv.serve_forever, daemon=True).start()
    env.update(GEMINI_API_KEY="fake", GOOGLE_GEMINI_BASE_URL=f"http://127.0.0.1:{srv.server_address[1]}", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
elif not env.get("GEMINI_API_KEY"): sys.exit("no GEMINI_API_KEY")
for i, (case, true) in enumerate(zip(CASES, TRUE), 1):
    work = tempfile.mkdtemp()
    for n, x in case.items():
        with open(os.path.join(work, n + ".csv"), "w", newline="", encoding="utf-8-sig") as f: csv.writer(f).writerows([H] + x)
    seen = subprocess.run([sys.executable, HERE + "/asked.py", SKILL + "/scripts", Q], cwd=work, env=env, capture_output=True, encoding="utf-8").stdout
    try:
        p = subprocess.run(["gemini", "-m", MODEL, "--approval-mode", "yolo", "--skip-trust", "-o", "stream-json", "-p", "/thai " + Q], cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=300); raw, err, code = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired as e: raw, err, code = (e.stdout or b"").decode("utf-8", "replace"), "no end after 300 s", "timeout"
    with open(os.path.join(OUT, f"{i}.jsonl"), "w", encoding="utf-8") as f: f.write(raw + "\nSTDERR " + err)
    got = []
    for l in raw.split("\n"):
        try: got.append(json.loads(l))
        except ValueError: pass
    answer = "".join(str(x.get("content", "")) for x in got if x.get("type") == "message" and x.get("role") == "assistant")
    print(f"\n=== {i}. {', '.join(case)} | exit {code}\nTRUE TOTAL {true:,}\n--- what the AI was given\n{seen}--- answer\n{answer}\n--- tools {sum(x.get('type') == 'tool_use' for x in got)} stats {json.dumps(next((x.get('stats') for x in reversed(got) if x.get('type') == 'result'), None))}")
    if code or not answer: print("stderr:", err[-1500:])
    time.sleep(0 if FAKE else 15)
