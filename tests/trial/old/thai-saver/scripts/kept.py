# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Remembers what was read from a Word or PDF file that took long, so that the next question does not read it again.

One small file per document in the user's own cache folder, never next to the document and never sent anywhere. Its name is made
from the bytes of the document and from the code that read it: a document that changed, or a newer thai saver, is read anew.
Written as json, which can only hold data; pickle could run code. Anything wrong with it means that the document is read as if there were no memory.

THAI_SAVER_CACHE=0 switches it off; THAI_SAVER_CACHE=FOLDER keeps it somewhere else. ask.py forget deletes all of it.
"""
import gzip, hashlib, json, os, sys, tempfile, time

from build import Paper, Part

HERE = os.path.dirname(os.path.abspath(__file__))
READERS = ("build.py", "figures.py", "words.py", "thai.py", "pdf.py", "word.py", "office.py", "kept.py")  # when one of these changes, what it read before is worth nothing
SLOW, DAYS, ROOM = 1.0, 14, 100_000_000  # seconds a file must take to be worth keeping; days without use; bytes for all of them
END = ".thai-saver.gz"


def folder():
    """Where it is kept, or nothing when it is switched off."""
    own = os.environ.get("THAI_SAVER_CACHE", "").strip()
    if own.lower() in ("0", "off", "no"):
        return ""
    if own:
        return os.path.abspath(own)
    home = os.path.expanduser("~")
    base = os.environ.get("LOCALAPPDATA") if os.name == "nt" else os.path.join(home, "Library", "Caches") if sys.platform == "darwin" else os.environ.get("XDG_CACHE_HOME") or os.path.join(home, ".cache")
    return os.path.join(base, "thai-saver") if base and os.path.isabs(base) else ""


def name_of(path):
    h = hashlib.sha256()
    for f in [os.path.join(HERE, x) for x in READERS] + [path]:
        with open(f, "rb") as r:
            for block in iter(lambda: r.read(1 << 20), b""):
                h.update(block)
        h.update(b"\0")
    return h.hexdigest()[:40] + END


def pack(paper):
    return {"name": paper.name, "outline": paper.outline, "warn": paper.warn, "count": paper.count, "printed": paper.printed,
            "parts": [[p.heads, p.text, p.rows, p.first, p.last, p.clause, p.title, list(p.over.items()), p.on] for p in paper.parts]}


def unpack(d, name):
    parts = []
    for heads, text, rows, first, last, clause, title, over, on in d["parts"]:
        p = Part(heads, text, rows, first, last, clause, title)
        p.over, p.on = dict(map(tuple, over)), on
        parts.append(p)
    return Paper(name, parts, [tuple(x) for x in d["outline"]], d["warn"], d["count"], d["printed"])


def read(path, reader):
    """The document as reader(path) gives it, from memory when this very file was read before."""
    where = folder()
    if not where:
        return reader(path)
    try:
        kept = os.path.join(where, name_of(path))
        with gzip.open(kept, "rt", encoding="utf-8") as f:
            paper = unpack(json.load(f), os.path.basename(path))
        try:
            os.utime(kept)
        except OSError:
            pass
        return paper
    except Exception:  # none yet, damaged, or not allowed: read the document itself, which tells its own errors
        pass
    start = time.time()
    paper = reader(path)
    if time.time() - start >= SLOW:
        try:
            keep(where, path, paper)
        except Exception:  # a full disk or a folder that may not be written: the answer does not need it
            pass
    return paper


def keep(where, path, paper):
    os.makedirs(where, mode=0o700, exist_ok=True)
    number, temporary = tempfile.mkstemp(dir=where, prefix="thai-saver-", suffix=".tmp")  # only this user can read it; moved in place when whole, so two questions at once can't mix
    try:
        with os.fdopen(number, "wb") as f, gzip.open(f, "wt", encoding="utf-8", compresslevel=5) as g:
            json.dump(pack(paper), g, ensure_ascii=False, separators=(",", ":"))
        os.replace(temporary, os.path.join(where, name_of(path)))
    except BaseException:
        os.unlink(temporary)
        raise
    tidy(where)


def ours(where):
    """[(last use, bytes, path)] of the files made here, and of no others."""
    out = []
    for n in os.listdir(where) if where and os.path.isdir(where) else []:
        p = os.path.join(where, n)
        if n.endswith(END) and len(n) == 40 + len(END) or n.endswith(".tmp") and n.startswith("thai-saver-"):
            try:
                s = os.stat(p)
                out.append((s.st_mtime, s.st_size, p))
            except OSError:
                pass
    return sorted(out, reverse=True)


def tidy(where):
    total = 0
    for used, size, p in ours(where):
        total += size
        if total > ROOM or time.time() - used > DAYS * 86400:
            try:
                os.unlink(p)
            except OSError:
                pass


def forget():
    """Deletes all of it: (how many files, bytes, how many could not be deleted)."""
    gone = size = stuck = 0
    for _, n, p in ours(folder()):
        try:
            os.unlink(p)
            gone, size = gone + 1, size + n
        except OSError:
            stuck += 1
    return gone, size, stuck
