#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Puts the web page together. pack.py SKILL_FOLDER PYODIDE_FOLDER OUT: index.html, the scripts as scripts.json, and Pyodide (npm pyodide@0.29.5) with its library as text, so that the page asks no other host for anything."""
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
    skill, pyodide, out = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(os.path.join(out, "pyodide"), exist_ok=True)
    shutil.copy(os.path.join(HERE, "index.html"), out)
    with open(os.path.join(out, "scripts.json"), "w", encoding="utf-8") as f:
        json.dump(need(os.path.join(skill, "scripts")), f, ensure_ascii=False)
    for n in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json"):
        shutil.copy(os.path.join(pyodide, n), os.path.join(out, "pyodide"))
    with zipfile.ZipFile(os.path.join(pyodide, "python_stdlib.zip")) as z, open(os.path.join(out, "pyodide", "library.json"), "w", encoding="utf-8") as f:
        json.dump({n: z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".py") and not OFF.search(n)}, f, ensure_ascii=False)
