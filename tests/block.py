"""Runs the command block of SKILL.md as Claude Code would, in the shell named: sh, powershell or pwsh.

    python tests/block.py thai-saver powershell
"""
import base64, os, re, subprocess, sys, tempfile

skill, shell = os.path.abspath(sys.argv[1]), sys.argv[2]
text = open(os.path.join(skill, "SKILL.md"), encoding="utf-8").read()
block = re.search(r"^```!\n(.*?)^```", text, re.S | re.M).group(1)
ASKED = {"thai": ("ผ้าเบรกวีออสเหลือกี่ชุด", "89"), "file named": ("stock.csv ผ้าเบรกวีออสเหลือกี่ชุด", "89"),
         "quotes": ("""ผ้าเบรก "วีออส" it's $HOME `x` เหลือกี่ชุด""", "89"), "nothing typed": ("", "/thai-saver")}
bad = 0
with tempfile.TemporaryDirectory() as d:
    with open(os.path.join(d, "stock.csv"), "w", encoding="utf-8") as f:
        f.write("ชื่อ,ราคาขาย,คงเหลือ\nผ้าเบรก วีออส,3365,89\nหัวเทียน ซิตี้,120,14\n")
    for name, (question, want) in ASKED.items():
        if shell != "sh":
            want = "REQUEST: " + question  # PowerShell only hands the request over
        code = block.replace("${CLAUDE_SKILL_DIR}", skill.replace("\\", "/") if shell == "sh" else skill).replace("$ARGUMENTS", question)
        if shell == "sh":
            run = [r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else "bash", "-c", code]  # plain bash is WSL there
        else:
            run = [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", base64.b64encode(code.encode("utf-16-le")).decode()]
        r = subprocess.run(run, cwd=d, capture_output=True, stdin=subprocess.DEVNULL, timeout=100)
        out, err = r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
        # what the shell must not leave behind: its own errors, or the other shell's half of the block
        ok = r.returncode == 0 and want in out and "THAI_SAVER_" not in out and "ParserError" not in err and "Out-Null" not in out
        bad += not ok
        print("ok " if ok else "BAD", "block:", name)
        if not ok:
            print("  exit", r.returncode, "\n  out:", out[:1500], "\n  err:", err[:1500])
print(shell, sys.platform, len(ASKED) - bad, "ok", bad, "bad")
sys.exit(bool(bad))
