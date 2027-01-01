# -*- coding: utf-8 -*-
"""Whole-file jobs: cutting, pace and JSON. python3 tests/jobs.py thai-saver. A stand-in service on this computer, no account."""
import json, os, random, re, sys, tempfile, threading, time
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
os.environ["THAI_SAVER_CACHE"] = "0"
import api, ask, job, reader, table
ok = bad = 0; TMP = tempfile.mkdtemp(); os.chdir(TMP)


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:600])


# ---------------------------------------------------------------- one block longer than a piece
bare = lambda s: re.sub(r"\s+", "", s)
R = random.Random(5)
TEXTS = {"with spaces": "นายจ้างต้องแจ้งพนักงานล่วงหน้า " * 3000, "no space at all": "นายจ้างต้องแจ้งพนักงานล่วงหน้าผู้น้ำที่เก็บไว้" * 1500, "sentences": "".join(f"The fee of item {i} is {i * 1234:,}.50 baht. " for i in range(4000)),
         "lines": "".join(f"แถว {i} ราคา {i * 7:,} บาท\n" for i in range(4000)), "numbers side by side": "".join(f"รหัส{R.randint(10**6, 10**9)}และ{R.randint(1000, 99999):,}.{R.randint(10, 99)}บาท" for _ in range(2500))}
for name, text in TEXTS.items():
    for limit in (300, 5000):
        p = job.pieces([("x", [(None, "สั้น"), (None, text), (None, "ท้าย")])], limit); sizes = [ask.tokens(x) for x in p]
        t(f"{name}, {limit}: no piece is larger than the limit", max(sizes) <= limit * 1.02 + 10, max(sizes)); t(f"{name}, {limit}: not cut smaller than needed", len(p) <= 2.2 * ask.tokens(text) / limit + 2, len(p))
        t(f"{name}, {limit}: nothing lost, nothing twice", bare("".join(p)) == bare("สั้น" + text + "ท้าย"))
        ends = [(a.rstrip("\n"), b.lstrip("\n")) for a, b in zip(p, p[1:])]
        t(f"{name}, {limit}: never inside a number or a Thai letter with its marks", not any(re.search(r"[\d๐-๙][,.]?$", a) and re.match(r"[,.]?[\d๐-๙]", b) or re.match(r"[\u0E30-\u0E3A\u0E45\u0E47-\u0E4E]", b) or re.search(r"[\u0E40-\u0E44]$", a) for a, b in ends), [(a[-15:], b[:15]) for a, b in ends][:5])
p = job.pieces([("x", [(None, TEXTS["lines"])])], 5000); t("cut between lines when there are lines", all(re.search(r"บาท\s*$", x) for x in p), [x[-20:] for x in p])
p = job.pieces([("x", [(None, TEXTS["sentences"])])], 5000); t("cut between sentences when there are any", all(re.search(r"baht\.\s*$", x) for x in p), [x[-20:] for x in p])
small = [("x", [("ก", "หนึ่ง"), ("ก", "สอง"), ("ข", "สาม")])]; t("short blocks as before", job.pieces(small, 5000) == ["\n## ก\nหนึ่ง\n\nสอง\n\n\n## ข\nสาม\n"], job.pieces(small, 5000))
open("wide.csv", "w", encoding="utf-8").write("ชื่อ,ราคา,หมายเหตุ\nหมวก,120," + "สีแดงสดใสมาก " * 2500 + "\nถุงเท้า,45,ดำ\n")
p = job.pieces(ask.load("wide.csv"), 2000); joined = "".join(p); t("one very long table row: cut, with the headings in every piece", len(p) > 3 and max(map(ask.tokens, p)) <= 2100 and all("ชื่อ|ราคา" in x for x in p) and joined.count("สีแดงสดใสมาก") == 2500 and "ถุงเท้า|45|ดำ" in joined, (len(p), max(map(ask.tokens, p)), joined.count("สีแดงสดใสมาก"), p[1][:200]))
t("and every later piece says which row goes on", all("หมวก" in x for x in p[:-1]), [x[:120] for x in p])
start = time.time(); job.pieces([("x", [(None, "กขค " * 400000)])], 5000); t("a very long one is cut fast", time.time() - start < 20, time.time() - start)
# a question on plain writing: the parts it is looked for in are never cut inside a number either
text = "".join(f"เงื่อนไขที่{i}จอดรถซ้อนคันปรับ{i * 1111 + 100000}บาทต่อครั้งโดยไม่มีข้อยกเว้น" for i in range(400)); numbers = set(re.findall(r"\d{6}", text))
parts = table.load_text(text); t("plain writing: every number whole, nothing lost", "".join(b for _, b in parts) == text and all(any(n in b for _, b in parts) for n in numbers) and max(len(b) for _, b in parts) <= 1200, [b[-12:] for _, b in parts][:5])
rows = "\n".join(json.dumps({"messages": [{"role": "user", "content": text}]}, ensure_ascii=False) for _ in range(2)); parts = table.load_text(rows); t("and so in long records", all(any(n in b for _, b in parts) for n in numbers), len(parts))


# ---------------------------------------------------------------- the pace of a service
class Clock:
    """Time that passes only when someone sleeps, for all threads together."""
    def __init__(self): self.now, self.lock = 1000.0, threading.Condition(); self.wake = []; self.busy = 0

    def sleep(self, s):
        with self.lock:
            until = self.now + s; self.wake.append(until); self.lock.notify_all()
            while self.now < until - 1e-9:
                if len(self.wake) >= self.busy and min(self.wake) > self.now: self.now = min(self.wake); self.lock.notify_all()
                else: self.lock.wait(0.02)
            self.wake.remove(until); self.lock.notify_all()


import http.server
LIMIT, HITS, SEEN, AFTER, MODE = [10], [], [], [None], ["limit"]; CLOCK = Clock(); GATE = threading.Lock()


class Service(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with GATE:
            now = CLOCK.now; HITS[:] = [h for h in HITS if now - h < 60]; good = len(HITS) < LIMIT[0] and MODE[0] == "limit"; SEEN.append((now, good))
            if good: HITS.append(now)
        x = json.dumps({"choices": [{"message": {"content": "ผลของ " + str(re.findall(r"ย่อหน้าที่ \d+", b["messages"][1]["content"])[:1])}, "finish_reason": "stop"}], "usage": {}} if good else {"error": {"message": "busy"}}, ensure_ascii=False).encode()
        self.send_response(200 if good else 429)
        if not good and AFTER[0]: self.send_header("Retry-After", AFTER[0])
        self.send_header("Content-Length", str(len(x))); self.end_headers(); self.wfile.write(x)


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Service); threading.Thread(target=server.serve_forever, daemon=True).start(); PORT = server.server_address[1]; TURN = [0]


def fresh(limit, after=None, mode="limit", **more):
    LIMIT[0], AFTER[0], MODE[0] = limit, after, mode; HITS.clear(); SEEN.clear(); CLOCK.now += 1000; TURN[0] += 1
    return api.Api(f"http://127.0.0.1:{PORT}/v{TURN[0]}", "m", 8192, "k", None, sleep=CLOCK.sleep, clock=lambda: CLOCK.now, **more)


def whole(n, a):
    """A summary of n paragraphs by the stand-in: the lines, and how long it took."""
    job.API = a; open("r.txt", "w").write("x"); start = CLOCK.now
    data = [("doc", [(None, f"ข้อความย่อหน้าที่ {i} " + "เนื้อหาเอกสารทดสอบ" * 20) for i in range(n)])]
    try: return job.job("r.txt", data, "สรุป", ask_big=False), CLOCK.now - start
    finally: job.API = None


for what, more in (("whose pace is known", {"gap": 6.5}), ("whose pace nobody knows", {}), ("that says when to come back", {"after": "20"})):
    a = fresh(10, **{k: v for k, v in more.items() if k == "after"}, **{k: v for k, v in more.items() if k != "after"}); out, took = whole(260, a); said = "\n".join(out)
    t(f"ten requests a minute, a service {what}: no piece is missing", "INCOMPLETE" not in said and "JOB DONE" in said and sum(g for _, g in SEEN) >= 20, (said[:300], len(SEEN), took))
    if more.get("gap"): t("and with the pace known at most one is refused (the clock of this test jumps between sending and arriving)", sum(not g for _, g in SEEN) <= 1, [x for x in SEEN if not x[1]])
    t(f"few requests for nothing ({what})", len(SEEN) <= 1.7 * sum(g for _, g in SEEN), (len(SEEN), sum(g for _, g in SEEN)))
a = fresh(100, gap=6.5); start = CLOCK.now; [a.call("s", "p", 30) for _ in range(3)]; t("the few requests of one question do not wait for each other", CLOCK.now - start < 2, CLOCK.now - start)
a = fresh(100, gap=6.5); start = CLOCK.now; [a.call("s", "p", 30) for _ in range(20)]; t("a question is never refused by our own pace: the service decides", len(SEEN) == 20, len(SEEN))
a = fresh(100, gap=6.5); b = api.Api(a.url, "m", 8192, "k", None, sleep=CLOCK.sleep, clock=lambda: CLOCK.now, gap=6.5); start = CLOCK.now; [x.call("s", "p", 300) for x in (a, b) * 6]; t("two that speak to one service share its pace", CLOCK.now - start >= 55, CLOCK.now - start)
a = fresh(10, gap=6.5); out, took = whole(2500, a); said = "\n".join(out); t("more than fits the time at this pace: said before anything is sent", said.startswith("NO TIME") and not SEEN and "9 requests a minute" in said, (said[:300], len(SEEN)))
a = fresh(0, mode="never"); start = CLOCK.now
try: a.call("s", "p", 560); said = ""
except api.Silent as e: said = str(e)
t("a service that refuses for good (a quota of the day): given up after a minute and a half, not nine", "too many requests" in said and CLOCK.now - start < 130, (said, CLOCK.now - start))
a = fresh(0, after="4000"); start = CLOCK.now
try: a.call("s", "p", 560); said = ""
except api.Silent as e: said = str(e)
t("told to come back after the time is over: given up at once, with the reason", len(SEEN) == 1 and CLOCK.now - start < 1 and "4,000" in said, (said, len(SEEN)))
PACES = {n: api.known(n, "m").pace.most for n in api.KNOWN}  # None: their documents give no number a minute, so it is learnt from the first refusal, as tested above
t("the services of the list have a pace, or say that none is known", all("gap" in x for x in api.KNOWN.values()) and all(PACES[n] for n in ("typhoon", "sealion", "gemini", "groq")) and PACES["sealion"] == PACES["groq"] == 9 and {n for n, x in PACES.items() if not x} == {"openai", "claude", "deepseek", "openrouter", "ollama", "lmstudio"}, PACES)

# ---------------------------------------------------------------- JSON, however it is written
ROWS = [{"สินค้า": "ปากกา", "ราคา": 15, "คงเหลือ": 4}, {"สินค้า": "สมุด", "ราคา": 40, "คงเหลือ": 10}, {"สินค้า": "ยางลบ", "ราคา": 5, "คงเหลือ": 30}]
D = lambda x, n=None: json.dumps(x, ensure_ascii=False, indent=n)


def asked(name, text, q, raw=False):
    open(name, "wb").write(text if raw else text.encode()); return ask.answer([name, q])


plain = asked("plain.json", D(ROWS), "ราคารวมเท่าไหร่").split("\n", 1)[1]; t("a list: worked out", "total 60" in plain, plain)
for name, text in {"pretty": D(ROWS, 2), "tabs": D(ROWS, "\t"), "lines": "\n".join(map(D, ROWS)), "lines with empty ones": "\n\n".join(map(D, ROWS)) + "\n\n", "wrapped": D({"items": ROWS}), "wrapped pretty": D({"items": ROWS}, 2), "wrapped twice": D({"data": {"items": ROWS}}, 4), "objects of several lines, one after another": "\n".join(D(x, 2) for x in ROWS), "windows lines": D({"items": ROWS}, 2).replace("\n", "\r\n")}.items():
    out = asked("a.json", text, "ราคารวมเท่าไหร่").split("\n", 1)[1]; t(f"{name}: the same table, the same total", out == plain, out[:300])
    t(f"{name}: the records", reader.records(text) == ROWS and reader.records("\ufeff" + text) == ROWS)
for name, raw in {"utf-8 with a mark": "\ufeff".encode() + D(ROWS, 2).encode(), "utf-16": D(ROWS, 2).encode("utf-16"), "two marks": "\ufeff\ufeff".encode() + D({"items": ROWS}).encode()}.items(): t(f"{name}: read", "total 60" in asked("b.json", raw, "ราคารวมเท่าไหร่", True))
t("one object over several lines: as on one line", asked("c.json", D(ROWS[0], 2), "ปากการาคาเท่าไหร่") == asked("c.json", D(ROWS[0]), "ปากการาคาเท่าไหร่"))
out = asked("d.json", D({"ร้าน": "เจริญดี", "วันที่นับ": "2569-12-01", "items": ROWS}, 2), "ราคารวมเท่าไหร่"); t("what stands beside the list is not lost", "total 60" in out and "เจริญดี" in out and "2569-12-01" in out, out)
out = asked("e.json", D({"items": ROWS, "หมายเหตุ": {"ก": "ข" * 900}}, 2), "ราคารวมเท่าไหร่"); t("much beside the list: said that it is left out", "total 60" in out and "LEFT OUT" in out and "หมายเหตุ" in out and "ข" * 400 not in out, out[:500])
out = asked("f.json", D({"ขาย": ROWS, "ลูกค้า": [{"ชื่อ": "สมมติ", "โทร": "02-000"}, {"ชื่อ": "ใจดี", "โทร": "02-111"}]}, 2), "ราคารวมเท่าไหร่"); t("two lists: two tables, each by its name", "sheet ขาย" in out and "สมุด|40|10" in out, out[:500]); t("and the other can be asked", "02-111" in ask.answer(["f.json", "เบอร์โทรของใจดี"]))
for name, text in {"a line cut short": "\n".join([D(ROWS[0]), D(ROWS[1])[:-9], D(ROWS[1]), D(ROWS[2])]), "a line that is no record": "\n".join([D(ROWS[0]), "12", D(ROWS[1]), D(ROWS[2])])}.items():
    out = asked("g.jsonl", text, "ราคารวมเท่าไหร่"); t(f"{name}: the others are used, and it is named", "total 60" in out and "WARNING: line 2 " in out, out[:500])
talk = {"messages": [{"role": "user", "content": "สวัสดี"}]}; out = asked("h.jsonl", D(talk) + "\n{bad\n" + D(talk), "ทักว่าอะไร"); t("the same for records that are no table", "สวัสดี" in out and "WARNING: line 2 " in out, out)
out = asked("i.json", D(ROWS, 2)[:-20], "ราคารวมเท่าไหร่"); t("a file that breaks off: as text, and said that nothing is worked out", "ปากกา" in out and "WARNING" in out and "not valid JSON" in out, out[:400])
out = asked("j.json", D(["ก", "ข"], 1), "มีอะไรบ้าง"); t("a list of words: as text, without a warning", "ก" in out and "WARNING" not in out, out)
out = asked("k.txt", "{ข้อความ} ธรรมดา\nบรรทัดสอง", "บรรทัดสองว่าอะไร"); t("writing that begins with a brace is writing", "บรรทัดสอง" in out and "WARNING" not in out, out)
out = asked("l.json", D({"a": {"b": {"c": 1}}, "d": [1, 2]}, 2), "ค่า c เท่าไหร่"); t("settings: nothing is lost", '"c": 1' in out and "1, 2" in out, out)
out = asked("m.json", D({"items": [{"ชื่อ": "หมวก", "ขนาด": {"กว้าง": 3}}], "ร้าน": "เจริญดี"}, 2), "หมวกกว้างเท่าไหร่"); t("records with records inside: as text, with what stands beside them", "กว้าง" in out and "เจริญดี" in out, out)
t("deep nesting does not stop it", "FILE" in asked("n.json", "[" * 100000, "อะไร"))
print("jobs", ok, "ok", bad, "bad"); sys.exit(bool(bad))
