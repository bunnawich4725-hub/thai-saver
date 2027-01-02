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
import copy, gc, os, re, shlex, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import joins, lookup
from build import Paper, from_text
from figures import few, fmt, log, norm, quiet, tokens
from files import MADE, files_here, find, listing, unnamed
from items import asked as asked_for, how_many
from lookup import ask_many, ask_one, ask_text, kit, titled
from paper import WHOLE as WHOLE_PAPER, answer as ask_paper, table_of
from table import Parts, Raw, Table, joined, load, size_of, text_of
import copies
import kept
import guard
import slots
import units
from reader import read_text, records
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
    if cmd == "sum" and t.only_order(expr):
        raise ValueError(t.only_order(expr))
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
        out = units.totals(t, expr, r)
        return out + guard.prices(t, "", out, names, fmt) + more
    cut = v[min(n, len(v)) - 1]
    hit = [x for x in r if (x[1] <= cut if low else x[1] >= cut)]
    return [f"{expr}, {'lowest' if low else 'highest'} of {len(names)}:"] + [f"{x}: {fmt(y)}{of.get(x, '')}" for of in [units.of_row(t, expr, [x for x, _ in r])] for x, y in hit] + more + t.notes([x for x, _ in hit])


def hinted(words):
    """The request, and what stands after a lone //: words the AI thinks the document may use. They only help to find the place, and are no part of the question."""
    for i, w in enumerate(words):
        m = re.search(r"(?:^|\s)//(?:\s|$)", w)
        if m:
            return [x for x in words[:i] + [w[:m.start()].strip()] if x], " ".join([w[m.end():]] + words[i + 1:]).strip()[:200]
    return words, ""


def in_raw(data, q, given):
    """The tables that go as they stand and hold a name from the slots that no readable table has: their rows, in place of a line that the name is not in the file. None when there is none."""
    words = [w.split("=")[-1].strip() for k, some in given.items() if k not in ("ขอ", "แยก") for v in some for w in re.split(r"[,;/]", v)]
    holds = lambda cells, w: any(norm(c) == norm(w) or len(norm(w)) > 2 and norm(w) in norm(c) for c in cells)
    read = [c for _, d in data if isinstance(d, Table) for c in (*d.fields, *d.rows, *(v for f in d.raw for v in d.raw[f].values()))]
    words = [w for w in words if norm(w) and not holds(read, w)]
    raw = [(n, d) for n, d in data if isinstance(d, Raw) and any(holds([c for _, l in d for c in l.split("|")], w) for w in words)]
    if not raw:
        return None
    q = " ".join([q] + [w for w in words if w not in q])
    out = ask_many(raw, q) if len(raw) > 1 else titled(raw[0][0], ask_one(raw[0][1], q), len(data) > 1)
    return [f"CHECK: the words after // were not used to work anything out: {', '.join(words)} stands in a table whose headings could not be read. Answer from its rows below"] + out


def linked_files(paths, q, given):
    """The answer from files that hold different things of the same codes, such as sales and a price list; None when one of them answers alone or they can't be linked."""
    data = [(n, d) for n, p in zip(joins.names(paths), paths) for name, d in load(p) if isinstance(d, Table)]
    if len(data) != len(paths):
        return None
    for _, d in data:
        try:
            if not slots.of_table(copy.deepcopy(d), q, given)[0].startswith("NO DATA"):
                return None
        except (ValueError, SyntaxError):
            pass
    out = slots.over_two(data, q, given)[0]
    return out if out and not out[0].startswith("NOT CALCULATED") else None


def together(paths, words, hint, given, add):
    """One question over several files, see joins.py; None when they are not several tables."""
    found = joins.joined(paths)
    if not found:
        return None
    first, table, why, tell = found
    if table is None or why and not add:
        linked = linked_files(paths, " ".join(words), given) if table is None and given else None
        if linked:
            return [first] + linked
        out = [first, f"NOT ADDED UP over the files: {'; '.join(why)}. Tell the user this, and give no total over the files." + (" When the user says that the files are right as they are, ask again with --add-up" if table else "")] + tell
        if len(paths) > joins.SHOWN:
            return out + [f"Each file by itself is not shown, there are more than {joins.SHOWN}. Ask again with the names of the files"]
        for p in paths:
            try:
                out += ["", *(run([p, *words] + ["//", hint] * bool(hint), given, False) or [])]
            except ValueError as e:
                out.append(f"FILE {os.path.relpath(p)}: {e}")
        return out
    q = " ".join(words)
    if not q.strip() and not given:
        raise ValueError("the files are known, but there is no question. Ask the user what they want to know")
    out = slots.answers([("", table)], q, given) if given else ask_one(table, q)
    figure = re.compile(r": count [\d,]+, total ")
    if len(paths) <= joins.SHOWN and any(map(figure.search, out)):  # a total never stands without its parts
        alone = []
        for n, p in zip(joins.names(paths), paths):
            try:
                alone += [f"{n}: {l}" for l in run([p, *words], given, False) or [] if figure.search(l)]
            except ValueError:
                pass  # writing beside the tables: told already
        out += ["Each file by itself:"] * bool(alone) + alone
    out += [f"WARNING: added up because the user said so, although {'; '.join(why)}"] * bool(why) + tell + [w for w in table.warn if w not in out]
    if hint:
        out.append(f"CHECK: the words after // were not used: {quiet(hint)[:200]}. If they are part of the question, ask again without //")
    log(cmd="files", q=q, sent_tokens=lambda: tokens("\n".join(out)), file_tokens=lambda: size_of([("", table)]))
    return [first] + out


def run(words, given=None, several=True):
    """given: what the calling AI wrote into slots, see slots.py."""
    said = slots.cut(words) if given is None else None
    if said:  # only a table is worked out by them; for a document they stay the hint words they were
        out = run(*said, several)
        if out:
            return out
    big = bool(words) and words[0].lower() == "big"
    sheet, cheap = flag(words, "--sheet"), "--haiku" in words
    words, hint = hinted([w for w in words if w != "--haiku"])
    add, words = "--add-up" in words, [w for w in words if w != "--add-up"]
    group = joins.which(words) if several and not big and not sheet else None
    if group:
        out = together(*group, hint, given, add)
        if out:
            return out
    path, words, how = find(words[1:] if big else words)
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
            if not big:  # a job over the whole file leaves no sheet out
                copies.once(d, " ".join([*words, *(v for some in (given or {}).values() for v in some)]))
    paper = data[0][1] if isinstance(data[0][1], Paper) else None
    if paper:
        first += f", {paper.count} pages" if paper.count > 0 else ""
        if cmd in ("get", "top", "where", "sum"):  # figures: from the tables of the document
            data = [(f"{i + 1} [{paper.place(p)}] {p.title}".strip(), t) for i, (p, t) in enumerate((p, table_of(paper, p, kit())) for p in paper.parts if p.rows) if t]
            if not data:
                raise ValueError(f"{paper.name} has no table to calculate with")
    rest = words[1:] if cmd != "ask" else words
    q, warn = " ".join(rest), [w for _, d in data if isinstance(d, Table) for w in d.warn] + (paper.warn if paper else []) + [w for _, d in data if isinstance(d, Parts) for w in d.warn]
    text, many = all(isinstance(d, list) and not isinstance(d, Raw) for _, d in data), len(data) > 1
    if cmd == "ask":
        q = unnamed(q, path)
    if cmd == "ask" and not q.strip() and not given:
        raise ValueError(f"the file is {os.path.basename(path)}, but there is no question. Ask the user what they want to know")
    if big:
        from job import job
        return [first] + job(path, data, q, cheap, ask_big=False)
    if given:
        out = slots.answers(data, q, given)
        if out[0].startswith("NOT CALCULATED"):
            out = in_raw(data, q, given) or out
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
        count = how_many(q, whole) if not paper else []
        every = every and not count
        if every and size > (800 if change else lookup.WHOLE):  # needs every part: a cheaper model reads it, not this chat
            try:
                from job import job
                return [first] + job(path, data, q, cheap)
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                why = str(e)
        parts = [p for _, d in data for p in d]
        if size <= (lookup.WHOLE if every else 0 if paper else 1500):
            out = (["Say in the answer which page or heading it comes from."] if paper and not change and not re.search("สรุป|summar", q.lower()) else [lookup.AS_WRITTEN] if not paper and not change else []) + [quiet(whole)]
        elif paper:
            out, hint = ask_paper(paper, q, kit(), hint=hint), ""
            if every and why and not any("whole document is below" in l for l in out[:2]):
                out.insert(0, f"INCOMPLETE: the request needs the whole file ({size:,} tokens), but the other model could not read it ({why[:200]}). Below are only some of its {len(paper.parts)} passages. "
                              "Begin the answer by telling the user that it covers only part of the file, and why")
        else:
            found, note = asked_for(q, whole)
            out = ["The items of the file that the question names:"] + [note] * bool(note) + [quiet(whole[a:z].strip()) for _, a, z in found] if found else None
            if not out and path.lower().endswith(".txt") and not records(whole):  # the way of Word: it finds more, and tells when it is not sure
                out, hint = ask_paper(from_text(os.path.basename(path), read_text(path)), q, kit(), hint=hint), ""
                count = []  # told among those lines already
            out = out or ask_text(parts, q)
            out[1:1] = count
            if every:
                out.insert(0, f"INCOMPLETE: the request needs the whole file ({size:,} tokens), but the other model could not read it ({why[:200]}). Below are only {len(out) - 1} of {len(parts)} parts. "
                              "Begin the answer by telling the user that it covers only part of the file, and why. To read it all here, at that cost, run this command with: FILE table")
    else:
        out = ask_many(data, q) if many else ask_one(data[0][1], q)
    out += [w for w in warn if w not in out]
    if hint and not paper:
        out.append(f"CHECK: the words after // were not used: {quiet(hint)[:200]}. If they are part of the question, ask again without //")
    log(cmd=cmd, q=q, sent_tokens=lambda: tokens("\n".join(out)), file_tokens=lambda: size_of(data))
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


def typed():
    """The request when it comes as one text: from ts.ps1 in a variable, else from stdin."""
    asked = os.environ.pop("THAI_SAVER_ASKED", None)
    return split_words((sys.stdin.read() if asked is None else asked).lstrip("\ufeff").strip().replace("$ARGUMENTS", ""))


def answer(words, several=True):
    """What to show for these words, as text. A failure is told in it too: nothing is raised. several: may one question go over several files?"""
    if " ".join(words).strip().lower() in FORGET:
        gone, size, stuck = kept.forget()
        return f"HELP: show this to the user as it is.\n" + (f"ลบไฟล์ที่จำไว้แล้ว {gone} ไฟล์ ({size / 1e6:.1f} MB)" if gone else "ไม่มีไฟล์ที่จำไว้") + (f" ลบไม่ได้ {stuck} ไฟล์ ให้ลบเองที่ {kept.folder()}" if stuck else "")
    try:
        return "\n".join(run(words, several=several)) if words else HELP + "\nไฟล์ในโฟลเดอร์นี้: " + listing([p for p in files_here() if not re.search(MADE, os.path.basename(p))])
    except PermissionError as e:
        return f"NO DATA: this computer does not let the file be read or written ({e.filename}). Tell the user to close it in Excel, check that it is not locked, and try again; on a Mac also allow Files and Folders for the terminal in System Settings, Privacy & Security"
    except (ValueError, OSError, SyntaxError, subprocess.SubprocessError) as e:
        return f"NO DATA: {e}"
    except Exception as e:  # never silent: with nothing printed, nobody would know why
        return f"NO DATA: the skill failed on this file or request ({type(e).__name__}: {str(e)[:200]}). Tell the user"


def with_orders(text):
    """The result, and below it what Claude Code has to know of these lines and of no others. SKILL.md is sent again with every question, so what is seldom needed stands here (told in SKILL.md until 2.1)."""
    starts, here = {l.split(":")[0] for l in text.split("\n")}, os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
    begins = lambda w: any(l.startswith(w) for l in starts)
    more = ["Give the answer, or say in one line what the file holds, with the file name. Do not open, check or redo the saved file."] if begins("JOB DONE") else []
    if begins("ROW JOB"):
        more.append(f'For a job on every row (label, sort, translate, extract) run: sh "{here}/ts.sh" rows FILE "TASK IN ENGLISH" --labels a,b,c. Then conclude from the counts and samples it prints and name the saved file. No --labels for free answers. '
                    "Two labels per row (topic and feeling): pass every pair as one label, --labels ส่ง-ดี,ส่ง-แย่,ราคา-ดี,ราคา-แย่. Above 500 rows run --dry first and tell the user the estimate.")
    if "NOT YET APPLIED TO THE NUMBER: " in text:
        more.append("NOT YET APPLIED: work that change into the number.")
    return "\n".join([text] + more)


if __name__ == "__main__":
    for f in (sys.stdin, sys.stdout, sys.stderr):  # Thai also on a screen set to another encoding
        f.reconfigure(encoding="utf-8", errors="replace")
    gc.set_threshold(5_000_000)  # one question and out: looking for garbage among the cells of a large file took a fifth of the time
    words = sys.argv[1:]
    if words[:1] == ["rows"]:
        from rows import main
        sys.exit(main(words[1:]))
    print(with_orders(answer(words or typed())))  # and exit 0: a failing command would stop the whole skill from loading
