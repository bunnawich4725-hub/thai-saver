"""How many tokens Gemini counts in made-up texts: countTokens only, no answer is ever asked for. Not for main."""
import base64, json, os, sys, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); M = "gemini-3.5-flash-lite"; BASE = os.environ.get("BASE", "https://generativelanguage.googleapis.com"); sys.stdout.reconfigure(encoding="utf-8")
def call(path, body=None):
    for n in range(4):
        r = urllib.request.Request(f"{BASE}/v1beta/models/{M}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        try:
            with urllib.request.urlopen(r, timeout=120) as f: return json.load(f)
        except urllib.error.HTTPError as e:
            said = e.read().decode("utf-8", "replace")[:300]
            if e.code != 429 or n == 3: return {"error": e.code, "said": said}
            time.sleep(30)
count = lambda part: call(":countTokens", {"contents": [{"role": "user", "parts": [part]}]})
i = call(""); print("MODEL", i.get("name"), i.get("version"), "input limit", i.get("inputTokenLimit"), i.get("said", ""))
seen = {}
with open(HERE + "/items.json", encoding="utf-8") as f: items = json.load(f)
for k, t in items.items():
    if t not in seen: seen[t] = count({"text": t}); time.sleep(.5)
    x = seen[t]; print("COUNT", k, x.get("totalTokens", x), flush=True)
with open(HERE + "/a.pdf", "rb") as f: print("COUNT full|pdf|file", count({"inlineData": {"mimeType": "application/pdf", "data": base64.b64encode(f.read()).decode()}}))
