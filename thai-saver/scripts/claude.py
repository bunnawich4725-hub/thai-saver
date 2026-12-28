# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""The other model behind the claude command: everything that is tied to Claude Code is in this file."""
import glob, json, os, re, shutil, signal, subprocess, tempfile


def chat_model():
    """The model this chat runs on, as far as Claude Code shows it; empty when unknown."""
    sid, home = os.environ.get("CLAUDE_CODE_SESSION_ID", ""), os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    for p in glob.glob(os.path.join(glob.escape(home), "projects", "*", glob.escape(sid) + ".jsonl")) if sid else []:
        try:
            with open(p, "rb") as f:
                f.seek(max(0, os.path.getsize(p) - 400_000))
                lines = f.read().decode("utf-8", "replace").splitlines()
            for l in reversed(lines):
                if '"assistant"' in l:
                    try:
                        x = json.loads(l)
                    except ValueError:
                        continue
                    m = x.get("type") == "assistant" and (x.get("message") or {}).get("model") or ""
                    if m.startswith("claude"):
                        return m
        except OSError:
            pass
    if os.environ.get("ANTHROPIC_MODEL"):
        return os.environ["ANTHROPIC_MODEL"]
    for p in (".claude/settings.local.json", ".claude/settings.json", os.path.join(home, "settings.json")):
        try:
            with open(p, encoding="utf-8") as f:
                m = json.load(f).get("model")
            if m:
                return str(m)
        except (OSError, ValueError, AttributeError):
            pass
    return ""


def claude():
    """The claude command: from PATH, or from where the installers and the desktop and editor apps keep it."""
    home, npm = os.path.expanduser("~"), os.environ.get("APPDATA") or ""
    places = [shutil.which("claude"), os.environ.get("CLAUDE_CODE_EXECPATH")]
    if os.name == "nt":
        places += [os.path.join(home, ".local", "bin", "claude.exe"), npm and os.path.join(npm, "npm", "claude.cmd")]
    else:
        places += [os.path.join(home, ".local", "bin", "claude"), "/opt/homebrew/bin/claude", "/usr/local/bin/claude"]
    for p in places:
        if p and os.path.isfile(p) and re.match(r"claude(?:\.\w+)?$", os.path.basename(p).lower()):
            return p
    raise ValueError("the claude command is not on this computer's PATH")


def ask_claude(command, prompt, timeout, folder):
    """Runs the command and returns what it wrote. When time is up everything it started ends too, or Windows waits on for the rest."""
    more = {} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", cwd=folder, **more)
    try:
        return p.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise


def call(model, system, prompt, timeout):
    """One call to another model with no tools. Returns the answer, tokens and cost; raises ValueError when it gives none."""
    exe = claude()
    with tempfile.TemporaryDirectory() as d:  # in a file: Windows mangles long arguments
        with open(os.path.join(d, "system.txt"), "w", encoding="utf-8") as f:
            f.write(system)
        try:
            wrote, error = ask_claude([exe, "-p", "--model", model, "--output-format", "json", "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
                                "--system-prompt-file", os.path.join(d, "system.txt")], prompt, max(1, timeout), d)
        except subprocess.TimeoutExpired:
            raise ValueError(f"{model} took too long")
    try:
        x = json.loads(wrote)
        x = x[-1] if isinstance(x, list) else x
        u, text = x["usage"], (x.get("result") or "").strip()
    except (ValueError, KeyError, IndexError, TypeError):
        raise ValueError(f"{model} did not answer: {(error or wrote).strip()[-200:]}")
    if x.get("is_error") or not text:
        raise ValueError(f"{model} did not answer: {text[:200]}")
    if x.get("stop_reason") == "max_tokens":
        raise ValueError(f"{model} ran out of room before the end")
    return text, u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u["output_tokens"], x.get("total_cost_usd") or 0, u["output_tokens"]
