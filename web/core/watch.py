"""Looks over the shoulder of thai saver 2.0 while it answers: which rows went into a figure and which did not.

2.0 stays as it is. Its functions are wrapped for the time of one call and put back after it, so the lines it gives are the lines it always gave."""
import contextlib
from types import SimpleNamespace as Event

import lookup, reader, table, units
from figures import norm


class Watch:
    def __init__(self, pick=None):
        self.pick, self.tables, self.sums, self.groups, self.shown, self.facts, self.wanted, self.asked, self.unsure = pick, [], [], [], [], [], [], [], []

    def of(self, t):
        return next((x for x in self.tables if x.t is t), None)

    @contextlib.contextmanager
    def on(self):
        old = []

        def put(where, name, make):
            f = getattr(where, name)
            old.append((where, name, f))
            setattr(where, name, make(f))

        def join(f):  # sheets made into one table: every row keeps its sheet and its number
            def g(sheets):
                sheets = list(sheets)
                key = lambda s: tuple(map(norm, s.head)) if len(s.head) > 1 and s.rows and not s.across else (s.name, s.unread)
                for s in sheets:
                    s.src = [(s.name, n) for n in s.at]
                out = f(sheets)
                for s in out:
                    if not hasattr(s, "src"):
                        s.src = [x for o in sheets if key(o) == key(next(z for z in sheets if z.name == s.parts[0])) for x in o.src]
                return out
            return g

        def grid(f):
            def g(s):
                src = list(getattr(s, "src", None) or [(s.name, n) for n in s.at])
                every, head = list(s.rows), list(s.head)
                t = f(s)
                if isinstance(t, table.Table):
                    at = {id(r): x for r, x in zip(every, src)} if len(src) == len(every) else {}
                    kept = {id(r) for r in s.rows}
                    place = [at.get(id(r)) for r in s.rows]
                    self.tables.append(Event(t=t, name=s.name, head=head, names=list(t.rows), rows=every, src=src if at else [], lines=dict(zip(t.rows, s.rows)),
                                             place=dict(zip(t.rows, place)) if len(place) == len(t.rows) and all(place) else {}, totals=[at[id(r)] for r in every if id(r) in at and id(r) not in kept]))
                return t
            return g

        def totals(f):
            def g(t, x, v, *a, **k):
                out = f(t, x, v, *a, **k)
                by = units.kinds(t, x, [n for n, _ in v])
                self.sums.append(Event(t=t, x=x, v=list(v), lines=list(out), by=by, twice=bool(units.twice(t, x)), pool=None))
                return out
            return g

        def grouped(f):
            def g(t, by, exprs, names, *a, **k):
                out = f(t, by, exprs, names, *a, **k)
                self.groups.append(Event(t=t, by=by, x=list(exprs), names=list(names), lines=list(out), kinds=t.kinds(by, names)))
                return out
            return g

        def show(f):
            def g(t, names=None):
                self.shown.append(Event(t=t, names=list(names or t.rows)))
                return f(t, names)
            return g

        def facts(f):
            def g(t, q, pool, cannot):
                out = f(t, q, pool, cannot)
                self.facts.append(Event(t=t, pool=list(out[3]), lines=list(out[0])))
                return out
            return g

        def wanted(f):
            def g(t, q):
                out = f(t, q)
                self.wanted.append(Event(t=t, fields=list(out[0])))
                return out
            return g

        def answer_table(f):
            def g(t, q):
                s = t.scope(q)
                self.asked.append(Event(t=t, q=q, rows=list(t.rows), said=s.said, chosen=None if s.rows is None else set(s.rows), stop=s.stop, odd=list(s.odd), exact=t.match(q)[0]))
                return f(t, q)
            return g

        def kept_rows(f):
            def g(t, q, keep, lines, stop, used):
                if keep is not None and not stop:  # a row with no date or number there may belong too
                    self.unsure += [Event(t=t, row=n, field=c) for c in used for n in t.rows if (c not in t.num[n] if c in t.calc else not t.dated(c, n))]
                    self.conditions = list(lines)
                return f(t, q, keep, lines, stop, used)
            return g

        def ask_table(f):
            def g(t, q):
                if self.pick and not getattr(t, "picked", False):
                    t.picked = True
                    by, values = self.pick
                    keep = {n for n in t.rows if (t.raw.get(by, {}).get(n) if by else t.base.get(n, n)) in values}
                    if keep and len(keep) < len(t.rows):
                        t.cut(keep)
                        t.asked = None, None
                return f(t, q)
            return g
        self.conditions = []
        put(reader, "join", join), put(table, "grid", grid), put(units, "totals", totals), put(table.Table, "grouped", grouped), put(table.Table, "table", show)
        for name, make in dict(facts=facts, wanted=wanted, answer_table=answer_table, kept_rows=kept_rows, ask_table=ask_table).items():
            put(lookup, name, make)
        try:
            yield self
        finally:
            for where, name, f in reversed(old):
                setattr(where, name, f)
