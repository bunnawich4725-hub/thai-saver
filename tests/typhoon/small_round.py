# -*- coding: utf-8 -*-
"""The small round: 50 questions in everyday Thai about one made-up document, asked once each of a real AI through wrap.py, with a full record of every step. It judges nothing.

    python tests/typhoon/small_round.py thai-saver OUT_FOLDER typhoon|sealion|gemini        (or --api URL --model NAME: a stand-in on this computer)
Without a key nothing is sent. Writes SERVICE.jsonl, one line for each question. When a service refuses for its limit, twice in a row with a pause between, the round of that service stops there.
"""
import json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); BOX = os.path.join(HERE, "small")
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "scripts")); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
import ask, job, lookup, paper, proof, wrap

# the way of finding text of part 1b, with its room; wrap.py on its own still uses the one before it. What fits one request of the service stays the bound (paper.LEFT)
paper.ROOM, paper.LONG, paper.BLIND, paper.JOINED = 11000, 11000, 14000, True
paper.ONCE_MORE = ""  # words for an AI that can call the skill again; one behind wrap.py can't
paper.NEAR = paper.NEAR.replace(", or ask once more with other words as the hint", "")
PAUSE = float(os.environ.get("SMALL_ROUND_PAUSE", "65"))

NOW = {}


def stage(system, prompt):
    if system == wrap.FORMAL: return "hint"
    if system == proof.VERIFY: return "second request"
    if system == proof.LOOK: return "look again"
    if system.startswith("A question has to be answered from a document"): return "headings"
    return "retry" if "WHAT LOOKS WRONG:" in prompt else "answer"


def watched(api):
    """The service, with every request written down."""
    send = api.call

    def call(system, prompt, timeout=120, most=None):
        one = dict(stage=stage(system, prompt), system=system, prompt=prompt)
        NOW["requests"].append(one)
        start, asked = time.time(), api.asked
        try:
            text, both, cost, wrote = send(system, prompt, timeout, most)
            one.update(reply=text, tokens_in=both - wrote, tokens_out=wrote)
            return text, both, cost, wrote
        except Exception as e:
            one.update(error=api.clean(f"{type(e).__name__}: {e}"))
            raise
        finally:
            one.update(seconds=round(time.time() - start, 2), tries=api.asked - asked)
    api.call = call
    return api


def kept(module, name, label=None):
    """Writes down what a step of wrap.py or proof.py was given and gave back."""
    do = getattr(module, name)

    def step(*a, **k):
        out = do(*a, **k)
        NOW["steps"].append(dict(step=label or name, after_request=len(NOW["requests"]), result=out if isinstance(out, (str, bool, int, float, type(None))) else json.loads(json.dumps(out, ensure_ascii=False, default=str))))
        return out
    setattr(module, name, step)


for m, names in ((wrap, ("likely", "again", "looked_over", "put_right", "prepare")), (proof, ("doubts", "to_verify", "unproved", "look_again", "misplaced", "signs", "turned"))):
    for n in names:
        if callable(getattr(m, n, None)): kept(m, n)


def main():
    out, words = os.path.abspath(sys.argv[2]), sys.argv[3:]
    name = words.pop(0) if words and not words[0].startswith("--") else "stand-in"
    api, key = wrap.setup(["--api", name] if name != "stand-in" else words)
    if not api._key and api.url.startswith("https://"):
        print(f"NOT RUN: no key in {key}. Nothing was sent"); return 0
    with open(os.path.join(BOX, "questions.json"), encoding="utf-8") as f: questions = json.load(f)
    os.makedirs(out, exist_ok=True); os.chdir(BOX)
    watched(api); job.API = api
    limited, done = 0, 0
    with open(os.path.join(out, name + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(service=name, model=api.model, room=api.room, code=os.environ.get("CODE", ""), questions=len(questions), settings=dict(ROOM=paper.ROOM, LONG=paper.LONG, BLIND=paper.BLIND, JOINED=paper.JOINED, CHECK=wrap.CHECK, RETRY=wrap.RETRY, MOST_SENT=wrap.free(api) - 200)), ensure_ascii=False) + "\n")
        i = 0
        while i < len(questions):
            q = questions[i]
            NOW.clear(); NOW.update(id=q["id"], question=q["question"], requests=[], steps=[])
            start, lines = time.time(), []
            try:
                final, lines = wrap.respond(["handbook.docx", q["question"]], api)
            except Exception as e:  # nothing of it is hidden: the record says what broke, and the round goes on
                final = api.clean(f"BROKE {type(e).__name__}: {e}")
            full = any("too many requests" in r.get("error", "") for r in NOW["requests"])
            NOW.update(final=api.clean(final), lines=lines, seconds=round(time.time() - start, 1), at=time.strftime("%H:%M:%SZ", time.gmtime()), refused_for_limit=full,
                       tokens_in=sum(r.get("tokens_in", 0) for r in NOW["requests"]), tokens_out=sum(r.get("tokens_out", 0) for r in NOW["requests"]))
            f.write(json.dumps(NOW, ensure_ascii=False) + "\n"); f.flush()
            print(q["id"], "limit" if full else "ok", [r["stage"] + ("!" if "error" in r else "") for r in NOW["requests"]], NOW["tokens_in"], NOW["tokens_out"], NOW["seconds"], flush=True)
            limited = limited + 1 if full else 0
            if limited == 2:
                print(f"STOPPED at question {q['id']}: the service refuses for its limit. {done} questions done"); break
            if full:
                time.sleep(PAUSE); continue  # once more, after the minute is over
            done += 1; i += 1
        else:
            print(f"ALL {done} questions done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
