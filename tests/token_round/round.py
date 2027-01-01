"""The same five questions through the real Gemini CLI, with 2.0 and with the trial version of thai saver: .txt, Word, a table without and with hints, PDF. Made-up files.
Allowed by the owner on 1 Jan 2027: ten questions in all, once. Not for main.   python round.py OUT [--fake]"""
import http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(sys.argv[1]); FAKE = "--fake" in sys.argv; MODEL = "gemini-3.5-flash-lite"
sys.stdout.reconfigure(encoding="utf-8")
with open(HERE + "/files/ask.json", encoding="utf-8") as f: ASK = json.load(f)

class Stand(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        said = b.get("contents", [{}])[-1].get("parts", [{}]); x = "SAW " + " ".join(str(p.get("text", "")) for p in said)[-20000:]
        x = json.dumps({"candidates": [{"content": {"role": "model", "parts": [{"text": x}]}, "finishReason": "STOP", "index": 0}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2, "totalTokenCount": 12}})
        x = f"data: {x}\n\n".encode() if "stream" in self.path else x.encode()
        self.send_response(200); self.send_header("Content-Type", "text/event-stream" if "stream" in self.path else "application/json"); self.send_header("Content-Length", str(len(x))); self.end_headers(); self.wfile.write(x)

total = 0
for ver in ("old", "new"):
  HOME = tempfile.mkdtemp(); os.makedirs(HOME + "/.gemini"); os.makedirs(HOME + "/Downloads"); os.makedirs(OUT, exist_ok=True)
  with open(HOME + "/.gemini/settings.json", "w") as f: json.dump({"privacy": {"usageStatisticsEnabled": False}, "telemetry": {"enabled": False}, "general": {"enableAutoUpdate": False}, "security": {"auth": {"selectedType": "gemini-api-key"}}}, f)
  env = {**os.environ, "HOME": HOME, "PYTHONUTF8": "1", "NO_COLOR": "1"}
  if FAKE:
      srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand); threading.Thread(target=srv.serve_forever, daemon=True).start()
      env.update(GEMINI_API_KEY="made-up", GOOGLE_GEMINI_BASE_URL=f"http://127.0.0.1:{srv.server_port}", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
  elif not env.get("GEMINI_API_KEY"): sys.exit("no GEMINI_API_KEY: nothing asked")
  zipfile.ZipFile(HERE + f"/{ver}.zip").extractall(HOME + "/Downloads")
  print(subprocess.run([sys.executable, "thai-saver/scripts/agent.py", "install"], cwd=HOME + "/Downloads", env=env, check=True, capture_output=True, encoding="utf-8").stdout)
  for i, (q, want) in enumerate(ASK, 1):
      work = os.path.join(tempfile.mkdtemp(), "งาน"); shutil.copytree(f"{HERE}/files/{i}", work); start = time.time()
      try:
          p = subprocess.run(["gemini", "-m", MODEL, "--approval-mode", "yolo", "--skip-trust", "-o", "stream-json", "-p", "/thai " + q], cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=300); raw, err, code = p.stdout, p.stderr, p.returncode
      except subprocess.TimeoutExpired as e: raw, err, code = (e.stdout or b"").decode("utf-8", "replace"), "no end after 300 s", "timeout"
      with open(f"{OUT}/{ver}-{i}.jsonl", "w", encoding="utf-8") as f: f.write(raw + "\nSTDERR " + err)
      got = []
      for l in raw.split("\n"):
          try: got.append(json.loads(l))
          except ValueError: pass
      a = "".join(str(x.get("content", "")) for x in got if x.get("type") == "message" and x.get("role") == "assistant")
      print(f"\n=== {ver} {i}. {q} | exit {code}, {time.time() - start:.0f} s, files {sum(os.path.getsize(os.path.join(work, x)) for x in os.listdir(work)):,} bytes\nwords found {all(w in a for w in want)} {want}\nanswer: {a}\ntools {[x.get('tool_name') for x in got if x.get('type') == 'tool_use']} stats {json.dumps(next((x.get('stats') for x in reversed(got) if x.get('type') == 'result'), None))}")
      total += ((next((x.get("stats") for x in reversed(got) if x.get("type") == "result"), None)) or {}).get("total_tokens", 0)
      if total > 250000: sys.exit("more than 250,000 tokens: stopped")
      if code or not a: print("stderr:", err[-1500:])
      time.sleep(0 if FAKE else 15)
