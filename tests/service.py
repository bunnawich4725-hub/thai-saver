#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The service behind the app (server/): guests, members, what each may use, and the one door to an AI. service.py SKILL_FOLDER [word of a test ...]

Everything goes over real HTTP to a service on this computer, and the AI is a stand-in on this computer too, reached by the same code as a real one. No key, no network."""
import json, os, re, shutil, sqlite3, sys, tempfile, threading, time, traceback, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "thai-saver")
sys.path[:0] = [os.path.join(ROOT, "server"), os.path.join(SKILL, "scripts")]
import limits, pretend, service

NOON = 1798866000  # 2 Jan 2027, 12:00 in Thailand
ENGLISH = "\n\n".join(f"The old boat number {i} went down the river with {i * 7} boxes of rice, and nobody in the town knew why it had left so early." for i in range(30, 60))
COLUMNS = [{"name": "สาขา", "kind": "text"}, {"name": "ยอดขาย", "kind": "number"}, {"name": "วันที่", "kind": "date"}]


class Bench:
    """A service with its stand-in AI, a clock that the test moves, and one way to ask it."""

    def __init__(self, folder=None, ai=None, **change):
        self.own = not folder
        self.folder, self.ai = folder or tempfile.mkdtemp(), ai or pretend.Service()
        self.now = NOON
        self.set = limits.load()
        for k, v in change.items():
            at, *rest = k.split("__")
            d = self.set
            for r in rest:
                d, at = d[at], r
            d[at] = v
        self.begin()

    def begin(self):
        self.mail = []
        self.service = service.Service(self.set, self.folder, secret=b"test", clock=lambda: self.now, post=lambda to, code: self.mail.append((to, code)), pretend=self.ai)
        self.http = self.service.serve("127.0.0.1", 0)
        self.at = f"http://127.0.0.1:{self.http.server_address[1]}"

    def stop(self, all=True):
        self.service.stop()
        if all:
            self.ai.stop()
            shutil.rmtree(self.folder, ignore_errors=True)

    def ask(self, method, path, token=None, body=None, raw=None, head=None):
        data = raw if raw is not None else json.dumps(body, ensure_ascii=False).encode() if body is not None else None
        r = urllib.request.Request(self.at + path, data, {"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {}), **(head or {})}, method=method)
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=60) as f:
                return f.status, json.loads(f.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def guest(self):
        return self.ask("POST", "/v1/start", body={})[1]["token"]

    def member(self, email="a@example.com", token=None):
        token = token or self.guest()
        s, a = self.ask("POST", "/v1/code", token, {"email": email})
        assert s == 200, (s, a)
        s, a = self.ask("POST", "/v1/enter", token, {"email": email, "code": self.mail[-1][1], "agreed": True})
        assert s == 200, (s, a)
        return a["token"]

    def me(self, token):
        return self.ask("GET", "/v1/me", token)[1]

    def agree(self):
        return self.me(self.guest())["ais"][0]["agree"]

    def read(self, token, question="ขายได้เท่าไหร่", **more):
        return self.ask("POST", "/v1/read", token, {"question": question, "columns": COLUMNS, "agreed": self.note, **more})

    def job(self, token, kind="translate", text=ENGLISH, key=None, **more):
        return self.ask("POST", "/v1/jobs", token, {"kind": kind, "text": text, "key": os.urandom(6).hex() if key is None else key, "agreed": self.note, **more})

    @property
    def note(self):
        self._note = getattr(self, "_note", None) or self.agree()
        return self._note

    def wait(self, token, id, want=("done", "stopped", "failed"), most=40):
        end = time.time() + most
        while time.time() < end:
            s, a = self.ask("GET", "/v1/jobs/" + id, token)
            if s != 200 or a["state"] in want:
                return a
            time.sleep(0.02)
        raise AssertionError(f"job still {a}")

    def on_disk(self):
        out = b""
        for at, _, names in os.walk(self.folder):
            for n in names:
                with open(os.path.join(at, n), "rb") as f:
                    out += f.read()
        return out


TESTS = []


def test(f):
    TESTS.append(f)
    return f


# ---------------------------------------------------------------- who

@test
def a_guest_begins_without_signing_up(b):
    m = b.me(b.guest())
    assert m["level"] == "guest" and m["left"]["read"]["left"] == 5, m
    assert m["files_kept"] == 1 and m["file_mb"] == 2 and m["left"]["translate"]["of"] == 1, m


@test
def without_a_token_nothing_is_done(b):
    for token in (None, "nonsense"):
        s, a = b.ask("GET", "/v1/me", token)
        assert s == 401 and a["why"] == "who", a


@test
def a_member_has_the_limits_of_a_member(b):
    m = b.me(b.member())
    assert m["level"] == "member" and m["files_kept"] == 3, m
    assert [m["left"][k]["left"] for k in ("read", "summary", "translate")] == [20, 5, 2], m


@test
def a_wrong_code_lets_nobody_in_and_five_end_it(b):
    t = b.guest()
    b.ask("POST", "/v1/code", t, {"email": "a@example.com"})
    code = b.mail[-1][1]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert b.ask("POST", "/v1/enter", t, {"email": "a@example.com", "code": wrong, "agreed": True})[0] == 403
    assert b.ask("POST", "/v1/enter", t, {"email": "a@example.com", "code": code, "agreed": True})[0] == 403


@test
def a_code_is_good_once_and_for_ten_minutes(b):
    t = b.guest()
    b.member("a@example.com", t)
    assert b.ask("POST", "/v1/enter", t, {"email": "a@example.com", "code": b.mail[-1][1], "agreed": True})[0] in (401, 403)
    t = b.guest()
    b.ask("POST", "/v1/code", t, {"email": "b@example.com"})
    b.now += 601
    assert b.ask("POST", "/v1/enter", t, {"email": "b@example.com", "code": b.mail[-1][1], "agreed": True})[0] == 403


@test
def the_code_is_never_in_an_answer(b):
    t = b.guest()
    a = b.ask("POST", "/v1/code", t, {"email": "a@example.com"})[1]
    assert b.mail[-1][1] not in json.dumps(a), a


@test
def codes_cannot_be_sent_without_end(b):
    t = b.guest()
    got = [b.ask("POST", "/v1/code", t, {"email": "a@example.com"})[0] for _ in range(6)]
    assert got == [200] * 3 + [429] * 3, got


@test
def what_is_no_address_gets_no_code(b):
    t = b.guest()
    for e in ("", "a", "a@b", "a b@example.com", "a@example.com\nBcc: x@example.com", 7, None):
        assert b.ask("POST", "/v1/code", t, {"email": e})[0] == 400, e
    assert not b.mail


@test
def signing_up_needs_a_yes_to_the_terms(b):
    t = b.guest()
    b.ask("POST", "/v1/code", t, {"email": "a@example.com"})
    s, a = b.ask("POST", "/v1/enter", t, {"email": "a@example.com", "code": b.mail[-1][1]})
    assert s == 400 and a["why"] == "agree", a


@test
def no_address_and_no_token_lies_on_the_disk(b):
    t = b.member("somchai.j@example.com")
    disk = b.on_disk()
    assert b"somchai" not in disk and t.encode() not in disk and b.mail[-1][1].encode() not in disk


@test
def leaving_ends_the_token(b):
    t = b.member()
    assert b.ask("POST", "/v1/leave", t, {})[0] == 200
    assert b.ask("GET", "/v1/me", t)[0] == 401


@test
def deleting_an_account_does_not_fill_its_limits_again(b):
    t, other = b.member(), b.member()
    assert b.job(t)[0] == 202
    assert b.ask("POST", "/v1/forget", t, {})[0] == 200
    assert b.ask("GET", "/v1/me", t)[0] == 401 and b.ask("GET", "/v1/me", other)[0] == 401
    assert b.me(b.member())["left"]["translate"]["left"] == 1


# ---------------------------------------------------------------- limits

@test
def the_sixth_question_of_a_guest_is_refused_and_the_next_day_it_is_not(b):
    t = b.guest()
    got = [b.read(t)[0] for _ in range(6)]
    assert got == [200] * 5 + [429], got
    s, a = b.read(t)
    assert a["why"] == "limit" and "พรุ่งนี้" in a["no"] and "สมัคร" in a["no"], a
    b.now += 12 * 3600  # midnight in Thailand
    assert b.read(t)[0] == 200


@test
def a_day_ends_at_midnight_in_thailand(b):
    t = b.guest()
    for _ in range(5):
        b.read(t)
    b.now = NOON + 12 * 3600 - 1
    assert b.read(t)[0] == 429
    assert b.me(t)["left"]["read"]["full_at"] == NOON + 12 * 3600


@test
def a_month_ends_at_its_end(b):
    t = b.member()
    for _ in range(2):
        b.wait(t, b.job(t)[1]["id"])
    s, a = b.job(t)
    assert s == 429 and a["why"] == "limit", a
    b.now = 1801414800 - 1  # one second before 1 Feb 2027 in Thailand
    assert b.job(t)[0] == 429
    b.now += 1
    assert b.job(t)[0] == 202


@test
def taps_at_the_same_time_do_not_get_more(b):
    t = b.member()
    b.note
    with ThreadPoolExecutor(16) as ex:
        got = list(ex.map(lambda _: b.read(t)[0], range(40)))
    assert got.count(200) == 20 and got.count(429) == 20, got


@test
def two_devices_of_a_member_share_the_limits(b):
    one, two = b.member(), b.member("A@Example.com ")
    b.read(one)
    assert b.me(two)["left"]["read"]["left"] == 19


@test
def one_mailbox_is_one_member(b):
    b.read(b.member("so.me.one@gmail.com"))
    assert b.me(b.member("someone+2@googlemail.com"))["left"]["read"]["left"] == 19


@test
def guests_from_one_address_share_a_roof(b):
    b.set["guard"]["reads_of_guests_from_one_place_a_day"] = 12
    b.note
    got = [b.read(b.guest())[0] for _ in range(15)]
    assert got == [200] * 12 + [429] * 3, got


@test
def tokens_for_guests_are_not_given_without_end(b):
    b.set["guard"]["new_guests_from_one_place_a_day"] = 4
    got = [b.ask("POST", "/v1/start", body={})[0] for _ in range(6)]
    assert got == [200] * 4 + [429] * 2, got


@test
def a_header_cannot_pretend_another_address(b):
    b.set["guard"]["new_guests_from_one_place_a_day"] = 2
    got = [b.ask("POST", "/v1/start", body={}, head={"X-Forwarded-For": f"1.2.3.{i}"})[0] for i in range(4)]
    assert got == [200, 200, 429, 429], got


@test
def a_guest_has_one_job_of_each_kind_and_then_is_told_to_sign_up(b):
    g = b.guest()
    for kind in ("summary", "translate"):
        s, a = b.job(g, kind)
        assert s == 202, (s, a)
        b.wait(g, a["id"])
        b.now += 40 * 86400  # not each month
        s, a = b.job(g, kind)
        assert s == 429 and a["why"] == "limit" and "สมัคร" in a["no"], a


@test
def new_guests_from_one_place_have_no_endless_jobs(b):
    got = [b.job(b.guest(), "summary")[0] for _ in range(7)]
    assert got == [202] * 5 + [429] * 2, got


# ---------------------------------------------------------------- reading a question

@test
def a_question_comes_back_in_plain_words_with_its_tokens(b):
    b.ai.say("รวมยอดขาย")
    s, a = b.read(b.guest())
    assert s == 200 and a["as"] == "รวมยอดขาย" and a["told"] == [] and a["tokens"]["sent"] > 0 and a["left"] == 4, a


@test
def the_page_understands_every_form_that_the_ai_is_told_to_use(b):
    import ais, csv
    sys.path.insert(0, os.path.join(ROOT, "web"))
    import bridge
    path = os.path.join(b.folder, "x.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([["วันที่", "สาขา", "ยอดขาย"], ["2026-12-03", "ตรัง", 100], ["2026-12-09", "ระยอง", 900], ["2026-11-02", "ระยอง", 250]])
    json.loads(bridge.call("open", json.dumps([path])))
    forms = re.search(r"these forms: (.*?), each may be followed by (.*?), a month", ais.READ)
    first = [x.strip().replace("<column>ไหน", "สาขาไหน").replace("<column>", "ยอดขาย") for x in forms[1].split("|")]
    then = ["", " แยกตามสาขา", " เฉพาะระยอง", " ไม่รวมตรัง", " เดือนธันวาคม 2569"] + [f" ยอดขาย{x} 200" for x in "มากกว่า/น้อยกว่า/ไม่เกิน/ตั้งแต่".split("/")]
    assert len(first) == 6 and all(x.strip()[:3] in forms[2] for x in then[1:4]), forms.groups()
    bad = []
    for f in first:
        for x in then:
            if "ไหน" in f and "แยก" in x:
                continue
            a = json.loads(bridge.call("read", json.dumps([f + x, {}])))
            if "c" not in a.get("ok", {}) or a["ok"]["unused"]:
                bad.append((f + x, a))
    assert not bad, (len(bad), bad[:3])


@test
def only_the_question_and_the_headings_reach_the_ai(b):
    b.read(b.guest(), columns=[{"name": "ยอดขาย", "kind": "number", "min": "SECRET-1"}], rows=["SECRET-2"])
    sent = json.dumps(b.ai.asked[-1], ensure_ascii=False)
    assert "ยอดขาย" in sent and "SECRET" not in sent, sent


@test
def a_figure_or_a_not_that_the_ai_dropped_is_told(b):
    b.ai.say("รวมยอดขาย")
    a = b.read(b.guest(), "ยอดขายเกิน 1,500 ไม่เอาตรัง ได้เท่าไหร่")[1]
    assert len(a["told"]) == 2 and "1,500" in a["told"][0] and "ไม่เอา" in a["told"][1], a
    b.ai.say("รวมยอดขาย มากกว่า 1500 ไม่รวมตรัง")
    assert b.read(b.guest(), "ยอดขายเกิน 1,500 ไม่เอาตรัง ได้เท่าไหร่")[1]["told"] == []


@test
def a_limit_that_the_ai_dropped_or_turned_is_told(b):
    import ais
    for typed, plain, told in (("บิลที่ไม่ถึงพันบาทมีกี่บิล", "มีกี่รายการ", 1), ("บิลที่ไม่ถึงพันบาทมีกี่บิล", "มีกี่รายการ ยอดขายน้อยกว่า 1000", 0), ("ตั้งแต่ 3 พันขึ้นไปมีกี่รายการ", "มีกี่รายการ ยอดขายมากกว่า 3000", 1),
                               ("ตั้งแต่ 3 พันขึ้นไปมีกี่รายการ", "มีกี่รายการ ยอดขายตั้งแต่ 3000", 0), ("ยอดเกิน 500 กี่บิล", "มีกี่รายการ ยอดขายน้อยกว่า 500", 1), ("ยอดเกิน 500 กี่บิล", "มีกี่รายการ ยอดขายมากกว่า 500", 0),
                               ("ยอดไม่เกิน 500 กี่บิล", "มีกี่รายการ ยอดขายไม่เกิน 500", 0), ("ขายได้กี่พันบาท", "รวมยอดขาย", 0), ("ตั้งแต่เดือน 8 ขายได้เท่าไร", "รวมยอดขาย ตั้งแต่เดือน 8", 0), ("500 บาทขึ้นไปมีกี่บิล", "มีกี่รายการ ยอดขายตั้งแต่ 500", 0),
                               ("ยอด 2 ล้านห้าแสน", "ยอด 2 ล้านห้าแสน", 0)):
        got = ais.differs(typed, plain)
        assert len(got) == told, (typed, plain, got)


@test
def the_phone_sees_a_name_of_its_file_that_the_ai_dropped(b):
    import csv
    sys.path.insert(0, os.path.join(ROOT, "web"))
    import bridge, plainer
    path = os.path.join(b.folder, "x.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([["สาขา", "หมวด", "ยอดขาย"], ["สุรินทร์", "เครื่องนอน", 100], ["ตรัง", "ครัว", 900], ["ระยอง", "ครัว", 250]])
    bridge.open_file(path)
    lost = lambda a, c: plainer.lost(bridge.OPENED, a, c)
    assert lost("เครื่องนอนที่สุรินทร์ทำเงินไปเท่าไหร่", "รวมยอดขาย เฉพาะสาขาสุรินทร์") == ["AI ไม่ได้ใช้คำว่า 'เครื่องนอน' ที่คุณพิมพ์ ซึ่งมีในคอลัมน์ หมวด"]
    assert lost("เครื่องนอนที่สุรินทร์ทำเงินไปเท่าไหร่", "รวมยอดขาย เฉพาะเครื่องนอน เฉพาะสุรินทร์") == [] == lost("ขายได้เท่าไร", "รวมยอดขาย")


@test
def a_figure_that_the_ai_made_up_is_told(b):
    b.ai.say("รวมยอดขาย เดือน 12 ปี 2569")
    a = b.read(b.guest(), "เดือนที่แล้วขายได้เท่าไหร่")[1]
    assert len(a["told"]) == 2 and "12" in a["told"][0], a


@test
def what_the_ai_could_not_read_is_not_counted(b):
    t = b.guest()
    for answer in ("?", "", "บรรทัด\nสอง\nสาม", "x" * 900):
        b.ai.say(answer)
        s, a = b.read(t)
        assert s in (422, 503) and "ไม่นับ" in a["no"], (answer, a)
    assert b.me(t)["left"]["read"]["left"] == 5


@test
def but_it_cannot_be_tried_without_end(b):
    t = b.guest()
    b.note
    for _ in range(30):
        b.ai.say("?")
    got = [b.read(t)[0] for _ in range(20)]
    assert got.count(422) == 15 and got[-1] == 429, got


@test
def an_ai_that_is_down_costs_nothing_and_says_so(b):
    t = b.guest()
    b.ai.down = True
    s, a = b.read(t)
    assert s == 503 and a["why"] == "ai" and "ไม่นับ" in a["no"], a
    assert b.me(t)["left"]["read"]["left"] == 5
    b.ai.down = False
    assert b.read(t)[0] == 200


@test
def nothing_is_sent_before_the_note_of_that_ai_is_agreed_to(b):
    t = b.guest()
    for x in (None, "", True, "old"):
        s, a = b.ask("POST", "/v1/read", t, {"question": "ขายได้เท่าไร", "columns": COLUMNS, "agreed": x})
        assert s == 400 and a["why"] == "agree" and a["note"], a
    assert not b.ai.asked


@test
def the_person_picks_the_ai(b):
    b.set["ais"].append({**b.set["ais"][0], "id": "second", "name": "ตัวที่สอง", "model": "second-model"})
    t = b.guest()
    m = b.me(t)
    assert [x["id"] for x in m["ais"]] == ["standard", "second"], m
    assert b.read(t, ai="second", agreed=m["ais"][1]["agree"])[0] == 200 and b.ai.asked[-1]["model"] == "second-model"
    assert b.read(t, ai="third")[0] == 400


@test
def an_ai_that_is_off_is_neither_shown_nor_asked(b):
    b.set["ais"].append({**b.set["ais"][0], "id": "off", "on": False})
    t = b.guest()
    assert "off" not in [x["id"] for x in b.me(t)["ais"]] and b.read(t, ai="off")[0] == 400


@test
def a_real_ai_needs_more_than_a_switch_in_a_file(b):
    b.set["ais"][0].update(service="gemini", on=True)
    os.environ.pop("THAI_SAVER_REAL_AI", None)
    try:
        service.Service(b.set, tempfile.mkdtemp(), secret=b"x")
    except ValueError as e:
        assert "THAI_SAVER_REAL_AI" in str(e)
    else:
        raise AssertionError("it started")


@test
def when_the_ai_of_the_day_is_used_up_nobody_loses_a_turn(b):
    b.set["ais"][0]["requests_a_day"] = 3
    b.note
    t = b.guest()
    got = [b.read(t) for _ in range(5)]
    assert [s for s, _ in got] == [200] * 3 + [503] * 2 and got[-1][1]["why"] == "full", got
    assert b.me(t)["left"]["read"]["left"] == 2


@test
def long_work_leaves_requests_for_questions(b):
    b.set["ais"][0].update(requests_a_day=12, kept_for_questions=10)
    t = b.member()
    s, a = b.job(t)
    assert s == 503 and a["why"] == "full" and b.me(t)["left"]["translate"]["left"] == 2, a
    assert b.read(t)[0] == 200


# ---------------------------------------------------------------- long documents

@test
def a_translation_is_whole_and_counted_once(b):
    t = b.member()
    s, a = b.job(t)
    assert s == 202 and a["left"] == 1, a
    a = b.wait(t, a["id"])
    assert a["state"] == "done" and a["told"] == [], a
    for i in range(30, 60):
        assert str(i * 7) in a["result"], i
    assert a["tokens"]["sent"] > 0 and b.me(t)["left"]["translate"]["left"] == 1, a


@test
def a_summary_is_made_and_a_figure_not_in_the_file_is_told(b):
    t = b.member()
    b.ai.say("เรือเก่าออกแต่เช้า พร้อมข้าว 210 กล่อง ขายได้ 98,765 บาท", kind="summary")
    a = b.wait(t, b.job(t, "summary")[1]["id"])
    assert a["state"] == "done" and "210" in a["result"], a
    assert len(a["told"]) == 1 and "98,765" in a["told"][0] and "210" not in a["told"][0], a
    assert b.me(t)["left"]["summary"]["left"] == 4


@test
def how_much_it_is_stands_before_the_start(b):
    t = b.member()
    s, a = b.ask("POST", "/v1/quote", t, {"kind": "translate", "letters": 120000})
    assert s == 200 and a["whole"] is False and a["most"] == 30000 and a["part"] == 25 and a["left"] == 2, a
    a = b.ask("POST", "/v1/quote", t, {"kind": "translate", "letters": 9000})[1]
    assert a["whole"] is True and a["minutes"] >= 1, a


@test
def a_file_that_is_too_long_is_never_cut_in_silence(b):
    b.set["levels"]["member"]["translate"]["letters"] = 1000
    t = b.member()
    s, a = b.job(t)
    assert s == 413 and a["why"] == "long" and a["part"] < 100 and b.me(t)["left"]["translate"]["left"] == 2, a
    s, a = b.job(t, part=True)
    assert s == 202
    a = b.wait(t, a["id"])
    assert a["state"] == "done" and a["part"] < 100 and "ส่วนแรก" in a["told"][0], a
    last = [l for l in ENGLISH.split("\n\n") if re.search(r"with (\d+) boxes", l)[1] in a["result"]]
    assert 0 < len(last) < 15 and a["result"].rstrip().endswith("."), a  # cut between paragraphs, not inside one


@test
def the_same_tap_sent_twice_is_one_job(b):
    t = b.member()
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda _: b.job(t, key="same")[1]["id"], range(6)))
    assert len(set(got)) == 1 and b.me(t)["left"]["translate"]["left"] == 1, got


@test
def one_job_at_a_time(b):
    b.ai.hold.clear()
    t = b.member()
    one = b.job(t)[1]["id"]
    s, a = b.job(t)
    b.ai.hold.set()
    assert s == 409 and a["why"] == "busy", a
    b.wait(t, one)
    assert b.job(t)[0] == 202


@test
def nobody_sees_or_stops_the_job_of_another(b):
    id = b.job(b.member())[1]["id"]
    other = b.member("other@example.com")
    for how, path in (("GET", ""), ("DELETE", ""), ("POST", "/again")):
        assert b.ask(how, f"/v1/jobs/{id}{path}", other, {} if how == "POST" else None)[0] == 404


@test
def an_ai_that_is_down_for_the_whole_job_gives_the_turn_back(b):
    t = b.member()
    b.ai.down = True
    a = b.wait(t, b.job(t)[1]["id"])
    assert a["state"] == "failed" and "ไม่นับ" in a["no"], a
    assert b.me(t)["left"]["translate"]["left"] == 2


@test
def a_job_cut_short_shows_what_is_missing_and_goes_on_for_nothing(b):
    t = b.member()
    b.ai.after = 2  # then it is down
    id = b.job(t)[1]["id"]
    a = b.wait(t, id)
    assert a["state"] == "stopped" and "[ยังไม่ได้แปล]" in a["result"] and "ยังไม่ได้แปล" in a["told"][0], a
    assert b.me(t)["left"]["translate"]["left"] == 1
    b.ai.after, before = None, len(b.ai.asked)
    assert b.ask("POST", f"/v1/jobs/{id}/again", t, {})[0] == 202
    a = b.wait(t, id)
    assert a["state"] == "done" and "[ยังไม่ได้แปล]" not in a["result"] and len(b.ai.asked) - before < 6, (a, len(b.ai.asked) - before)
    assert b.me(t)["left"]["translate"]["left"] == 1


@test
def going_on_while_the_ai_is_down_loses_nothing(b):
    t = b.member()
    b.ai.after = 2
    id = b.job(t)[1]["id"]
    one = b.wait(t, id)
    b.ai.down = True
    assert b.ask("POST", f"/v1/jobs/{id}/again", t, {})[0] == 202
    two = b.wait(t, id)
    assert two["state"] == "stopped" and two["result"] == one["result"] and "ยังไม่ได้แปล" in two["told"][0], two
    assert b.me(t)["left"]["translate"]["left"] == 1
    b.ai.down, b.ai.after = False, None
    b.ask("POST", f"/v1/jobs/{id}/again", t, {})
    assert b.wait(t, id)["state"] == "done"


@test
def another_service_is_added_from_the_environment_and_its_key_goes_only_there(b):
    b.stop(all=False)
    os.environ.update(THAI_SAVER_REAL_AI="yes", THAI_SAVER_AI_URL=b.ai.url, THAI_SAVER_AI_MODEL="some-model", THAI_SAVER_AI_KEY="key-5521")
    try:
        b.set["ais"][0].update(service="environment", model="")
        b.begin()
        t = b.member()
        assert b.read(t)[0] == 200 and b.ai.asked[-1]["model"] == "some-model" and b.ai.keys[-1] == "Bearer key-5521"
        a = b.wait(t, b.job(t)[1]["id"])
        assert a["state"] == "done" and set(b.ai.keys) == {"Bearer key-5521"}, a
        assert b"key-5521" not in b.on_disk() and "key-5521" not in json.dumps([a, list(b.service.log_lines)])
    finally:
        for k in ("REAL_AI", "AI_URL", "AI_MODEL", "AI_KEY"):
            os.environ.pop("THAI_SAVER_" + k)


@test
def a_service_that_stopped_in_the_middle_goes_on_when_it_starts(b):
    t = b.member()
    b.ai.after = 3
    b.ai.stall = True  # from then on it hangs, as when the power goes
    id = b.job(t)[1]["id"]
    end = time.time() + 20
    while len(b.ai.asked) < 3 and time.time() < end:
        time.sleep(0.02)
    b.service.stop(wait=False)
    b.ai.after, b.ai.stall = None, False
    b.ai.hold.set()
    b.begin()
    a = b.wait(t, id)
    assert a["state"] == "done" and b.me(t)["left"]["translate"]["left"] == 1, a


@test
def a_job_that_takes_longer_than_one_run_goes_on_by_itself(b):
    b.set["guard"]["seconds_a_run"] = 1
    b.ai.slow = 0.4
    text = "\n\n".join(ENGLISH.replace("old boat", f"{x} boat") for x in ("red", "blue", "green", "white", "brown"))
    t = b.member()
    a = b.wait(t, b.job(t, text=text)[1]["id"])
    assert a["state"] == "done" and a["told"] == [] and len(b.ai.asked) < 40, (a["state"], a["told"], len(b.ai.asked))


@test
def thai_becomes_english_when_asked(b):
    t = b.member()
    a = b.wait(t, b.job(t, text="เรือออกจากท่าตอน 8 โมงเช้า พร้อมข้าว 210 กระสอบ", to="en")[1]["id"])
    assert a["state"] == "done" and "210" in a["result"] and not re.search("[ก-ฮ]", a["result"]), a


@test
def the_text_is_gone_when_the_job_is_and_the_result_a_day_later(b):
    t = b.member()
    id = b.job(t, text=ENGLISH + "\n\nZanzibar had 12 doors.")[1]["id"]
    a = b.wait(t, id)
    assert b"Zanzibar" not in b.on_disk() and b"old boat" not in b.on_disk()
    b.now += 25 * 3600
    b.service.tidy()
    assert b.ask("GET", "/v1/jobs/" + id, t)[0] == 404 and "ข้อความทดลอง".encode() not in b.on_disk()


@test
def a_result_can_be_deleted_at_once(b):
    t = b.member()
    id = b.job(t)[1]["id"]
    b.wait(t, id)
    assert b.ask("DELETE", "/v1/jobs/" + id, t)[0] == 200 and "ข้อความทดลอง".encode() not in b.on_disk()
    assert b.ask("GET", "/v1/jobs/" + id, t)[0] == 404 and b.me(t)["left"]["translate"]["left"] == 1


@test
def a_job_still_in_the_queue_is_taken_back_free(b):
    b.ai.hold.clear()
    one, two = b.member(), b.member("two@example.com")
    first = b.job(one)[1]["id"]
    end = time.time() + 10
    while not b.ai.asked and time.time() < end:
        time.sleep(0.01)
    id = b.job(two)[1]["id"]
    a = b.ask("GET", "/v1/jobs/" + id, two)[1]
    assert a["state"] == "waiting" and a["before"] == 1, a
    assert b.ask("DELETE", "/v1/jobs/" + id, two)[0] == 200 and b.me(two)["left"]["translate"]["left"] == 2
    b.ai.hold.set()
    assert b.wait(one, first)["state"] == "done"


@test
def deleting_an_account_takes_its_files_with_it(b):
    t = b.member()
    b.wait(t, b.job(t)[1]["id"])
    b.ask("POST", "/v1/forget", t, {})
    assert "ข้อความทดลอง".encode() not in b.on_disk()


# ---------------------------------------------------------------- the door itself

@test
def what_makes_no_sense_is_refused_and_not_counted(b):
    t = b.member()
    for raw in (b"", b"{", b"[1]", b'"x"', b"\xff\xfe", b"null"):
        assert b.ask("POST", "/v1/read", t, raw=raw)[0] == 400, raw
    for more in ({"question": ""}, {"question": 5}, {"question": "ก" * 501}, {"columns": "x"}, {"columns": []}, {"columns": [1]}, {"columns": [{"name": "x" * 500}] * 100}):
        assert b.read(t, **more)[0] == 400, more
    for more in ({"kind": "poem"}, {"text": ""}, {"text": 9}, {"text": "  \n "}, {"key": ""}, {"key": "x" * 99}, {"to": "klingon"}):
        assert b.job(t, **{"kind": "translate", "text": ENGLISH, "key": "k", **more})[0] == 400, more
    assert b.ask("POST", "/v1/quote", t, {"kind": "translate", "letters": -4})[0] == 400
    assert b.ask("GET", "/v1/nothing", t)[0] == 404 and b.ask("DELETE", "/v1/me", t)[0] in (404, 405)
    left = b.me(t)["left"]
    assert left["read"]["left"] == 20 and left["translate"]["left"] == 2, left


@test
def a_body_that_is_too_large_is_not_read(b):
    s, a = b.ask("POST", "/v1/start", raw=b"x" * 10, head={"Content-Length": "999999999"})
    assert s == 413, a


@test
def a_web_page_may_ask(b):
    r = urllib.request.Request(b.at + "/v1/me", method="OPTIONS")
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=5) as f:
        assert f.status == 204 and "Authorization" in f.headers["Access-Control-Allow-Headers"] and "DELETE" in f.headers["Access-Control-Allow-Methods"]


@test
def a_fault_inside_tells_nothing_of_itself(b):
    def broken(*a):
        raise RuntimeError("secret-path")
    t = b.guest()
    b.service.me = broken
    s, a = b.ask("GET", "/v1/me", t)
    assert s == 500 and "secret-path" not in json.dumps(a), a


@test
def the_log_has_no_question_and_no_token(b):
    t = b.member("who@example.com")
    b.read(t, "ร้านป้าแดงขายได้เท่าไร")
    log = json.dumps(list(b.service.log_lines), ensure_ascii=False)
    assert "/v1/read" in log and "ป้าแดง" not in log and t not in log and "who@" not in log, log


def run(f):
    b = None
    try:
        b = Bench()
        f(b)
        return None
    except Exception as e:
        at = traceback.extract_tb(e.__traceback__)
        line = next((x.lineno for x in reversed(at) if x.filename == os.path.abspath(__file__)), 0)
        return f"{f.__name__.replace('_', ' ')}: line {line}: {type(e).__name__} {str(e)[:300]}"
    finally:
        if b:
            b.ai.hold.set()
            b.stop()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    words = sys.argv[2:]
    some = [f for f in TESTS if not words or any(w in f.__name__ for w in words)]
    bad = [x for x in map(run, some) if x]
    print("\n".join(bad))
    print(f"{len(some) - len(bad)} of {len(some)} tests of the service passed")
    sys.exit(bool(bad))
