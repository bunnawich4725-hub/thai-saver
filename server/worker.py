# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""One long job in a process of its own: worker.py FOLDER. It is done by job.py of the skill, the same code as in the program.

FOLDER holds order.json and text.txt; result.md is written there, and what is done so far is kept there, so the same order goes on where it was cut.
Each request and the end are told on stdout, a line of json each. It ends at once when the one who started it does."""
import glob, json, os, re, sys, threading

folder = os.path.abspath(sys.argv[1])
os.environ["THAI_SAVER_CACHE"] = os.path.join(folder, "kept")
os.environ.pop("THAI_SAVER_LOG", None)
import ais
import job
from table import load

WHY = [(r"letters of another language", "มีตัวอักษรภาษาอื่นปน"), (r"came back as it was", "ไม่ได้แปล"), (r"much shorter", "สั้นกว่าต้นฉบับมาก"), (r"partly not translated", "แปลไม่ครบบรรทัด"),
       (r"not Thai words: (.*)", r"คำที่ไม่มีในพจนานุกรม: \1"), (r"without the name (.*)", r"ไม่มีชื่อ \1"), (r"without the number (.*)", r"ไม่มีตัวเลข \1"), (r"(.+)", r"ไม่พบ \1")]
SAYS = [  # what job.py tells an AI, for a person; "" is not for them
    (r"INCOMPLETE: (\d+) of (\d+) lines are not translated.*", r"ยังไม่ได้แปล \1 จาก \2 บรรทัด ในผลทำเครื่องหมาย [ยังไม่ได้แปล] ไว้"),
    (r"INCOMPLETE: pieces ([\d, ]+) of (\d+) got no answer.*", r"ขาดส่วนที่ \1 จากทั้งหมด \2 ส่วน ผลนี้จึงไม่ครบทั้งไฟล์"),
    (r".*could not be merged.*", "รวมผลของแต่ละส่วนเป็นฉบับเดียวไม่สำเร็จ จึงแสดงแยกทีละส่วน"),
    (r"CHECK: (\d+) lines lack.*", r"มี \1 บรรทัดที่ควรอ่านเทียบกับต้นฉบับ"),
    (r"CHECK: this AI garbled Thai words in about (\d+) of (\d+).*", r"AI ตัวนี้สะกดคำไทยเพี้ยนราว \1 จาก \2 บรรทัดในรอบแรก คำที่ผิดความหมายอาจยังเหลืออยู่"),
    (r"CHECK: these names were translated in more than one way, tell the user: (.*)", r"ชื่อที่แปลไม่เหมือนกันทุกที่: \1"),
    (r"CHECK: the AI gave no list of names.*", "ชื่อเดียวกันอาจสะกดไม่เหมือนกันทุกที่"),
]
TASK = {"summary": "สรุปทั้งไฟล์", "th": "แปลเป็นภาษาไทยทั้งไฟล์", "en": "แปลเป็นภาษาอังกฤษทั้งไฟล์"}
tell = lambda **x: print(json.dumps(x, ensure_ascii=False), flush=True)


def thai(lines):
    """The lines for a person. A CHECK nobody wrote words for is shown as it is, never dropped."""
    out = []
    for l in lines:
        m = re.fullmatch(r"- (.*?): (.* › .*)", l)
        if m:
            why = next(re.sub(a, b, m[1]) for a, b in WHY if re.fullmatch(a, m[1]))
            out.append(f"{why}: {m[2]}")
            continue
        for a, b in SAYS:
            if re.fullmatch(a, l, re.S):
                out.append(re.sub(a, b, l, flags=re.S))
                break
        else:
            if re.match("CHECK|INCOMPLETE|NO TIME|BIG FILE", l):
                out.append("หมายเหตุจากโปรแกรม: " + l)
    return out


def watch():
    sys.stdin.buffer.read()  # comes to its end when the service is gone
    os._exit(3)


def main():
    threading.Thread(target=watch, daemon=True).start()
    with open(os.path.join(folder, "order.json"), encoding="utf-8") as f:
        order = json.load(f)
    path = os.path.join(folder, "text.txt")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    job.LONGEST = order["seconds"]
    one = job.API = ais.speaker(order["ai"], order["url"])
    call, lock, seen = one.call, threading.Lock(), [0, 0, 0]

    def counted(*a, **k):
        try:
            return call(*a, **k)
        finally:  # a request that failed was asked too
            with lock:
                now = [one.asked, one.used["prompt"], one.used["completion"]]
                tell(asked=now[0] - seen[0], sent=now[1] - seen[1], got=now[2] - seen[2])
                seen[:] = now

    one.call = counted
    missing = None
    for _ in range(4):
        for old in glob.glob(os.path.join(folder, "text-*.md")):
            os.unlink(old)
        lines = job.translate(path, text, TASK[order["to"]], False) if order["kind"] == "translate" else job.job(path, load(path), TASK["summary"], ask_big=False)
        m = re.match(r"INCOMPLETE: (\d+) of \d+ lines are not translated \(the time was over\)", lines[0])
        if not m or missing is not None and int(m[1]) >= missing:  # only time was missing, and the last run brought something: on it goes
            break
        missing = int(m[1])
    found = glob.glob(os.path.join(folder, "text-*.md"))
    if not found:
        raise ValueError("no result: " + lines[0][:200])
    with open(found[0], encoding="utf-8") as f:
        result = f.read()
    told = thai(lines)
    if order["kind"] == "summary":
        odd = ais.unknown_figures(text, result)
        if odd:
            told.append("ตัวเลขในสรุปที่ไม่พบในไฟล์ ให้ตรวจก่อนใช้: " + ", ".join(odd[:12]) + (f" และอีก {len(odd) - 12}" if len(odd) > 12 else ""))
    os.replace(found[0], os.path.join(folder, "result.md"))
    tell(end="stopped" if any(l.startswith("INCOMPLETE") for l in lines) else "done", told=told)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as e:
        tell(end="failed", no=f"{type(e).__name__}: {str(e)[:200]}")
