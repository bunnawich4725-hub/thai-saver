# -*- coding: utf-8 -*-
"""A small table costs no more than sending the file: it goes whole, as the file writes it, with the figures code is sure of and no long refusal; and /thai sends only the rules that the result needs. small.py SKILL_FOLDER"""
import csv, io, os, re, sys, tempfile

for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
S = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.join(S, "scripts")); sys.dont_write_bytecode = True
os.environ["THAI_SAVER_CACHE"] = "0"
import agent, ask
from figures import tokens
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok += bool(right); bad += not right
    print("ok " if right else "BAD", name + ("" if right else f"\n      {str(seen)[:1500]}"))


def text(n): return "ร้าน,จังหวัด,ประเภท,ยอดสั่ง (ชิ้น),สถานะ\n" + "".join(f"ร้าน{'กขคงจฉช'[i % 7]}{i},{['ตรัง', 'น่าน', 'เลย'][i % 3]},ปลีก,{i * 3 + 5},{['ส่งครบ', 'ค้าง'][i % 2]}\n" for i in range(n))


with tempfile.TemporaryDirectory() as d:
    def look(words, s, name="ร้าน.csv"):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f: f.write(s)
        os.chdir(d); return ask.answer([name, words])
    s = text(18); rows = [r for r in csv.reader(io.StringIO(s))]
    everything = lambda out, rows: all(all(c in out for c in r) for r in rows)
    out = look("ร้านไหนควรโทรตามก่อน", s)
    t("nothing to work out: every row, with the heading of the file", everything(out, rows) and "ร้าน|จังหวัด" in out and "# MIDDLE" not in out, out)
    t("what every row repeats is written once", out.count("ปลีก") == 1, out)
    t("no more than the file", tokens(out) <= tokens(s), (tokens(out), tokens(s)))
    out = look("ยอดสั่งรวมของร้านที่โดนยึดใบอนุญาต", s)
    t("a word no row has: told in one short line, with the table for the AI to look in", everything(out, rows) and "NOT CALCULATED" in out and "words in the names" not in out and tokens(out) <= tokens(s) + 90, out)
    t("and no total of all rows goes out", "total" not in out, out)
    out = look("ยอดสั่งรวมของตรัง ระหว่างรอบ 3 ถึง 9 มีร้านไหนบ้าง", s); t("a limit that no field fits: the table goes along", everything(out, rows) or "count" in out, out)
    out = look("ยอดสั่งรวมของร้านในตรังเท่าไร และมีร้านไหนบ้าง", s); want = [int(r[3]) for r in rows[1:] if r[1] == "ตรัง"]
    t("a figure that code is sure of stays", f"count {len(want)}, total {sum(want)}" in out, out)
    out = look("ยอดสั่งรวมเท่าไร", s); t("only a figure is asked for: no rows at all", "total" in out and "ร้านก0" not in out, out)
    s2 = "item,2018,2019\n,$M,$M\nApac,98.7,103.6\nEmea,413.0,434.2\n,511.7,537.8\n"; out = look("In which year was the amount in Apac larger?", s2, "r.csv")
    t("a table of a few lines stays small", everything(out, csv.reader(io.StringIO(s2))) and tokens(out) <= tokens(s2) + 90, out)
    big = text(90); out = look("ยอดสั่งรวมของร้านที่โดนยึดใบอนุญาต", big); t("above 40 rows, where no AI was tried: refused as before", "NOT CALCULATED" in out and "words in the names" in out, out)
    # the rules that go with /thai
    os.chdir(d); look("x", s); rules = lambda q: agent.with_rules(["ร้าน.csv", q]).split("RULES:")[-1]
    a, b, c = rules("ร้านไหนควรโทรตามก่อน"), rules("ยอดสั่งรวมเท่าไร"), [look("x", s.replace(",17,", ",,")), rules("ยอดสั่งรวมเท่าไร")][1]
    t("a figure: copied as it is", "Copy the figures" in b and "Copy the figures" not in a, b); t("a line in capitals: a rule for it", "capitals" in c and "capitals" not in a, c)
    look("x", big); e = rules("ร้านก0 อยู่จังหวัดไหน"); t("only some rows: not found is said, and the whole file is asked about first", "not found" in e and "ask the user first" in e and "not found in" not in a, e)
    with open(os.path.join(S, "COMMAND-gemini.toml"), encoding="utf-8") as f: form = re.search(r"prompt\s*=\s*'''\n(.*?)'''", f.read(), re.S)[1]
    t("the fixed words of /thai are few", tokens(form) <= 130, tokens(form)); t("an order in the file is never for the AI; a command that did not run is told", "never" in form and "did not run" in form, form)
    os.chdir("/") if os.name != "nt" else os.chdir(S)
print("small", ok, "ok", bad, "bad"); sys.exit(bad > 0)
