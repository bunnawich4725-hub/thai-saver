#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""The service behind the app: who somebody is, what they may still use, and work for an AI. Totals of a table never come here; the phone does them.

    python3 server/service.py --local      on this computer, with a stand-in AI; codes for signing in are printed here

Kept: a mark of the address and of the token (HMAC and SHA-256, never they themselves), counts, and the text of a job until the job is done.
A turn is taken before the AI is asked, in one step, so taps at the same time get no more; it is given back when nothing came of it."""
import argparse, collections, hashlib, hmac, http.server, json, os, re, secrets, shutil, sqlite3, subprocess, sys, threading, time

import ais, limits
import pretend as stand_in

HERE = os.path.dirname(os.path.abspath(__file__))
LARGEST = 2_000_000  # bytes of one request
TABLES = """
create table if not exists tokens (mark text primary key, who text, level text, used integer);
create table if not exists codes (who text primary key, mark text, until integer, wrong integer);
create table if not exists uses (who text, what text, span text, n integer, until integer, primary key (who, what, span));
create table if not exists spent (ai text, day text, kind text, requests integer, sent integer, got integer, primary key (ai, day, kind));
create table if not exists jobs (id text primary key, who text, tap text, kind text, state text, ai text, span text, made real, ended real, part integer, expected integer,
  asked integer default 0, sent integer default 0, got integer default 0, told text default '[]', no text default '', tries integer default 0, unique (who, tap));
"""
NAMES = {"read": "ให้ AI ช่วยอ่านคำถาม", "summary": "สรุปเอกสาร", "translate": "แปลเอกสาร"}
COUNT = {"read": "ครั้ง", "summary": "ไฟล์", "translate": "ไฟล์"}
AFTER = {"day": "เริ่มใหม่พรุ่งนี้", "month": "เริ่มใหม่ต้นเดือนหน้า", "once": "เป็นสิทธิ์ลองครั้งเดียว"}
AI_MADE = "AI เขียนผลนี้ อาจผิดได้ เรื่องสำคัญให้เทียบกับต้นฉบับ"
OPEN = "('waiting', 'working')"


class No(Exception):
    """Refused. `no` is for the person, `why` for the app."""

    def __init__(self, status, why, no, **more):
        super().__init__(no)
        self.status, self.body = status, {"no": no, "why": why, **more}


def address(x):
    """An address as one mailbox writes it: one person is not two members by a dot or a +."""
    x = x.strip().lower() if isinstance(x, str) else ""
    if len(x) > 200 or not re.fullmatch(r"[a-z0-9._%+'-]+@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}", x):
        raise No(400, "email", "อีเมลนี้ไม่ถูกรูปแบบ ลองตรวจอีกครั้ง")
    name, at = x.split("@")
    name, at = name.split("+")[0], "gmail.com" if at == "googlemail.com" else at
    name = name.replace(".", "") if at == "gmail.com" else name
    if not name:
        raise No(400, "email", "อีเมลนี้ไม่ถูกรูปแบบ ลองตรวจอีกครั้ง")
    return x, f"{name}@{at}"


def words(body, name, most, what):
    x = body.get(name)
    if not isinstance(x, str) or not x.strip():
        raise No(400, name, f"ยังไม่มี{what}")
    if len(x) > most:
        raise No(400, name, f"{what}ยาวเกินไป ใส่ได้ไม่เกิน {most:,} ตัวอักษร")
    return x


def first_part(text, most):
    """The beginning of a text, at most this long, cut where a paragraph, a line or a word ends."""
    for mark in ("\n\n", "\n", " "):
        k = text.rfind(mark, 0, most + len(mark))
        if k > most * 0.5:
            return text[:k]
    return text[:most]


class Service:
    def __init__(self, settings, folder, secret, clock=time.time, post=None, pretend=None):
        ais.check(settings["ais"])
        self.set, self.folder, self.secret, self.clock, self.post = settings, folder, secret, clock, post
        self.own = None
        if pretend is None and any(a["on"] and a["service"] == "pretend" for a in settings["ais"]):
            pretend = self.own = stand_in.Service()
        self.url = pretend.url if pretend else ""
        os.makedirs(os.path.join(folder, "jobs"), mode=0o700, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(os.path.join(folder, "service.db"), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("pragma journal_mode = delete; pragma secure_delete = on;" + TABLES)
        self.log_lines = collections.deque(maxlen=1000)
        self.ended, self.bell, self.now = False, threading.Event(), {}  # now: {job: its process}
        self.http = None
        self.db.execute("update jobs set state = 'waiting' where state = 'working'")  # the service stopped in the middle of it
        self.tidy()
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.thread.start()

    # ------------------------------------------------------------ small things

    def one(self, sql, *given):
        with self.lock:
            return self.db.execute(sql, given).fetchone()

    def do(self, sql, *given):
        with self.lock:
            return self.db.execute(sql, given).rowcount

    def together(self):
        """All of it or nothing, and nobody in between."""
        service = self

        class Together:
            def __enter__(self):
                service.lock.acquire()
                try:
                    service.db.execute("begin immediate")
                except BaseException:
                    service.lock.release()
                    raise

            def __exit__(self, kind, *a):
                try:
                    service.db.execute("rollback" if kind else "commit")
                finally:
                    service.lock.release()
        return Together()

    def mark(self, kind, x):
        return hmac.new(self.secret, f"{kind}:{x}".encode(), hashlib.sha256).hexdigest()

    def take(self, who, what, each, most):
        """One turn of `most`: the span it was taken from, or None when there is none left."""
        span, until = limits.span(each, self.clock())
        if most <= 0:
            return None
        got = self.do("insert into uses values (?, ?, ?, 1, ?) on conflict do update set n = n + 1 where n < ?", who, what, span, until, most)
        return span if got else None

    def back(self, who, what, span):
        self.do("update uses set n = max(0, n - 1) where who = ? and what = ? and span = ?", who, what, span)

    def guard(self, who, what, each, most, no="ใช้ถี่เกินไป พักสักครู่แล้วลองใหม่"):
        if not self.take(who, what, each, most):
            raise No(429, "often", no)

    def left(self, me, kind):
        rule = self.set["levels"][me["level"]][kind]
        span, until = limits.span(rule["each"], self.clock())
        n = self.one("select n from uses where who = ? and what = ? and span = ?", me["who"], kind, span)
        return {"left": max(0, rule["times"] - (n["n"] if n else 0)), "of": rule["times"], "each": rule["each"], "full_at": until}

    def turn(self, me, kind):
        rule = self.set["levels"][me["level"]][kind]
        span = self.take(me["who"], kind, rule["each"], rule["times"])
        if not span:
            more = f" สมัครสมาชิกฟรีได้เพิ่มเป็น {self.set['levels']['member'][kind]['times']} {COUNT[kind]}" if me["level"] == "guest" else ""
            raise No(429, "limit", f"{NAMES[kind]}ครบ {rule['times']} {COUNT[kind]}แล้ว {AFTER[rule['each']]}{more}", full_at=limits.span(rule["each"], self.clock())[1])
        return span

    def ai(self, body):
        """The AI the person picked, and their yes to what is said about it."""
        some = [a for a in self.set["ais"] if a["on"]]
        want = body.get("ai")
        a = next((a for a in some if want in (None, a["id"])), None)
        if not a:
            raise No(400, "ai_name", "ไม่มี AI ตัวที่เลือก")
        if body.get("agreed") != ais.note_id(a):
            raise No(400, "agree", "ต้องกดยอมรับก่อนส่งให้ AI", note=a["note"], agree=ais.note_id(a))
        return a

    def spend(self, ai, kind, requests, sent=0, got=0):
        self.do("insert into spent values (?, ?, ?, ?, ?, ?) on conflict do update set requests = requests + excluded.requests, sent = sent + excluded.sent, got = got + excluded.got",
                ai["id"], limits.day_of_ai(ai, self.clock()), kind, requests, sent, got)

    def room(self, ai, need, kept):
        """Whether the AI takes this many more requests today, with what the open jobs still need."""
        used = self.one("select coalesce(sum(requests), 0) as n from spent where ai = ? and day = ?", ai["id"], limits.day_of_ai(ai, self.clock()))["n"]
        held = self.one(f"select coalesce(sum(max(0, expected - asked)), 0) as n from jobs where ai = ? and state in {OPEN}", ai["id"])["n"]
        if used + held + need > ai["requests_a_day"] - kept:
            raise No(503, "full", "วันนี้มีคนใช้ AI ตัวนี้เต็มแล้ว ลองใหม่พรุ่งนี้ ครั้งนี้ไม่นับโควตาของคุณ")

    # ------------------------------------------------------------ who

    def whoever(self, token):
        mark = hashlib.sha256((token or "").encode()).hexdigest()
        r = self.one("select * from tokens where mark = ?", mark)
        if not r:
            raise No(401, "who", "ต้องเริ่มใหม่ เปิดแอปอีกครั้ง")
        if self.clock() - r["used"] > 86400:
            self.do("update tokens set used = ? where mark = ?", int(self.clock()), mark)
        return dict(r)

    def token(self, who, level):
        t = secrets.token_urlsafe(32)
        self.do("insert into tokens values (?, ?, ?, ?)", hashlib.sha256(t.encode()).hexdigest(), who, level, int(self.clock()))
        return t

    def start(self, place):
        self.guard(place, "guests", "day", self.set["guard"]["new_guests_from_one_place_a_day"], "วันนี้เริ่มใช้จากเครือข่ายนี้หลายครั้งแล้ว สมัครสมาชิกฟรีหรือลองใหม่พรุ่งนี้")
        return {"token": self.token("g" + secrets.token_hex(12), "guest"), "level": "guest"}

    def me(self, me):
        level = self.set["levels"][me["level"]]
        return {"level": me["level"], "files_kept": level["files_kept"], "file_mb": level["file_mb"], "left": {k: self.left(me, k) for k in limits.KINDS},
                "ais": [{"id": a["id"], "name": a["name"], "note": a["note"], "agree": ais.note_id(a)} for a in self.set["ais"] if a["on"]]}

    def code(self, me, body, place):
        to, box = address(body.get("email"))
        who, g = "m" + self.mark("mail", box), self.set["guard"]
        self.guard(place, "codes", "hour", g["codes_from_one_place_an_hour"])
        self.guard(who, "codes", "hour", g["codes_for_one_address_an_hour"], "ส่งรหัสไปหลายครั้งแล้ว ดูในกล่องจดหมายและจดหมายขยะ หรือลองใหม่ในอีก 1 ชั่วโมง")
        if not self.post:
            raise No(503, "mail", "ตอนนี้ยังส่งรหัสไม่ได้")
        code = f"{secrets.randbelow(10 ** 6):06d}"
        self.do("insert or replace into codes values (?, ?, ?, 0)", who, self.mark("code", who + code), int(self.clock()) + 600)
        self.post(to, code)
        return {"sent": True, "minutes": 10}

    def enter(self, me, body):
        who = "m" + self.mark("mail", address(body.get("email"))[1])
        if body.get("agreed") is not True:
            raise No(400, "agree", "ต้องยอมรับเงื่อนไขการใช้งานก่อน")
        given = body.get("code") if isinstance(body.get("code"), str) else ""
        with self.together():
            r = self.one("select * from codes where who = ? and until > ? and wrong < 5", who, int(self.clock()))
            good = bool(r) and hmac.compare_digest(r["mark"], self.mark("code", who + given.strip()))
            self.do("delete from codes where who = ?", who) if good else self.do("update codes set wrong = wrong + 1 where who = ?", who)
            if good:
                self.do("delete from tokens where mark = ?", me["mark"])
                token = self.token(who, "member")
        if not good:
            raise No(403, "code", "รหัสไม่ถูกหรือหมดเวลาแล้ว ขอรหัสใหม่ได้")
        return {"token": token, "level": "member"}

    def leave(self, me):
        self.do("delete from tokens where mark = ?", me["mark"])
        return {"left": True}

    def forget(self, me):
        """All of a person but the counts of this month, which hold only the mark of the address and go when the month does."""
        with self.lock:
            some = [r["id"] for r in self.db.execute("select id from jobs where who = ?", (me["who"],))]
        for id in some:
            self.remove(id)
        with self.together():
            self.do("delete from tokens where who = ?", me["who"])
            self.do("delete from codes where who = ?", me["who"])
        return {"forgotten": True}

    # ------------------------------------------------------------ a question

    def read(self, me, body, place):
        question, columns = words(body, "question", 500, "คำถาม"), body.get("columns")
        good = isinstance(columns, list) and 0 < len(columns) <= 60 and all(isinstance(c, dict) and isinstance(c.get("name"), str) and 0 < len(c["name"]) <= 120 for c in columns)
        if not good:
            raise No(400, "columns", "ส่งชื่อคอลัมน์มาไม่ถูกรูปแบบ")
        columns = [(" ".join(c["name"].split()), c["kind"] if c.get("kind") in ("text", "number", "date", "order") else "text") for c in columns]  # nothing else of the file goes on
        ai, g, rule = self.ai(body), self.set["guard"], self.set["levels"][me["level"]]["read"]
        roof = None
        with self.together():  # a refusal takes back all that was taken before it
            self.room(ai, 1, 0)
            span = self.turn(me, "read")
            self.guard(me["who"], "tries", "day", rule["times"] * g["tries_for_each_time"], "วันนี้ลองหลายครั้งแล้ว เริ่มใหม่พรุ่งนี้")
            if me["level"] == "guest":
                roof = self.take(place, "reads", "day", g["reads_of_guests_from_one_place_a_day"])
                if not roof:
                    raise No(429, "limit", "วันนี้มีคนใช้จากเครือข่ายนี้ครบแล้ว สมัครสมาชิกฟรีเพื่อใช้ต่อ หรือเริ่มใหม่พรุ่งนี้")
            self.spend(ai, "read", 1)
        one = ais.speaker(ai, self.url)
        try:
            plain = ais.read(one, question, columns, limits.span("day", self.clock())[0])
        except BaseException as e:
            self.back(me["who"], "read", span)
            if roof:
                self.back(place, "reads", roof)
            if isinstance(e, ais.Unread):
                raise No(422, "unread", "AI อ่านคำถามนี้ไม่ออก ลองพิมพ์ใหม่ให้ชัดขึ้น ครั้งนี้ไม่นับโควตา")
            if isinstance(e, ValueError):
                raise No(503, "ai", "AI ไม่ตอบตอนนี้ ลองใหม่อีกครั้ง ครั้งนี้ไม่นับโควตา")
            raise
        finally:
            self.spend(ai, "read", max(0, one.asked - 1), one.used["prompt"], one.used["completion"])
        return {"as": plain, "told": ais.differs(question, plain), "tokens": {"sent": one.used["prompt"], "got": one.used["completion"]}, "left": self.left(me, "read")["left"]}

    # ------------------------------------------------------------ a whole document

    def long(self, me, body):
        kind = body.get("kind")
        if kind not in ("summary", "translate"):
            raise No(400, "kind", "ไม่รู้จักงานนี้")
        if not self.set["levels"][me["level"]][kind]["times"]:
            raise No(403, "member", f"{NAMES[kind]}ใช้ได้เมื่อสมัครสมาชิกฟรี")
        return kind, self.set["levels"][me["level"]][kind]["letters"]

    def quote(self, me, body):
        kind, most = self.long(me, body)
        n = body.get("letters")
        if type(n) is not int or n < 1:
            raise No(400, "letters", "ไม่รู้ว่าไฟล์ยาวเท่าไร")
        need = limits.expected(kind, min(n, most))
        return {"whole": n <= most, "most": most, "part": min(100, max(1, most * 100 // n)), "left": self.left(me, kind)["left"], "minutes": max(1, -(-need // 8))}

    def job(self, me, body, place):
        kind, most = self.long(me, body)
        text, tap = words(body, "text", LARGEST, "ข้อความในไฟล์").strip(), words(body, "key", 64, "รหัสของงาน")
        to = body.get("to", "th")
        if to not in ("th", "en"):
            raise No(400, "to", "แปลได้เป็นไทยหรืออังกฤษ")
        ai, g, part = self.ai(body), self.set["guard"], 100
        if len(text) > most:
            short = first_part(text, most)
            part = max(1, len(short) * 100 // len(text))
            if body.get("part") is not True:
                raise No(413, "long", f"ไฟล์นี้ยาวเกินโควตาฟรี ทำได้ส่วนแรกราว {part}% ของไฟล์", part=part, most=most)
            text = short
        need, id = limits.expected(kind, len(text)), secrets.token_hex(12)
        folder = os.path.join(self.folder, "jobs", id)
        try:
            with self.together():
                old = self.one("select id from jobs where who = ? and tap = ?", me["who"], tap)
                if not old:
                    if self.one(f"select 1 from jobs where who = ? and state in {OPEN}", me["who"]):
                        raise No(409, "busy", "มีงานที่กำลังทำอยู่ รอให้เสร็จก่อนแล้วค่อยเริ่มงานใหม่")
                    span = self.turn(me, kind)
                    self.guard(me["who"], "jobs", "day", g["jobs_started_a_day"], "วันนี้เริ่มงานหลายครั้งแล้ว ลองใหม่พรุ่งนี้")
                    if me["level"] == "guest":  # a new installation is a new guest
                        no = "วันนี้มีคนลองสรุปหรือแปลครบแล้ว ลองใหม่พรุ่งนี้ ครั้งนี้ไม่นับสิทธิ์ของคุณ"
                        self.guard(place, "guest jobs", "day", g["guest_jobs_from_one_place_a_day"], no)
                        self.guard("all", "guest jobs", "day", g["guest_jobs_a_day"], no)
                    self.room(ai, need, ai["kept_for_questions"])
                    os.mkdir(folder, 0o700)
                    with open(os.path.join(folder, "text.txt"), "w", encoding="utf-8", errors="replace", newline="\n") as f:
                        f.write(text)
                    with open(os.path.join(folder, "order.json"), "w", encoding="utf-8") as f:
                        json.dump({"kind": kind, "to": to, "ai": ai, "seconds": g["seconds_a_run"]}, f, ensure_ascii=False)
                    self.do("insert into jobs (id, who, tap, kind, state, ai, span, made, part, expected) values (?, ?, ?, ?, 'waiting', ?, ?, ?, ?, ?)", id, me["who"], tap, kind, ai["id"], span, self.clock(), part, need)
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        self.bell.set()
        return {"id": old["id"] if old else id, "left": self.left(me, kind)["left"]}

    def mine(self, me, id):
        r = self.one("select * from jobs where id = ? and who = ?", id, me["who"])
        if not r:
            raise No(404, "job", "ไม่พบงานนี้ อาจลบไปแล้วหรือเก็บครบเวลาแล้ว")
        return dict(r)

    def show(self, me, id):
        r = self.mine(me, id)
        out = {"id": id, "kind": r["kind"], "state": r["state"], "part": r["part"], "tokens": {"sent": r["sent"], "got": r["got"]}, "told": json.loads(r["told"]), "left": self.left(me, r["kind"])["left"]}
        if r["state"] == "waiting":
            out["before"] = self.one(f"select count(*) as n from jobs where state in {OPEN} and (state = 'working' or made < ?)", r["made"])["n"]
        if r["state"] == "working":
            out["percent"] = min(95, r["asked"] * 100 // r["expected"])
        if r["state"] == "failed":
            out["no"] = r["no"]
        if r["state"] in ("done", "stopped"):
            if r["part"] < 100:
                out["told"].insert(0, f"ทำเฉพาะส่วนแรกราว {r['part']}% ของไฟล์ ไม่ใช่ทั้งไฟล์")
            try:
                with open(os.path.join(self.folder, "jobs", id, "result.md"), encoding="utf-8") as f:
                    out.update(result=f.read(), note=AI_MADE, kept_until=int(r["ended"] + self.set["guard"]["hours_a_result_is_kept"] * 3600))
            except FileNotFoundError:
                raise No(404, "job", "ไม่พบงานนี้ อาจลบไปแล้วหรือเก็บครบเวลาแล้ว")
        return out

    def again(self, me, id):
        r = self.mine(me, id)
        ai = next((a for a in self.set["ais"] if a["id"] == r["ai"] and a["on"]), None)
        if r["state"] != "stopped" or not ai:
            raise No(409, "state", "งานนี้ทำต่อไม่ได้")
        if r["tries"] >= self.set["guard"]["jobs_gone_on_with"]:
            raise No(429, "often", "ทำต่อหลายครั้งแล้ว AI ยังทำไม่ครบ ลองเริ่มงานใหม่วันหลัง")
        with self.together():
            if self.one(f"select 1 from jobs where who = ? and state in {OPEN}", me["who"]):
                raise No(409, "busy", "มีงานที่กำลังทำอยู่ รอให้เสร็จก่อน")
            self.room(ai, max(2, r["expected"] - r["asked"]), ai["kept_for_questions"])
            self.do("update jobs set state = 'waiting', tries = tries + 1 where id = ? and state = 'stopped'", id)
        self.bell.set()
        return {"id": id}

    def drop(self, me, id):
        """Taken back free while it waits; once the AI is at it, it counts."""
        r = self.mine(me, id)
        with self.together():
            if self.do("delete from jobs where id = ? and state = 'waiting' and tries = 0", id):
                self.back(me["who"], r["kind"], r["span"])
        self.remove(id)
        return {"deleted": True}

    def remove(self, id):
        with self.lock:
            self.do("delete from jobs where id = ?", id)
            p = self.now.get(id)
        if p:
            p.kill()
            p.wait()
        shutil.rmtree(os.path.join(self.folder, "jobs", id), ignore_errors=True)

    # ------------------------------------------------------------ the one who works, one job after the other

    def work(self):
        while not self.ended:
            self.bell.clear()
            with self.together():
                r = self.one("select * from jobs where state = 'waiting' order by made limit 1")
                if r:
                    self.do("update jobs set state = 'working' where id = ?", r["id"])
            if not r:
                self.bell.wait(1)
                continue
            try:
                self.run(dict(r))
            except Exception as e:  # one broken job must not end all work
                self.log("job", type(e).__name__)
                self.finish(dict(r), "failed", [], "งานนี้ทำไม่สำเร็จ")

    def run(self, r):
        folder = os.path.join(self.folder, "jobs", r["id"])
        with open(os.path.join(folder, "order.json"), encoding="utf-8") as f:
            order = json.load(f)
        order["url"] = self.url
        with open(os.path.join(folder, "order.json"), "w", encoding="utf-8") as f:
            json.dump(order, f, ensure_ascii=False)
        with self.lock:
            if self.ended or not self.one("select 1 from jobs where id = ?", r["id"]):
                return
            p = self.now[r["id"]] = subprocess.Popen([sys.executable, os.path.join(HERE, "worker.py"), folder], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        late = threading.Timer(self.set["guard"]["minutes_a_job"] * 60, p.kill)
        late.start()
        end, asked = {"end": "failed"}, 0
        try:
            for line in p.stdout:
                x = json.loads(line)
                if "end" in x:
                    end = x
                    continue
                asked += x["asked"]
                with self.lock:
                    self.do("update jobs set asked = asked + ?, sent = sent + ?, got = got + ? where id = ?", x["asked"], x["sent"], x["got"], r["id"])
                    self.spend(order["ai"], r["kind"], x["asked"], x["sent"], x["got"])
                if asked > 4 * r["expected"] + 20:  # something goes round in a circle
                    p.kill()
            p.wait()
        finally:
            late.cancel()
            p.stdin.close()
            p.stdout.close()
            self.now.pop(r["id"], None)
        if not self.ended:
            self.finish(r, end["end"], end.get("told", []), end.get("no", ""))

    def finish(self, r, state, told, why):
        if state == "failed" and os.path.exists(os.path.join(self.folder, "jobs", r["id"], "result.md")):  # going on brought nothing: what was there before stays
            state, told = "stopped", json.loads(r["told"])
        if why:
            self.log("job", r["kind"], "failed")
        with self.together():
            there = self.do("update jobs set state = ?, ended = ?, told = ?, no = ? where id = ?", state, self.clock(), json.dumps(told, ensure_ascii=False), "AI ทำงานนี้ไม่สำเร็จ ครั้งนี้ไม่นับโควตา ลองใหม่ได้" if state == "failed" else "", r["id"])
            if there and state == "failed":
                self.back(r["who"], r["kind"], r["span"])
        if state != "stopped":  # the source is not needed any more
            self.clear(r["id"])

    def clear(self, id):
        folder = os.path.join(self.folder, "jobs", id)
        for n in os.listdir(folder) if os.path.isdir(folder) else []:
            if n != "result.md":
                p = os.path.join(folder, n)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.unlink(p)

    def tidy(self):
        """Results whose time is over, counts of spans that are over, guests who never came again."""
        now = self.clock()
        with self.lock:
            old = [r["id"] for r in self.db.execute(f"select id from jobs where state not in {OPEN} and ended < ?", (now - self.set["guard"]["hours_a_result_is_kept"] * 3600,))]
            known = {r["id"] for r in self.db.execute("select id from jobs")}
        for id in old + [x for x in os.listdir(os.path.join(self.folder, "jobs")) if x not in known]:
            self.remove(id)
        self.do("delete from uses where until < ?", now)
        self.do("delete from codes where until < ?", now)
        self.do("delete from tokens where used < ?", now - 180 * 86400)

    # ------------------------------------------------------------ the door

    def log(self, *x):
        self.log_lines.append([int(self.clock()), *x])

    def answer(self, method, path, token, body, place):
        if (method, path) == ("POST", "/v1/start"):
            return 200, self.start(place)
        me = self.whoever(token)
        plain = {("GET", "/v1/me"): lambda: self.me(me), ("POST", "/v1/code"): lambda: self.code(me, body, place), ("POST", "/v1/enter"): lambda: self.enter(me, body), ("POST", "/v1/leave"): lambda: self.leave(me),
                 ("POST", "/v1/forget"): lambda: self.forget(me), ("POST", "/v1/read"): lambda: self.read(me, body, place), ("POST", "/v1/quote"): lambda: self.quote(me, body)}.get((method, path))
        if plain:
            return 200, plain()
        if (method, path) == ("POST", "/v1/jobs"):
            return 202, self.job(me, body, place)
        m = re.fullmatch(r"/v1/jobs/([0-9a-f]{24})(/again)?", path)
        if m and m[2] and method == "POST":
            return 202, self.again(me, m[1])
        if m and not m[2] and method in ("GET", "DELETE"):
            return 200, self.show(me, m[1]) if method == "GET" else self.drop(me, m[1])
        raise No(404, "path", "ไม่มีหน้านี้")

    def serve(self, host, port):
        service = self

        class Door(http.server.BaseHTTPRequestHandler):
            timeout, server_version, sys_version = 30, "thai-saver", ""

            def log_message(self, *a):
                pass

            def place(self):
                far = self.client_address[0]
                if service.set["guard"]["behind_a_proxy"]:  # only then is the header to be believed, and only what the proxy itself put last
                    far = (self.headers.get("X-Forwarded-For") or far).split(",")[-1].strip()
                return "p" + service.mark("place", far)

            def body(self):
                n = self.headers.get("Content-Length") or "0"
                if not n.isdigit() or int(n) > LARGEST:
                    raise No(413, "size", "ข้อมูลที่ส่งมาใหญ่เกินไป")
                raw = self.rfile.read(int(n))
                if self.command != "POST":
                    return {}
                try:
                    x = json.loads(raw)
                except (ValueError, RecursionError):
                    x = None
                if not isinstance(x, dict):
                    raise No(400, "form", "ข้อมูลที่ส่งมาไม่ถูกรูปแบบ")
                return x

            def handle_one(self):
                try:
                    token = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
                    status, x = service.answer(self.command, self.path.split("?")[0], token, self.body(), self.place())
                except No as e:
                    status, x = e.status, e.body
                except OSError:
                    return
                except Exception as e:
                    status, x = 500, {"no": "ระบบขัดข้อง ลองใหม่อีกครั้ง", "why": "fault"}
                    service.log("fault", type(e).__name__)
                service.log(self.command, re.sub(r"[0-9a-f]{24}", "ID", self.path.split("?")[0])[:60], status)
                self.say(status, json.dumps(x, ensure_ascii=False).encode("utf-8", "replace"))

            def say(self, status, data=b""):
                try:
                    self.send_response(status)
                    for k, v in {"Content-Type": "application/json; charset=utf-8", "Content-Length": str(len(data)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": "*",
                                 "Access-Control-Allow-Headers": "Authorization, Content-Type", "Access-Control-Allow-Methods": "GET, POST, DELETE"}.items():
                        self.send_header(k, v)
                    self.end_headers()
                    self.wfile.write(data)
                except OSError:
                    pass

            do_GET = do_POST = do_DELETE = handle_one

            def do_OPTIONS(self):
                self.say(204)

        self.http = http.server.ThreadingHTTPServer((host, port), Door)
        self.http.daemon_threads = True
        threading.Thread(target=self.http.serve_forever, args=(0.05,), daemon=True).start()
        return self.http

    def stop(self, wait=True):
        self.ended = True
        if self.http:
            self.http.shutdown()
            self.http.server_close()
        with self.lock:
            some = list(self.now.values())
        for p in some:
            p.kill()
        self.bell.set()
        self.thread.join(10)
        with self.lock:
            self.db.close()
        if self.own:
            self.own.stop()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--local", action="store_true", required=True, help="the only way there is so far: on this computer alone")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--folder", default=os.path.join(os.path.expanduser("~"), ".thai-saver-service"))
    a = p.parse_args()
    os.makedirs(a.folder, mode=0o700, exist_ok=True)
    key = os.path.join(a.folder, "secret")
    if not os.path.exists(key):
        with open(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(secrets.token_bytes(32))
    with open(key, "rb") as f:
        secret = f.read()
    s = Service(limits.load(), a.folder, secret, post=lambda to, code: print(f"code for {to}: {code}", flush=True))
    s.serve("127.0.0.1", a.port)
    print(f"http://127.0.0.1:{a.port}  (stop with Ctrl+C)", flush=True)
    try:
        while True:
            time.sleep(3600)
            s.tidy()
    except KeyboardInterrupt:
        s.stop()


if __name__ == "__main__":
    main()
