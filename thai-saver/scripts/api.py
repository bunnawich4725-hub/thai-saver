"""Speaks to any AI whose service takes OpenAI-style chat requests, Typhoon among them. Nothing here knows of Claude.

The key comes from the environment only: it is never an argument, never in a file of this skill and never printed.
"""
import json, os, re, time, urllib.error, urllib.parse, urllib.request

# room: tokens one request may hold, question and answer together, as each service's own documents say
KNOWN = {"typhoon": dict(url="https://api.opentyphoon.ai/v1", model="typhoon-v2.5-30b-a3b-instruct", room=8192, key="TYPHOON_API_KEY", more={"repetition_penalty": 1.05}),
         # its documents give no room, so the smaller one is kept; 10 requests a minute; thinking before the answer is switched off
         "sealion": dict(url="https://api.sea-lion.ai/v1", model="aisingapore/Qwen-SEA-LION-v5-27B", room=8192, key="SEALION_API_KEY", more={"chat_template_kwargs": {"enable_thinking": False}})}
WAITS = (2, 5, 10)  # seconds before each new try when the service is busy


def estimate(s):
    """Tokens of a text for models other than Claude, a little high on purpose: most count every digit as one."""
    thai, digits = len(re.findall("[\u0E00-\u0E7F]", s)), len(re.findall(r"[0-9]", s))
    return round(thai * 0.9 + digits + (len(s) - thai - digits) * 0.5)


class Silent(ValueError):
    """No answer came: too slow, too busy or not reached. Another try, or another AI, may help."""


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):  # the key must not follow to another address
        return None


class Api:
    def __init__(self, url, model, room, key, more=None, sleep=time.sleep):
        at = urllib.parse.urlsplit(url)
        if at.scheme != "https" and not (at.scheme == "http" and at.hostname in ("localhost", "127.0.0.1", "::1")):
            raise ValueError("the address of the AI has to start with https://")
        if at.username or at.query:
            raise ValueError("the address of the AI must hold no key or password")
        self.url, self.model, self.room, self.more, self.sleep = url.rstrip("/"), model, room, more or {}, sleep
        self._key, self.asked, self.used = key, 0, {"prompt": 0, "completion": 0}

    def __repr__(self):
        return f"Api({self.url}, {self.model})"

    def piece(self, change):
        """Tokens of a file (as ask.py counts them) in one request of a whole-file job; a translation is as long as what it translates."""
        return round(self.room * (0.3 if change else 0.5))

    def clean(self, s):
        return str(s).replace(self._key, "[key]") if self._key else str(s)

    def call(self, system, prompt, timeout=120, most=None):
        """One request, no tools: (answer, tokens, cost, tokens written). The cost is 0: only the service knows its price."""
        left = self.room - estimate(system + prompt) - 64
        if left < 200:
            raise ValueError(f"too long for {self.model}: it takes {self.room:,} tokens in all")
        body = {"model": self.model, "temperature": 0, "stream": False, "max_tokens": min(left, most or left), "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}], **self.more}
        head = {"Content-Type": "application/json", "User-Agent": "thai-saver", **({"Authorization": f"Bearer {self._key}"} if self._key else {})}
        ask = urllib.request.Request(self.url + "/chat/completions", json.dumps(body, ensure_ascii=False).encode(), head)
        end, x, gone = time.monotonic() + timeout, None, ValueError
        for wait in (*WAITS, None):
            try:
                self.asked += 1
                with urllib.request.build_opener(Stay).open(ask, timeout=max(1, end - time.monotonic())) as f:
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
                if e.code != 429 and e.code < 500:
                    raise ValueError(error)
                gone = Silent
            except (OSError, ValueError) as e:  # no connection, no time, or no JSON
                gone = Silent
                error = f"{self.model} did not answer: {self.clean(getattr(e, 'reason', e))[:200]}"
            if wait is None or time.monotonic() + wait > end:
                raise gone(error)
            self.sleep(wait)
        try:
            one, u = x["choices"][0], x.get("usage") or {}
            text = re.sub(r"(?s)^\s*<think>.*?</think>", "", one["message"].get("content") or "").strip()
            read, wrote = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise ValueError(f"{self.model} answered in a form that can't be read")
        self.used["prompt"] += read
        self.used["completion"] += wrote
        if one.get("finish_reason") == "length":
            raise ValueError(f"{self.model} ran out of room before the end")
        if not text:
            raise ValueError(f"{self.model} gave an empty answer")
        return text, read + wrote, 0, wrote
