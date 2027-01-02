"""Every test of this repository with one command, a few at a time, each with its time and what it said last:

    python3 tests/all.py                all of them
    python3 tests/all.py slots papers   only those with one of these words in their name
    python3 tests/all.py --part 1/4     a quarter of them, for a machine that stops long commands
    python3 tests/all.py --list         their names

It needs Python 3.8 or newer; openpyxl (python3 -m pip install openpyxl) only to make the Excel files of the test called check. No key, no AI and no network."""
import os, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); SKILL = os.path.join(ROOT, "thai-saver")
TESTS = [  # name, file and its arguments
    ("layers: imports and word lists", "layers.py"), ("slots", "slots.py"), ("slots with the question", "slots_question.py"), *((f"slots at random {i}", f"slots_random.py {{skill}} 200 {i}") for i in (1, 2, 3)),
    *((f"totals {i + 1}", "totals.py {skill} " + " ".join(os.path.join(HERE, f"questions_{x}.py") for x in some.split())) for i, some in enumerate(("dev new new2 new3", "new4 real talk", "units lasting marks query average", "exam exam2 exam3", "counted counted2 value said"))),
    *((f"grid of tables and questions {i}", f"grid.py {{skill}} {x}") for i, x in ((1, "--all"), (2, "--more --all"))), ("labels", "labels.py"), ("another AI", "wrap.py"), ("other agent programs", "agent.py"), ("answers checked", "proof.py"), ("shown sums and joined quotes", "checked.py"), ("rows with short names", "short_names.py"), ("conditions said in everyday words", "unused.py"), ("small tables", "small.py"), ("headings and days", "headings.py"), ("units that differ", "units.py"), ("several files", "many.py"), ("the same file written another way", "changed.py"), ("files of other programs", "formats.py"), ("counted twice", "again.py"), ("copied sheets, currencies, a minus behind", "silent.py"), ("places, the median, two tables", "gaps.py"), ("row, column and who calculates", "cells.py"), ("item numbers", "items.py"), ("answers turned around", "turned.py"), ("figures at their place", "placed.py"), ("sheet and row", "origin.py"), ("hidden orders", "hidden_orders.py"), ("refs", "refs.py"), ("refs held aside", "refs.py {skill} --aside"),
    ("numbered", "numbered.py"), ("long documents", "long.py"), ("jobs", "jobs.py"), ("whole texts translated", "book.py"), ("what goes wrong in a translated book", "slips.py"), ("the page reads PDF with the same files", "page_reader.py"), ("the web page: figures", "web.py"), ("the web page: what people type", "wish.py"), ("the web page: a name that two have", "names.py"), ("the web page: Word and PDF", "web_paper.py"), ("the web page: two columns, two groupings, several figures, two tables", "web_more.py"), ("files kept", "kept.py"), ("papers: Word and PDF", "papers.py"), ("same: old answers to the letter", "same.py --base {skill}"), ("block of SKILL.md", "block.py {skill} sh")]
if os.path.exists(os.path.join(HERE, "translated.py")):
    TESTS.append(("translations", "translated.py"))


def run(test, env):
    name, line = test
    words = line.split() if "{skill}" in line or "--base" in line else line.split() + ["{skill}"]
    start = time.time()
    p = subprocess.run([sys.executable, os.path.join(HERE, words[0]), *(SKILL if w == "{skill}" else w for w in words[1:])], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.decode("utf-8", "replace").strip().split("\n")
    print(f"{'ok  ' if not p.returncode else 'FAIL'} {time.time() - start:5.0f} s  {name}: {out[-1][:110]}", flush=True)
    if p.returncode:
        print("\n".join("       " + x[:200] for x in out[-12:]), flush=True)
    return not p.returncode


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    tests = list(TESTS)
    if os.name != "nt":
        fx = os.path.join(tempfile.mkdtemp(), "fx")
        try:
            import openpyxl  # noqa: F401
            subprocess.run([sys.executable, os.path.join(HERE, "mk.py"), fx], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
            tests.insert(0, ("check: tables, Excel, commands, tokens", f"check.py {{skill}} {fx} sh"))
        except ImportError:
            print("not run: check.py, which needs openpyxl (python3 -m pip install openpyxl)")
    if "--part" in args:
        i, n = map(int, args.pop(args.index("--part") + 1).split("/")); args.remove("--part"); tests = tests[i - 1::n]
    if "--list" in args:
        return print("\n".join(n for n, _ in tests))
    tests = [t for t in tests if not args or any(a in t[0] for a in args)]
    start = time.time()
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 2) - 1)) as pool:
        good = list(pool.map(lambda t: run(t, env), tests))
    print(f"{sum(good)} of {len(good)} passed in {time.time() - start:.0f} s")
    sys.exit(not all(good) or not good)


if __name__ == "__main__":
    main(sys.argv[1:])
