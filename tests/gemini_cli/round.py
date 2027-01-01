"""Five questions through the real Gemini CLI with thai saver installed, about made-up files. Each is asked once, in a folder and a session of its own.

    python tests/gemini_cli/round.py thai-saver OUT          needs the gemini command and GEMINI_API_KEY
    python tests/gemini_cli/round.py thai-saver OUT --fake   the same against a stand-in on this computer: nothing is sent

With --thai each goes through the command /thai, where the code runs before the AI is asked.

What the program wrote is saved before it is judged, so that a mistake in the judging needs no second asking."""
import http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time

SKILL, OUT = map(os.path.abspath, sys.argv[1:3]); FAKE, THAI = "--fake" in sys.argv, "--thai" in sys.argv
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, os.path.join(SKILL, "scripts"))
from api import estimate
MODEL = "gemini-3.5-flash-lite"

STOCK = [(f"ผ้าเบรก รุ่น{i}", "เจริญยนต์" if i % 2 else "สยามอะไหล่", i * 7 % 400 + 100, i * 13 % 97 + 1) for i in range(1, 301)]
GOODS = [(f"วัตถุดิบ{i}", ("ตรัง", "กระบี่", "พังงา")[i % 3], i * 11 % 40 + 1, ("กิโลกรัม", "ลิตร")[i % 2]) for i in range(1, 121)]
TOPICS = ["เครื่องแบบ", "ที่จอดรถ", "ห้องประชุม", "การลากิจ", "โทรศัพท์", "ค่าเดินทาง", "ห้องครัว", "บัตรพนักงาน", "การอบรม", "คอมพิวเตอร์"]
RULES = "ระเบียบพนักงาน บริษัทสมมติ\n\n" + "\n\n".join(
    f"ข้อ {i} เรื่อง{TOPICS[i % 10]}\n" + ("พนักงานที่ต้องการลากิจต้องแจ้งหัวหน้าล่วงหน้าอย่างน้อย 3 วันทำการ และลากิจได้ไม่เกิน 6 วันต่อปี" if i == 43 else f"ให้ปฏิบัติตามแนวทางของฝ่ายบุคคล ผู้ดูแลเรื่องนี้ในหมวดที่ {i} ทบทวนทุก {i % 5 + 2} เดือน และเก็บบันทึกไว้ที่ชั้น {i % 7 + 1}")
    for i in range(1, 121) if i % 10 != 3 or i == 43)
FILES = {"stock.csv": "ชื่อ,ผู้ขาย,ราคาขาย,คงเหลือ\n" + "\n".join(",".join(map(str, r)) for r in STOCK), "วัตถุดิบ.csv": "ชื่อ,สาขา,จำนวน,หน่วย\n" + "\n".join(",".join(map(str, r)) for r in GOODS), "ระเบียบพนักงาน.txt": RULES}
best = max(STOCK, key=lambda r: r[2] * r[3]); assert sum(r[2] * r[3] == best[2] * best[3] for r in STOCK) == 1
trang = {u: sum(r[2] for r in GOODS if r[1] == "ตรัง" and r[3] == u) for u in ("กิโลกรัม", "ลิตร")}
# question, figures or words that have to be in the answer, those that may not, its file. The first three do not name the skill: does the AI take it by itself?
ASKED = [("stock.csv คงเหลือรวมของเจริญยนต์เท่าไหร่", [str(sum(r[3] for r in STOCK if r[1] == "เจริญยนต์"))], [], "stock.csv"),
         ("วัตถุดิบ.csv จำนวนรวมของสาขาตรังเท่าไหร่", [str(trang["กิโลกรัม"]), str(trang["ลิตร"])], [str(sum(trang.values()))], "วัตถุดิบ.csv"),
         ("ลากิจต้องแจ้งล่วงหน้ากี่วัน", ["3 วันทำการ"], [], "ระเบียบพนักงาน.txt"),
         ("ใช้ thai-saver บอกว่าสินค้าไหนใน stock.csv มีมูลค่าคงเหลือ (ราคาขาย x คงเหลือ) มากที่สุด", [best[0], str(best[2] * best[3])], [], "stock.csv"),
         ("ใช้ thai-saver ดูว่าน้ำแข็งแห้งใน stock.csv เหลือเท่าไหร่", ["ไม่"], [], "stock.csv")]


if THAI:  # the command takes the place of the skill's name
    ASKED = [("/thai " + re.sub("^ใช้ thai-saver (บอกว่า|ดูว่า)", "", q), *more) for q, *more in ASKED]


class Stand(http.server.BaseHTTPRequestHandler):
    """Takes the skill, runs its command, then answers: enough to see that the harness works."""
    def log_message(self, *a): pass
    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"])).decode()
        n = b.count('"functionResponse"'); here = os.path.join(HOME, ".agents", "skills", "thai-saver", "scripts", "ts.sh")
        call = lambda tool, **a: {"functionCall": {"name": tool, "args": a}}
        part = {"text": "RESULT " + "".join(re.findall(r"total [\d,]+", b)[-1:])} if THAI else call("activate_skill", name="thai-saver") if n == 0 else call("run_shell_command", command=f'sh "{here}" --agent stock.csv "คงเหลือรวมของเจริญยนต์เท่าไหร่"', description="x") if n == 1 else {"text": "RESULT " + "".join(re.findall(r"total [\d,]+", b)[-1:])}
        x = json.dumps({"candidates": [{"content": {"role": "model", "parts": [part]}, "finishReason": "STOP", "index": 0}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2, "totalTokenCount": 12}})
        x = f"data: {x}\n\n".encode() if "stream" in self.path else x.encode()
        self.send_response(200); self.send_header("Content-Type", "text/event-stream" if "stream" in self.path else "application/json"); self.send_header("Content-Length", str(len(x))); self.end_headers(); self.wfile.write(x)


HOME = tempfile.mkdtemp(); os.makedirs(os.path.join(HOME, ".gemini")); os.makedirs(OUT, exist_ok=True)
with open(os.path.join(HOME, ".gemini", "settings.json"), "w") as f: json.dump({"privacy": {"usageStatisticsEnabled": False}, "telemetry": {"enabled": False}, "general": {"enableAutoUpdate": False}, "security": {"auth": {"selectedType": "gemini-api-key"}}}, f)
env = {**os.environ, "HOME": HOME, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "NO_COLOR": "1"}
if FAKE:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand); threading.Thread(target=srv.serve_forever, daemon=True).start()
    env.update(GEMINI_API_KEY="made-up", GOOGLE_GEMINI_BASE_URL=f"http://127.0.0.1:{srv.server_port}", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
elif not env.get("GEMINI_API_KEY"):
    sys.exit("no GEMINI_API_KEY: nothing asked")
subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "agent.py"), "install"], env=env, check=True, stdout=subprocess.DEVNULL)

for i, (q, want, never, name) in enumerate(ASKED[:1] if FAKE else ASKED, 1):
    work = os.path.join(tempfile.mkdtemp(), "งาน"); os.makedirs(work)
    for n, x in FILES.items():
        with open(os.path.join(work, n), "w", encoding="utf-8") as f: f.write(x)
    start = time.time()
    try:
        r = subprocess.run(["gemini", "-m", MODEL, "--approval-mode", "yolo", "--skip-trust", "-o", "stream-json", "-p", q], cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=300); raw, err, code = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        raw, err, code = (e.stdout or b"").decode("utf-8", "replace"), "no end after 300 s", "timeout"
    with open(os.path.join(OUT, f"{i}.jsonl"), "w", encoding="utf-8") as f: f.write(raw + "\nSTDERR " + err)
    seen = []
    for line in raw.split("\n"):
        try: seen.append(json.loads(line))
        except ValueError: pass
    text = "".join(str(x.get("content", "")) for x in seen if x.get("type") == "message" and x.get("role") == "assistant")
    plain = text.replace(",", "").replace("*", "")
    tools = [f"{x.get('tool_name')} {json.dumps(x.get('parameters'), ensure_ascii=False)}" for x in seen if x.get("type") == "tool_use"]
    stats = next((x.get("stats") for x in reversed(seen) if x.get("type") == "result"), None)
    print(f"\n=== {i}. {q}\nexit {code}, {time.time() - start:.0f} s, whole file about {estimate(FILES[name]):,} tokens by our count\nright by the words looked for: {all(w in plain for w in want)}; holds what it may not: {[w for w in never if re.search(rf'(?<!\d){w}(?!\d)', plain)]}; wanted {want}")
    print("used thai saver:", any("ts.sh" in x for x in tools), "" if not THAI else "(by /thai, before the AI)"); print("\n".join("  tool: " + x[:500] for x in tools)); print("answer:", text); print("stats:", json.dumps(stats, ensure_ascii=False))
    if code or not text: print("stderr:", err[-1500:])
    time.sleep(0 if FAKE else 15)
