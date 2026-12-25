"""Loads the skill in the real Claude Code program, talking to a stand-in model service on this computer (no sign-in, no real answers).
e2e.py SKILL_FOLDER FIXTURES LABEL"""
import base64, json, os, re, shutil, subprocess, sys, tempfile, time, socket
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); S, FX, LABEL = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
root = tempfile.mkdtemp(prefix="ทดสอบ ช่องว่าง "); home = os.path.join(root, "สมชาย ใจดี"); work = os.path.join(root, "งาน ร้าน"); log = os.path.join(root, "log"); os.mkdir(work)
shutil.copytree(S, os.path.join(home, ".claude", "skills", "thai-saver"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, os.path.join(HERE, "server.py"), str(port), log]); time.sleep(1.5)
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
for k in ("CLAUDE_CODE_GIT_BASH_PATH",):
    if k in os.environ: env[k] = os.environ[k]
env.update(HOME=home, USERPROFILE=home, ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}", ANTHROPIC_API_KEY="stand-in", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
exe, bad = shutil.which("claude"), 0
import glob
real = next(iter(glob.glob(os.path.join(os.path.dirname(exe), "node_modules", "@anthropic-ai", "claude-code", "bin", "claude.exe"))), exe) if os.name == "nt" else exe  # past the .cmd, so that Thai and quotes arrive as typed
print(LABEL, "claude", exe, subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip(), "| sh:", shutil.which("sh"), "bash:", shutil.which("bash"), "pwsh:", shutil.which("pwsh"))

def ask(prompt, *files, more=()):
    for f in os.listdir(work): os.remove(os.path.join(work, f))
    for f in files: shutil.copy(os.path.join(FX, f), work)
    if os.path.exists(log): os.remove(log)
    try:
        r = subprocess.run([real, "-p", prompt, *more], stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", cwd=work, env=env, timeout=150)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = "TIMEOUT " + str(e.stdout)[-500:]
    seen, tools = [], []
    for l in open(log, encoding="utf-8") if os.path.exists(log) else []:
        x = json.loads(l); tools = x["tools"] or tools
        for m in x["messages"]:
            for c in m["content"] if isinstance(m["content"], list) else [{"text": m["content"]}]:
                if m["role"] == "user": seen.append(c.get("text") or json.dumps(c, ensure_ascii=False))
    return out, "\n".join(seen), tools

def t(name, cond, out="", seen=""):
    global bad
    bad += not cond
    print("ok " if cond else "BAD", LABEL, name)
    if not cond:
        i = seen.find("The result:")
        print("   program:", out[-700:].strip().replace("\n", "\n   ")); print("   model saw:", seen[max(i, 0):][:900].replace("\n", "\n   "))

ROW = "ผ้าเบรก วีออส ของเทียบ|"
def through(tool, command):  # the stand-in model answers with this tool call
    return "RUNTOOL<%s>%sENDTOOL" % (tool, base64.b64encode(json.dumps({"command": command, "description": "x"}).encode()).decode())

def after_tool(m):
    i = m.find('"tool_result"'); return m[max(i - 200, 0):] if i >= 0 else ""

def without_bash(f):
    """Windows without Git Bash: the skill hands the request over, and the script runs once the user allows it."""
    script = os.path.join(home, ".claude", "skills", "thai-saver", "scripts", "ts.ps1").replace("\\", "/")
    q = f + " it's \"ผ้าเบรกวีออสของเทียบ\" เหลือกี่ชุด"
    o, m, _ = ask("/thai-saver " + q, f); t("request handed over whole", "NOT RUN YET" in m and "REQUEST: " + q in m and "THAI_SAVER_Q" not in m, o, m)
    for allowed in (False, True):
        o, m, _ = ask("/thai-saver x " + through("PowerShell", f"& \"{script}\" --asked '{q.replace(chr(39), chr(39) * 2)}'"), f, more=("--allowedTools", "PowerShell") if allowed else ())
        t("answered once the user allows it" if allowed else "not run without the user's yes", (ROW in after_tool(m)) == allowed, o, after_tool(m))
    o, m, _ = ask("/thai-saver x " + through("PowerShell", f"& \"{script}\" --asked 'doc.txt สรุปทั้งไฟล์'"), "doc.txt", more=("--allowedTools", "PowerShell"))
    made = [x for x in os.listdir(work) if "สรุป" in x]
    t("summary by a second claude, saved", "JOB DONE by" in m and made and "FAKE-ANSWER" in open(os.path.join(work, made[0]), encoding="utf-8").read(), o, after_tool(m))
    srv.kill(); print(LABEL, "bad", bad); sys.exit(bad > 0)

f = "parts.xlsb" if "xlsb" in open(S + "/scripts/reader.py", encoding="utf-8").read() else "parts.xlsx"
o, m, tools = ask(f"/thai-saver {f} it's \"ผ้าเบรกวีออสของเทียบ\" เหลือกี่ชุด", f)
print("   shell tools offered:", [x for x in tools if x in ("Bash", "PowerShell")])
if "Bash" not in tools: without_bash(f)
t("question about " + f, ROW in m, o, m)
sh, ps = re.search(r'sh ("[^"\n]*ts\.sh")', m), re.search(r'(& "[^"\n]*ts\.ps1")', m)
o, m, _ = ask("/thai-saver", "parts.csv"); t("nothing typed shows help", "HELP" in m, o, m)
o, m, _ = ask("/thai-saver doc.txt สรุปทั้งไฟล์", "doc.txt")
made = [x for x in os.listdir(work) if "สรุป" in x]
t("summary by a second claude, saved", "JOB DONE by" in m and made and "FAKE-ANSWER" in open(os.path.join(work, made[0]), encoding="utf-8").read(), o, m)
for tool, cmd in (("Bash", sh and "sh " + sh[1]), ("PowerShell", ps and ps[1])):
    if tool in tools and cmd:
        for rest in ('top "(ราคาขาย - ต้นทุน) * ขายต่อเดือน" -n 3', 'sum "ราคาขาย"'):
            o, m, _ = ask("/thai-saver parts.csv RUNTOOL<%s>%sENDTOOL" % (tool, base64.b64encode(json.dumps({"command": f"{cmd} parts.csv {rest}", "description": "x"}).encode()).decode()), "parts.csv")
            i = m.find('"tool_result"'); r = m[max(i - 200, 0):] if i >= 0 else ""
            t(f"follow-up through {tool} with no question to the user: {rest[:3]}", ("highest of 128" if rest[:3] == "top" else "count 128") in r, o, r)
srv.kill(); print(LABEL, "bad", bad); sys.exit(bad > 0)
