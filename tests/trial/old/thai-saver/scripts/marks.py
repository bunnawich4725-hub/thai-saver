# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What the question says a mark in a cell means: "ขีดคือหมด", "(ช่องที่เขียน - คือไม่มีของ)"."""
import re

DASH = {"-", "–", "—"}
M = "[\ue000-\ue0ff]"  # stands for one mark while the question is read
NOTHING = r"(?:(?:ของ|สินค้า)?(?:ที่)?หมด(?:สต็?๊?[อ็]?[กค])?(?:แล้ว)?|ไม่มี(?:ของ|สินค้า)(?:เหลือ|แล้ว)?|ไม่เหลือ(?:ของ)?(?:แล้ว)?|ศูนย์|sold ?out|out of stock|none left|zero|0(?![\d.,]))(?!\s*(?:หรือ|อายุ|ไม่|แต่))"
SEEN = (r"""["“'‘](?P<q>[^\s"”'’]{1,6})["”'’]|(?P<na>(?<![A-Za-z])n/a(?![A-Za-z])|(?<![A-Za-z0-9])[x*?](?![A-Za-z0-9]))|(?<![^\s("'“‘:,\u0E00-\u0E7F])(?P<d>[-–—])(?![^\s)"'”’=,\u0E00-\u0E7F])"""
        r"|(?:เครื่องหมาย\s*)?(?P<k>ขีด(?!จำกัด|เส้น|เขียน|สุด|ฆ่า)(?:กลาง)?(?:เอาไว้|ไว้)?|เครื่องหมายลบ|\b(?:a )?(?:dash|hyphen)(?:es)?\b)"
        rf"|(?P<b>ว่าง(?=\s*(?:คือ|แปลว่า|หมายถึง|ถือว่า|=)\s*{NOTHING})|เว้นว่าง(?:เอาไว้|ไว้)?|ว่าง(?:เอาไว้|ไว้)|\bblanks?(?: cells?)?\b|(?<=ช่อง)ว่าง(?:เปล่า)?|(?<=ช่องที่)ว่าง(?:เปล่า)?|ไม่(?:ได้)?กรอก(?:อะไร)?)"
        r"|(?P<z>(?<![\d.,=<>])0(?=\s*(?:คือ|หมายถึง|หมายความว่า|แปลว่า)))")
MEANS = r"(?:ไม่ใช่|ก็(?=หมด|ไม่มีของ)|(?:means?|is|are|stands? for)\b|(?:ให้\s*|จะ\s*|ก็\s*)?(?:คือ|หมายถึง|หมายความว่า|แปลว่า|แสดงว่า|คิดเป็น|เท่ากับ|=|นับเป็น|นับว่า|ถือเป็น|ถือว่าเป็น|ถือว่า|เป็น|แทน))\s*(?:ว่า\s*)?"
GLUE = r"(?:(?:หมายเหตุ\s*:?|พวก|ในไฟล์|ช่อง|ที่|ไหน|เขียน|ว่า|เป็น|โดย|ถ้า|เวลา|เพราะ|ร้าน|เรา|ใช้|จะ|ใส่|ให้|นับ|รวม|ด้วย|ไม่ต้อง|ไม่เอา|อย่าลืม|อย่า|ห้าม|ถือ|ข้าม|คงเหลือ|ตัว|เครื่องหมาย|ส่วน|ซึ่ง|และ|แต่|มี)\s*)*"
TAIL = r"(?:\s*(?:ด้วย|นะ|ไปเลย|ไป|เลย|ครับ|ค่ะ|คะ|จ้า))*"


def explained(q):
    """The question without what it says about marks, the marks that mean nothing is left, and the words that were not understood."""
    seen, zero, odd = [], set(), []

    def mark(m):
        seen.append((m[0], "-" if m["d"] or m["k"] or m["q"] in DASH else "" if m["b"] else m["q"] or m["na"] or "0", bool(m["q"] or m["na"]) and m["q"] not in DASH))
        return chr(0xE000 + len(seen) - 1)
    of = lambda c: seen[ord(c) - 0xE000]
    back = lambda s: re.sub(M, lambda m: of(m[0])[0], s)
    if len(q) > 4000:
        return q, zero, odd
    s = re.sub(SEEN, mark, q, flags=re.I)

    def forward(m):
        text, cell, named = of(m["m"])
        if cell == "0" and m["n"]:
            return m[0]  # nothing new
        if m["n"] and not re.search("ไม่|อย่า(?!ลืม)|ห้าม", m[0][:m.start("n") - m.start()]):
            zero.add(cell)
        elif named:
            return m[0]  # a name in quotes, not a mark
        else:
            odd.append(back(m[0]).strip(" ("))
        return " "

    def reverse(m):
        zero.add(of(m["m"])[1])
        return " "
    s = re.sub(rf"(?P<g>{GLUE})(?P<m>{M})(?P<gap>[^\ue000-\ue0ff,()\n]{{0,20}}?)(?:{MEANS})(?:(?P<n>{NOTHING}){TAIL}|[^\s,()]*(?:\s+ไม่ใช่(?:ของ)?หมด)?)", forward, s)
    s = re.sub(rf"(?:เวลา|ถ้า|เพราะ)?(?:ของ|สินค้า)?(?:ที่)?(?:หมด|ไม่มีของ|ไม่มีสินค้า)(?:แล้ว)?(?:ร้าน|เรา|จะ|ก็|ผม|ให้|\s)*(?:เขียน|ใส่|ใช้|ลง|=|แทนด้วย)\s*(?:เป็น|ว่า|ด้วย|ช่อง|\s)*(?P<m>{M}){TAIL}", reverse, s)

    def bare(m):  # "leave out the cells with a dash": told apart from a dash between two words
        if not re.search("ช่อง|เขียน|เป็น|ใส่", m[1]) or of(m[2])[2]:
            return m[0]
        if of(m[2])[1] not in zero:
            odd.append(back(m[0]).strip(" ("))
        return " "
    s = re.sub(rf"(?:พนักงาน|ร้าน|เรา)?(?:จะ)?(?:เขียน|ใส่|ใช้|ลง)\s*(?P<m>{M})\s*(?:เวลา|ถ้า|เมื่อ|ตอน)(?:ที่)?{NOTHING}{TAIL}", reverse, s)
    s = re.sub(rf"({GLUE})({M})(?:ไม่[^\s,()]*)?{TAIL}", bare, s)
    return (" ".join(re.sub(r"\(\s*\)", " ", back(s)).split()), zero, odd) if zero or odd else (q, zero, odd)
