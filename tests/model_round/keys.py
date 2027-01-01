"""Which services have a key here, and does the service take it. Lists models only (free, nothing is asked). Never prints a key."""
import json, os, re, urllib.error, urllib.request
AT = {"GEMINI": "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", "OPENAI": "https://api.openai.com/v1/models", "ANTHROPIC": "https://api.anthropic.com/v1/models?limit=100", "TYPHOON": "https://api.opentyphoon.ai/v1/models", "SEALION": "https://api.sea-lion.ai/v1/models", "DEEPSEEK": "https://api.deepseek.com/models", "GROQ": "https://api.groq.com/openai/v1/models", "OPENROUTER": "https://openrouter.ai/api/v1/key"}
for name, url in AT.items():
    key = os.environ.get(name, "").strip()
    if not key: print(name, "NO KEY"); continue
    head = {"GEMINI": {"x-goog-api-key": key}, "ANTHROPIC": {"x-api-key": key, "anthropic-version": "2023-06-01"}}.get(name, {"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={**head, "User-Agent": "thai-saver-check"}), timeout=60) as f: x = json.load(f)
        if name == "OPENROUTER": print(name, "KEY WORKS"); continue
        got = x if isinstance(x, list) else x.get("models") or x.get("data") or []; print(name, "KEY WORKS", len(got), "models")
        for m in got:
            m = m if isinstance(m, dict) else {"id": str(m)}; i = m.get("name") or m.get("id")
            if name not in ("GEMINI", "OPENAI") or re.search(r"(gemini-3.*(flash|pro))|gpt-6", i): print("   ", i, {k: m[k] for k in ("inputTokenLimit", "max_model_len", "context_length", "max_input_tokens") if k in m})
    except urllib.error.HTTPError as e: print(name, "KEY THERE, REFUSED: HTTP", e.code, e.read(300).decode("utf-8", "replace").replace(key, "***"))
    except Exception as e: print(name, "KEY THERE, no answer:", type(e).__name__)
