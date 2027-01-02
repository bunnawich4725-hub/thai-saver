"""Ten short made-up questions, each asked once of two AIs with the same words. No second try. The log is sealed."""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "server"), os.path.join(ROOT, "thai-saver", "scripts")]
import ais, api, made
api.WAITS = ()
MODEL, URL, KEY = "qwen4-35b-a3b", "https://api.apexie.online/v1", os.environ.get("THAI_SAVER_AI_KEY", "").strip()
with urllib.request.urlopen(urllib.request.Request(URL + "/models", headers={"Authorization": "Bearer " + KEY, "User-Agent": "thai-saver"}), timeout=30) as f:
    if MODEL not in [m["id"] for m in json.load(f)["data"] if m.get("is_free") is True]: sys.exit("not free now")
b = api.Api(URL, MODEL, 32000, KEY, {"chat_template_kwargs": {"enable_thinking": False}}, think=1000, each=api.MEASURED)
a = api.known("gemini")
for x in (a, b): x.pace = api.Pace(0)  # the pace is kept here: one question of each, at least 9 seconds apart
kinds = list(zip(made.HEAD, ["date", "text", "text", "text", "text", "number", "number", "number", "text"]))
out = {"a": [], "b": []}
for q, _ in made.ASK3:
    begun = time.time()
    for name, one in (("a", a), ("b", b)):
        had, start = dict(one.used), time.time()
        try: x = {"as": ais.read(one, q, kinds, "2027-01-02")}
        except Exception as e: x = {"as": None, "no": f"{type(e).__name__}: {one.clean(e)}"[:300]}
        out[name].append({**x, "seconds": round(time.time() - start, 1), "sent": one.used["prompt"] - had["prompt"], "got": one.used["completion"] - had["completion"]})
    time.sleep(max(0, 9 - (time.time() - begun)))
out["asked"] = [a.asked, b.asked]
print(json.dumps(out, ensure_ascii=False, indent=1))
