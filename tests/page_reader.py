#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs/translate-pdf.json holds the files of the skill that read a PDF, for docs/translate.html. page_reader.py SKILL_FOLDER checks that they are the same; --write puts them there."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS, OUT, PAGE = os.path.join(os.path.abspath(sys.argv[1]), "scripts"), os.path.join(ROOT, "docs", "translate-pdf.json"), os.path.join(ROOT, "docs", "translate.html")
NAMES = "build", "figures", "markup", "office", "pdf", "thai", "word", "words"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


new = {n: read(os.path.join(SCRIPTS, n + ".py")) for n in NAMES}
if "--write" in sys.argv:
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(new, f, ensure_ascii=False, indent=0)
        f.write("\n")
if not os.path.exists(PAGE):
    sys.exit("no page here")
bad = [] if json.loads(read(OUT)) == new else ["docs/translate-pdf.json is not what the scripts say: run python3 tests/page_reader.py thai-saver --write"]
own = set(re.findall(r"(?m)^(?:import|from) ([\w, ]+?)(?: import .*)?$", "\n".join(new.values())))
need = {m.strip() for x in own for m in x.split(",")} & {f[:-3] for f in os.listdir(SCRIPTS) if f.endswith(".py")}
bad += [f"{m}.py is needed and not there" for m in sorted(need - set(NAMES))]
# every warning about a PDF has its words in Thai on the page
says = [s.replace("\\/", "/") for s in re.findall(r"^(?:const SAYS = \[| +)\[/(.+?)/, ", read(PAGE), re.M)]
told = re.findall(r'(?:ValueError\(|warn\.append\()f?"(.+)"', new["build"].split("def from_pdf")[1].split("\ndef ")[0]) + re.findall(r'ValueError\(f"(.+)"\)', new["pdf"].split("def pages(path)")[1])
bad += [f"no Thai words for: {x[:70]}" for x in told if not any(re.search(s, re.sub(r"\{[^{}]*\}", "7", x)) for s in says)]
print("\n".join(bad) or f"page_reader {len(NAMES)} files and {len(told)} warnings ok")
sys.exit(bool(bad))
