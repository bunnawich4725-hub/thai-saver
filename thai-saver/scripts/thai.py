"""Which rows a Thai question means: the names it says, those it leaves out, and the words no row has."""
import functools, re, unicodedata

DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")


@functools.lru_cache(400_000)  # the same names are compared many times
def norm(s):
    return re.sub(r"[^\w\u0E00-\u0E7F]+", "", unicodedata.normalize("NFC", s).lower().replace("ํา", "ำ")).translate(DIGITS)


# words of a question that never say which rows are meant
ASKING = sorted("""
สินค้า รายการ ราคา ราคาขาย ราคาทุน ทั้งหมด ทั้งสิ้น ทั้งร้าน ทั้งไฟล์ ทุกรายการ ทุกตัว ทุกอย่าง ทุก รวม รวมกัน ยอด ยอดรวม ยอดขาย ผลรวม มูลค่า สต็อก สต๊อก สต๊อค สต็อค สตอก สตอค คงเหลือ เหลือ เท่าไร เท่าไหร่ เท่าไหร เท่าใด เท่ากับ เท่า
กี่ กี่บาท กี่ชิ้น กี่ตัว กี่อัน กี่ชุด กี่รายการ กี่อย่าง ไหน ใด อะไร บ้าง ตัว ชิ้น อัน ชุด อย่าง บาท เงิน เป็นเงิน จำนวน จำนวนเงิน กำไร ขั้นต้น ต้นทุน ทุน ขาย ขายดี ขายได้ ขายออก ขายส่ง ขายปลีก ซื้อ เดือน เดือนนี้ ต่อเดือน ต่อชิ้น ต่อ ต่อหน่วย หน่วย ปี วัน วันนี้
สุด ที่สุด มาก มากสุด มากที่สุด น้อย น้อยสุด น้อยที่สุด สูง สูงสุด ต่ำ ต่ำสุด แพง แพงสุด ถูก ถูกสุด เยอะ เยอะสุด อันดับ อันดับแรก แรก เรียง เรียงลำดับ ลำดับ จากมากไปน้อย จากน้อยไปมาก เฉลี่ย ค่าเฉลี่ย โดยเฉลี่ย นับ คำนวณ คำนวน คิด คิดเป็น คิดตาม ตาม ราคาตาม คูณ ลบ บวก หาร ด้วย
ของ จาก ใน ที่ ซึ่ง ว่า มี อยู่ เป็น คือ และ กับ หรือ แล้ว แล้วก็ ก็ ให้ ไป มา ได้ จะ ควร ต้อง ต้องการ อยากรู้ อยากทราบ อยาก รู้ ทราบ ขอ ขอดู ดู บอก ช่วย ช่วยบอก ช่วยรวม ช่วยหา ช่วยคิด หา สรุป หน่อย ด้วย ที ครับ คับ ค่ะ คะ นะ นะคะ นะครับ จ้า เอา เฉพาะ เท่านั้น แค่ เพียง แบบ ตอนนี้ ปัจจุบัน ล่าสุด นี้ นั้น ไว้ กัน
ร้าน เรา ร้านเรา ผม ฉัน ไฟล์ ตาราง ข้อมูล แยก แบ่ง แยกตาม แต่ละ ราย กลุ่ม หมวด หมวดหมู่ ประเภท ชนิด รุ่น ยี่ห้อ แบรนด์ สี ขนาด เจ้า เจ้าไหน สาขา ผู้ขาย คน ฝั่ง ถ้า หาก
ใกล้หมด ของหมด หมด หมดแล้ว หมดสต็อก เติมของ เติม สั่ง สั่งซื้อ สั่งเพิ่ม จุดสั่งซื้อ จุดสั่ง จุด ถึง กว่า มากกว่า น้อยกว่า สูงกว่า ต่ำกว่า ไม่เกิน ไม่ถึง ไม่ต่ำกว่า ไม่น้อยกว่า ไม่มาก เกิน ตั้งแต่ ขึ้นไป ลงมา ระหว่าง หรือเท่ากับ เท่ากัน ต่างกัน ต่างจาก เทียบ เทียบกับ ศูนย์
โหล คู่ ลัง กล่อง แพ็ค แพค ห่อ ถุง ขวด กระป๋อง ร้อย พัน หมื่น แสน ล้าน เปอร์เซ็นต์ กิโล กก ลิตร มล กรัม เมตร เล่ม แผ่น ใบ เส้น ม้วน ก้อน
ผ่าน ทำ ทำได้ ขายไป ออกไป ไปแล้ว เข้า ออก รับ จ่าย โอน ใช้ ใช้ไป ยัง อีก กำลัง น่าจะ คาดว่า พอ ครบ ก่อน หลัง ช่วง ภายใน ผ่านทาง ทาง ช่องทาง ผ่านมา ที่ผ่านมา เปิด ปิด วาง เก็บ พร้อม
ภาพรวม แต่ ไม่ค่อย ดี เพิ่ม ส่ง ห่วง น่าห่วง ไหม มั้ย หรือเปล่า รึเปล่า ตรวจ เช็ค เช็ก แสดง ลิสต์ พวก เหล่านี้ ทีเดียว ประมาณ โดย ถึง เพราะ ทำไม ยังไง อย่างไร เมื่อ ตอน แต่ละตัว ละ เอง จริง
the of in is are what which how many much total sum average count number price stock value cost profit all each every per by from and or with for a an to me show give please top highest lowest most least more less than under over below above between low high baht thb qty quantity x items item products product table sheet file
""".split(), key=len, reverse=True)
WORD = re.compile("|".join(map(re.escape, dict.fromkeys(map(norm, ASKING)))))
NOT = re.compile("ไม่ใช่|ที่ไม่ได้มาจาก|ยกเว้น|ไม่รวม(?:ถึง)?|ไม่นับ(?:รวม)?|ไม่เอา|นอกจาก|เว้นแต่|excluding|exclude|except|without|otherthan|notfrom|not")
# "not" before any other word is a condition nobody has worked out yet: ยังไม่เสร็จ, ไม่มีราคา
UNDONE = re.compile("(?:ที่|ซึ่ง|ยัง)ไม่(?!เกิน|ถึง|ต่ำกว่า|น้อยกว่า|มากกว่า|สูงกว่า|ใช่|รวม|นับ|เอา)[^\\d]{2,12}")
ALSO = re.compile("และ|กับ|หรือ|รวมถึง|รวมทั้ง|and|or|[,/+&]")
OF = re.compile("(?:เฉพาะ|ของ|จาก|ยี่ห้อ|แบรนด์|รุ่น|สี|สาขา|หมวด|ประเภท|ชนิด|กลุ่ม|เจ้า|ผู้ขาย|ที่เป็น|เป็น|of|from|only|for)$")


# words of ASKING that names begin with too: มาสด้า, ดีเซล, ทีวี, ไปรษณีย์; and, only after ของ and the like, ร้านกาแฟ, วันจันทร์
HEAD = re.compile("(?:มา|ไป|ดี|ที|สี|ใบ|คู่|พอ|หา|ลัง|ถุง|ทุน|เส้น|บาท|อัน|ตัว|พัน|แสน|ล้าน|ร้อย|เมตร|กล่อง)$")
AFTER = re.compile("(?:ร้าน|วัน|ปี|เดือน|ราย|ทำ|ทาง|นับ|เอา|คน|ซื้อ|เข้า|ออก|เก็บ|เปิด|ปิด|ส่ง|รับ|จ่าย|ใช้|หลัง|ก่อน|หมวด|ขวด|กระป๋อง|แผ่น|ม้วน|ก้อน|ห่อ|แพ็ค|เล่ม|กรัม|ลิตร)$")


SORT = re.compile("(?:ยี่ห้อ|แบรนด์|รุ่น|สี|สาขา|หมวด|ประเภท|ชนิด|กลุ่ม|brand)$")


class Term:
    """One name or value the question says: its text, its rows, where it stands, and what it belongs to (a field, or "" for the name)."""
    def __init__(self, text, rows, at, field, place):
        self.text, self.rows, self.at, self.field, self.place, self.out = text, rows, at, field, place, False


class Scope:
    """rows: those meant, or None for all; said: the words that say so; stop: why the rows can't be told; odd: words left over."""
    def __init__(self, rows=None, said="", stop="", odd=(), left_out=False, each=()):
        self.each = each  # the rows of every word
        self.rows, self.said, self.stop, self.odd, self.left_out = rows, said, stop, list(odd), left_out


def squeeze(q):
    """The question without spaces and marks, and the places where a word can't run on: at a space or a mark, but not inside a name."""
    k, cuts = "", {0}
    for w in re.split(r"([^\w\u0E00-\u0E7F]+)", unicodedata.normalize("NFC", q)):
        k += norm(w)
        cuts.add(len(k))
    return k, cuts


def places(word, k):
    """Every place of a word in the question; '5' is not in '50', nor 'pro' in 'product'."""
    a = r"(?<!\d)" if word[0].isdigit() else r"(?<![a-z])" if re.match("[a-z]", word) else ""
    if word not in k:
        return []
    b = r"(?!\d)" if word[-1].isdigit() else r"(?![a-z])" if re.search("[a-z]$", word) else ""
    return [m.span() for m in re.finditer(a + re.escape(word) + b, k)]


def scope(q, names, values, fields=(), about=()):
    """names: {row: its name}; values: {field: {row: text}}; fields: headings; about: words of the file, sheet and title. Neither says which rows are meant."""
    k, cuts = squeeze(q)
    every, found = set(names), {}
    bare = lambda f: re.sub(r"\s*\(.*?\)", "", f).strip()
    spots = lambda some: [s for w in {norm(x) for x in some if len(norm(x)) > 1} for s in places(w, k)]
    fixed, aside = spots(fields), spots(about)
    inside = lambda s, others: any(a <= s[0] and s[1] <= b for a, b in others)
    asking = [m.span() for m in WORD.finditer(k)]

    def add(word, row, field, place):
        found.setdefault((word, field), [set(), set()])
        found[word, field][0].add(row)
        found[word, field][1].add(place)
    hit = {}  # is this word in the question?
    says = lambda w: hit.setdefault(w, bool(places(w, k)))
    begins, split = {}, {}
    for n, name in names.items():
        if name not in split:
            split[name] = [w for w in map(norm, re.split(r"[^\w\u0E00-\u0E7F.]+", name)) if w]
        words = split[name]
        if not words:
            continue
        j = next((j for j in range(len(words), 0, -1) if says("".join(words[:j]))), 0)
        if j:
            add("".join(words[:j]), n, "", 0)
        else:  # the beginning of a long first word: ไส้กรอง for ไส้กรองน้ำมัน
            w = words[0]
            if w not in begins:
                begins[w] = next((w[:i] for i in range(len(w) - 1, 2, -1) if w[:i] in k), "").rstrip("เแโใไ")
            if len(begins[w]) > 2:
                add(begins[w], n, "", 0)
        for i, w in enumerate(words):
            if len(w) > 2 and says(w):
                add(w, n, "", i)
            if w.isdigit() and i + 1 < len(words) and says(w + words[i + 1]):  # a size: 5 กก.
                add(w + words[i + 1], n, "", i)
    for f, cells in values.items():
        short, after, low = re.escape(bare(f).lower()), {}, q.lower()
        for n, v in cells.items():
            if v not in after:
                w = norm(v)
                after[v] = w if w and w in k and (len(w) > 2 and says(w) or re.search(rf"{short}\s*{re.escape(v.strip().lower())}(?=\s|$)", low)) else ""
            if after[v]:
                add(after[v], n, f, 0)

    def terms():
        out = []
        for (w, f), (rows, place) in found.items():
            for s in places(w, k) or [m.span() for m in re.finditer(re.escape(w), k)]:
                out.append(Term(w, rows, s, f, place))
        keep = lambda t: not inside(t.at, fixed) and (not inside(t.at, asking) or t.field and (SORT.search(k[:t.at[0]]) or k[:t.at[0]].endswith(norm(bare(t.field))))) and not any(
            o.at != t.at and o.at[0] <= t.at[0] and t.at[1] <= o.at[1] for o in out)
        same, one = {}, []
        for t in filter(keep, out):  # a word that stands in a name and in a field as well
            if t.at in same:
                same[t.at].rows = same[t.at].rows | t.rows
            else:
                same[t.at] = t
                one.append(t)
        return sorted(one, key=lambda t: t.at)
    got = terms()

    def rest():
        """What is left when every known word is gone: [(text, start, end)]"""
        free = [True] * len(k)
        for a, b in fixed + aside + [t.at for t in got] + [m.span() for m in NOT.finditer(k)]:
            free[a:b] = [False] * (b - a)
        out, i = [], 0
        while i < len(k):
            if not free[i]:
                i += 1
                continue
            j = i + 1
            while j < len(k) and free[j] and j not in cuts:
                j += 1
            at = i
            for m in [*re.finditer(rf"\d+(?:บ|k|%)?|{WORD.pattern}", k[i:j]), None]:
                end = i + m.start() if m else j
                if end > at:
                    out.append((k[at:end], at, end))
                at = i + m.end() if m else j
            i = j
        return out
    flat = {}
    plain = lambda x: flat[x] if x in flat else flat.setdefault(x, norm(x))
    headings = [norm(f) for f in fields]
    for w, a, b in rest():  # part of a longer word: วีออส for a name written ผ้าเบรกวีออส
        if len(w) > 2 and not any(w in h for h in headings):  # not ห้อง of the heading ประเภทห้อง
            for n, name in names.items():
                if w in plain(name):
                    add(w, n, "", -1)
            for f, cells in values.items():
                if not any(t.field == f and (t.at[0] == b or t.at[1] == a) for t in got):  # beside a whole value it adds nothing
                    for n, v in cells.items():
                        if w in plain(v):
                            add(w, n, f, 0)
    got = terms()
    left = [(w, a, b) for w, a, b in rest() if re.search(r"[^\W\d_]", w)]
    joined = {}  # a name that begins with a common word, put back together: มา + สด้า, at the start of a word or after ของ
    for w, a, b in left:
        for m in filter(None, [] if a in cuts or len(w) < 2 else [HEAD.search(k[:a]), AFTER.search(k[:a])]):
            if (m.re is HEAD and (m.start() in cuts or re.search("(?:มี|ดู|เช็ค|เช็ก|นับ|รวม|ยอด)$", k[:m.start()])) or OF.search(k[:m.start()])) and not any(t.at[0] < a and m.start() < t.at[1] for t in got):
                joined[a] = m[0] + w
    left = [(joined.get(a, w), a, b) for w, a, b in left]
    beside = lambda a, b: any(t.at[1] == a and not t.at[1] in cuts for t in got)
    kinds = [norm(bare(f)) for f in values]
    headed = lambda a: any(k[:a].endswith(h) for h in kinds if h) or SORT.search(k[:a])  # อาคารซี, สวนชุมพร
    lost = [w for w, a, b in left if len(w) > 1 and not any(w in h for h in headings) and (headed(a) or len(w) > 2 and OF.search(k[:a]) or a in joined or beside(a, b) or re.search("[a-z]{3}", w))]
    odd = [w for w, a, b in left if len(w) > 2 and w not in lost and not any(w in h for h in headings)]
    lost += [m[0] for m in re.finditer(r"(?:รุ่น|รหัส|เบอร์|สาขา|หมวด|กลุ่ม|โซน)(?=(\d))\d+|(?<!\d)(?=(\d))\d+(?:กก|กิโล|กรัม|มล|ลิตร|นิ้ว|ซม|เมตร|วัตต์|แอมป์|kg|ml|mm|cm)", k) if not any(t.at[0] <= max(m.start(1), m.start(2)) < t.at[1] for t in got) and not inside(m.span(), fixed + aside)]

    for h in filter(None, kinds):  # ชั้น 9 when there is no such floor
        lost += [m[0] for m in re.finditer(re.escape(h) + r"(\d+)", k) if not any(t.at[0] <= m.start(1) < t.at[1] for t in got) and m[0] not in lost]

    for m in NOT.finditer(k):
        if inside(m.span(), [t.at for t in got] + fixed):
            continue
        after, end = [t for t in got if t.at[0] >= m.end()], m.end()
        chain = []
        for t in after:
            gap = k[end:t.at[0]]
            if not chain and re.fullmatch("(?:ของ|จาก|สินค้า|ที่|เป็น|รุ่น|ยี่ห้อ|สี|สาขา|หมวด|ผู้ขาย|พวก|กลุ่ม|ตัว|รายการ|from|the)*", gap) or chain and (gap == "" or ALSO.search(gap)):
                chain.append(t)
                end = t.at[1]
            else:
                break
        if not chain:
            return Scope(stop=f"the question leaves something out ({m[0]} ...), but no name or value in the file matches what follows", odd=odd)
        far = [t for t in after if t not in chain]
        if far and not NOT.search(k[end:far[0].at[0]]):
            return Scope(stop=f"it is not clear whether '{far[0].text}' is also left out or is what to keep", odd=odd)
        for t in chain:
            t.out = True
    undone = next((m for m in UNDONE.finditer(k) if not inside(m.span(), [t.at for t in got]) and not NOT.match(k, m.start())), None)
    if undone and not any(t.at[0] <= undone.start() < t.at[1] for t in got):
        return Scope(stop=f"the condition '{undone[0]}' has not been worked out", odd=odd)
    if lost:
        return Scope(stop=f"no name or value in the file matches '{', '.join(lost)}'", odd=odd)

    def pick(some):
        """Rows of several terms. Words of one sort (two kinds, two makers) are added together; words of different sorts narrow each other."""
        sorts = []
        for t in some:
            for s in sorts:
                linked = lambda o: bool(ALSO.search(k[min(o.at[1], t.at[1]):max(o.at[0], t.at[0])]))
                if all(o.field == t.field and (o.text == t.text or not o.rows & t.rows and (t.field or o.place & t.place or linked(o))) for o in s):
                    s.append(t)
                    break
            else:
                sorts.append([t])
        order = [next(i for i, s in enumerate(sorts) if t in s) for t in some]
        runs = [x for i, x in enumerate(order) if not i or order[i - 1] != x]
        if len(runs) > len(set(runs)):
            return None
        return set.intersection(*[set.union(*[t.rows for t in s]) for s in sorts]) if sorts else set(every)
    keep, drop = pick([t for t in got if not t.out]), pick([t for t in got if t.out])
    if keep is None or drop is None:
        return Scope(stop="the names in the question can be paired in more than one way: ask for them one at a time", odd=odd)
    some = [t for t in got if t.out]
    rows = keep - drop if some else keep
    said = ", ".join(dict.fromkeys(t.text for t in got if not t.out and t.rows != every))
    if some:
        said = (said + " " if said else "") + "without " + ", ".join(dict.fromkeys(t.text for t in some))
    if got and not rows:
        return Scope(stop=f"no row fits all of: {said}", odd=odd)
    return Scope(rows if rows != every else None, said, odd=odd, left_out=bool(some), each=[t.rows for t in got if not t.out])
