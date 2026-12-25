"""Tries several forms of SKILL.md in the real Claude Code, to see which one its permission check accepts. probe.py SKILL_FOLDER FIXTURES"""
import os, re, shutil, subprocess, sys, tempfile, concurrent.futures as cf
sys.stdout.reconfigure(encoding="utf-8")
S, FX = map(os.path.abspath, sys.argv[1:3]); HERE = os.path.dirname(os.path.abspath(__file__))
text = open(os.path.join(S, "SKILL.md"), encoding="utf-8").read()
D = "${CLAUDE_SKILL_DIR}/scripts/ts.ps1"
BASH = 'Bash(sh "${CLAUDE_SKILL_DIR}/scripts/ts.sh" *) '
own = f'PowerShell(& "{D}" *)'
hand = lambda body: "```!\necho \\' '\n<# ' >/dev/null\nsh \"${CLAUDE_SKILL_DIR}/scripts/ts.sh\" <<'THAI_SAVER_Q'\n$ARGUMENTS\nTHAI_SAVER_Q\ntrue <<'THAI_SAVER_PS'\n#>\n" + body + "\n<#\nTHAI_SAVER_PS\n#>\n```"
V = {"one line": (own, f"```!\n& \"{D}\" --asked 'parts.csv'\n```", ""), "one line, no rule": ("", f"```!\n& \"{D}\" --asked 'parts.csv'\n```", ""),
     "echo alone": ("", "```!\necho 'HAND OVER'\n```", ""), "both, echo": ("", hand("echo 'HAND OVER'"), ""), "both, Write-Output": ("", hand("Write-Output 'HAND OVER'"), "")}
def one(item):
    name, (rule, block, extra) = item
    d = os.path.join(tempfile.mkdtemp(), "thai-saver"); shutil.copytree(S, d)
    t = re.sub(r"^allowed-tools:.*\n", lambda m: f"allowed-tools: {BASH}{rule}\n{extra}", text, flags=re.M)
    if block: t = re.sub(r"^```!\n.*?^```", lambda m: block, t, flags=re.S | re.M)
    open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8", newline="\n").write(t)
    r = subprocess.run([sys.executable, os.path.join(HERE, "e2e.py"), d, FX, "p"], capture_output=True, encoding="utf-8", errors="replace")
    o = r.stdout + r.stderr
    why = re.findall(r'```": (.*)', o)
    return f"## {name}: ok {len(re.findall('^ok ', o, re.M))} bad {len(re.findall('^BAD ', o, re.M))}\n   " + "\n   ".join(dict.fromkeys([w[:300] for w in why] + re.findall("^(?:BAD .*|.*(?:HAND OVER|HELP|SHOWN).*|.*shell tools.*)", o, re.M)))
with cf.ThreadPoolExecutor(3) as ex:
    for r in ex.map(one, V.items()): print(r, flush=True)
