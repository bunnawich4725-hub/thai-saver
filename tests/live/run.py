"""Is the key there, and which models are there? Asks no model anything."""
import json, os, urllib.error, urllib.request
key = os.environ.get("THAI_SAVER_AI_KEY", "").strip()
print("key", bool(key), len(key))
if key:
    try:
        r = urllib.request.Request("https://api.apexie.online/v1/models", headers={"Authorization": "Bearer " + key, "User-Agent": "thai-saver"})
        with urllib.request.urlopen(r, timeout=30) as f:
            print(f.status, f.read(200000).decode("utf-8", "replace").replace(key, "[key]"))
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, dict(e.headers), e.read(3000).decode("utf-8", "replace").replace(key, "[key]"))
    except OSError as e:
        print("no connection", e)
