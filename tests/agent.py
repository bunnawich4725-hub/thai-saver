"""thai saver in other agent programs: what is installed, and that the same question gives the same lines as in Claude Code.

    python tests/agent.py thai-saver
"""
import os, re, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1]); S = os.path.join(SKILL, "scripts"); WIN = os.name == "nt"
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
good = bad = 0


def t(name, ok, show=""):
    global good, bad
    good += bool(ok); bad += not ok
    print("ok " if ok else "BAD", "agent:", name + ("" if ok else f"\n      {str(show)[:900]}"))


top = tempfile.mkdtemp(); home, work = os.path.join(top, "บ้าน ของฉัน"), os.path.join(top, "งาน"); os.makedirs(home); os.makedirs(work)
trap = os.path.join(top, "bin"); os.makedirs(trap); told = os.path.join(top, "asked")  # a claude command that leaves a trace when anybody calls it
with open(os.path.join(trap, "claude"), "w") as f: f.write(f'#!/bin/sh\ntouch "{told}"\n')
os.chmod(os.path.join(trap, "claude"), 0o755)
env = {**os.environ, "HOME": home, "USERPROFILE": home, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "PATH": trap + os.pathsep + os.environ["PATH"], "TYPHOON_API_KEY": "made-up", "THAI_SAVER_API": "typhoon"}


def run(*words, cwd=work, text=None):
    r = subprocess.run(list(words), cwd=cwd, env=env, input=text, capture_output=True, encoding="utf-8", timeout=100)
    return r.returncode, r.stdout + r.stderr


def agent(*words, **more): return run(sys.executable, os.path.join(S, "agent.py"), *words, **more)
def ask(*words, **more): return run(sys.executable, os.path.join(S, "ask.py"), *words, **more)
def read(p): return open(p, encoding="utf-8").read()


STOCK = "ชื่อ,ผู้ขาย,ราคาขาย,คงเหลือ\n" + "\n".join(f"ผ้าเบรก รุ่น{i},{'เจริญยนต์' if i % 2 else 'สยามอะไหล่'},{i * 7 + 100},{i}" for i in range(1, 301))
LONG = "\n\n".join(f"ข้อ {i} พนักงานลาได้ {i} วัน ต้องแจ้งล่วงหน้าและกรอกแบบฟอร์มให้ครบ " * 3 for i in range(1, 150))
for d in (work,):
    for n, x in (("stock.csv", STOCK), ("กฎ.txt", LONG)):
        with open(os.path.join(d, n), "w", encoding="utf-8") as f: f.write(x)

# the same lines as ask.py
for q in (["stock.csv", "คงเหลือรวมของเจริญยนต์เท่าไหร่"], ["stock.csv", "คงเหลือรวม // ขอ=คงเหลือ เฉพาะ=สยามอะไหล่"], ["stock.csv", "sum", "ราคาขาย * คงเหลือ", "--by", "ผู้ขาย"], ["stock.csv", "table"], ["กฎ.txt", "ข้อ 12 ว่าอย่างไร"], ["stock.csv", "คงเหลือรวมของน้ำแข็งแห้ง"]):
    a, b = agent(*q), ask(*q); t(f"the same as in Claude Code: {' '.join(q)[:60]}", a == b and len(a[1]) > 20, (a, b))
a = agent(text="stock.csv คงเหลือรวมของเจริญยนต์เท่าไหร่"); t("the request from stdin", a == ask(text="stock.csv คงเหลือรวมของเจริญยนต์เท่าไหร่") and "22,500" in a[1], a)
# nothing goes to another AI, though a claude command and a key are there
for q in (["กฎ.txt", "สรุปทั้งไฟล์"], ["กฎ.txt", "แปลทั้งไฟล์เป็นอังกฤษ"], ["big", "กฎ.txt", "สรุปทั้งไฟล์"]):
    code, out = agent(*q); t(f"a whole-file job is not sent anywhere, and says so: {' '.join(q)}", code == 0 and "asks no second AI" in out and "FILE table" in out and re.search("INCOMPLETE|NO DATA", out) and not os.path.exists(told) and len(os.listdir(work)) == 2, (out[:500], os.listdir(work)))
code, out = agent("rows", "stock.csv", "sort", "--labels", "ก,ข"); t("nor a row job", "NO DATA" in out and "table" in out and not os.path.exists(told), out)
if not WIN: ask("กฎ.txt", "สรุปทั้งไฟล์"); t("the trap works: in Claude Code the claude command is asked", os.path.exists(told))
out = agent(text="")[1]; t("nothing asked: help without Claude", out.startswith("HELP") and "Claude" not in out and "/thai-saver" not in out and "stock.csv" in out, out)
empty = os.path.join(top, "ว่าง"); os.makedirs(empty); out = agent("ยอดรวมเท่าไหร่", cwd=empty)[1]; t("no file: told without Claude Code", out.startswith("NO DATA") and "Claude" not in out and "Start this program" in out, out)

# installing
code, out = agent("install"); at = os.path.join(home, ".agents", "skills", "thai-saver"); text = read(os.path.join(at, "SKILL.md")) if code == 0 else ""
t("installed for the user", code == 0 and os.path.isfile(os.path.join(at, "scripts", "ask.py")) and os.path.isfile(os.path.join(at, "NOTICE.md")), out)
head, body = text.split("---\n", 2)[1:] if text else ("", "")
name, said = re.search(r"(?m)^name: (.+)$", head), re.search(r"(?m)^description: (.+)$", head)
t("the head is what the standard allows (agentskills.io, read 1 Jan 2027)", name and name[1] == "thai-saver" == os.path.basename(at) and said and 1 <= len(said[1]) <= 1024 and ": " not in said[1] and len(re.search(r"(?m)^compatibility: (.+)$", head)[1]) <= 500 and set(re.findall(r"(?m)^([a-z-]+):", head)) <= {"name", "description", "license", "compatibility", "metadata"}, head)
t("nothing of Claude Code is left in it, and no place to fill in", not re.search(r"Claude|CLAUDE|\$ARGUMENTS|```!|\{SKILL", text), text)
t("it is short enough to load", len(text) < 6000 and text.count("\n") < 100, len(text))
t("the same version as SKILL.md", re.search(r'(?m)^  version: .*$', head)[0] == re.search(r'(?m)^  version: .*$', read(os.path.join(SKILL, "SKILL.md")))[0])
t("one SKILL.md in a folder, or a program finds the skill twice", sum(f.lower() == "skill.md" for _, _, fs in os.walk(at) for f in fs) == 1 == sum(f.lower() == "skill.md" for _, _, fs in os.walk(SKILL) for f in fs))
command = re.search(r"```sh\n(.+)\n```", body)
if not WIN and command:  # the command as it stands there, as an agent would fill it in
    line = command[1].replace("FILE", "stock.csv", 1).replace("QUESTION // HINT", "คงเหลือรวมเท่าไหร่ // ขอ=คงเหลือ เฉพาะ=เจริญยนต์")
    code, out = run("sh", "-c", line); t("the command in it, run as it stands, from a folder with a space in its name", code == 0 and "22,500" in out, (line, out))
if WIN and (command := re.search(r"```powershell\n(.+)\n```", body)):
    line = command[1].replace("FILE", "stock.csv", 1).replace("QUESTION // HINT", "คงเหลือรวมเท่าไหร่ // ขอ=คงเหลือ เฉพาะ=เจริญยนต์")
    code, out = run("powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", line); t("the PowerShell command in it, run as it stands", code == 0 and "22,500" in out, (line, out))
mine = os.path.join(at, "ของฉัน.txt"); open(mine, "w").close(); code, out = agent("install"); t("installed again over itself: a file of the user stays", code == 0 and os.path.exists(mine), out)
code, out = agent("install", "--project"); text = read(os.path.join(work, ".agents", "skills", "thai-saver", "SKILL.md")); t("for one project: paths from the project, no name of the user's folder", code == 0 and 'sh ".agents/skills/thai-saver/scripts/ts.sh"' in text and top not in text, text[:2500])
deep = os.path.join(work, "ย่อย"); os.makedirs(deep); t("started in a folder below the project: it is told where the script stands when the path is not found (Codex looks for skills upwards)", "beside this SKILL.md" in text and os.path.isfile(os.path.join(work, ".agents", "skills", "thai-saver", "scripts", "ts.sh")), text[:1500])
t("no copy for Claude Code there: nothing said of one", "Cursor" not in out, out)
for base, more in ((home, ()), (work, ("--project",))):  # Cursor reads .claude/skills too, and Copilot that of a project (their documents, read 1 Jan 2027)
    os.makedirs(os.path.join(base, ".claude", "skills", "thai-saver")); shutil.copy(os.path.join(SKILL, "SKILL.md"), os.path.join(base, ".claude", "skills", "thai-saver"))
    code, out = agent("install", *more); t(f"the copy for Claude Code is there too: told which one to choose {' '.join(more)}", code == 0 and "Cursor" in out and os.path.join(base, ".claude", "skills", "thai-saver") in out and os.path.isfile(os.path.join(base, ".claude", "skills", "thai-saver", "SKILL.md")), out)
# Gemini CLI: its command runs the code before the AI is asked
made = os.path.join(home, ".gemini", "commands", "thai.toml"); t("a user without Gemini CLI gets nothing of it", not os.path.exists(os.path.join(home, ".gemini")))
os.makedirs(os.path.join(home, ".gemini")); code, out = agent("install", "--project"); t("a project's copy leaves the user's own Gemini folder alone", code == 0 and not os.path.exists(made), out)
code, out = agent("install"); text = read(made) if os.path.exists(made) else ""; t("with Gemini CLI: its command is made, and told", code == 0 and "/thai ตาม" in out and text.count("'" * 3) == 2 and "Claude" not in text and "{{RUN}}" not in text, out + text)
t("not under the name of the skill, which Gemini CLI takes for itself", os.listdir(os.path.dirname(made)) == ["thai.toml"] and name[1] != "thai")
line = re.search(r"(?m)^!\{(.+)\}$", text); line = line[1] if line else ""
def gemini(asked):  # as Gemini CLI fills it in: the request as one quoted word
    if WIN: return run("powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", line.replace("{{args}}", "'" + asked.replace("'", "''") + "'"))
    return run("sh", "-c", line.replace("{{args}}", "'" + asked.replace("'", "'\\''") + "'"))
code, out = gemini("stock.csv คงเหลือรวมของเจริญยนต์เท่าไหร่"); t("its line, run as it stands", code == 0 and "total 22,500" in out and out.startswith(ask(text="stock.csv คงเหลือรวมของเจริญยนต์เท่าไหร่")[1].rstrip()) and "RULES:" in out, (line, out))
shutil.copy(os.path.join(work, "stock.csv"), os.path.join(work, "ของ ฉัน.csv")); code, out = gemini('"ของ ฉัน.csv" คงเหลือรวม // ขอ=คงเหลือ เฉพาะ=เจริญยนต์'); t("a file with a space in its name, and a hint", "FILE ของ ฉัน.csv" in out and "22,500" in out, out); os.remove(os.path.join(work, "ของ ฉัน.csv"))
code, out = gemini("$(touch x1) `touch x2` ; touch x3 it's stock.csv"); t("an order to the shell inside the request is only text", not [x for x in os.listdir(work) if x.startswith("x")], out)
code, out = gemini(""); t("nothing asked: help", out.startswith("HELP"), out)
with open(made, "w", encoding="utf-8") as f: f.write('prompt = "mine"\n')
code, out = agent("install"); t("a command of the user's own with that name stays, and it is told", code == 0 and read(made) == 'prompt = "mine"\n' and "ไม่ได้แตะ" in out, out)
other = os.path.join(top, "อื่น"); code, out = agent("install", "--to", other); t("in another skills folder", code == 0 and os.path.isfile(os.path.join(other, "thai-saver", "SKILL.md")), out)
foreign = os.path.join(top, "x", "thai-saver"); os.makedirs(foreign)
with open(os.path.join(foreign, "SKILL.md"), "w") as f: f.write("---\nname: another\n---\n")
code, out = agent("install", "--to", os.path.dirname(foreign)); t("a folder that is not ours is left alone, and told", code == 1 and "not a thai saver" in out and os.listdir(foreign) == ["SKILL.md"], out)
code, out = run(sys.executable, os.path.join(at, "scripts", "agent.py"), "install"); t("not over the copy it is run from", code == 1 and "downloaded" in out and "Traceback" not in out, out)
code, out = agent("install", "--global"); t("a word it does not know is told", code == 1 and "--project" in out, out)
print("agent", good, "ok", bad, "bad"); sys.exit(bad > 0)
