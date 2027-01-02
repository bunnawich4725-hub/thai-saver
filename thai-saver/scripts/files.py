# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Which file the user means: by its name, by a part of it, or by what is in it."""
import difflib, os, re
from figures import norm
from reader import FILES
from table import Table, load


OTHER = (".doc", ".rtf", ".odt", ".ppt", ".numbers")  # known, but not readable here


def files_here(top="."):
    """Data files under this folder, without what this skill or Office wrote."""
    found, home = [], os.path.realpath(top) == os.path.realpath(os.path.expanduser("~"))
    for d, sub, names in os.walk(top):
        deep = d[len(top):].count(os.sep)
        sub[:] = [] if home or deep >= 3 else sorted(s for s in sub if not s.startswith(".") and s not in ("node_modules", "__pycache__", "scripts", "evals", "venv"))
        found += [os.path.join(d, n) for n in sorted(names) if n.lower().endswith(FILES) and not n.startswith(("~$", ".", "thai-token-log", "thai-saver-log"))
                  and n.lower() not in ("readme.md", "claude.md", "agents.md", "skill.md", "requirements.txt", "package.json", "package-lock.json", "tsconfig.json")]
        if len(found) > 300:
            break
    return found


MADE = r"-(?:สรุป|แปล|quick|work)(?:-?\d+)?\.(?:md|epub|docx|srt|vtt)$|^result(?:-\d+)?\.csv$"  # results of this skill


def by_content(files, q):
    """The one file with a row whose name is in the question."""
    k, hits = norm(q), []
    for p in files[:15]:
        try:
            if os.path.getsize(p) > 4_000_000:
                continue
            names = [norm(n) for _, d in load(p) if isinstance(d, Table) for n in d.rows if norm(n) in k and d.alone(q).at(norm(n))]
        except (ValueError, OSError, KeyError, IndexError):
            continue
        best = max((len(n) for n in names if len(n) > 3 and n in k), default=0)
        if best:
            hits.append((best, p))
    hits.sort(reverse=True)
    return hits[0][1] if hits and (len(hits) == 1 or hits[0][0] > hits[1][0]) else None


def find(words):
    """The data file meant by the words. Returns the path, the other words, and how it was chosen if that is not plain."""
    for i in range(len(words)):
        for j in range(len(words), i, -1):
            p = os.path.expanduser(" ".join(words[i:j]).strip("\"'“”,").lstrip("@"))
            if p.lower().endswith(FILES) and os.path.isfile(p):
                return p, words[:i] + words[j:], ""
    text, found = " ".join(words), files_here()
    base = lambda p: norm(os.path.basename(p))
    stem = lambda p: norm(os.path.splitext(os.path.basename(p))[0])
    drop = lambda p: [w for w in words if norm(os.path.basename(w)) != base(p)]
    typed = [w.strip("\"'“”,").lstrip("@") for w in words if re.search(r"\.[A-Za-z]{2,7}[\"'”,]*$", w) and w.strip("\"'“”,").lower().endswith(FILES + OTHER)]
    if typed:  # a file name was given: never answer from a different one
        same = [p for p in found if base(p) == norm(os.path.basename(typed[0])) or base(p) in norm(text) and base(p).endswith(norm(os.path.basename(typed[0])))]
        if len(same) == 1:
            return same[0], [w for w in drop(same[0]) if w not in typed], ""
        if typed[0].lower().endswith(OTHER):
            raise ValueError(f"cannot read {os.path.splitext(typed[0])[1]} files. Readable: {' '.join(FILES)}. An old .doc or .ppt: save it as .docx, .pptx or .pdf first")
        if not same and not os.path.dirname(typed[0]):
            for d in ("Downloads", "Desktop", "Documents"):
                p = os.path.join(os.path.expanduser("~"), d, typed[0])
                if os.path.isfile(p):
                    return p, [w for w in words if w.strip("\"'“”,").lstrip("@") != typed[0]], f"from the {d} folder"
        near = same or [p for p in found if difflib.SequenceMatcher(None, base(p), norm(os.path.basename(typed[0]))).ratio() > 0.6]
        raise ValueError(f"no single file '{typed[0]}' here. " + ("Ask the user which one is meant: " if near else "Files here: " if found else "") + listing(near or found))
    if not found:
        raise ValueError("no data file here. Start Claude Code in the folder that holds the file, or give the full path")
    named = [p for p in found if len(stem(p)) > 1 and stem(p) in norm(text)]
    named = [p for p in named if not any(stem(p) != stem(o) and stem(p) in stem(o) for o in named)]
    if len(named) == 1:
        return named[0], drop(named[0]), "from its name"
    pool = named or [p for p in found if not re.search(MADE, os.path.basename(p))] or found
    if len(pool) == 1:
        return pool[0], words, "the only data file here"
    first = norm(words[0]) if words else ""
    part = [p for p in pool if len(first) > 2 and first in stem(p)]
    if len(part) == 1:
        return part[0], words, f"name contains '{words[0]}'"
    p = by_content(part or pool, text)
    if p:
        return p, words, "the only file with that item"
    raise ValueError("several data files here and the request does not say which. Ask the user to pick one: " + listing(part or pool))


def last(path):
    """The name of a file without its folders, with the slashes of any system."""
    return re.split(r"[\\/]", path)[-1]


def folders_off(words, path):
    """The words with the folders of this file left out, however often it is named: folders often hold the user's own name, and an AI needs only the file's."""
    name, typed, out = last(path), lambda some: os.path.expanduser(" ".join(some).strip("\"'“”,").lstrip("@")), list(words)
    for i in range(len(out)):  # as find() reads it: a path with spaces may come as several words
        j = next((j for j in range(len(out), i, -1) if typed(out[i:j]) == path), None)
        if j:
            out[i:j] = [name]
            break
    full = {path, os.path.abspath(path), path.replace(os.path.expanduser("~"), "~", 1)} - {name}
    for x in sorted(full, key=len, reverse=True):
        out = [w.replace(x, name) for w in out]
    return [re.sub(rf"(?<![A-Za-z0-9_-])(?:(?:[A-Za-z]:|[A-Za-z0-9_.~-]+)?[\\/](?:[^\s\"'“”()]*[\\/])?){re.escape(name)}(?![A-Za-z0-9])", lambda m: name, w, flags=re.I) for w in out]


def unnamed(q, path):
    """The question without the name of its own file, however often it is said: Claude writes "a.csv ดูไฟล์ a.csv ...". Other files stay in."""
    q = q.replace(os.path.abspath(path), " ").replace(path, " ") if os.path.dirname(path) else q
    return re.sub(rf"(?<![A-Za-z0-9_-])(?:(?:[A-Za-z]:|[A-Za-z0-9_.~-]+)?[\\/](?:[^\s\"'“”()]*[\\/])?)?{re.escape(os.path.basename(path))}(?![A-Za-z0-9])", " ", q, flags=re.I)


def listing(files):
    return "; ".join(os.path.relpath(p) for p in files[:20]) + (f"; and {len(files) - 20} more" if len(files) > 20 else "") if files else "there are no data files here"
