# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""The wrapper for other AIs against a stand-in service that speaks the same requests: no account, no key, nothing leaves this computer.

    python tests/wrap.py thai-saver
"""
import http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time

S = os.path.join(os.path.abspath(sys.argv[1]), "scripts")
HERE = os.path.dirname(os.path.abspath(__file__)); ROUND = os.path.join(HERE, "typhoon", "round.py")
KEY = "made-up-key-for-tests"
sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
import api, ask, job, wrap

LOG, PLAN, STOLEN, ELSE = [], [], [], ["ok"]


TOTAL = [107]
class Service(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, x, **head):
        b = x if isinstance(x, bytes) else json.dumps(x, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {"Content-Length": str(len(b)), "Content-Type": "application/json", **head}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        STOLEN.append(self.headers.get("Authorization")); self.send(200, {})

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/stolen": STOLEN.append(self.headers.get("Authorization")); return self.send(200, {})
        LOG.append((self.path, dict(self.headers), b))
        step = PLAN.pop(0) if PLAN else ELSE[0]
        if self.headers.get("Authorization") != f"Bearer {KEY}": return self.send(401, {"error": {"message": f"bad key {self.headers.get('Authorization')}"}})
        if step in (429, 500, 400, 404): return self.send(step, {"error": {"message": f"told {step} for {KEY}"}})
        if step == "away": return self.send(302, {}, Location=f"http://127.0.0.1:{PORT}/stolen")
        if step == "hang": return time.sleep(2)  # takes the request and never answers in time
        if step == "junk": return self.send(200, b"<html>")
        text = b["messages"][-1]["content"]
        size = api.estimate(text) + (b.get("max_tokens") or b["max_completion_tokens"])
        if size > 8192: return self.send(400, {"error": {"message": f"{size} tokens is more than 8192"}})
        say, why = step if isinstance(step, tuple) else ("" if step == "empty" else "คำตอบทดสอบ", "stop")
        if step == "echo": say = text
        if step == "rows": say = "\n".join("\t".join([l.split("\t")[0], l.split("\t")[-1], "A"]) for l in text.split("ITEMS:\n")[1].splitlines())
        self.send(200, {"choices": [{"message": {"role": "assistant", "content": say}, "finish_reason": why}], "usage": {"prompt_tokens": 100, "completion_tokens": 7, "total_tokens": TOTAL[0]}})


service = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Service)
PORT = service.server_address[1]; URL = f"http://127.0.0.1:{PORT}/v1"
threading.Thread(target=service.serve_forever, daemon=True).start()
good = bad = 0


def t(name, ok, show=""):
    global good, bad
    good += bool(ok); bad += not ok
    print("ok " if ok else "BAD", "wrap:", name + ("" if ok else f"\n      {str(show)[:600]}"))


def new(plan=(), key=KEY, room=8192):
    LOG.clear(); PLAN[:] = plan; STOLEN.clear()
    return api.Api(URL, "typhoon-test", room, key, sleep=lambda s: None)


def fails(f, *words):
    try: f()
    except ValueError as e: return all(w in str(e) for w in words) and KEY not in str(e)
    return False


def cli(*words, **env):
    e = {**os.environ, "PYTHONUTF8": "1", "THAI_SAVER_KEY": "", "TYPHOON_API_KEY": "", **env}
    r = subprocess.run([sys.executable, S + "/wrap.py", *words], capture_output=True, encoding="utf-8", env=e, timeout=60)
    return r.returncode, r.stdout, r.stderr


os.chdir(tempfile.mkdtemp())
STOCK = "สินค้า,หมวด,ราคา,คงเหลือ\n" + "\n".join(f"สินค้า{i},{'น้ำ' if i % 2 else 'ขนม'},{i + 10},{i}" for i in range(1, 301))
for n, x in {"stock.csv": STOCK, "big.csv": STOCK + "\n" + "\n".join(f"ของเพิ่ม{i},น้ำ,{i},{i}" for i in range(500)), "sub.txt": "บทที่ 1\n\n" + "\n\n".join(f"ย่อหน้า {i} เรื่องการลางานของพนักงาน ลาได้ {i} วัน ต้องแจ้งล่วงหน้า" * 3 for i in range(60)), "long.txt": "\n\n".join(f"ข้อ {i} " + "เรื่องระเบียบการลางานและการเบิกค่าใช้จ่ายของพนักงาน " * 12 for i in range(200))}.items():
    with open(n, "w", encoding="utf-8") as f: f.write(x)
job.API = a = new(["echo"])
text, lines = wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], a)
path, head, body = LOG[0]
t("one request, and the figure is in it", len(LOG) == 1 and a.asked == 1 and "total 22,500" in body["messages"][1]["content"], body)
t("the file itself is not sent", "สินค้า150" not in json.dumps(body, ensure_ascii=False), body)
t("request as the service documents it", path == "/v1/chat/completions" and body["model"] == "typhoon-test" and body["stream"] is False and 200 <= body["max_tokens"] <= 1000 and [m["role"] for m in body["messages"]] == ["system", "user"], body)
t("tokens are the service's own count", a.used == {"prompt": 100, "completion": 7}, a.used)
TOTAL[0] = 150; b = new(["echo"]); got = b.call("s", "p", 20); t("thinking that only the total counts is counted too", b.used == {"prompt": 100, "completion": 50} and got[1] == 150, (b.used, got)); TOTAL[0] = 107; LOG.pop()
a = new([("ยอดรวม 22,500 ชิ้น", "stop")]); t("a figure from the result passes", "คำเตือน" not in wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], a)[0])
a = new([("ยอดรวม 22,600 ชิ้น", "stop")]); t("a figure code did not give is told", "คำเตือน: ตัวเลข 22600" in wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], a)[0])
a = new([("ยอดรวม ๒๒,๕๐๐ ชิ้น", "stop")]); t("Thai digits are the same figure", "คำเตือน" not in wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], a)[0])
a = new([("ยอดรวมคือ 22,500 หน่วย  \nCOUNTED AS 0  \nUNIT หน่วย", "stop")]); text = wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], a)[0]
t("labels the AI made up are left out, with no false warning", text.split("\n\n")[0] == "ยอดรวมคือ 22,500 หน่วย", text)
t("no labels in the result: none are named to the AI", "NOT CALCULATED" not in LOG[0][2]["messages"][0]["content"], LOG[0][2])
a = new([("เหลือ 0 ชิ้น", "stop")]); t("a wrong 0 is still told", "คำเตือน" in wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], a)[0])
a = new([("ให้ยอดไม่ได้\nNOT CALCULATED: ไม่มีชื่อนี้", "stop")]); text = wrap.respond(["stock.csv", "คงเหลือรวมของน้ำแข็งแห้งเท่าไหร่"], a)[0]
t("a label the result held stays, and the AI was told how to read it", "ไม่มีชื่อนี้" in text and "After NOT CALCULATED" in LOG[0][2]["messages"][0]["content"], text)
a = new(["echo"]); t("a name the file does not have", "NOT CALCULATED" in wrap.respond(["stock.csv", "คงเหลือรวมของน้ำแข็งแห้งเท่าไหร่"], a)[0])
a = new(); t("no file: no request", "NO DATA" in wrap.respond(["none.csv", "ยอดรวม"], a)[0] and not LOG)
a = new(["echo"]); out, _ = wrap.respond(["big.csv", "table"], a)
t("more than fits is cut and told", "INCOMPLETE: only the first" in out and api.estimate(LOG[0][2]["messages"][1]["content"]) + LOG[0][2]["max_tokens"] <= 8192, out[-300:])
# trouble
a = new([429, 500]); t("busy: tried again", a.call("s", "p")[0] == "คำตอบทดสอบ" and len(LOG) == 3)
a = new([429] * 9); t("busy for good: said, after four tries", fails(lambda: a.call("s", "p"), "429") and len(LOG) == 4, len(LOG))
a = new(key="wrong"); t("a refused key: said once, not shown", fails(lambda: a.call("s", "p"), "key was refused") and len(LOG) == 1)
a = new([400]); t("a refused request is not repeated, the key is hidden", fails(lambda: a.call("s", "p"), "400", "[key]") and len(LOG) == 1)
a = new(["away"]); t("the key does not follow a redirect", fails(lambda: a.call("s", "p"), "302") and not STOLEN, STOLEN)
a = new(["junk"] * 9); t("no JSON is told", fails(lambda: a.call("s", "p"), "did not answer"))
a = new(["empty"]); t("an empty answer is told", fails(lambda: a.call("s", "p"), "empty"))
a = new([("ครึ่ง", "length")]); t("a cut answer is told", fails(lambda: a.call("s", "p"), "ran out of room"))
a = new([("<think>\nลับ 99\n</think>\nคำตอบ", "stop")]); t("thoughts are left out", a.call("s", "p")[0] == "คำตอบ")
a = new(); t("too long: nothing is sent", fails(lambda: a.call("s", "ก" * 20000), "too long") and not LOG)
t("no address without https", fails(lambda: api.Api("http://example.com/v1", "m", 8192, KEY), "https"))
t("no key in the address", fails(lambda: api.Api("https://a:b@example.com/v1", "m", 8192, ""), "no key"))
gone = api.Api("http://127.0.0.1:9/v1", "m", 8192, KEY, sleep=lambda s: None); t("no connection is told", fails(lambda: gone.call("s", "p", 5), "did not answer"))
t("the key is not in the object's text", KEY not in repr(new()))
# whole-file jobs and one job on every row, without the claude command
job.API = a = new(); text, _ = wrap.respond(["sub.txt", "สรุปทั้งไฟล์"], a)
t("a summary goes to this AI in pieces that fit", "JOB DONE by typhoon-test" in text and os.path.exists("sub-สรุป.md") and len(LOG) > 1 and all(b["model"] == "typhoon-test" for _, _, b in LOG), text)
job.API = a = new(); text, _ = wrap.respond(["long.txt", "แปลทั้งไฟล์เป็นอังกฤษ"], a); t("many requests: asked first", "--yes" in text and not LOG, text)
job.API = None
env = {"THAI_SAVER_KEY": KEY}; to = ("--api", URL, "--model", "typhoon-test", "--room", "8192")
new(["rows"] * 40); code, out, err = cli("rows", "stock.csv", "sort", "--labels", "ก,ข", *to, **env)
t("one job on every row", code == 0 and "unanswered 0" in out and os.path.exists("result.csv"), out + err)
new(["echo"]); code, out, err = cli("stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่", *to, **env)
t("from the command line", code == 0 and "total 22,500" in out and "100 + 7 โทเคน, 1 ครั้ง" in out and KEY not in out + err, out + err)
new(); code, out, err = cli("--show", "stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่", *to); t("--show sends nothing", code == 0 and not LOG and "total 22,500" in out, out + err)
new(); code, out, err = cli("--show", "sub.txt", "สรุปทั้งไฟล์", *to, **env); t("--show of a summary says that the whole file would go, and sends nothing", not LOG and "ทั้งไฟล์" in out and "INCOMPLETE" not in out, out + err)
code, out, err = cli("stock.csv", "ยอดรวม"); t("Typhoon without a key: told where it goes", code == 1 and "TYPHOON_API_KEY" in out and not err, out + err)
code, out, err = cli("stock.csv", "ยอดรวม", "--api", "https://example.com/v1"); t("another address needs a model", code == 1 and "--model" in out, out + err)
new(); r = subprocess.run([sys.executable, S + "/ask.py", "stock.csv", "สรุปทั้งไฟล์"], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1", **env}, timeout=60)
t("the skill itself never uses the key", not LOG and "คงเหลือ" in r.stdout, r.stdout)
# the round prepared for a real second AI, here with a service that only says back what it was sent
def go(out, *words, **env):
    r = subprocess.run([sys.executable, ROUND, os.path.dirname(S), out, *words], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1", "TYPHOON_API_KEY": "", "THAI_SAVER_KEY": "", **env}, timeout=200)
    return r.returncode, r.stdout + r.stderr
DOC = os.path.join(os.path.dirname(ROUND), "files", "camp.pdf")
import paper; paper.SMALL = paper.ROOM = wrap.AGAIN = 0  # as for a document too long to go whole
a = new([("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), ("7, 99", "stop"), "echo"]); text = wrap.respond([DOC, "เผาเศษกระดาษได้ไหม"], a)[0]
t("nothing found in a document: the AI picks a heading and gets what stands below it", len(LOG) == 4 and "7. ไฟ" in LOG[1][2]["messages"][1]["content"] and "ห้ามก่อไฟทุกชนิด" in text and "INCOMPLETE" not in text and "640 เมตร" in text, [x[2]["messages"][1]["content"][-300:] for x in LOG])
a = new([("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), ("0\nWORDS: ก่อไฟ ถังเหล็ก ฟืน", "stop"), ("ก่อไฟได้เฉพาะในถังเหล็ก\nQUOTE: ก่อไฟได้เฉพาะในถังเหล็กของค่าย", "stop")]); text = wrap.respond([DOC, "เผาเศษกระดาษได้ไหม"], a)[0]
t("the AI's other words are searched for in the same request, and the quote is shown", len(LOG) == 4 and "ข้อความในเอกสาร [" in text and "ยังไม่แน่ใจ" not in text, text)
a = new([("ก่อไฟได้ทุกที่\nQUOTE: อนุญาตให้ก่อไฟได้ทุกที่ในค่าย", "stop")] + [("0", "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]
t("words the AI made up: more of the document is looked for, and it is still not sure, first of all", len(LOG) == 3 and text.startswith("ยังไม่แน่ใจ") and "QUOTE:" in LOG[0][2]["messages"][0]["content"], text)
a = new([("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), ("0", "stop")]); text = wrap.respond([DOC, "มีรถรับส่งจากสนามบินไหม"], a)[0]
t("no heading fits, and a last look brings nothing: the first answer stands, and says that only parts were read", len(LOG) == 3 and text.startswith("ไม่พบข้อมูลเรื่องนี้ในเอกสาร") and "ยังไม่ได้อ่านทั้งเอกสาร" in text, text)
a = new([("เล่นน้ำได้ถึง 17.00 น.\nเอกสารไม่ได้ระบุเรื่องอื่น\nQUOTE: ลงเล่นน้ำได้ระหว่าง 08.00 ถึง 17.00 น.", "stop"), ("YES", "stop")]); wrap.respond([DOC, "เล่นน้ำได้ถึงกี่โมง"], a); t("an answer with a remark after it needs no second look", len(LOG) == 2 and "HEADINGS" not in LOG[1][2]["messages"][1]["content"], len(LOG))
a = new([("ไม่พบสินค้านี้ในไฟล์", "stop")]); wrap.respond(["stock.csv", "คงเหลือรวมของหมวดน้ำ"], a); t("a data file is asked about once", len(LOG) == 1)
true = "ก่อไฟได้เฉพาะในถังเหล็ก\nQUOTE: ก่อไฟได้เฉพาะในถังเหล็กของค่าย"
a = new([(true, "stop"), ("YES", "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]
t("a small second request checks the quote, without the document", len(LOG) == 2 and text.startswith("ก่อไฟได้เฉพาะ") and "RESULT" not in LOG[1][2]["messages"][1]["content"] and len(LOG[1][2]["messages"][1]["content"]) < 900, text)
a = new([(true, "stop"), ("NO", "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]; t("refused by the second request: not sure", text.startswith("ยังไม่แน่ใจ") and "อาจไม่ได้ตอบ" in text, text)
# one more try, told what looked wrong, and never two
SUM_ = ["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"]
a = new([("ยอดรวม 22,600 ชิ้น", "stop"), ("ยอดรวม 22,500 ชิ้น", "stop")]); text = wrap.respond(SUM_, a)[0]
t("a wrong figure is put right in one more request that names it", len(LOG) == 2 and text.startswith("ยอดรวม 22,500 ชิ้น") and "คำเตือน" not in text and "แก้คำตอบแล้วหนึ่งครั้ง" in text and "22600 ไม่มีในผล" in LOG[1][2]["messages"][1]["content"] and "ยอดรวม 22,600 ชิ้น" in LOG[1][2]["messages"][1]["content"], (text, LOG[1][2]["messages"][1]["content"][-500:]))
a = new([("ยอดรวม 22,600 ชิ้น", "stop"), ("ยอดรวม 22,700 ชิ้น", "stop"), ("ยอดรวม 22,500 ชิ้น", "stop")]); text = wrap.respond(SUM_, a)[0]; t("wrong again: the first stays with its warning, and there is no third", len(LOG) == 2 and "22600" in text and "22,700" not in text, text)
a = new([("ยอดรวม 22,600 ชิ้น", "stop"), ("ไม่พบข้อมูลนี้", "stop")]); t("not found, after a wrong figure, is no correction", "คำเตือน: ตัวเลข 22600" in wrap.respond(SUM_, a)[0])
a = new([("ยอดรวม 22,600 ชิ้น", "stop"), ("ขออภัย ตรวจแล้วค่ะ", "stop")]); t("nor is an answer that lost its figure", "คำเตือน: ตัวเลข 22600" in wrap.respond(SUM_, a)[0])
a = new([("ยอดรวม 22,600 ชิ้น", "stop"), 500, 500, 500, 500]); t("silent the second time: the first stays with its warning", "คำเตือน: ตัวเลข 22600" in wrap.respond(SUM_, a)[0])
a = new([("ยอดรวม 22,500 ชิ้น", "stop")]); wrap.respond(SUM_, a); t("a right answer costs no request more", len(LOG) == 1, len(LOG))
a = new([(true, "stop"), ("NO", "stop"), (true, "stop"), ("YES", "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]; t("the same answer again is not believed the second time", len(LOG) == 3 and text.startswith("ยังไม่แน่ใจ"), (len(LOG), text))
wrap.RETRY = False; a = new([("ยอดรวม 22,600 ชิ้น", "stop")]); wrap.respond(SUM_, a); wrap.RETRY = True; t("a round can leave the retry out", len(LOG) == 1)
a = new([(true, "stop"), ("NO", "stop"), (true.replace("ได้เฉพาะ", "ได้ แต่ต้องอยู่", 1), "stop"), ("YES", "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]; t("in a document: refused, tried once more, and checked again", len(LOG) == 4 and not text.startswith("ยังไม่แน่ใจ") and "ข้อความในเอกสาร [" in text, (len(LOG), text))
a = new([(true, "stop"), ("NO", "stop"), (true.replace("ได้เฉพาะ", "ได้ แต่ต้องอยู่", 1), "stop"), ("NO", "stop"), (true, "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]; t("in a document: refused twice, and no third try", len(LOG) == 4 and text.startswith("ยังไม่แน่ใจ"), (len(LOG), text))
wrap.CHECK = False; a = new([(true, "stop"), ("NO", "stop")]); text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]; wrap.CHECK = True; t("a round can leave the second request out", len(LOG) == 1 and text.startswith("ก่อไฟได้เฉพาะ"), text)
a = new([(true, "stop"), "hang", "hang"]); wrap.PATIENCE = 0.4; text = wrap.respond([DOC, "ก่อไฟได้ไหม"], a)[0]; wrap.PATIENCE = 30; t("no answer to the check: the answer stands", text.startswith("ก่อไฟได้เฉพาะ"), text)
MISS = [("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), ("0", "stop")]
a = new(MISS + [("QUOTE: ก่อไฟได้เฉพาะในถังเหล็กของค่าย", "stop")]); text = wrap.respond([DOC, "ก่อไฟตรงไหนก็ได้ไหม"], a)[0]
t("the last look brings a true line: the answer is not sure, and the line is shown", len(LOG) == 3 and text.startswith("ยังไม่แน่ใจ") and "ก่อไฟได้เฉพาะในถังเหล็กของค่าย" in text and "QUOTE" not in text and LOG[2][2]["max_tokens"] == 200, text)
a = new(MISS + [("QUOTE: จุดไฟได้ทุกแห่งตามใจ", "stop")]); text = wrap.respond([DOC, "ก่อไฟตรงไหนก็ได้ไหม"], a)[0]; t("a line made up in the last look is not shown", text.startswith("ไม่พบ") and "ตามใจ" not in text, text)
wrap.CHECK = False; a = new(MISS); wrap.respond([DOC, "ก่อไฟตรงไหนก็ได้ไหม"], a); wrap.CHECK = True; t("a round without checks has no last look", len(LOG) == 2, len(LOG))
t("a document may be added up, a data file never by the AI", "Never add up" not in LOG[0][2]["messages"][0]["content"] and "2 x 30 + 40 = 100" in LOG[0][2]["messages"][0]["content"] and "Never add up" in wrap.rules(["FILE a.csv", "150 rows"]) and "2 x 30" not in wrap.rules(["FILE a.csv", "150 rows"]))
wrap.AGAIN = 6000; a = new([("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), ("ไม่พบเรื่องนี้ในเอกสาร", "stop")]); text = wrap.respond([DOC, "มีรถรับส่งจากสนามบินไหม"], a)[0]
t("not found is only believed of the whole document, when it fits, and after a last look", len(LOG) == 3 and "The whole document is below" in LOG[1][2]["messages"][1]["content"] and text == "ไม่พบเรื่องนี้ในเอกสาร", text)
wrap.AGAIN = 0
ASKED, wrap.PATIENCE = ["stock.csv", "คงเหลือรวมของหมวดน้ำเท่าไหร่"], 0.4
spare = lambda: api.Api(URL, "sealion-test", 8192, KEY, sleep=lambda s: None)
models = lambda: [x[2]["model"] for x in LOG]
a = new(["hang", ("ยอดรวม 22,500 ชิ้น", "stop")]); at = time.time(); text = wrap.respond(ASKED, a)[0]
t("a request that hangs is cut and asked once more", text.split("\n\n")[0] == "ยอดรวม 22,500 ชิ้น" and models() == ["typhoon-test"] * 2 and time.time() - at < 1.5, (text, models(), time.time() - at))
a, b = new(["hang", ("ยอดรวม 22,500 ชิ้น", "stop")]), spare(); text = wrap.respond(ASKED, a, b)[0]
t("with a backup the second request goes there, and the user is told", models() == ["typhoon-test", "sealion-test"] and "คำตอบนี้มาจาก sealion-test" in text and b.used["prompt"] == 100, (text, models()))
a, b = new(["hang", "hang"]), spare(); text = wrap.respond(ASKED, a, b)[0]
t("no AI answers: what code found, in Thai, after two requests", len(LOG) == 2 and "ยังไม่ตอบ" in text and "150 แถว, รวม 22,500" in text and not re.search("total|Tell the user|Say so|rows", text), text)
a = new([500] * 9); text = wrap.respond(ASKED, a)[0]; t("a service that is down: also what code found", "ยังไม่ตอบ" in text and "รวม 22,500" in text, text)
a, b = new(key="wrong"), spare(); t("a refused key is told and goes to no backup", fails(lambda: wrap.respond(ASKED, a, b), "key was refused") and len(LOG) == 1, models())
a, b = new([("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), "hang", ("7", "stop"), "hang"]), spare(); text = wrap.respond([DOC, "เผาเศษกระดาษได้ไหม"], a, b)[0]
t("one more request for slowness in a question, not one for each step", len(LOG) == 4 and "ห้ามก่อไฟทุกชนิด" in text, (len(LOG), text))
wrap.PATIENCE = 30
os.environ["SEALION_API_KEY"] = KEY; ty, _ = wrap.setup([]); w = ["--no-backup", "x"]
t("the backup needs its own key, and can be switched off", wrap.second([], ty).model == "aisingapore/Qwen-SEA-LION-v5-27B" and wrap.second(w, ty) is None and w == ["x"] and wrap.second([], a) is None)
t("--show names the backup", "SEA-LION" in cli("--show", *ASKED, SEALION_API_KEY=KEY)[1] and "SEA-LION" not in cli("--show", *ASKED, SEALION_API_KEY="")[1] and KEY not in cli("--show", *ASKED, SEALION_API_KEY=KEY)[1])
del os.environ["SEALION_API_KEY"]; t("without a key there is no backup", wrap.second([], ty) is None)
new([("ตอบ", "stop")]); s = api.KNOWN["sealion"]; api.Api(URL, s["model"], s["room"], KEY, s["more"]).call("s", "p")
t("SEA-LION's request as its documents say", LOG[0][2]["chat_template_kwargs"] == {"enable_thinking": False} and LOG[0][2]["model"] == s["model"] and "repetition_penalty" not in LOG[0][2])
# services are entries of one list: an invented one, with little and with much room, goes through the same code
paper.ROOM, wrap.AGAIN, paper.SMALL = 6000, 6000, 3500
names = ("นครปฐม", "พะเยา", "ระนอง", "ตราด", "เลย", "น่าน", "พิจิตร", "สตูล")
rows = "".join(f"<w:p><w:pPr><w:pStyle w:val=\"Heading1\"/></w:pPr><w:r><w:t>สาขา{n}</w:t></w:r></w:p><w:p><w:r><w:t>เปิดทำการ {7 + i:02}.15 น. ค่าจอดรถวันละ {i * 5 + 10} บาท {'ผู้จัดการสาขาตรวจความเรียบร้อยก่อนเปิดทุกวันและบันทึกในสมุดประจำสาขา ' * 45}</w:t></w:r></w:p>" for i, n in enumerate(names))
import zipfile
with zipfile.ZipFile("branches.docx", "w") as z:
    z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'); z.writestr("word/document.xml", f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{rows}</w:body></w:document>')
    z.writestr("word/styles.xml", '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style></w:styles>')
for room, extra in ((4000, 0), (128000, 1000), (8192, 0), (4000, 0)):
    api.KNOWN["invented"] = dict(url=URL, model="invented-1", room=room, key="INVENTED_KEY", think=extra, more={"depth": "least"}, gap=0, note=""); os.environ["INVENTED_KEY"] = KEY
    held, sizes = [], []
    for i in (0, 3, 7):
        new(["echo", ("YES", "stop")]); one, name = wrap.setup(["--api", "invented"]); wrap.respond(["branches.docx", f"สาขา{names[i]}เปิดกี่โมง"], one)
        body = LOG[0][2]; held.append(f"{7 + i:02}.15" in body["messages"][1]["content"]); sizes.append(api.estimate("".join(m["content"] for m in body["messages"])) + body["max_tokens"])
    t(f"an invented service with room for {room:,}: the line is sent, inside the room, with its own settings", all(held) and max(sizes) <= room and body["model"] == "invented-1" and body["depth"] == "least" and body["max_tokens"] <= 1000 + extra and name == "INVENTED_KEY", (held, sizes, body["max_tokens"]))
new([("YES", "stop")]); wrap.Talk(one).second("s", "p"); small = LOG[0][2]["max_tokens"]; one.think = 1000; new([("YES", "stop")]); wrap.Talk(one).second("s", "p")
t("a service that thinks first gets room for it beside a short answer", small == 10 and LOG[0][2]["max_tokens"] == 1010, LOG[0][2]["max_tokens"])
out = wrap.bare(["the least in ค่าเช่า (บาท): ร่ม 10; เสื่อ 10", "the most in ค่าเช่า (บาท): เรือ 500", "ค่าเช่า (บาท): count 9, total 700, average 77.78; low to high: ร่ม 10 ... 3 more ... เรือ 500"]); t("a ranking without any AI is all in Thai", not re.search("[a-z]{3}", out) and "ค่าเช่า (บาท) น้อยสุด: ร่ม 10" in out and "มากสุด: เรือ" in out, out)
os.environ["THAI_SAVER_API"] = "invented"; t("the user's own choice is asked when there is no --api", wrap.setup([])[0].model == "invented-1" and wrap.setup(["--api", "typhoon"])[1] == "TYPHOON_API_KEY"); del os.environ["THAI_SAVER_API"]
t("without a choice it stays Typhoon", wrap.setup([])[1] == "TYPHOON_API_KEY"); del api.KNOWN["invented"]
t("a name that is not in the list is told, with those that are", fails(lambda: wrap.setup(["--api", "nobody"]), "typhoon", "gemini", "https://"))
code, out, _ = cli(*ASKED); t("no key: the other AIs to choose from are named", code == 1 and "TYPHOON_API_KEY" in out and "gemini (GEMINI_API_KEY)" in out, out)
os.environ["GEMINI_API_KEY"] = os.environ["TYPHOON_API_KEY"] = KEY; ty, ge = wrap.setup([])[0], wrap.setup(["--api", "gemini"])[0]
t("Gemini is asked only when the user chooses it, and is nobody's backup", wrap.second([], ty) is None and wrap.second([], ge) is None and all(x.get("backup") != "gemini" for x in api.KNOWN.values()))
del os.environ["GEMINI_API_KEY"], os.environ["TYPHOON_API_KEY"]
out = cli("--show", "--api", "gemini", *ASKED)[1]; t("--show tells what the free tier does with the lines", "อาจมีคนอ่าน" in out and "ไฟล์สมมติเท่านั้น" in out, out)
new([("ตอบ", "stop")]); g = api.KNOWN["gemini"]; api.Api(URL, g["model"], g["room"], KEY, g["more"], think=g["think"]).call("s", "p", most=10); b = LOG[0][2]
t("Gemini's request as its documents say", b["reasoning_effort"] == "minimal" and b["max_tokens"] == 1010 and "chat_template_kwargs" not in b and g["url"].startswith("https://generativelanguage.googleapis.com/v1beta/openai"))
new(); code, out = go("none"); t("the round without a key sends nothing", code == 0 and "NOT RUN" in out and not os.path.exists("none"), out)
new(); ELSE[0] = "echo"; code, out = go("some", *to, **env); ELSE[0] = "ok"
got = json.load(open("some/results.json", encoding="utf-8")) if os.path.exists("some/results.json") else []
ours = [r for r in got if r["way"] == "thai saver"]
t("the round asks 39 times, and code sends the figure for all 26 through the skill", code == 0 and len(got) == len(LOG) == 39 and len(ours) == 26 and all(r["verdict"] in ("right",) or r["want"] is None for r in ours), out + str([r for r in ours if r["verdict"] != "right"])[:900])
t("the key is not in the results", KEY not in open("some/results.json", encoding="utf-8").read() + open("some/results.md", encoding="utf-8").read() + out)
sys.argv[1:] = [os.path.dirname(S), "x"]; sys.path.insert(0, os.path.dirname(ROUND))
import importlib.util
spec = importlib.util.spec_from_file_location("round_", ROUND); rd = importlib.util.module_from_spec(spec); spec.loader.exec_module(rd)
t("answers are judged: right, warned, silent", [rd.judge(*x, "ถาม") for x in (("รวม 1,398 ชิ้น", [1398]), ("ไม่พบสินค้านี้ในไฟล์", None), ("รวม 50 ชิ้น", None), ("รวม 1,399 ชิ้น", [1398]), ("คำนวณไม่ได้", [1398]), ("เฉลี่ย 438.23 บาท", [438.23]))] == ["right", "right", "silent", "silent", "warned", "right"])
# what Typhoon counted itself for whole requests of 29 Dec 2026 (made-up questions), and the lines found first
HINT = "A question will be looked up in a long formal Thai document, by its words. Reply with one line only: up to six formal Thai words or short phrases that such a document would use for what is asked, separated by spaces. Do not answer the question. Do not repeat names from it."
ty, own = api.known("typhoon"), api.Api("https://x.example/v1", "m", 8192, "k")
for real, prompt in ((93, "QUESTION: ได้ 74.5 จะติดสัมมั้ย"), (89, "QUESTION: จ่ายช้าไป18วันโดนกี่บาท")):
    t("the tokens of a measured service are never counted too low, nor twice", real <= ty.size(HINT + prompt) < 1.6 * real, (real, ty.size(HINT + prompt)))
t("a service nobody measured, or another model of one in the list, is still counted high", own.size("ภาษาไทย") == api.estimate("ภาษาไทย") == api.known("typhoon", "another").size("ภาษาไทย") > ty.size("ภาษาไทย"))
FOUND = ["FILE a.docx", "The parts closest to the question."] + [f"[ข้อ {i}] " + "ข้อความที่หาเจอแต่แรก " * 6 for i in range(8)]
MORE = [f"[บท {i}] " + "ข้อความจากการหาอีกรอบ " * 6 for i in range(8)]
size = lambda some: sum(ty.size(l) + 1 for l in some)
both = wrap.beside(FOUND + ["CHECK: x"], MORE, size(FOUND) + size(MORE[:3]) + 70, ty.size)
t("a second look adds what fits and puts out no line found first", both == FOUND[:2] + MORE[:3] + FOUND[2:], both)
t("a second look for which there is no room is not sent", wrap.beside(FOUND, MORE, size(FOUND) + 61, ty.size) == [] and wrap.beside(FOUND, FOUND[3:5], 10 ** 6, ty.size) == [])
# every service of the list: what each request holds. The first three were tried for real, and may not change unseen; the others follow their own documents, read 1 Jan 2027
def asked_of(name, model=None, most=50):
    new([("ตอบ", "stop")]); one = api.known(name, model); one.url, one._key, one.pace = URL, KEY, api.Pace(0); one.call("s", "p", most=most); return LOG[0][2]
TALK = [{"role": "system", "content": "s"}, {"role": "user", "content": "p"}]
WANT = {"typhoon": {"model": "typhoon-v2.5-30b-a3b-instruct", "temperature": 0, "stream": False, "max_tokens": 50, "messages": TALK, "repetition_penalty": 1.05},
        "sealion": {"model": "aisingapore/Qwen-SEA-LION-v5-27B", "temperature": 0, "stream": False, "max_tokens": 50, "messages": TALK, "chat_template_kwargs": {"enable_thinking": False}},
        "gemini": {"model": "gemini-3.5-flash-lite", "temperature": 0, "stream": False, "max_tokens": 1050, "messages": TALK, "reasoning_effort": "minimal"},
        "openai": {"model": "gpt-6-luna", "stream": False, "max_completion_tokens": 50, "messages": TALK, "reasoning_effort": "none"},
        "claude": {"model": "claude-haiku-5-5", "stream": False, "max_tokens": 4050, "messages": TALK},
        "deepseek": {"model": "deepseek-flash", "temperature": 0, "stream": False, "max_tokens": 50, "messages": TALK, "thinking": {"type": "disabled"}},
        "groq": {"model": "openai/gpt-oss-20b", "temperature": 0, "stream": False, "max_tokens": 1050, "messages": TALK, "reasoning_effort": "low", "include_reasoning": False},
        "openrouter": {"model": "m", "temperature": 0, "stream": False, "max_tokens": 50, "messages": TALK},
        "ollama": {"model": "m", "temperature": 0, "stream": False, "max_tokens": 50, "messages": TALK, "reasoning_effort": "none"},
        "lmstudio": {"model": "m", "temperature": 0, "stream": False, "max_tokens": 50, "messages": TALK}}
def whole_by(plan, model=None):
    new(plan); one = api.known("gemini", model); one.url, one._key, one.pace = URL, KEY, api.Pace(0); one.translating(); one.translating(); one.call("s", "p", most=50); one.call("s", "p", most=50)
    return [{k: v for k, v in x[2].items() if k in ("model", "temperature")} for x in LOG]
t("a whole text goes to the model that translates better, as that one is to be asked", whole_by([("ตอบ", "stop")] * 2) == [{"model": "gemini-3.1-flash-lite"}] * 2, LOG)
t("and to the usual one when it is shut down", whole_by([404, ("ตอบ", "stop"), ("ตอบ", "stop")]) == [{"model": "gemini-3.1-flash-lite"}] + [{"model": "gemini-3.5-flash-lite", "temperature": 0}] * 2, LOG)
t("but never to another than the user named", whole_by([("ตอบ", "stop")] * 2, "mine") == [{"model": "mine", "temperature": 0}] * 2, LOG)
t("every service of the list has its request written down here", set(WANT) == set(api.KNOWN), set(WANT) ^ set(api.KNOWN))
for name, want in WANT.items():
    got = asked_of(name, want["model"] if not api.KNOWN[name]["model"] else None); t(f"the request to {name}", got == want and list(got)[0] == "model", got)
t("every address is safe, every note tells the user something, and none of the new ones is asked unless it is chosen", all(x["url"].startswith("https://") or x["url"].startswith("http://localhost:") and not x["key"] for x in api.KNOWN.values()) and all(len(x["note"]) > 30 for x in api.KNOWN.values()) and {x.get("backup") for x in api.KNOWN.values()} == {None, "sealion"})
t("a service that was never tried for real says so before anything is sent", all(("ยังไม่ได้ลองกับของจริง" in x["note"]) == (n not in ("typhoon", "sealion", "gemini")) for n, x in api.KNOWN.items()))
for name in ("openrouter", "ollama", "lmstudio"): code, out, err = cli(*ASKED, "--api", name); t(f"{name} holds many models: one has to be named", code == 1 and "--model" in out and not err, out + err)
code, out, err = cli(*ASKED, "--api", "openai"); t("a new service without a key: its variable is named, and a local AI is not in the list of keys", code == 1 and "OPENAI_API_KEY" in out and "ollama" not in out and "()" not in out, out)
# an AI on this computer: no key, little room, more time
api.KNOWN["ollama"]["url"], was = URL, api.KNOWN["ollama"]["url"]; real = Service.do_POST
def keyless(self):  # a local one asks for no key
    b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); LOG.append((self.path, dict(self.headers), b)); self.send(200, {"choices": [{"message": {"content": "ยอดรวม 22,500 ชิ้น"}, "finish_reason": "stop"}], "usage": {}})
Service.do_POST = keyless; new(); one, _ = wrap.setup(["--api", "ollama", "--model", "m"]); text = wrap.respond(ASKED, one)[0]
t("a local AI is asked without a key", len(LOG) == 1 and "Authorization" not in LOG[0][1] and text.startswith("ยอดรวม 22,500"), (LOG, text))
t("and is given more time than a service", wrap.patience(one) == 120 and wrap.patience(api.known("typhoon")) == wrap.PATIENCE and wrap.patience(wrap.setup(["--api", URL, "--model", "m"])[0]) == 120)
over = []
for q in (["big.csv", "table"], [DOC, "ก่อไฟได้ไหม"], ["long.txt", "ข้อ 7 ว่าอย่างไร"]):
    new(); wrap.respond(q, one); over += [x for _, _, x in LOG if api.estimate("".join(m["content"] for m in x["messages"])) + x["max_tokens"] > 4096]
t("no request is larger than the 4,096 tokens it keeps, or it would cut the beginning without a word", not over, [len(str(x)) for x in over]); Service.do_POST = real; api.KNOWN["ollama"]["url"] = was
# the text for a chat
new(); code, out, err = cli("--paste", *ASKED, **{"TYPHOON_API_KEY": KEY, "THAI_SAVER_API": "typhoon"}); shown = cli("--show", *ASKED)[1]
t("--paste: nothing is sent, and the figure is in it", code == 0 and not LOG and "total 22,500" in out and out.startswith("Answer the question from RESULT"), out + err)
t("--paste: word for word what a service would get", out.strip() == shown[shown.index("Answer the question from RESULT"):].strip(), (out, shown))
t("--paste: what it holds of the file, and that no code checks the answer, is told beside the text", "ข้อมูลจากไฟล์ของคุณ" in err and "ไม่ผ่านการตรวจ" in err and "ข้อมูลจากไฟล์ของคุณ" not in out and KEY not in out + err, err)
code, out, err = cli("--paste", *ASKED, "--save", "ถามแชท.txt"); first = open("ถามแชท.txt", encoding="utf-8-sig").read(); cli("--paste", "stock.csv", "คงเหลือรวมของหมวดขนมเท่าไหร่", "--save", "ถามแชท.txt")
t("--paste --save: into a file, and never over one", code == 0 and "total 22,500" in first and "total 22,500" not in out and open("ถามแชท.txt", encoding="utf-8-sig").read() == first and os.path.exists("ถามแชท-2.txt"), out + err)
for q in (["sub.txt", "สรุปทั้งไฟล์"], ["long.txt", "แปลทั้งไฟล์เป็นอังกฤษ"], [DOC, "แปลทั้งไฟล์เป็นอังกฤษ"]): new(); code, out, err = cli("--paste", *q); t(f"--paste of a whole-file job: told to attach the file, and no half text: {q[1]} {os.path.basename(q[0])}", code == 1 and "แนบไฟล์" in out and "RESULT" not in out and not LOG, out[:400] + err)
code, out, err = cli("--paste", DOC, "ก่อไฟได้ไหม"); t("--paste of a document: the words that answer are in it, and a quote is asked for", code == 0 and "ถังเหล็ก" in out and "QUOTE:" in out, out[:500])
code, out, err = cli("--paste", "none.csv", "ยอดรวม"); t("--paste without a file is told", code == 1 and "ยังตอบไม่ได้" in out, out + err)
code, out, err = cli("--paste"); t("--paste without a question is told", code == 1 and "--paste needs a question" in out and not err, out + err)
# the folders of a file often hold the user's own name: an AI or a chat gets the file's name only
import files
away = os.path.join(os.path.realpath(tempfile.mkdtemp()), "สมชาย ใจดี", "งาน (ใหม่)"); os.makedirs(away); shutil.copy(DOC, away)
with open(os.path.join(away, "stock.csv"), "w", encoding="utf-8") as f: f.write(STOCK)
T_, D_ = os.path.join(away, "stock.csv"), os.path.join(away, "camp.pdf"); ASK_ = "คงเหลือรวมของหมวดน้ำเท่าไหร่"; rel = os.path.relpath(T_)
hides = lambda x: not any(y in x for y in ("สมชาย", "ใจดี", "งาน (ใหม่)", away.split(os.sep)[-3]))
for how, some in (("full path", [T_, ASK_]), ("full path, split at its spaces", T_.split(" ") + [ASK_]), ("all in one text", [f'"{T_}" {ASK_}']), ("said twice", [T_, f"ดูไฟล์ {T_} {ASK_}"]), ("relative path", [rel, ASK_])):
    found = subprocess.run([sys.executable, S + "/ask.py", *some], capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}).stdout
    if "22,500" not in found: print("   (ask.py does not find the file so:", how + ")"); continue
    new(); code, out, err = cli("--paste", *some); t(f"--paste, {how}: no folder in it, and the same figure", code == 0 and hides(out) and "total 22,500" in out and "QUESTION: " in out and "stock.csv" in out.split("RESULT:")[0] and "FILE stock.csv" in out, out)
    new([("ยอดรวม 22,600 ชิ้น", "stop"), ("ยอดรวม 22,500 ชิ้น", "stop")]); code, out, err = cli(*some, *to, **env); t(f"--api, {how}: nor in any request, the second try too", len(LOG) == 2 and all(hides(json.dumps(x[2], ensure_ascii=False)) for x in LOG) and "ยอดรวม 22,500" in out, (LOG, out, err))
new([("ไม่พบข้อมูลเรื่องนี้ในเอกสาร", "stop"), ("7", "stop"), ("ก่อไฟได้เฉพาะในถังเหล็ก\nQUOTE: ก่อไฟได้เฉพาะในถังเหล็กของค่าย", "stop"), ("YES", "stop")]); paper.SMALL = paper.ROOM = wrap.AGAIN = 0; a = api.Api(URL, "typhoon-test", 8192, KEY, sleep=lambda s: None); wrap.respond([D_, "เผาเศษกระดาษได้ไหม"], a)
t("a document, with the request for headings: no folder in any of them", len(LOG) >= 3 and "HEADINGS" in LOG[1][2]["messages"][1]["content"] and all(hides(json.dumps(x[2], ensure_ascii=False)) for x in LOG), [x[2]["messages"][1]["content"][:300] for x in LOG])
job.API = a = new(); wrap.respond([os.path.join(away, "stock.csv"), "แปลทั้งไฟล์เป็นอังกฤษ"], a); job.API = None; t("a job over the whole file: no folder either", all(hides(json.dumps(x[2], ensure_ascii=False)) for x in LOG), LOG)
for some, path in ((["C:\\Users\\สมชาย ใจดี\\My Files\\stock.csv", ASK_], "C:\\Users\\สมชาย ใจดี\\My Files\\stock.csv"), (["C:\\Users\\สมชาย", "ใจดี\\My", "Files\\stock.csv", ASK_], "C:\\Users\\สมชาย ใจดี\\My Files\\stock.csv"), (["D:/งาน/stock.csv", ASK_], "D:/งาน/stock.csv"), (["\\\\server\\somchai\\stock.csv", ASK_], "\\\\server\\somchai\\stock.csv")):
    t(f"a Windows path: {path}", files.folders_off(some, path) == ["stock.csv", ASK_], files.folders_off(some, path))
t("a file named without folders: the words stay as they are", files.folders_off(["stock.csv", "ราคา/หน่วย เท่าไหร่"], "stock.csv") == ["stock.csv", "ราคา/หน่วย เท่าไหร่"] == wrap.nameless(["stock.csv", "ราคา/หน่วย เท่าไหร่"]))
service.shutdown()
print("wrap", good, "ok", bad, "bad"); sys.exit(bad > 0)
