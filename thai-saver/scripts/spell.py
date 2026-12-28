# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A name spelled another way than in the file: a slip of the keyboard, another tone mark, or the other script (วีออส and Vios). Plain rules, no model."""
import difflib, re, unicodedata

MARKS = "็ฺ่้๊๋ํ๎"
SAME = str.maketrans("ศษฎฏณฬญฆฅฃฑฒธฐภใ", "สสดตนลยคคขททททพไ")
NEAR = [set("กขค"), set("ตทดถ"), set("บปพฟผ"), set("สซ"), set("ลร"), set("นล"), set("ะา"), set("ิี"), set("ึื"), set("ุู"), set("จช")]
CONSONANT = "กขฃคฅฆงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬอฮ"


def key(s):
    """Letters that sound, without tone marks and silent letters: คุ๊กกี้ and คุกกี้, บราวนี่ and บราวนี are one."""
    out = []
    for c in unicodedata.normalize("NFC", s).lower():
        if c == "์":
            if out and out[-1] not in CONSONANT:
                out.pop()
            if out:
                out.pop()
        elif c not in MARKS and (c.isalnum() or "\u0E00" <= c <= "\u0E7F"):
            out.append(c.translate(SAME))
    return "".join(out)


def slip(a, b):
    """Are two keys one slip apart? Digits never count as a slip."""
    if abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 4:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
        j += 1
    x, y = a[i:len(a) - j], b[i:len(b) - j]
    if re.search(r"\d", x + y) or max(len(x), len(y)) > 2:
        return False
    if len(x) == len(y) == 1 and any(x in g and y in g for g in NEAR):
        return True
    if len(x) == len(y) == 1 and (min(len(a), len(b)) < 8 or j < 2):  # อาคารซี is not อาคารบี
        return False
    return min(len(a), len(b)) >= 6 and i > 0 and (len(x) + len(y) <= 2 or len(x) == len(y) == 2 and x == y[::-1])


T = dict(zip("กขฃคฅฆงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬฮ", "k k k k k k ng c c c s c y d t t t t n d t t t t n b p p f p f p m y r l w s s s h l h".split()))
V = {"ะ": "a", "ั": "a", "า": "a", "ำ": "am", "ิ": "i", "ี": "i", "ึ": "u", "ื": "u", "ุ": "u", "ู": "u"}
LEAD = {"เ": "e", "แ": "a", "โ": "o", "ไ": "ai", "ใ": "ai"}


def sound(s):
    """How a word sounds, roughly, in one alphabet for both scripts."""
    s = unicodedata.normalize("NFC", s).lower()
    if re.search("[\u0E00-\u0E7F]", s):
        s = re.sub("[" + CONSONANT + "][ิุ]?์", "", re.sub(f"[{MARKS}]", "", s))
        s = re.sub(r"เ([ก-ฮ]{1,2}?)ีย", r"\1ีา", s)
        s = re.sub(r"เ([ก-ฮ]{1,2}?)ือ", r"\1ืา", s)
        s = re.sub(r"เ([ก-ฮ][รลว]?)า", r"\1าว", s)  # เกา, เปล่า, but not เมก้า
        s = re.sub(r"เ([ก-ฮ]{1,2}?)ิ", r"เ\1", s)
        s = re.sub(r"([ก-ฮ])ัว", r"\1ุา", s)
        s = re.sub(r"([เแโไใ])([กขคตทดปพผบฟ][รล](?=[ก-ฮ])|[ก-ฮ])", r"\2\1", s)  # แกร็บ: k r a b
        out = []
        for i, c in enumerate(s):
            if c == "อ":
                nxt, prev = s[i + 1:i + 2], s[i - 1:i]
                out.append("o" if prev in T or prev == "อ" and not (nxt and nxt in [*V, *LEAD]) else "")
            else:
                out.append(T.get(c) or V.get(c) or LEAD.get(c) or (c if c.isalnum() else ""))
        s = "".join(out)
    else:
        s = re.sub("[^a-z0-9]", "", s)
        for a, b in [("^x", "s"), ("x", "ks"), ("ph", "f"), ("sch|sh|tch|ch", "C"), ("th", "t"), ("ck|q", "k"), ("c(?=[eiy])", "s"), ("c", "k"), ("C", "c"), ("j", "c"), ("z", "s"), ("v", "w"), ("wh", "w"), ("gh", ""), ("(?<!n)g", "k"),
                     ("oo|ou", "u"), ("ee|ea|ie", "i"), ("(?<=.)y", "i"), ("(?<=[aeiou])r(?=[^aeiou]|$)", ""), ("(?<=[^aeiou])e$", ""), ("e(?=[aiou])", "i")]:
            s = re.sub(a, b, s)
    return re.sub(r"(.)\1+", r"\1", s.replace("y", "i"))  # โตโยต้า has ย where Toyota has a y that is read as i


def alike(a, b):
    """How near two words sound. A silent letter may be spoken in the other script: ไลน์, line."""
    return max(_alike(x, y) for x in {a, a.replace("์", "")} for y in {b, b.replace("์", "")})


def _alike(a, b):
    x, y = sound(a), sound(b)
    if min(len(x), len(y)) < 3 or re.findall(r"\d+", x) != re.findall(r"\d+", y):
        return 0
    r = difflib.SequenceMatcher(None, x, y, False).ratio()
    bones = lambda s: re.sub("[aeiou]", "", s)
    if bones(x) == bones(y) and len(bones(x)) > 1:
        r = max(r, 0.6 + r * 0.4)
    return r if x[0] == y[0] or r > 0.88 else 0


THAI, LATIN = re.compile("[ก-ฮ]"), re.compile("[a-z]", re.I)


def closest(word, known):
    """The one spelling in the file that this word stands for, or None when nothing, or more than one thing, is near."""
    k = key(word)
    if len(k) < 3 and len(word) < 4:
        return None
    keys = {} if len(k) < 3 else {w: key(w) for w in known}
    for test in (lambda x: len(k) > 3 and x == k, lambda x: slip(k, x)):
        hit = {x: w for w, x in keys.items() if test(x)}
        if len(hit) == 1:
            return next(iter(hit.values()))
        if hit:
            return None
    best = by_sound(word, known)
    if best and best[0][0] >= SURE and (len(best) == 1 or best[0][0] - best[1][0] >= 0.08 or sound(best[0][1]) == sound(best[1][1])):
        return best[0][1]
    return None


SURE = 0.92  # in the other script: ฮุนได and Honda are 0.89 alike and two makers of cars, while true pairs are mostly above this


def by_sound(word, known):
    """The two names in the other script that sound most like the word: [(how alike, name)]."""
    here, there = (THAI, LATIN) if THAI.search(word) else (LATIN, THAI)
    if not here.search(word) or there.search(word):
        return []
    return sorted(((alike(word, w), w) for w in known if there.search(w) and not here.search(w)), reverse=True)[:2]


def perhaps(word, known):
    """The names that sound near the word but not near enough to be taken for it: only to ask the user about."""
    return [w for r, w in by_sound(word, known) if r >= 0.7]


def split(word, known):
    """(text, name) when a run of letters begins or ends with a name of the file spelled another way: น้ำมันเครืองโตโยต้า."""
    keys = {}
    for w in known:
        keys.setdefault(key(w), []).append(w)
    keys = {k: w[0] for k, w in keys.items() if len(k) > 4 and len(w) == 1}
    for i in range(len(word) - 1, 3, -1):
        for part in (word[:i], word[-i:]):
            if re.match(f"[{MARKS}ะ-ู์]", word[i:] if part == word[:i] else part) or part[-1] in "เแโไใ":
                continue
            hit = keys.get(key(part))
            if hit is None and len(keys) <= 2000 and len(key(part)) > 5:
                some = [w for k, w in keys.items() if slip(key(part), k)]
                hit = some[0] if len(some) == 1 else None
            if hit and part not in known:
                return part, hit
    return None
