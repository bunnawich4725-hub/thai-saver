"""One small look at SEA-LION before a round: which models it lists, and whether the one of api.py answers without thinking first. Prints no key."""
import json, os, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "thai-saver", "scripts")); sys.stdout.reconfigure(encoding="utf-8")
import api

one = api.KNOWN["sealion"]; key = os.environ.get(one["key"], "").strip()
if not key: sys.exit("no key: nothing was sent")
try:
    ask = urllib.request.Request(one["url"] + "/models", headers={"Authorization": f"Bearer {key}", "User-Agent": "thai-saver"})
    with urllib.request.build_opener(api.Stay).open(ask, timeout=30) as f: got = json.load(f)
except urllib.error.HTTPError as e:
    sys.exit(f"the list of models: HTTP {e.code} " + ("the key was refused" if e.code in (401, 403) else ""))
names = [m["id"] for m in got.get("data", [])]
for m in got.get("data", []): print("model", m["id"], {k: v for k, v in m.items() if k in ("max_model_len", "context_length", "max_tokens", "mode")})
if one["model"] not in names: sys.exit("the model of api.py is not in the list")
a, at = api.Api(one["url"], one["model"], one["room"], key, one["more"]), time.time()
text, tokens, _, wrote = a.call("Answer in Thai, one short sentence.", "ร้านเปิด 08.30 ถึง 17.00 น. ร้านปิดกี่โมง", 60, 200)
print("answer:", text, "| tokens", tokens, "of them written", wrote, "| seconds", round(time.time() - at, 1))
