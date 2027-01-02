"""Does the code keep its order? layers.py SKILL_FOLDER

An import may only go down the layers below, never up and never in a circle; a list of words that two files share stands in words.py and nowhere else.
A new file has to be put in a layer here and in ARCHITECTURE.md, which is the moment to ask where it belongs."""
import ast, os, re, sys, tokenize

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.join(sys.argv[1], "scripts")
LAYERS = [("words and numbers", "words figures sums"),
          ("reading files", "heads thai office reader pdf word marks markup build kept"),
          ("the words of a question", "dates spell query refs items"),
          ("calculating", "worth again units table"),
          ("what a question wants", "files joins said slots heard guard lookup paper"),
          ("checking an answer", "origin proof placed translated turned"),
          ("jobs over a whole file", "book slips shaped typeset paged job rows"),
          ("the way in", "ask wrap agent")]
SERVICES = {"api", "claude"}  # beside the layers: they know nothing of the rest, and only jobs and the way in may call them
CALLERS = {"job", "ask", "wrap", "agent"}
LATE = {("job", "translated"), ("ask", "job"), ("ask", "rows"), ("wrap", "rows")}  # imported inside a function, for start time: most questions need no job
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:900])


files = {f[:-3]: ast.parse(open(os.path.join(S, f), encoding="utf-8").read()) for f in sorted(os.listdir(S)) if f.endswith(".py")}


def nested(path):
    """Lines where an f-string holds its own quotes again within { }: Python before 3.12 cannot read the file, and newer ones say nothing (they cut f-strings into tokens, older ones fail above, at ast.parse)."""
    out, quotes = [], []
    for k in tokenize.generate_tokens(open(path, encoding="utf-8").readline):
        kind, q = tokenize.tok_name[k.type], k.string.lstrip("rRbBuUfF")
        if kind in ("STRING", "FSTRING_START") and any(q.startswith(x) for x in quotes): out.append(k.start[0])
        if kind == "FSTRING_START": quotes.append(q)
        elif kind == "FSTRING_END": quotes.pop()
    return out


for m in files: t(f"{m} can be read by Python before 3.12", not nested(os.path.join(S, m + ".py")), nested(os.path.join(S, m + ".py")))
level = {m: i for i, (_, some) in enumerate(LAYERS) for m in some.split()}
t("every file has a layer", set(files) == set(level) | SERVICES, set(files) ^ (set(level) | SERVICES))
goes = {}
for m, tree in files.items():
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for x in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module]:
                if x in files:
                    goes.setdefault(m, set()).add(x)
                    t(f"{m} imports {x} at the top of the file", n in tree.body or (m, x) in LATE)
for m, some in goes.items():
    for x in some:
        if x in SERVICES: t(f"{m} may call the service {x}", m in CALLERS)
        elif m in SERVICES: t(f"the service {m} knows nothing of {x}", False)
        else: t(f"{m} imports {x}, which is not above it", level[x] <= level[m])


def circle(m, way):
    return way[way.index(m):] + [m] if m in way else next((c for x in sorted(goes.get(m, ())) for c in [circle(x, way + [m])] if c), None)


found = next((c for m in files for c in [circle(m, [])] if c), None)
t("no circle of imports", not found, " > ".join(found or []))

# the same run of Thai words, five or more between bars, written in two files
runs = {}
for m, tree in files.items():
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and "|" in n.value:
            w = re.split(r"\|", n.value)
            for i in range(len(w) - 4):
                g = "|".join(w[i:i + 5])
                if all(re.fullmatch(r"[ก-๙.]+", x) for x in w[i:i + 5]): runs.setdefault(g, set()).add(m)
twice = {g: sorted(ms) for g, ms in runs.items() if len(ms) > 1}
t("no list of words written in two files: put it in words.py", not twice, twice)
print("layers", ok, "ok", bad, "bad"); sys.exit(bad > 0)
