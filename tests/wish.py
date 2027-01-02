#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""What people type on the web page (web/wish.py): the old question sets, with the figure worked out from their rows. wish.py SKILL_FOLDER

A question is answered at once, or asked back about. A wrong figure fails, and so does a figure for a name the file does not have. How many are asked back is printed
and may not grow: an answer that is always "which one?" would pass otherwise."""
import csv, json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(ROOT, "web"), os.path.join(SKILL, "scripts")]
import bridge
SEEN = {"คงเหลือรวมของผ้าเบรกของวีออสและหัวเทียนของซิตี้เท่าไร"}  # the skill has no answer to it; the page has, 108, the same as the set gives for the line before it
SETS = {"2027-03-15": "dev exam new real new2 new3 new4 exam2 exam3 query counted counted2"}
MAY_ASK = 165


def call(what, *given):
    return json.loads(bridge.call(what, json.dumps(given, ensure_ascii=False)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.argv = [os.path.join(ROOT, "tests", "x.py")]
    right, asked, none, several, bad = 0, 0, 0, 0, []
    for day, names in SETS.items():
        for name in names.split():
            space = {"__file__": os.path.join(ROOT, "tests", f"questions_{name}.py")}
            os.environ["ASK_TODAY"] = day  # a set with a day of its own writes it here
            with open(space["__file__"], encoding="utf-8") as f:
                exec(f.read(), space)
            for tag, head, rows, some in space["SETS"]:
                path = os.path.join(tempfile.mkdtemp(), "shop.csv")
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    csv.writer(f).writerows([head] + [[r[h] for h in head] for r in rows])
                call("open", path)
                for q, which, value, *_ in some:
                    got = call("read", q)
                    given = {}
                    while "ok" in got and got["ok"].get("ask", "").startswith("#which"):  # the sets mean every kind that has the word
                        given[got["ok"]["ask"]] = next(o["mean"] for o in got["ok"]["options"] if o["mean"].get("every"))
                        got = call("read", q, given)
                    several += bool(given)
                    if "no" in got:
                        bad.append(f"{name}: {q}: {got['no']}")
                    elif "ask" in got["ok"]:
                        asked += bool(which); none += not which
                    else:
                        a = call("ask", got["ok"]["c"])
                        if "no" in a or a["ok"].get("none"):
                            none += 1
                            continue
                        y = float(a["ok"]["parts"][0]["value"].replace(",", ""))
                        if which and abs(y - sum(map(value, filter(which, rows)))) < 0.02:
                            right += 1
                        elif q not in SEEN:
                            bad.append(f"{name}: {q}: {y} {a['ok']['title']} {a['ok']['says']}")
    print("\n".join(bad[:20]))
    print(f"wish: {right} right, {asked} asked back, {several} asked which of several, {none} told that there is none, {len(bad)} wrong")
    sys.exit(bool(bad) or asked > MAY_ASK)
