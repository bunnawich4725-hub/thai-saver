#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Puts the web page together. pack.py SKILL_FOLDER PYODIDE_FOLDER OUT: index.html, the scripts as scripts.json, and Pyodide (npm pyodide@0.29.5) with its library as text, so that the page asks no other host for anything.
With --net: the page for a host of our own, joined to the same service as the app (app/service.json) and allowed to reach no other address; kept out of search engines while it is on trial."""
import json, os, re, shutil, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
OFF = re.compile(r"^(?:test|tkinter|turtledemo|idlelib|lib2to3|ensurepip|distutils|unittest|pydoc_data|venv|wsgiref|curses|dbm|sqlite3|msilib|xmlrpc|_pyrepl|asyncio/windows)|^(?:turtle|pydoc|doctest|pdb|antigravity|this)\.py|/tests?/")


def need(folder):
    """bridge.py, the files beside it and every script of the skill that they lead to."""
    have = {f[:-3] for f in os.listdir(folder) if f.endswith(".py")}
    out, left = {}, ["bridge", "wish", "take", "papers", "plainer"]
    while left:
        n = left.pop()
        if n not in out:
            with open(os.path.join(HERE if n in ("bridge", "wish", "take", "papers", "plainer") else folder, n + ".py"), encoding="utf-8") as f:
                out[n] = f.read()
            for m in re.findall(r"(?m)^\s*(?:import|from) ([\w, ]+?)(?: as \w+)?(?: import .*)?(?:\s*#.*)?$", out[n]):
                left += [x.split(" as ")[0].strip() for x in m.split(",") if x.split(" as ")[0].strip() in have]
    return dict(sorted(out.items()))


if __name__ == "__main__":
    net = "--net" in sys.argv
    skill, pyodide, out = map(os.path.abspath, [x for x in sys.argv[1:] if x != "--net"][:3])
    os.makedirs(os.path.join(out, "pyodide"), exist_ok=True)
    shutil.copy(os.path.join(HERE, "index.html"), out)
    if net:
        with open(os.path.join(HERE, "..", "app", "service.json"), encoding="utf-8") as f:
            service = json.load(f)
        url = service["url"].rstrip("/")
        if not re.fullmatch(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9_-]+)*", url) or "service_role" in service["public"] or service["public"].startswith("sb_secret"):
            sys.exit("service.json: an https address, and a key that anyone may see")
        rule = f"connect-src 'self' blob: data: {url}/"
        with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
            page = f.read()
        if page.count("<style>") < 1:
            sys.exit("index.html: no place for the service")
        with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
            f.write(page.replace("<style>", f'<meta http-equiv="Content-Security-Policy" content="{rule}"><meta name="robots" content="noindex"><script>self.thaiSaverService={json.dumps(url)};self.thaiSaverPublic={json.dumps(service["public"])}</script><style>', 1))
        with open(os.path.join(out, "_headers"), "w", encoding="utf-8") as f:
            f.write(f"/*\n  Content-Security-Policy: {rule}; frame-ancestors 'none'\n  X-Content-Type-Options: nosniff\n  X-Robots-Tag: noindex\n  Referrer-Policy: no-referrer\n")
    with open(os.path.join(out, "scripts.json"), "w", encoding="utf-8") as f:
        json.dump(need(os.path.join(skill, "scripts")), f, ensure_ascii=False)
    for n in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json"):
        shutil.copy(os.path.join(pyodide, n), os.path.join(out, "pyodide"))
    with zipfile.ZipFile(os.path.join(pyodide, "python_stdlib.zip")) as z, open(os.path.join(out, "pyodide", "library.json"), "w", encoding="utf-8") as f:
        json.dump({n: z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".py") and not OFF.search(n)}, f, ensure_ascii=False)
