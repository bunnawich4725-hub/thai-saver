# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Speaks to any AI whose service takes OpenAI-style chat requests, Typhoon among them. Nothing here knows of Claude.

The key comes from the environment only: it is never an argument, never in a file of this skill and never printed.
"""
import email.utils, json, math, os, re, threading, time, urllib.error, urllib.parse, urllib.request

# Every service in one list, and all that differs between them: a new one is one new entry. Nothing else in this skill knows them by name.
# room: tokens one request may hold, question and answer together. key: the environment variable, empty for an AI on this computer. more: extra settings of a request.
# think: tokens the service writes to itself before the answer, kept free beside it. gap: seconds between requests, on average, that the service allows.
# each: what the tokens of a letter, digit and sign were measured to be there (see MEASURED); without it they are counted high.
# whole: (model, more, what else when it reads its translation again) for translating a whole text, where another one of the same price writes better Thai; the usual one takes over when it is gone.
# wait: seconds given to one answer, where the usual ones are too few. backup: who is asked when it stays silent, only when that one's key is set too. note: what the user has to know before sending.
MEASURED = 0.66, 1.1, 0.35, 1.0  # tokens of a Thai letter, a digit, a Latin letter or space, any other sign. Fitted to 577 requests that Typhoon, SEA-LION and Gemini counted themselves (29 Dec 2026): never below what any of them counted, for Typhoon a fifth above
KNOWN = {
    "typhoon": dict(url="https://api.opentyphoon.ai/v1", model="typhoon-v2.5-30b-a3b-instruct", room=8192, key="TYPHOON_API_KEY", each=MEASURED, more={"repetition_penalty": 1.05}, gap=0.4, backup="sealion",
                    note="บริการฟรีนี้อาจนำสิ่งที่ส่งไปพัฒนาระบบ อย่าส่งข้อมูลส่วนตัวหรือความลับ"),
    # its documents give no room, so the smaller one is kept; 10 requests a minute; thinking before the answer is switched off
    "sealion": dict(url="https://api.sea-lion.ai/v1", model="aisingapore/Qwen-SEA-LION-v5-27B", room=8192, key="SEALION_API_KEY", each=MEASURED, more={"chat_template_kwargs": {"enable_thinking": False}}, gap=6.5,
                    note="บริการฟรีนี้อาจนำสิ่งที่ส่งไปพัฒนาระบบ อย่าส่งข้อมูลส่วนตัวหรือความลับ"),
    # Google's pages, 26 Dec 2026: the address and "Reasoning cannot be turned off for Gemini 3" from docs/openai, so the least of it is asked for; free of charge from docs/pricing.
    # The limits are not on them (each account sees its own in AI Studio); a user reported 15 a minute and 500 a day for the Flash-Lite before this one
    # whole: chosen 2 Jan 2027, after both had translated the same text; docs/deprecations: not shut down before 7 May 2027. Its pages advise against a temperature of one's own
    "gemini": dict(url="https://generativelanguage.googleapis.com/v1beta/openai", model="gemini-3.5-flash-lite", room=32000, key="GEMINI_API_KEY", each=MEASURED, more={"reasoning_effort": "minimal"}, think=1000, gap=6.5,
                   whole=("gemini-3.1-flash-lite", {"reasoning_effort": "minimal", "temperature": None}, {"reasoning_effort": "low"}),
                   note="แบบฟรีของ Google นำสิ่งที่ส่งไปพัฒนาผลิตภัณฑ์ และอาจมีคนอ่าน ใช้กับไฟล์สมมติเท่านั้น"),
    # From here on: written from each service's own pages, read 1 Jan 2027, and tried only against a stand-in, never against the service itself. None is anybody's backup.
    # A setting of None is taken out of the request. cap: the service's own name for the most tokens of an answer
    # docs/models/gpt-6-luna: 1,050,000 tokens, reasoning none to max; latest-model guide: no temperature beside reasoning, so it is left out; your-data: not used to train, kept up to 30 days
    "openai": dict(url="https://api.openai.com/v1", model="gpt-6-luna", room=32000, key="OPENAI_API_KEY", more={"reasoning_effort": "none", "temperature": None}, cap="max_completion_tokens", gap=0,
                   note="ยังไม่ได้ลองกับของจริง บริการนี้คิดเงินตามการใช้ เอกสารของ OpenAI บอกว่าไม่นำข้อมูลจาก API ไปฝึกโมเดล แต่เก็บไว้ได้ถึง 30 วัน"),
    # platform.claude.com, OpenAI SDK compatibility: a temperature below 1 is refused, thinking is on and can't be steered from here, so it gets room; meant for trying out, not for lasting use
    "claude": dict(url="https://api.anthropic.com/v1", model="claude-haiku-5-5", room=32000, key="ANTHROPIC_API_KEY", more={"temperature": None}, think=4000, gap=0,
                   note="ยังไม่ได้ลองกับของจริง บริการนี้คิดเงินตามการใช้ เอกสารของ Anthropic บอกว่าไม่นำข้อมูลที่เก็บไว้ไปฝึกโมเดลถ้าไม่ได้อนุญาต และลบภายใน 30 วันโดยทั่วไป"),
    # api-docs.deepseek.com: 1M tokens, thinks unless told not to. The privacy policy (10 Feb 2026) names China and training; the terms of the open platform say nothing of training
    "deepseek": dict(url="https://api.deepseek.com", model="deepseek-flash", room=32000, key="DEEPSEEK_API_KEY", more={"thinking": {"type": "disabled"}}, gap=0,
                     note="ยังไม่ได้ลองกับของจริง บริการนี้คิดเงินตามการใช้ นโยบายของ DeepSeek เก็บข้อมูลในจีน และใช้ข้อมูลฝึกโมเดลได้ อย่าส่งข้อมูลส่วนตัวหรือความลับ"),
    # console.groq.com: 10 requests and 8,000 tokens a minute; the thoughts stay out of the answer but take room in it
    "groq": dict(url="https://api.groq.com/openai/v1", model="openai/gpt-oss-20b", room=8000, key="GROQ_API_KEY", more={"reasoning_effort": "low", "include_reasoning": False}, think=1000, gap=6.5,
                 note="ยังไม่ได้ลองกับของจริง รับราว 8,000 โทเคนต่อนาที ถามติดกันจึงอาจต้องรอ เอกสารของ Groq บอกว่าปกติไม่เก็บสิ่งที่ส่ง ยกเว้นบางกรณีเก็บได้ถึง 30 วัน"),
    # openrouter.ai: one key for the models of many companies, so the user names one
    "openrouter": dict(url="https://openrouter.ai/api/v1", model="", room=32000, key="OPENROUTER_API_KEY", gap=0,
                       note="ยังไม่ได้ลองกับของจริง ข้อมูลผ่าน OpenRouter ไปยังบริษัทเจ้าของโมเดลที่เลือก ซึ่งแต่ละเจ้ามีเงื่อนไขต่างกัน"),
    # on this computer, no key. docs.ollama.com: 4,096 tokens under 24 GB of video memory, and a longer request can't ask for more, so this is the room until the user gives --room
    "ollama": dict(url="http://localhost:11434/v1", model="", room=4096, key="", more={"reasoning_effort": "none"}, gap=0, wait=120,
                   note="ยังไม่ได้ลองกับของจริง โมเดลรันในเครื่องนี้ ถ้าไม่ได้เลือกโมเดลแบบ cloud ข้อมูลไม่ออกนอกเครื่อง ถ้าตั้ง context ของ Ollama ไว้มากกว่า 4,096 ให้เติม --room ตามนั้น"),
    "lmstudio": dict(url="http://localhost:1234/v1", model="", room=4096, key="", gap=0, wait=120,
                     note="ยังไม่ได้ลองกับของจริง โมเดลรันในเครื่องนี้ ข้อมูลไม่ออกนอกเครื่อง ตอนโหลดโมเดลตั้ง context ไว้เท่าไร ให้เติม --room ตามนั้น"),
}
WAITS = (2, 5, 10)  # seconds before each new try when the service is busy


class Pace:
    """How many requests a service takes in a minute, shared by every thread that speaks to it. A few in a row go at once; only the one that would be too many waits."""
    ALL, LOCK = {}, threading.Lock()

    def __init__(self, gap):
        self.most, self.space, self.said = max(1, int(60 / gap)) if gap else None, min(gap, 0.4), bool(gap)
        self.turns, self.hold, self.lock = [], 0, threading.Lock()

    @classmethod
    def of(cls, url, gap):
        with cls.LOCK:
            one = cls.ALL.setdefault(url, cls(gap))
            if gap and not one.said:
                one.said, one.most, one.space = True, max(1, int(60 / gap)), min(gap, 0.4)
            return one

    def turn(self, now, room):
        """The seconds to wait before the next request may go, or None when that is more than `room`; the turn is taken."""
        with self.lock:
            at = max(now, self.hold, self.turns[-1] + self.space if self.turns else 0)
            if self.most and len(self.turns) >= self.most:
                at = max(at, self.turns[-self.most] + 60.5)
            if at > now and at - now > room:
                return None
            self.turns = [x for x in self.turns if x > now - 120][-1000:] + [at]
            return at - now

    def refused(self, now, wait):
        """The service said 'too many': nobody asks before that time is over, and a pace that was not known is learnt from what went through in the last minute."""
        with self.lock:
            self.hold = max(self.hold, now + wait)
            if self.turns:
                self.turns.pop()
            if not self.said:
                went = len([x for x in self.turns if now - 60 < x <= now])
                if went >= 5 or self.most:  # after fewer than that it is busy, not at its limit
                    self.most = max(4, min(self.most - 1, went) if self.most else went)


def estimate(s, each=None):
    """Tokens of a text for models other than Claude, high on purpose: most count every digit as one. each: what was measured for a service of the list."""
    if each:
        thai, digits, plain = (len(re.findall(x, s)) for x in ("[\u0E00-\u0E4F\u0E5A-\u0E7F]", "[0-9]", r"[A-Za-z\s]"))
        return math.ceil(thai * each[0] + digits * each[1] + plain * each[2] + (len(s) - thai - digits - plain) * each[3])
    thai, digits = len(re.findall("[\u0E00-\u0E7F]", s)), len(re.findall(r"[0-9]", s))
    return round(thai * 0.9 + digits + (len(s) - thai - digits) * 0.5)


def later(said):
    """Seconds of a Retry-After line, which is a number or a date; None without one."""
    try:
        return max(0, float(said))
    except (TypeError, ValueError):
        pass
    try:
        return max(0, email.utils.parsedate_to_datetime(said).timestamp() - time.time())
    except (TypeError, ValueError, AttributeError):
        return None


class Silent(ValueError):
    """No answer came: too slow, too busy or not reached. Another try, or another AI, may help."""


def known(name, model=None, room=None):
    """An AI of the list, with its key from the environment."""
    one = KNOWN[name]
    if not (model or one["model"]):
        raise ValueError(f"{name} holds many models, so it also needs --model NAME")
    return Api(one["url"], model or one["model"], int(room or one["room"]), os.environ.get(one["key"], "").strip(), one.get("more"), think=one.get("think", 0), gap=one.get("gap", 0), each=None if model and model != one["model"] else one.get("each"), cap=one.get("cap", "max_tokens"), wait=one.get("wait"), whole=None if model else one.get("whole"))


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # the key must not follow to another address
        return None


class Nobody:
    """Stands where an AI would, when none may be asked: it has the sizes of one, and whatever would send something fails with `why`."""
    url, model, think, gap, each = "", "AI", 0, 0, MEASURED

    def __init__(self, why, room=32000):
        self.why, self.room, self.pace, self.whole = why, room, Pace(0), False  # whole: a job over the whole file was asked for

    def size(self, s):
        return estimate(s, self.each)

    def piece(self, change):
        self.whole = True
        raise ValueError(self.why)

    def call(self, *a, **k):
        raise ValueError(self.why)


class Api:
    def __init__(self, url, model, room, key, more=None, sleep=time.sleep, think=0, gap=0, clock=time.monotonic, each=None, cap="max_tokens", wait=None, whole=None):
        at = urllib.parse.urlsplit(url)
        if at.scheme != "https" and not (at.scheme == "http" and at.hostname in ("localhost", "127.0.0.1", "::1")):
            raise ValueError("the address of the AI has to start with https://")
        if at.username or at.query:
            raise ValueError("the address of the AI must hold no key or password")
        self.url, self.model, self.room, self.more, self.sleep, self.think = url.rstrip("/"), model, room, more or {}, sleep, think
        self.each, self.cap, self.wait, self.whole, self.usual, self.reads = each, cap, wait, whole, None, {}
        self.pace, self.clock = Pace.of(self.url, gap), clock
        self._key, self.asked, self.used = key, 0, {"prompt": 0, "completion": 0}

    def __repr__(self):
        return f"Api({self.url}, {self.model})"

    def size(self, s):
        return estimate(s, self.each)

    def piece(self, change):
        """Tokens of a file (as ask.py counts them) in one request of a whole-file job; a translation is as long as what it translates."""
        return round(self.room * (0.3 if change else 0.5))

    def translating(self):
        """From now on a whole text is translated: the model that is better at it, where the list names one."""
        if self.whole and not self.usual:
            self.usual = self.model, self.more
            self.model, self.more, self.reads = self.whole

    def clean(self, s):
        return str(s).replace(self._key, "[key]") if self._key else str(s)

    def call(self, system, prompt, timeout=120, most=None, reading=False):
        """One request, no tools: (answer, tokens, cost, tokens written). The cost is 0: only the service knows its price."""
        left = self.room - self.size(system + prompt) - 64
        if left < 200:
            raise ValueError(f"too long for {self.model}: it takes {self.room:,} tokens in all")
        body = {"model": self.model, "temperature": 0, "stream": False, self.cap: min(left, most + self.think if most else left), "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}], **self.more, **(self.reads if reading else {})}
        body = {k: v for k, v in body.items() if v is not None}
        head = {"Content-Type": "application/json", "User-Agent": "thai-saver", **({"Authorization": f"Bearer {self._key}"} if self._key else {})}
        ask = urllib.request.Request(self.url + "/chat/completions", json.dumps(body, ensure_ascii=False).encode(), head)
        end, x, gone, refused = self.clock() + timeout, None, ValueError, 0  # refused: seconds spent waiting after "too many requests"
        waits = list(WAITS)
        while True:
            pause = self.pace.turn(self.clock(), end - self.clock())
            if pause is None and timeout <= 120:  # one question: it is sent all the same, and the service decides
                pause = 0
            if pause is None:
                raise Silent(error if refused else f"{self.model} takes {self.pace.most} requests a minute, and the time was over before the turn of this one")
            if pause > 0:
                self.sleep(pause)
            again = None
            try:
                self.asked += 1
                with urllib.request.build_opener(Stay).open(ask, timeout=max(1, end - self.clock())) as f:
                    x = json.loads(f.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                try:
                    say = json.loads(e.read().decode("utf-8", "replace"))["error"]
                    say = say.get("message") if isinstance(say, dict) else say
                except (ValueError, KeyError, TypeError, AttributeError):
                    say = ""
                why = {401: "the key was refused", 403: "the key may not use this model", 404: "no such address or model", 429: "too many requests for now"}.get(e.code, "it answered with an error")
                error = f"{self.model}: {why} (HTTP {e.code}) {self.clean(say)[:200]}".strip()
                if e.code == 404 and self.usual and self.usual[0] != self.model:  # shut down: the usual one does it
                    (self.model, self.more), self.whole, self.reads = self.usual, None, {}
                    return self.call(system, prompt, end - self.clock(), most)
                if e.code != 429 and e.code < 500:
                    raise ValueError(error)
                gone = Silent
                if e.code == 429:
                    again = later(e.headers.get("Retry-After"))
                    if again is not None and self.clock() + again > end:
                        raise Silent(f"{error}. It asks to come back in {again:,.0f} seconds, which is later than this job may take")
                    if timeout > 120:  # a long job: the limit of a minute passes, so it waits for it instead of leaving a piece out; a quota of the day does not
                        again = again if again is not None else min(20, 2 + refused)
                        refused += max(2, again)
                        if refused > 90:
                            raise Silent(error)
                        self.pace.refused(self.clock(), again)
                        continue
            except (OSError, ValueError) as e:  # no connection, no time, or no JSON
                gone = Silent
                error = f"{self.model} did not answer: {self.clean(getattr(e, 'reason', e))[:200]}"
            wait = waits.pop(0) if waits else None
            if wait is None or self.clock() + max(wait, again or 0) > end:
                raise gone(error)
            self.sleep(max(wait, again or 0))
        try:
            one, u = x["choices"][0], x.get("usage") or {}
            text = re.sub(r"(?s)^\s*<think>.*?</think>", "", one["message"].get("content") or "").strip()
            read, wrote = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
            wrote = max(wrote, int(u.get("total_tokens") or 0) - read)  # some services count thinking in the total alone
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise ValueError(f"{self.model} answered in a form that can't be read")
        self.used["prompt"] += read
        self.used["completion"] += wrote
        if one.get("finish_reason") == "length":
            raise ValueError(f"{self.model} ran out of room before the end")
        if not text:
            raise ValueError(f"{self.model} gave an empty answer")
        return text, read + wrote, 0, wrote
