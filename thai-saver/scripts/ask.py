#!/usr/bin/env python3
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""thai saver Demo: picks the few lines of a data file that a question needs, so no model has to read the file.

ask.py FILE "question"            the matching rows, figures or paragraphs
ask.py FILE table                 the whole file, compact (for several questions in one chat)
ask.py FILE get NAME [NAME ...]   rows by name
ask.py FILE top EXPR [--low] [-n 5] [--in TEXT]    highest or lowest
ask.py FILE where "COND" [--in TEXT]               rows where COND is true, with a count
ask.py FILE sum EXPR [--in TEXT]                   count, total, average
ask.py FILE sum EXPR --by FIELD [--in TEXT]        the same for every value of FIELD, such as every supplier
ask.py big FILE "request"         summarise or translate a very long file in pieces (other models)
ask.py rows FILE "TASK" ...       one simple job on every row (other models), see rows.py
With no arguments, the same words are read from stdin. FILE may be left out when it is clear which file is meant.
EXPR and COND use field names: (ราคาขาย - ต้นทุน) * ขายต่อเดือน, คงเหลือ < จุดสั่งซื้อ
--in keeps only rows that contain TEXT, such as a kind of item, a group or a supplier. --sheet NAME reads one Excel sheet. --haiku summarises with the cheapest model.
"""
import os, re, shlex, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lookup
from build import Paper
from figures import few, fmt, log, quiet, tokens
from files import Unclear, MADE, files_here, find, listing, unnamed
from lookup import ask_many, ask_one, ask_text, kit, titled
import paper as paper_file
from paper import WHOLE as WHOLE_PAPER, answer as ask_paper, order as order_paper, table_of
from table import Parts, Table, joined, load, size_of, text_of
import kept
import guard
import clash
import several
import slots
from words import TRANSLATE

ALL = r"สรุป|ไหนบ้าง|ทั้งไฟล์|ทั้งหมด|ทุก(?:ข้อ|ชุด|หัวข้อ|เรื่อง|บท|ส่วน|หน้า)|กี่(?:ข้อ|ครั้ง|คน|เรื่อง)|เรียบเรียง|summar"


# ---------------------------------------------------------------- which file

FORGET = ("forget", "ล้างความจำ", "ลืมไฟล์", "ลืมไฟล์ทั้งหมด")
HELP = """HELP: show this to the user as it is.
thai saver Demo: ถามเรื่องในไฟล์ โดยไม่ต้องให้ Claude อ่านทั้งไฟล์
จัดทำโดย Bunnawich ใช้ฟรี ห้ามใช้ในธุรกิจ เงื่อนไขอยู่ใน NOTICE.md
พิมพ์ /thai-saver ตามด้วยสิ่งที่อยากรู้ เช่น
- /thai-saver ผ้าเบรกวีออสเหลือกี่ชุด
- /thai-saver stock.xlsx ตัวไหนใกล้หมด
- /thai-saver คู่มือ.txt สรุปทั้งไฟล์
- /thai-saver คู่มือ.txt สรุปทั้งไฟล์ --haiku  (ใช้รุ่นที่ถูกที่สุด)
- /thai-saver review.csv แยกหมวดทุกแถว สินค้า ราคา จัดส่ง
- /thai-saver ล้างความจำ  (ลบสำเนา Word และ PDF ที่จำไว้ในเครื่องนี้)
ไม่ต้องพิมพ์ชื่อไฟล์ ถ้าในโฟลเดอร์มีไฟล์เดียวหรือชื่อสินค้าอยู่แค่ในไฟล์เดียว"""


def flag(words, name, default=None):
    if name in words:
        i = words.index(name)
        v = words[i + 1] if i + 1 < len(words) else default
        del words[i:i + 2]
        return v
    return default


def command(t, cmd, rest):
    """get, top, where or sum on one table."""
    if cmd == "get":
        names = []
        for w in rest:
            e, near, _ = t.match(w)
            names += [n for n in ([w] if w in t.rows and not t.base else e or near[:4] or t.within(w)[:8]) if n not in names]
        if not names:
            raise ValueError("no such name. All names: " + ", ".join(list(t.rows)[:200]))
        return t.common + t.table(names)
    rest = list(rest)
    n, only, low, by = int(flag(rest, "-n", 5)), flag(rest, "--in"), "--low" in rest, flag(rest, "--by")
    if by and cmd != "sum":
        raise ValueError('--by goes with sum: sum "EXPR" --by FIELD')
    expr = " ".join(w for w in rest if w != "--low")
    names = t.within(only) if only else list(t.rows)
    if only and not names:
        raise ValueError(f"nothing contains '{only}'")
    if cmd == "where":
        get, used = t.value(expr)
        if not re.search(r"[<>≤≥]|[=!]=", expr):
            raise ValueError(f"'{expr}' compares nothing. Write it like: คงเหลือ < 5")
        hit = [x for x in names if get(x)]
        return [f"{len(hit)} of {len(names)} rows: {expr}"] + t.unsaid(used, names) + [f"{x}: " + ", ".join(f"{f} {t.rows[x].get(f) or t.raw[f].get(x)}" for f in used) for x in hit] + t.notes(hit)
    if by:
        return t.grouped(t.by(by), [expr] if expr else [], names, mean=True)
    r, used = t.ranked(expr, names, low)
    more = t.unsaid(used, names)
    lost = [x for x in names if all(f in t.num[x] for f in used) and x not in dict(r)]
    if lost:
        more.append(f"LEFT OUT: {len(lost)} rows divide by 0: {few(lost)}")
    v = [x[1] for x in r]
    if not v:
        raise ValueError("no numbers there. " + " ".join(more))
    if cmd == "sum":
        out = [f"{expr}: count {len(v)}, total {fmt(sum(v))}, average {fmt(sum(v) / len(v))}"]
        return out + guard.prices(t, "", out, names, fmt) + more
    cut = v[min(n, len(v)) - 1]
    hit = [x for x in r if (x[1] <= cut if low else x[1] >= cut)]
    return [f"{expr}, {'lowest' if low else 'highest'} of {len(names)}:"] + [f"{x}: {fmt(y)}" for x, y in hit] + more + t.notes([x for x, _ in hit])


def hinted(words):
    """The request, and what stands after a lone //: words the AI thinks the document may use. They only help to find the place, and are no part of the question."""
    for i, w in enumerate(words):
        m = re.search(r"(?:^|\s)//(?:\s|$)", w)
        if m:
            return [x for x in words[:i] + [w[:m.start()].strip()] if x], " ".join([w[m.end():]] + words[i + 1:]).strip()[:200]
    return words, ""


NAME_FILES = "The question is asked of several files. In the answer, name the file each point comes from by its name, not by its mark. [E1 · ข้อ 3] is a place in the file marked E1. If a file says nothing of what is asked, do not guess for it"


def run_several(paths, words, how):
    """One question over two to five files: what each says, with the mark of the file in front, and where they disagree."""
    words, hint = hinted(words)
    q = " ".join(words)
    for p in paths:
        q = unnamed(q, p)
    if not q.strip():
        q, hint = hint, ""
    if not q.strip():
        raise ValueError("several files are named, but there is no question. Ask the user what they want to know")
    paths, over = several.closest(paths, q)
    sources, bad = several.read(paths)
    if not sources:
        raise ValueError("none of the files can be read: " + "; ".join(f"{n} ({w})" for n, w in bad))
    out = [f"WARNING: '{n}' can't be read ({w}), so nothing of it is below. Tell the user first" for n, w in bad]
    out += [f"CHECK: only {len(paths)} files are looked at in one question, those closest to it. Not looked at: {', '.join(map(os.path.basename, over[:20]))}. Tell the user"] if over else []
    tables = []
    for s in sources:
        if s.tables:
            try:  # as if it had been asked alone, with the hint
                lines = run([s.path] + words + (["//", hint] if hint else []), alone=True)[1:]
            except ValueError as e:
                lines = [f"NOT CALCULATED: {e}"]
            if any(l.startswith("NOT CALCULATED: no name or value in the file matches") for l in lines) and len(sources) > 1:
                lines = [f"nothing in this table matches the question; its columns: {', '.join(s.tables[0][1].fields[:12])}"]
            tables += [f"[{s.mark}] table of {s.name}"] + lines
    paper, ranked, text, left = several.Several(sources), [], [], paper_file.LEFT
    if paper.parts:
        size = tokens("\n".join(b for _, b in paper))
        if (WHOLE_PAPER.search(q.lower()) or re.search(TRANSLATE, q.lower())) and size > lookup.WHOLE:
            raise ValueError(f"these files together are too long to be read whole in one question ({size:,} tokens). Ask for them one at a time, or ask for one thing in them")
        ranked = order_paper(paper, q, hint=hint)[2]
        paper_file.LEFT = left and max(left - tokens("\n".join(tables)) - 200, left // 3)  # the tables need room too
        try:
            text = ask_paper(paper, q, kit(), hint=hint)
        finally:
            paper_file.LEFT = left
        if paper_file.OUTLINE.search(q):  # what stands in each: file by file
            text = [l for s in sources if s.paper for l in [f"[{s.mark}] headings of {s.name}"] + ask_paper(s.paper, q, kit())]
        elif text[0].startswith("NO DATA"):
            text = ["CHECK: none of the documents tells it (" + re.split(r"\. | Its headings", text[0][9:])[0] + "). Tell the user, and name what they are about: " + "; ".join(f"{s.name}: {s.standing.title}" for s in sources if s.paper)]
        else:
            text += several.shown(paper, several.heard(paper, ranked, text, sources))
    differ = [told_apart(a, b, {s.mark: s for s in sources}) for a, b in clash.pairs(several.statements(sources, paper, ranked, q), q)]
    warn = [f"{w}" for s in sources for w in s.warn]
    lead = text[:1] if text and re.match("The parts closest to|The whole document is|Say in the answer which", text[0]) else []  # what a document answer opens with, also here, for the checks of the answer
    out = lead + [NAME_FILES] + out + [l for l in dict.fromkeys(differ) if l] + text[len(lead):] + tables + [w for w in warn if w not in text]
    log(cmd="several", q=q, sent_tokens=tokens("\n".join(out)), file_tokens=sum(size_of([("", d) for _, d in s.tables] + ([("", s.paper)] if s.paper else [])) for s in sources))
    first = f"FILES{f' ({how})' if how else ''}: " + "; ".join(s.line() for s in sources)
    return [first] + out


def told_apart(a, b, by):
    """The line that says how two files disagree, or which of them no longer holds."""
    one, two = by[a.source], by[b.source]
    said = f"[{one.mark}] {one.name} says '{a.told}', [{two.mark}] {two.name} says '{b.told}'"
    old, why = several.outdated(one, two)
    if old:
        new, held = (two, b) if old is one else (one, a)
        gone = a if old is one else b
        return f"OUTDATED: {said}. {old.name} {why}. Answer by {new.name} ('{held.told}'), and add that {old.name} says '{gone.told}' and why it does not hold, with the dates that are known"
    days = "; ".join(f"{s.name} is {s.standing.said()}" for s in (one, two) if s.standing.said())
    return f"DIFFERS: {said}. " + (f"{days}. " if days else "") + "Nothing in them tells which one holds. Give both with their files, say that they disagree, and choose neither for the user"


def run(words, given=None, alone=False):
    """given: what the calling AI wrote into slots, see slots.py."""
    many = several.meant(words) if given is None and not alone else None
    if many:
        return run_several(*many)
    said = slots.cut(words) if given is None else None
    if said:  # only a table is worked out by them; for a document they stay the hint words they were
        out = run(*said, alone=True)
        if out:
            return out
    big = bool(words) and words[0].lower() == "big"
    sheet, cheap = flag(words, "--sheet"), "--haiku" in words
    words, hint = hinted([w for w in words if w != "--haiku"])
    try:
        path, words, how = find(words[1:] if big else words)
    except Unclear as e:  # a few files and a question that names none: all of them are asked, and the answer says which file tells it
        if big or alone or given is not None or sheet or len(e.pool) > several.MOST or not words or words[0].lower() in several.COMMANDS:
            raise
        return run_several(list(e.pool), words + (["//", hint] if hint else []), "no file was named, so all here")
    if not words and hint and not big:  # FILE // question: nothing stands before the //, so what follows is the question
        words, hint = hinted([hint])
    first = f"FILE {os.path.relpath(path) if os.path.splitdrive(os.path.abspath(path))[0] == os.path.splitdrive(os.getcwd())[0] else path}" + (f" ({how})" if how else "")
    cmd = words[0] if words and words[0] in ("table", "get", "top", "where", "sum") else "ask"
    data = load(path, sheet)
    if not data:
        raise ValueError(f"{path} has no readable data")
    if given is not None and not any(isinstance(d, Table) for _, d in data):
        return None
    for _, d in data:
        if isinstance(d, Table):
            d.file = os.path.splitext(os.path.basename(path))[0]
    paper = data[0][1] if isinstance(data[0][1], Paper) else None
    if paper:
        first += f", {paper.count} pages" if paper.count > 0 else ""
        if cmd in ("get", "top", "where", "sum"):  # figures: from the tables of the document
            data = [(f"{i + 1} [{paper.place(p)}] {p.title}".strip(), t) for i, (p, t) in enumerate((p, table_of(paper, p, kit())) for p in paper.parts if p.rows) if t]
            if not data:
                raise ValueError(f"{paper.name} has no table to calculate with")
    rest = words[1:] if cmd != "ask" else words
    q, warn = " ".join(rest), [w for _, d in data if isinstance(d, Table) for w in d.warn] + (paper.warn if paper else []) + [w for _, d in data if isinstance(d, Parts) for w in d.warn]
    text, many = all(isinstance(d, list) for _, d in data), len(data) > 1
    if cmd == "ask":
        q = unnamed(q, path)
    if cmd == "ask" and not q.strip() and not given:
        raise ValueError(f"the file is {os.path.basename(path)}, but there is no question. Ask the user what they want to know")
    if big:
        from job import job
        return [first] + job(path, data, q, cheap, ask_big=False)
    if given:
        out = slots.answers(data, q, given)
    elif cmd == "table":
        out = [l for n, d in data for l in titled(n, d.pack() if isinstance(d, Table) else [quiet(joined(d))], many)]
    elif cmd != "ask":
        out, bad = [], []
        for n, d in data:
            try:
                if isinstance(d, Table):
                    out += titled(n, command(d, cmd, rest), many)
            except (ValueError, SyntaxError) as e:
                bad.append(f"{n}: {e}" if many else str(e))
        if not out:
            raise ValueError("; ".join(bad) or "this file is plain writing, not a table")
        other = [b.split(":")[0] for b in bad if "no field is called" in b]  # another kind of table
        bad = [b[:300] for b in bad if "no field is called" not in b]
        out += [f"sheets without these fields: {', '.join(other)}"] if other else []
        out += [f"NOT CALCULATED for some sheets. Tell the user: {'; '.join(bad)}"] if bad else []
    elif text:
        whole = "\n".join(text_of(d) for _, d in data)
        size, change = tokens(whole), bool(re.search(TRANSLATE, q.lower()))
        every, why = change or bool(WHOLE_PAPER.search(q.lower()) if paper else re.search(ALL, q.lower())), ""
        if every and size > (800 if change else lookup.WHOLE):  # needs every part: a cheaper model reads it, not this chat
            try:
                from job import job
                return [first] + job(path, data, q, cheap)
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                why = str(e)
        parts = [p for _, d in data for p in d]
        if size <= (lookup.WHOLE if every else 0 if paper else 1500):
            out = (["Say in the answer which page or heading it comes from."] if paper and not change and not re.search("สรุป|summar", q.lower()) else []) + [quiet(whole)]
        elif paper:
            out, hint = ask_paper(paper, q, kit(), hint=hint), ""
            if every and why and not any("whole document is below" in l for l in out[:2]):
                out.insert(0, f"INCOMPLETE: the request needs the whole file ({size:,} tokens), but the other model could not read it ({why[:200]}). Below are only some of its {len(paper.parts)} passages. "
                              "Begin the answer by telling the user that it covers only part of the file, and why")
        else:
            out = ask_text(parts, q)
            if every:
                out.insert(0, f"INCOMPLETE: the request needs the whole file ({size:,} tokens), but the other model could not read it ({why[:200]}). Below are only {len(out) - 1} of {len(parts)} parts. "
                              "Begin the answer by telling the user that it covers only part of the file, and why. To read it all here, at that cost, run this command with: FILE table")
    else:
        out = ask_many(data, q) if many else ask_one(data[0][1], q)
    out += [w for w in warn if w not in out]
    if hint and not paper:
        out.append(f"CHECK: the words after // were not used: {quiet(hint)[:200]}. If they are part of the question, ask again without //")
    log(cmd=cmd, q=q, sent_tokens=tokens("\n".join(out)), file_tokens=size_of(data))
    return [first] + out


def split_words(text):
    """Shell-like words. On Windows a backslash is part of a path."""
    s = shlex.shlex(text, posix=True)
    s.whitespace_split, s.commenters = True, ""
    if os.name == "nt":
        s.escape = ""
    try:
        return list(s)
    except ValueError:
        return text.split()


def answer(words):
    """What to show for these words, as text. A failure is told in it too: nothing is raised."""
    if " ".join(words).strip().lower() in FORGET:
        gone, size, stuck = kept.forget()
        return f"HELP: show this to the user as it is.\n" + (f"ลบไฟล์ที่จำไว้แล้ว {gone} ไฟล์ ({size / 1e6:.1f} MB)" if gone else "ไม่มีไฟล์ที่จำไว้") + (f" ลบไม่ได้ {stuck} ไฟล์ ให้ลบเองที่ {kept.folder()}" if stuck else "")
    try:
        return "\n".join(run(words)) if words else HELP + "\nไฟล์ในโฟลเดอร์นี้: " + listing([p for p in files_here() if not re.search(MADE, os.path.basename(p))])
    except PermissionError as e:
        return f"NO DATA: this computer does not let the file be read or written ({e.filename}). Tell the user to close it in Excel, check that it is not locked, and try again; on a Mac also allow Files and Folders for the terminal in System Settings, Privacy & Security"
    except (ValueError, OSError, SyntaxError, subprocess.SubprocessError) as e:
        return f"NO DATA: {e}"
    except Exception as e:  # never silent: with nothing printed, nobody would know why
        return f"NO DATA: the skill failed on this file or request ({type(e).__name__}: {str(e)[:200]}). Tell the user"


if __name__ == "__main__":
    for f in (sys.stdin, sys.stdout, sys.stderr):  # Thai also on a screen set to another encoding
        f.reconfigure(encoding="utf-8", errors="replace")
    words = sys.argv[1:]
    if words[:1] == ["rows"]:
        from rows import main
        sys.exit(main(words[1:]))
    if not words:
        asked = os.environ.pop("THAI_SAVER_ASKED", None)  # from ts.ps1
        words = split_words((sys.stdin.read() if asked is None else asked).lstrip("\ufeff").strip().replace("$ARGUMENTS", ""))
    print(answer(words))  # and exit 0: a failing command would stop the whole skill from loading
