# -*- coding: utf-8 -*-
"""The memory of files already read: python3 tests/kept.py thai-saver. No network, no AI."""
import gzip, json, os, re, shutil, stat, subprocess, sys, tempfile, threading, time
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
HOME = tempfile.mkdtemp(); os.environ["THAI_SAVER_CACHE"] = C = os.path.join(HOME, "ความจำ ของฉัน")
import ask, kept, paper, table
FILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "files"); ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:500])


reads = []; real = table.read_paper
def counted(p): reads.append(p); return real(p)
table.read_paper = counted; kept.SLOW = 0
ASKS = ["ลาป่วยกี่วันต้องมีใบรับรองแพทย์", "ข้อ 2 ว่าอย่างไร", "สาขาไหนมากที่สุด", "มีหัวข้ออะไรบ้าง", "หน้า 2 พูดถึงอะไร"]
for name in ("handbook-chrome.pdf", "bylaw-libre.pdf", "handbook.docx", "bylaw.docx", "bylaw-lab.pdf"):
    f = os.path.join(HOME, name); shutil.copy(os.path.join(FILES, name), f)
    os.environ["THAI_SAVER_CACHE"] = "0"; first = [ask.answer([f, q]) for q in ASKS]
    os.environ["THAI_SAVER_CACHE"] = C; reads.clear(); ask.answer([f, ASKS[0]]); n = len(reads); second = [ask.answer([f, q]) for q in ASKS]
    t(f"{name}: read once, then not again", n == 1 and len(reads) == 1, reads); t(f"{name}: the same answers letter for letter", first == second)
    a, b = real(f), kept.read(f, counted); t(f"{name}: all of it is kept", json.dumps(kept.pack(a), ensure_ascii=False) == json.dumps(kept.pack(b), ensure_ascii=False) and list(a) == list(b) and [type(p.heads) for p in a.parts] == [type(p.heads) for p in b.parts])
f = os.path.join(HOME, "handbook.docx"); reads.clear()
g = os.path.join(HOME, "สำเนา.docx"); shutil.copy(f, g); out = ask.answer([g, ASKS[0]]); t("a copy under another name is known, and named as it is now", not reads and "สำเนา.docx" in out and "handbook.docx" not in out, out)
when = os.stat(f); shutil.copy(os.path.join(FILES, "bylaw.docx"), g); os.utime(g, (when.st_mtime, when.st_mtime)); kept.forget(); ask.answer([f, ASKS[0]]); reads.clear()
shutil.copy(os.path.join(FILES, "bylaw.docx"), f); os.utime(f, (when.st_mtime, when.st_mtime)); out = ask.answer([f, "ข้อ 2 ว่าอย่างไร"]); t("a changed file with the same name and time is read anew", len(reads) == 1, out)
one = [p for *_, p in kept.ours(C)]
if os.name != "nt": t("only this user can read it", all(stat.S_IMODE(os.stat(p).st_mode) == 0o600 for p in one) and stat.S_IMODE(os.stat(C).st_mode) == 0o700, [oct(os.stat(p).st_mode) for p in one])
right = ask.answer([f, "ข้อ 2 ว่าอย่างไร"])
for what, data in (("empty", b""), ("cut short", open(one[0], "rb").read()[:200]), ("not gzip", b"hello"), ("other json", gzip.compress(b'{"parts": 5}')), ("no json", gzip.compress(b"\xff\xfe"))):
    for p in one: open(p, "wb").write(data)
    reads.clear(); out = ask.answer([f, "ข้อ 2 ว่าอย่างไร"]); t(f"a damaged memory ({what}): the file is read, the answer is the same", out == right and len(reads) == 1, out)
    reads.clear(); ask.answer([f, "ข้อ 2 ว่าอย่างไร"]); t(f"and it is mended ({what})", not reads)
old = kept.name_of(f); src = kept.HERE; new = os.path.join(HOME, "code"); shutil.copytree(S, new, ignore=shutil.ignore_patterns("__pycache__")); open(os.path.join(new, "pdf.py"), "a").write("\n# newer\n"); kept.HERE = new; t("newer code reads anew", kept.name_of(f) != old); kept.HERE = src
blocked = os.path.join(HOME, "file"); open(blocked, "w").close(); os.environ["THAI_SAVER_CACHE"] = blocked; t("a folder that can't be made: the answer still comes", ask.answer([f, "ข้อ 2 ว่าอย่างไร"]) == right); os.environ["THAI_SAVER_CACHE"] = C
os.environ["THAI_SAVER_CACHE"] = "0"; kept_before = len(kept.ours(C)); reads.clear(); ask.answer([f, "ข้อ 2 ว่าอย่างไร"]); t("switched off: read every time, nothing kept", len(reads) == 1 and len(kept.ours(C)) == kept_before and kept.folder() == ""); os.environ["THAI_SAVER_CACHE"] = C
kept.forget(); kept.SLOW = 99; ask.answer([f, "ข้อ 2 ว่าอย่างไร"]); t("a file that is read quickly is not kept", not kept.ours(C)); kept.SLOW = 0
outs = []; many = [threading.Thread(target=lambda: outs.append(ask.answer([f, "ข้อ 2 ว่าอย่างไร"]))) for _ in range(6)]; [x.start() for x in many]; [x.join() for x in many]
t("six questions at once: all right, one whole file kept, nothing left over", outs == [right] * 6 and len(os.listdir(C)) == 1, os.listdir(C))
mine = os.path.join(C, "ของฉัน.txt"); open(mine, "w").close(); open(os.path.join(C, "tmp1.tmp"), "w").close()
stale = os.path.join(C, "a" * 40 + kept.END); open(stale, "wb").write(b"x"); os.utime(stale, (time.time() - 15 * 86400,) * 2); kept.tidy(C); t("what was not used for 14 days goes", not os.path.exists(stale) and len(kept.ours(C)) == 1)
kept.ROOM, keep_room = 10, kept.ROOM; kept.tidy(C); kept.ROOM = keep_room; t("what does not fit goes", not kept.ours(C))
ask.answer([f, "ข้อ 2 ว่าอย่างไร"]); out = ask.answer(["ล้างความจำ"]); t("forget deletes ours and nothing else", "1 ไฟล์" in out and not kept.ours(C) and os.path.exists(mine) and os.path.exists(os.path.join(C, "tmp1.tmp")), out); t("forget with nothing kept", "ไม่มีไฟล์" in ask.answer(["forget"]))
t("a damaged document tells its own error", "NO DATA" in ask.answer([mine.replace(".txt", ".docx"), "ก"]) if open(mine.replace(".txt", ".docx"), "wb").write(b"no") else False)
env = {k: v for k, v in os.environ.items() if k != "THAI_SAVER_CACHE"}
where = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import kept; print(kept.folder())", S], capture_output=True, text=True, encoding="utf-8", env={**env, "PYTHONUTF8": "1"}).stdout.strip(); t("by default in the user's own cache folder", os.path.isabs(where) and where.endswith("thai-saver") and ("ache" in where or os.name == "nt"), where)
shutil.rmtree(HOME, ignore_errors=True)
print("kept", ok, "ok", bad, "bad"); sys.exit(bool(bad))
