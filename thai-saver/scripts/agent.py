#!/usr/bin/env python3
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""thai saver in other agent programs: Codex, Gemini CLI, Antigravity, Copilot and others that read a folder with a SKILL.md.

python agent.py install              puts the skill in .agents/skills of the user's own folder, for every project
python agent.py install --project    in .agents/skills of the folder you are in, for this project only
python agent.py install --to FOLDER  in another skills folder, for a program that reads only its own
ts.sh --agent ...                    what the installed skill runs: the same words and the same lines as ask.py

The one difference from ask.py: no second AI is ever asked from here. In Claude Code a summary of a long file goes to a cheaper Claude;
in another program that would send the file to a company the user did not choose, so the program is told to read the file itself.
"""
import os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask, job, lookup
from api import Nobody

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMAND = "COMMAND-gemini.toml"  # becomes /thai of Gemini CLI, where the code runs before the AI is asked: one request instead of three
FORM = "SKILL-other-agents.md"  # becomes SKILL.md where it is installed; under that name here, two skills would be found in one folder
ALONE = "thai saver asks no second AI from this program"
HELP = """HELP: show this to the user as it is.
thai saver Demo: ถามเรื่องในไฟล์ โดยไม่ต้องให้ AI อ่านทั้งไฟล์
จัดทำโดย Bunnawich ใช้ฟรี ห้ามใช้ในธุรกิจ เงื่อนไขอยู่ใน NOTICE.md
พิมพ์ชื่อ thai-saver ตามด้วยสิ่งที่อยากรู้ เช่น
- ใช้ thai-saver ผ้าเบรกวีออสเหลือกี่ชุด
- ใช้ thai-saver stock.xlsx ตัวไหนใกล้หมด
ไม่ต้องพิมพ์ชื่อไฟล์ ถ้าในโฟลเดอร์มีไฟล์เดียวหรือชื่อสินค้าอยู่แค่ในไฟล์เดียว"""


def answer(words):
    """The lines of ask.py for these words, with what it says of Claude Code put right."""
    if words[:1] == ["rows"]:
        return f"NO DATA: {ALONE}, so there is no row job here. Read the rows with: FILE table, and do the job yourself"
    job.API = Nobody(f"{ALONE}. Run it with: FILE table, and do the job from that")
    out = ask.answer(words)
    if not words:
        return HELP + out[len(ask.HELP):]
    return out.replace("Start Claude Code in the folder", "Start this program in the folder", 1) if out.startswith("NO DATA") else out


def with_rules(words):
    """The same for /thai of Gemini CLI, and below it the rules that these lines need, and no others: on a small file the fixed rules cost more than the file."""
    lines, rules = answer(words).split("\n"), []
    small, lines = lookup.EVERY_ROW in lines[1:3], [l for l in lines if l != lookup.EVERY_ROW]
    if any(re.search(r": count [\d,]+, total|^worked out from|^GROUPS|\d rows\b", l) for l in lines):
        rules.append("Copy the figures exactly, with their units; do not add them up again.")
    notes = [l for l in lines if re.match(r"[A-Z][A-Z0 ]{3,}( by code)?:", l)]
    if any(not l.startswith(("NOT CALCULATED by code", "READ AS")) for l in notes):  # those two say all of it themselves
        rules.append("Do what the lines in capitals say, tell in plain Thai what they mean for the user, and hide nothing that is missing.")
    if re.match(r"FILE .*\(.+\)", lines[0]):
        rules.append("The file was guessed: name it.")
    if not small:
        rules.append("If nothing above answers the request, say that it was not found in that file, and stop. Only when the request needs the whole file (summary, translation, every row): say that this uses many tokens and ask the user first. Keep conditions and real doubt. Health, food, electricity, gas, law: keep the safety limits.")
    return "\n".join(lines + ["RULES:"] * bool(rules) + rules)


def ours(folder):
    """Is this folder a thai saver, which may be replaced by a newer one?"""
    try:
        with open(os.path.join(folder, "SKILL.md"), encoding="utf-8") as f:
            return bool(re.search(r"(?m)^name: thai-saver\s*$", f.read(400)))
    except (OSError, ValueError):
        return False


def command(target):
    """Gives Gemini CLI its command when the user has that program, for the copy in the user's own folder only. What to tell about it, or nothing.
    Not under the name thai-saver: Gemini CLI makes a command of that name for the skill, and would rename this one (0.74.1, 1 Jan 2027)."""
    home = os.path.expanduser("~"); at = os.path.join(home, ".gemini", "commands", "thai.toml")
    if target != os.path.join(home, ".agents", "skills", "thai-saver") or not os.path.isdir(os.path.join(home, ".gemini")):
        return ""
    if os.path.lexists(at):
        with open(at, encoding="utf-8", errors="replace") as f:
            if not f.readline().startswith("# thai saver in Gemini CLI"):
                return f"\nข้อควรรู้: มี {at} ของคุณอยู่แล้ว จึงไม่ได้แตะ"
    with open(os.path.join(SKILL, COMMAND), encoding="utf-8") as f:
        text = f.read()
    run = f'& "{target}\\scripts\\ts.ps1" --agent --asked --rules {{{{args}}}}' if os.name == "nt" else f'sh "{target}/scripts/ts.sh" --agent --asked --rules {{{{args}}}}'
    os.makedirs(os.path.dirname(at), exist_ok=True)
    with open(at, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace("{{RUN}}", "{" + run + "}"))
    return "\nใน Gemini CLI พิมพ์ /thai ตามด้วยสิ่งที่อยากรู้ จะใช้โทเคนน้อยกว่า เพราะโค้ดทำงานก่อนถาม AI"


def twin(target):
    """What to tell when the copy for Claude Code stands beside this one: Cursor reads .claude/skills as well, and Copilot that of a project, but that copy is written for Claude Code alone."""
    other = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(target))), ".claude", "skills", "thai-saver")
    return f"\nข้อควรรู้: มีชุดสำหรับ Claude Code อยู่ที่ {other} ด้วย Cursor และบางโปรแกรมอ่านโฟลเดอร์นั้นเช่นกัน ถ้าเห็น thai-saver สองตัว ให้เลือกตัวที่อยู่ใน .agents" if ours(other) else ""


def install(words):
    """Puts a copy of the skill where the other programs look. Nothing is deleted, and a folder that is not a thai saver is left alone."""
    here, to = "--project" in words, ask.flag(words, "--to")
    left = [w for w in words if w != "--project"]
    if left or here and to:
        raise ValueError("use: install, install --project, or install --to FOLDER")
    target = os.path.join(os.path.abspath(os.path.expanduser(to)) if to else os.path.join(os.getcwd() if here else os.path.expanduser("~"), ".agents", "skills"), "thai-saver")
    if os.path.realpath(target) == os.path.realpath(SKILL):
        raise ValueError("that is the folder this is run from. Run it from the thai-saver folder you downloaded")
    if os.path.lexists(target) and not ours(target):
        raise ValueError(f"{target} is there already and is not a thai saver, so it was left as it is")
    with open(os.path.join(SKILL, FORM), encoding="utf-8") as f:
        text = f.read()
    os.makedirs(os.path.join(target, "scripts"), exist_ok=True)
    for f in sorted(os.listdir(os.path.join(SKILL, "scripts"))):
        if os.path.isfile(os.path.join(SKILL, "scripts", f)):
            shutil.copyfile(os.path.join(SKILL, "scripts", f), os.path.join(target, "scripts", f))
    for f in ("LICENSE.md", "NOTICE.md", FORM, COMMAND):
        shutil.copyfile(os.path.join(SKILL, f), os.path.join(target, f))
    # a project's folder moves with the project, so its path is written from the project; any other is written in full, as the program may start anywhere
    place = ".agents/skills/thai-saver" if here else target
    with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8", newline="\n") as f:  # last: without it no program sees a half-made copy
        f.write(text.replace("{SKILL}", place.replace("\\", "/")).replace("{SKILL_WINDOWS}", place.replace("/", "\\")))
    return target


if __name__ == "__main__":
    for f in (sys.stdin, sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8", errors="replace")
    words = sys.argv[1:]
    if words[:1] == ["install"]:
        try:
            at = install(words[1:])
            print(f"ติดตั้งแล้วที่ {at}\nปิดแล้วเปิดโปรแกรม AI ใหม่ จากนั้นพิมพ์ว่า ใช้ thai-saver ตามด้วยสิ่งที่อยากรู้ (ใน Codex พิมพ์ $thai-saver){command(at)}{twin(at)}")
        except (ValueError, OSError) as e:
            print(f"ติดตั้งไม่สำเร็จ: {e}")
            sys.exit(1)
    else:
        if words[:1] == ["--asked"]:  # one text, from ts.sh; ts.ps1 takes it out itself
            words = ask.split_words(" ".join(words[1:]).strip())
        else:
            words = words or ask.typed()
        print(with_rules(words[1:]) if words[:1] == ["--rules"] else answer(words))
