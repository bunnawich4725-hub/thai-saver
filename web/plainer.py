# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What an AI left out when it put a question into plainer words. Only the phone can see this, for only the phone has the file."""
from heard import headings

MOST = 2000  # different values of a column that are looked through


def lost(tables, typed, plain):
    """A line in Thai for each value of the file that stands in the question as typed and not in the plainer one. A value inside a longer one that was kept is no loss."""
    typed, plain, out = typed.lower(), plain.lower(), {}
    for t in tables:
        for f in headings(t):
            if f in t.calc:
                continue
            kinds = [v for v in t.kinds(f, t.rows) if len(v.strip()) > 1]
            for v in kinds if len(kinds) <= MOST else []:
                k = " ".join(v.lower().split())
                if k in typed and k not in plain:
                    out.setdefault(k, f"AI ไม่ได้ใช้คำว่า '{v}' ที่คุณพิมพ์ ซึ่งมีในคอลัมน์ {f}")
    return [x for k, x in out.items() if not any(k != o and k in o for o in out)]
