# -*- coding: utf-8 -*-
"""The same questions to one real AI through two versions of the skill, question by question in turn. It judges nothing and changes no setting of either version.

    python tests/typhoon/two_versions.py OUT_FOLDER typhoon|sealion|gemini OLD_SKILL NEW_SKILL [--only old:q01,new:q07]        (or --stand-in URL in place of the service)
Every question runs in a process of its own, as when a user types the command. Without a key nothing is sent. Writes OUT/SERVICE-old.jsonl and OUT/SERVICE-new.jsonl.
When the service refuses for its limit a question is asked once more after a pause; refused again, twice in a row, the round of that service stops and says what is missing."""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); BOX = os.path.join(HERE, "two")
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
PAUSE = float(os.environ.get("ROUND_PAUSE", "65")); GAP = float(os.environ.get("ROUND_GAP", "6.5"))  # seconds between two requests, the same for both versions


def one(skill, service, url, out):
    """One question in this process; what happened goes to the file `out`."""
    q = json.loads(sys.stdin.read())
    sys.path.insert(0, os.path.join(skill, "scripts")); sys.dont_write_bytecode = True
    import job, paper, proof, wrap
    api, key = wrap.setup(["--api", service])
    if url: api.url = url
    clock = os.path.join(os.path.dirname(out), "last")
    now = dict(id=q["id"], file=q["file"], question=q["q"], requests=[], steps=[])
    send = api.call

    def stage(system, prompt):
        for m, n, name in ((wrap, "FORMAL", "hint"), (proof, "VERIFY", "second request"), (proof, "LOOK", "look again")):
            if system == getattr(m, n, None): return name
        if system.startswith("A question has to be answered from a document"): return "headings"
        return "retry" if "WHAT LOOKS WRONG:" in prompt else "answer"

    def call(system, prompt, timeout=120, most=None):
        r = dict(stage=stage(system, prompt), system=system, prompt=prompt); now["requests"].append(r)
        try: last = float(open(clock).read())
        except (OSError, ValueError): last = 0
        time.sleep(max(0, min(GAP, last + GAP - time.time())))
        start, asked = time.time(), api.asked
        try:
            text, both, cost, wrote = send(system, prompt, timeout, most)
            r.update(reply=text, tokens_in=both - wrote, tokens_out=wrote); return text, both, cost, wrote
        except Exception as e:
            r.update(error=api.clean(f"{type(e).__name__}: {e}")); raise
        finally:
            r.update(seconds=round(time.time() - start, 2), tries=api.asked - asked)
            open(clock, "w").write(str(time.time()))
    api.call = call; job.API = api

    def kept(module, name):
        do = getattr(module, name, None)
        if not callable(do): return
        def step(*a, **k):
            v = do(*a, **k)
            now["steps"].append(dict(step=name, after_request=len(now["requests"]), result=json.loads(json.dumps(v, ensure_ascii=False, default=str)))); return v
        setattr(module, name, step)
    for n in ("prepare", "likely", "again", "looked_over", "put_right"): kept(wrap, n)
    for n in ("to_verify", "unproved", "look_again", "misplaced", "signs", "turned"): kept(proof, n)
    start, lines = time.time(), []
    try: final, lines = wrap.respond([q["file"], *q["q"].split()], api)
    except Exception as e: final = api.clean(f"BROKE {type(e).__name__}: {e}")
    now.update(final=api.clean(final), lines=lines, seconds=round(time.time() - start, 1), at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               refused_for_limit=any("too many requests" in r.get("error", "") for r in now["requests"]), unanswered=[r["stage"] for r in now["requests"] if "error" in r],
               tokens_in=sum(r.get("tokens_in", 0) for r in now["requests"]), tokens_out=sum(r.get("tokens_out", 0) for r in now["requests"]),
               model=api.model, room=api.room, settings={n: getattr(paper, n, None) for n in ("ROOM", "LONG", "BLIND", "JOINED", "LEFT")} | {n: getattr(wrap, n, None) for n in ("CHECK", "RETRY", "PATIENCE")})
    with open(out, "w", encoding="utf-8") as f: json.dump(now, f, ensure_ascii=False)


def main(words):
    only, url = None, ""
    if "--only" in words: i = words.index("--only"); only = {x for x in words[i + 1].split(",") if x}; del words[i:i + 2]
    if "--stand-in" in words: i = words.index("--stand-in"); url = words[i + 1]; del words[i:i + 2]
    out, service, old, new = os.path.abspath(words[0]), words[1], os.path.abspath(words[2]), os.path.abspath(words[3])
    key = service.upper() + "_API_KEY"
    if not url and not os.environ.get(key): print(f"NOT RUN: no key in {key}. Nothing was sent"); return 0
    questions = json.load(open(os.path.join(BOX, "questions.json"), encoding="utf-8")); os.makedirs(out, exist_ok=True)
    todo = [(v, s, q) for i, q in enumerate(questions) for v, s in ((("old", old), ("new", new)) if i % 2 == 0 else (("new", new), ("old", old))) if only is None or f"{v}:{q['id']}" in only]
    box = tempfile.mkdtemp(); limited, missing, total = 0, [], {}
    for n, (v, skill, q) in enumerate(todo):
        for turn in (1, 2):
            work = tempfile.mkdtemp(dir=box); shutil.copy(os.path.join(BOX, "files", q["file"]), work); done = os.path.join(box, "one.json")
            if os.path.exists(done): os.remove(done)
            p = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", skill, service, url, done], input=json.dumps(q, ensure_ascii=False), text=True, encoding="utf-8", capture_output=True, cwd=work, env={**os.environ, "THAI_SAVER_CACHE": "0"})
            shutil.rmtree(work, ignore_errors=True)
            r = json.load(open(done, encoding="utf-8")) if os.path.exists(done) else dict(id=q["id"], question=q["q"], requests=[], final="BROKE " + p.stderr[-600:].replace(os.environ.get(key) or "\0", "[key]"), refused_for_limit=False, tokens_in=0, tokens_out=0, seconds=0)
            r.update(version=v, turn=turn)
            with open(os.path.join(out, f"{service}-{v}.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(v, q["id"], "limit" if r["refused_for_limit"] else "BROKE" if r["final"].startswith("BROKE") else "ok", [x["stage"] + ("!" if "error" in x else "") for x in r["requests"]], r["tokens_in"], r["tokens_out"], r["seconds"], flush=True)
            if not r["refused_for_limit"]: break
            if turn == 1: time.sleep(PAUSE)
        if r["refused_for_limit"]:
            limited += 1; missing.append(f"{v}:{q['id']}")
        else:
            limited = 0; t = total.setdefault(v, [0, 0, 0]); t[0] += 1; t[1] += r["tokens_in"]; t[2] += r["tokens_out"]
        if limited == 2:
            missing += [f"{a}:{b['id']}" for a, _, b in todo[n + 1:]]; print("STOPPED: the service refuses for its limit"); break
    print("DONE", json.dumps(total), "MISSING", ",".join(missing) or "none"); return 0


if __name__ == "__main__":
    if sys.argv[1] == "--one": one(*sys.argv[2:])
    else: sys.exit(main(sys.argv[1:]))
