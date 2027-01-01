# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""Which rows a Thai question means: the names it says, those it leaves out, and the words no row has."""
import re, unicodedata
from figures import norm
from words import GROUPS, JOINS, OVER_UNDER

# words of a question that never say which rows are meant
ASKING = sorted("""
สินค้า รายการ ราคา ราคาขาย ราคาทุน ทั้งหมด ทั้งสิ้น ทั้งร้าน ทั้งไฟล์ ทุกรายการ ทุกตัว ทุกอย่าง ทุก รวม รวมกัน ยอด ยอดรวม ยอดขาย ผลรวม มูลค่า สต็อก สต๊อก สต๊อค สต็อค สตอก สตอค คงเหลือ เหลือ เท่าไร เท่าไหร่ เท่าไหร เท่าใด เท่ากับ เท่า
กี่แห่ง กี่ราย กี่หลัง กี่ฉบับ กี่เส้นทาง กี่ กี่บาท กี่ชิ้น กี่ตัว กี่อัน กี่ชุด กี่รายการ กี่อย่าง ไหน ใด อะไร บ้าง ตัว ชิ้น อัน ชุด อย่าง บาท เงิน เป็นเงิน จำนวน จำนวนเงิน กำไร ขั้นต้น ต้นทุน ทุน ขาย ขายดี ขายได้ ขายออก ขายส่ง ขายปลีก ซื้อ เดือน เดือนนี้ ต่อเดือน ต่อชิ้น ต่อ ต่อหน่วย หน่วย ปี วัน วันนี้
สุด ที่สุด มาก มากสุด มากที่สุด น้อย น้อยสุด น้อยที่สุด สูง สูงสุด ต่ำ ต่ำสุด แพง แพงสุด ถูก ถูกสุด เยอะ เยอะสุด อันดับ อันดับแรก แรก เรียง เรียงลำดับ ลำดับ จากมากไปน้อย จากน้อยไปมาก เฉลี่ย ค่าเฉลี่ย โดยเฉลี่ย นับ คำนวณ คำนวน คิด คิดเป็น คิดตาม ตาม ราคาตาม คูณ ลบ บวก หาร ด้วย
สำหรับ นั่ง ของ จาก ใน ที่ ซึ่ง ว่า มี อยู่ เป็น คือ และ กับ หรือ แล้ว แล้วก็ ก็ ให้ ไป มา ได้ จะ ควร ต้อง ต้องการ อยากรู้ อยากทราบ อยาก รู้ ทราบ ขอ ขอดู ดู บอก ช่วย ช่วยบอก ช่วยรวม ช่วยหา ช่วยคิด หา สรุป หน่อย ด้วย ที ครับ คับ ค่ะ คะ นะ นะคะ นะครับ จ้า เอา เฉพาะ เท่านั้น แค่ เพียง แบบ ตอนนี้ ปัจจุบัน ล่าสุด นี้ นั้น ไว้ กัน
ร้าน เรา ร้านเรา ผม ฉัน ไฟล์ ตาราง ข้อมูล แยก แบ่ง แยกตาม แต่ละ ราย กลุ่ม หมวด หมวดหมู่ ประเภท ชนิด รุ่น ยี่ห้อ แบรนด์ สี ขนาด เจ้า เจ้าไหน สาขา ผู้ขาย คน ฝั่ง ถ้า หาก
ใกล้หมด ของหมด หมด หมดแล้ว หมดสต็อก เติมของ เติม สั่ง สั่งซื้อ สั่งเพิ่ม จุดสั่งซื้อ จุดสั่ง จุด ถึง กว่า มากกว่า น้อยกว่า สูงกว่า ต่ำกว่า ไม่เกิน ไม่ถึง ไม่ต่ำกว่า ไม่น้อยกว่า ไม่มาก เกิน ตั้งแต่ ขึ้นไป ลงมา ระหว่าง หรือเท่ากับ เท่ากัน ต่างกัน ต่างจาก เทียบ เทียบกับ ศูนย์
โหล คู่ ลัง กล่อง แพ็ค แพค ห่อ ถุง ขวด กระป๋อง ร้อย พัน หมื่น แสน ล้าน เปอร์เซ็นต์ กิโล กก ลิตร มล กรัม เมตร เล่ม แผ่น ใบ เส้น ม้วน ก้อน
ผ่าน ทำ ทำได้ ขายไป ออกไป ไปแล้ว เข้า ออก รับ จ่าย โอน ใช้ ใช้ไป ยัง อีก กำลัง น่าจะ คาดว่า พอ ครบ ก่อน หลัง ช่วง ภายใน ผ่านทาง ทาง ช่องทาง ผ่านมา ที่ผ่านมา เปิด ปิด วาง เก็บ พร้อม
ภาพรวม แต่ ไม่ค่อย ดี เพิ่ม ส่ง ห่วง น่าห่วง ไหม มั้ย หรือเปล่า รึเปล่า ตรวจ เช็ค เช็ก แสดง ลิสต์ พวก เหล่านี้ ทีเดียว ประมาณ โดย ถึง เพราะ ทำไม ยังไง อย่างไร เมื่อ ตอน แต่ละตัว ละ เอง จริง
the of in is are what which how many much total sum average count number price stock value worth inventory sales revenue cost profit all each every per by from and or with for a an to me show give please top highest lowest most least more less than under over below above between low high baht thb qty quantity x items item products product table sheet file
""".split(), key=len, reverse=True)
either = lambda words: "|".join(re.escape(w) if not w.isascii() else rf"(?<![a-z]){re.escape(w)}(?![a-z])" for w in dict.fromkeys(map(norm, words)))  # not the a of mazda
WORD = re.compile(either(ASKING))
# ways of speaking. Looked at last, only in what no name or value of the file explains, and only when they explain all of it
TALK = sorted("""
การจอง การขาย การสั่งซื้อ สวัสดี หวัดดี รบกวน กรุณา โปรด ไว ไวๆ ขอโทษ ขออภัย ขอบคุณ ขอบใจ เธอ คุณ พี่ น้อง ป้า ลุง น้า อา แม่ พ่อ เฮีย เจ๊ ซ้อ เจ้านาย หัวหน้า ลูกน้อง นาย พนักงาน บัญชี ฝ่าย ทีม แอดมิน เพื่อน แฟน ลูก ลูกชาย ลูกสาว สามี ภรรยา ลูกค้า สรรพากร ธนาคาร เถ้าแก่ เจ้าของ เจ้าของร้าน หุ้นส่วน
ถาม ถามว่า ฝาก ฝากถาม สงสัย คำถาม คำตอบ ตอบ อธิบาย เข้าใจ รายละเอียด ละเอียด คร่าว คร่าวๆ สั้น สั้นๆ ยาว ง่าย ง่ายๆ เร็ว เร็วๆ ด่วน รีบ ทันที เดี๋ยว เดี๋ยวนี้ หนอ เอ่ย อ่ะ อะ อ้ะ จ๊ะ จ้ะ ฮะ ฮับ งับ คร้าบ ค่า เนอะ เนี่ย น่ะ ล่ะ หรอ เหรอ เลย ซิ สิ เถอะ เถิด แหละ แน่ แน่ๆ กันแน่ แน่นอน จัง มากๆ จริงๆ
ใคร ใครก็ได้ กรอก ฟอร์ม แบบฟอร์ม โอเค งั้น อ่าน ผลบวก ผลรวม ลอง ลองดู พยายาม เปรียบเทียบ คำนวณ บวก รวมๆ ทั้งนั้น ทั้งมวล ทั้งคลัง คลัง ในคลัง คงคลัง คลังสินค้า โกดัง หน้าร้าน หลังร้าน ชั้นวาง กิจการ ธุรกิจ บริษัท บริษัทเรา ออฟฟิศ บ้าน ทุกชิ้น ทุกอัน ทุกรุ่น ทุกยี่ห้อ ทุกแบบ ทุกชนิด ทุกประเภท ทุกแถว ทุกบรรทัด ทุกคน ทุกเจ้า ทุกราย ครบทุก ทั้งหลาย ทั้งปวง ต่างๆ
ช่อง คอลัมน์ แถว บรรทัด หัวข้อ หัวตาราง เขียน เขียนว่า ขีด ว่าง ช่องว่าง เครื่องหมาย หมายถึง แปลว่า หมายความว่า ไม่มีของ ทั้งเดือน ทั้งปี ทั้งวัน ทั้งหมดทั้งมวล คำอธิบาย ไม่
ล้วน ล้วนๆ ตัวเลข เลข เลขรวม ตรง ตรงๆ ไม่ตรง เป๊ะ เป๊ะๆ แม่นยำ ถูกต้อง ชัด ชัดเจน ทศนิยม ปัด ปัดเศษ เศษ กลม หลัก ผิด พลาด ใหม่ อีกที อีกครั้ง อีกรอบ ซ้ำ รอบ ครั้ง ครั้งนี้ เดียว ตัวเดียว บรรทัดเดียว คำเดียว อย่างเดียว เฉยๆ ก่อนนะ
ประชุม รายงาน เอกสาร สต๊อกสินค้า ปิดบัญชี ปิดงบ งบ ภาษี ประกัน ทำบัญชี ยื่น เสนอ นำเสนอ พรุ่งนี้ เมื่อกี้ เช้านี้ เย็นนี้ คืนนี้ สัปดาห์นี้ อาทิตย์นี้ สิ้นเดือน สิ้นปี ปลายปี ต้นปี ปลายเดือน ขณะนี้ บัดนี้ ณ ปัจจุบันนี้ แล้วหรือยัง หรือยัง
มัน นั่น นี่ โน่น พวกนี้ พวกนั้น เนื้อหา อันนี้ อันนั้น ตัวนี้ ตัวนั้น ไฟล์นี้ ในนี้ ตรงนี้ ข้างใน ข้างบน ข้างล่าง ภาษาไทย ภาษา ไทย ออกมา ขึ้นมา เข้ามา กลับมา ออกไป เท่านี้ เท่านั้น สุทธิ โดยรวม โดยประมาณ คร่าวแล้ว รวมแล้ว สรุปแล้ว ตกลง สุดท้าย ตกลงแล้ว จบ เสร็จ ทั้งที ค่อย เพิ่งจะ เพิ่ง เคย น่า อาจ อาจจะ คง คงจะ ไม่ต้อง ไม่ใช่เหรอ ไม่รู้ ไม่ทราบ ไม่แน่ใจ แน่ใจ เห็น คิดว่า รู้สึก นึก จำ ลืม บอกว่า พูด เล่า ให้ดู ให้ที แบบนี้ แบบนั้น เหมือน เหมือนกัน ปกติ ตามปกติ ธรรมดา ทำงาน ใช้งาน เปิดร้าน ปิดร้าน กับ ต่อไป ถัดไป ไง ยังไงบ้าง ขนาดไหน แค่ไหน เพียงใด มูลค่ารวม ตีเป็น ตีเป็นเงิน คิดเป็นเงิน เป็นเงินเท่าไร ตก อยู่ที่ ราวๆ ราว สัก ซัก พอดี เกี่ยวกับ เรื่อง ส่วน ด้าน ในส่วน ทั้งในและนอก ของเรา ของร้าน ของผม ของฉัน หนู เค้า เขา ดิฉัน กระผม ข้อ ข้อมูลนี้ แชท แชต บิล ใบเสร็จ ออเดอร์ คำสั่งซื้อ ธุรกรรม
รถ รถยนต์ อะไหล่ วัสดุ อุปกรณ์ ของใช้ สินค้าคงคลัง ของในร้าน ข้าวของ ผลิตภัณฑ์ โปรดักส์ ไอเทม ไอเท็ม สต๊อกของ
pls please thanks thank you hi hello ok just now all my our we i want need know tell can could would do does this that it here file data shop store currently today
""".split(), key=len, reverse=True)
LONG = re.compile(either(w for w in TALK if len(w) > 4))  # หัวหน้า is not the หัว of หัวเทียน
SAID = re.compile(rf"(?:(?:{either(TALK)}|{WORD.pattern})ๆ?)+")
# after these comes a name, not talk (ของคุณหนู), unless it is only the goods or the shop: ของอะไหล่ทั้งหมด
OWNER = re.compile("(?:ของ|เฉพาะ|" + GROUPS + "|ผู้ขาย)$")
GOODS = re.compile(rf"(?:{either('การจอง การขาย การสั่งซื้อ บิล ใบเสร็จ ออเดอร์ คำสั่งซื้อ ธุรกรรม รถ รถยนต์ อะไหล่ วัสดุ อุปกรณ์ ของใช้ สินค้าคงคลัง คงคลัง ผลิตภัณฑ์ คลัง คลังสินค้า ในคลัง โกดัง ในร้าน หน้าร้าน บริษัท กิจการ นี้ นี่ ไฟล์นี้ พวกนี้ ทุกชิ้น ทุกอัน ทุกรุ่น ทุกยี่ห้อ ทุกแบบ ทุกชนิด ทุกประเภท ทุกคน ทุกเจ้า ทุกราย ทั้งคลัง'.split())}|{WORD.pattern})+")
NOT = re.compile("ไม่ใช่|ที่ไม่ได้มาจาก|ยกเว้น|ไม่รวม(?:ถึง)?|ไม่นับ(?:รวม)?|ไม่เอา|นอกจาก|เว้นแต่|excluding|exclude|except|without|otherthan|notfrom|not")
# "not" before any other word is a condition nobody has worked out yet: ยังไม่เสร็จ, ไม่มีราคา
UNDONE = re.compile("(?:ที่|ซึ่ง|ยัง)ไม่(?!เกิน|ถึง|" + OVER_UNDER + "|ใช่|รวม|นับ|เอา)[^\\d]{2,12}")
ALSO = re.compile(JOINS + "|and|or|[,/+&]")
OF = re.compile("(?:เฉพาะ|ของ|จาก|" + GROUPS + "|เจ้า|ผู้ขาย|ที่เป็น|เป็น|of|from|only|for)$")


# words of ASKING that names begin with too: มาสด้า, ดีเซล, ทีวี, ไปรษณีย์; and, only after ของ and the like, ร้านกาแฟ, วันจันทร์
HEAD = re.compile("(?:มา|ไป|ดี|ที|สี|ใบ|คู่|พอ|หา|ลัง|ถุง|ทุน|เส้น|บาท|อัน|ตัว|พัน|แสน|ล้าน|ร้อย|เมตร|กล่อง)$")
AFTER = re.compile("(?:ร้าน|วัน|ปี|เดือน|ราย|ทำ|ทาง|นับ|เอา|คน|ซื้อ|เข้า|ออก|เก็บ|เปิด|ปิด|ส่ง|รับ|จ่าย|ใช้|หลัง|ก่อน|หมวด|ขวด|กระป๋อง|แผ่น|ม้วน|ก้อน|ห่อ|แพ็ค|เล่ม|กรัม|ลิตร)$")


SIDE = re.compile("หน้า|หลัง|ซ้าย|ขวา|บน|ล่าง|นอก|ใน|เล็ก|ใหญ่|กลาง")
LIKES = re.compile("ชอบ|ทนต่อ|ทน|เหมาะ(?:กับ|สำหรับ|แก่)?|ถูกกับ|นิยม")
SORT = re.compile("(?:" + GROUPS + "|brand)$")


class Term:
    """One name or value the question says: its text, its rows, where it stands, and what it belongs to (a field, or "" for the name)."""
    def __init__(self, text, rows, at, field, place):
        self.text, self.rows, self.at, self.field, self.place, self.out = text, rows, at, field, place, False


class Scope:
    """rows: those meant, or None for all; said: the words that say so; stop: why the rows can't be told; odd: words left over; unknown: words that may be a name or a condition, and no row has."""
    def __init__(self, rows=None, said="", stop="", odd=(), left_out=False, each=(), unknown=()):
        self.unknown = list(dict.fromkeys(unknown))
        self.unused = []  # everyday words that may be a condition, and chose no rows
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
    if not word or word not in k:  # a row called "-" has no letter left to look for
        return []
    a = r"(?<!\d)" if word[0].isdigit() else r"(?<![a-z])" if re.match("[a-z]", word) else ""
    b = r"(?!\d)" if word[-1].isdigit() else r"(?![a-z])" if re.search("[a-z]$", word) else ""
    return [m.span() for m in re.finditer(a + re.escape(word) + b, k)]


SHORT = 3  # letters: a name up to here is in the middle of many other words
COMMON = {norm(w) for w in [*ASKING, *TALK] if not w.isascii()}
CHAT = COMMON - {norm(w) for w in ASKING}
plain_word = lambda w: w in COMMON or len(w) == 2 and not w.isdigit()  # passed over unless the question says it as a condition
PIECE = f"{either(w for w in [*ASKING, *TALK] if len(w) > 1)}|{NOT.pattern}|{ALSO.pattern}"
AFTER_PIECE, BEFORE_PIECE = re.compile(PIECE), re.compile(rf"(?:{PIECE})$")
NAMING = re.compile("(?:ของ|เฉพาะ|คุณ|พี่|น้อง|นาย|นางสาว|นาง|ป้า|ลุง|น้า|อา|ช่าง|ครู|หมอ|ชื่อ|" + JOINS + ")$")  # what follows is a name
CLAIM = re.compile("(?:(?:ที่|ซึ่ง)(?:เป็น|ถูก|โดน)?|เฉพาะ)$")  # what follows says which rows are meant: งานที่เสร็จ
DOING = re.compile("(?:ขาย|ทำ|ซื้อ|ปลูก|ผลิต|ส่ง|รับ|เก็บ|ได้|มี|" + JOINS + ")")


class Alone:
    """Where the name of a row stands as a word of its own. Thai has no spaces, so a name of a few letters is found inside other words (ก in กก., ง in ทั้งหมด, เดือน in ทุกเดือน).
    As dictionaries of Thai cut a text, the longest known word wins (Theeramunkong and others, on character clusters: a letter is never cut from the vowel or tone that belongs to it);
    a name up to SHORT letters has to touch a space or a known word on both sides, and one that is itself a common word has to be brought in as a name."""
    def __init__(self, q, headings=(), names=()):
        self.k, self.cuts = squeeze(q)
        self.first = norm(headings[0]) if headings and headings[0] else ""  # what every row is
        self.heads = [w for w in {norm(h) for h in headings} if len(w) > 1]
        self.names = {norm(n) for n in names} - {""}
        self.seen, self.common = {}, []

    def held(self, word, a, b):
        """Inside a longer word that is known?"""
        k, near = self.k, range(max(0, a - 14), a + 1)
        return any(m and m.end() >= b and m.end() - x > b - a and not any(x < c < m.end() for c in self.cuts) for x in near for m in [AFTER_PIECE.match(k, x)]) or any(k.startswith(h, x) and x + len(h) >= b and len(h) > b - a for h in self.heads for x in near)

    def at(self, word):
        """The places of a name in the question that can be the name."""
        if word not in self.seen:
            self.seen[word] = [s for s in places(word, self.k) if not re.match("[ก-๎]", word) or self.stands(word, *s)]
        return self.seen[word]

    def stands(self, word, a, b):
        k, common = self.k, len(word) <= 5 and (word in COMMON or word in self.heads)
        if len(word) > SHORT and not common:
            return True
        if re.match("[ะ-ฺ็-๎]", k[b:]) or re.search("[เแโใไ]$", k[:a]):
            return False
        left, right = a in self.cuts, b in self.cuts
        if common:
            brought = NAMING.search(k[:a])  # ของเดือน; and beside a space or the first heading, when no longer word holds it: พนักงานใหม่
            if not brought and (self.held(word, a, b) or not (self.first and k[:a].endswith(self.first) or left and (right or DOING.match(k, b)))):
                self.common += [word] if left and word not in self.heads and (not self.held(word, a, b) or re.match("(?:ขาย|ทำ|ซื้อ)ได้", k[b:])) else []
                return False
            return True
        if self.held(word, a, b):
            return False
        others = [n for n in self.names if n != word]
        left = left or bool(BEFORE_PIECE.search(k[:a]) or re.search(r"[^ก-๎]$", k[:a])) or any(k[:a].endswith(w) for w in [*self.heads, *others])
        right = right or bool(AFTER_PIECE.match(k, b) or re.match("[^ก-๎]", k[b:])) or any(k.startswith(w, b) for w in [*self.heads, *others])
        return left and right


DOTTED = re.compile(r"(?<![ก-๙.])(?:เ?[ก-ฮ][ิี]?\.){2}")


def claimed(alone, word, heading=""):
    """The places where an everyday word is said as a condition: after ที่ or its own heading, and ending where a word ends."""
    k, h = alone.k, norm(re.sub(r"\s*\(.*?\)", "", heading))
    return [(a, b) for a, b in places(word, k) if (CLAIM.search(k[:a]) or len(h) > 1 and re.search(re.escape(h) + "(?:เป็น|คือ|ว่า)?$", k[:a])) and not re.match("[ะ-ฺ็-๎]", k[b:]) and (b in alone.cuts or AFTER_PIECE.match(k, b))]


def scope(q, names, values, fields=(), about=(), noun="", late=False):
    """The rows a question means (late: what it leaves out is told at its end); its pieces are the stretches of the question that hold a word no row has, for spell.py."""
    pieces, taken = [], []
    s = _scope(q, names, values, fields, about, pieces, norm(noun), late, taken)
    s.pieces = list(dict.fromkeys(pieces))
    s.unused = unused(Alone(q, fields, names.values()), values, [norm(x) for x in (*fields, *about, noun)], taken)
    return s


def unused(alone, values, known, taken):
    """Everyday words that may be a condition and chose no rows: a value of the file, or what follows ที่ when the file has no such word."""
    k, out = alone.k, []
    spots = lambda some: [p for w in some if len(w) > 1 for p in places(w, k)]
    taken = spots(known) + taken
    free = lambda a, b: not any(x < b and a < y for x, y in taken)

    def clause(a, b, w):
        """Does งานที่จบ, เฉพาะที่โอน or ที่ส่งแล้ว stand here, and not ยอดที่ขาย or เฉพาะการจองที่ ...?"""
        if k[:a].endswith("เฉพาะ"):
            return not re.match("ที่|ซึ่ง", k[b:])
        noun = k[max(c for c in alone.cuts if c <= a):a]
        return w in CHAT or k.startswith("แล้ว", b) or "เฉพาะ" in noun
    for w in {norm(v) for cells in values.values() for v in cells.values()}:
        out += [(a, w) for a, b in (places(w, k) if w in COMMON else alone.at(w) if plain_word(w) else []) if len(w) > 1 and free(a, b) and not alone.held(w, a, b)]
    for w in COMMON:
        out += [(a, w) for a, b in claimed(alone, w) if free(a, b) and not alone.held(w, a, b) and clause(a, b, w)]
    return list(dict.fromkeys(w for _, w in sorted(out)))


def _scope(q, names, values, fields, about, pieces, noun="", late=False, taken=None):
    """names: {row: its name}; values: {field: {row: text}}; fields: headings; about: words of the file, sheet and title. Neither says which rows are meant."""
    k, cuts = squeeze(q)
    alone_ = Alone(q, fields, names.values())
    every, found = set(names), {}
    bare = lambda f: re.sub(r"\s*\(.*?\)", "", f).strip()
    spots = lambda some: [s for w in {norm(x) for x in some if len(norm(x)) > 1} for s in places(w, k)]
    fixed, aside = spots(fields), spots([*about, noun])
    inside = lambda s, others: any(a <= s[0] and s[1] <= b for a, b in others)
    asking = [m.span() for m in WORD.finditer(k)]

    def add(word, row, field, place):
        found.setdefault((word, field), [set(), set()])
        found[word, field][0].add(row)
        found[word, field][1].add(place)
    hit = {}  # is this word in the question?
    # ม.ค. stands in รวมค่า and มี.ค. in มีค่า: a word shortened with dots is meant only where it stands alone or has its dots
    dotted = {norm(m): m for n in {*names.values(), *(v for c in values.values() for v in c.values())} for m in DOTTED.findall(n)}
    alone = lambda w: w not in dotted or re.search(rf"(?<![ก-๙])(?:{re.escape(dotted[w])}|{re.escape(w)}(?![ก-๙]))|{re.escape(dotted[w])}", q)
    says = lambda w: hit.setdefault(w, bool(alone_.at(w) and alone(w)))
    begins, split = {}, {}
    chat = [m.span() for m in LONG.finditer(k)]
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
                begins[w] = next((w[:i] for i in range(len(w) - 1, 2, -1) if any(not inside(m.span(), chat) and not k.startswith("ไหม", m.end()) and not re.match("[ะ-ฺ็-๎]", k[m.end():]) for m in re.finditer(re.escape(w[:i]), k))), "").rstrip("เแโใไ")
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
                after[v] = w if w and w in k and (len(w) > 2 and says(w) or plain_word(w) and claimed(alone_, w, f) or re.search(rf"{short}\s*{re.escape(v.strip().lower())}(?=\s|$)", low)) else ""
            if after[v]:
                add(after[v], n, f, 0)

    def terms():
        out = []
        for (w, f), (rows, place) in found.items():
            for s in alone_.at(w) or f and plain_word(w) and claimed(alone_, w, f) or [m.span() for m in re.finditer(re.escape(w), k)]:
                out.append(Term(w, rows, s, f, place))
        for t in [t for t in out if t.field == "" and t.place == {0}]:  # หม้อหุงข้าว Philips กับ Sharp: rice cookers of both, not every Sharp
            tail = [o for o in out if o.field == "" and o.at[1] == t.at[1] and o.at[0] > t.at[0] and not o.place & {0}]
            for p in tail[:1]:
                if any(o.field == "" and o.place & p.place and not o.rows & p.rows and re.fullmatch(rf"(?:{ALSO.pattern})(?:ของ|ยี่ห้อ|แบรนด์|รุ่น|สี)?", k[t.at[1]:o.at[0]]) for o in out if o.at[0] > t.at[1]):
                    out.remove(t)
        keep = lambda t: not (noun and t.text == noun and t.field == "") and not inside(t.at, fixed) and (not inside(t.at, asking) or t.at[0] in cuts and t.at[1] in cuts and re.fullmatch("[ก-ฮ]{1,2}", t.text) or t.field and (plain_word(t.text) and t.at in claimed(alone_, t.text, t.field) or SORT.search(k[:t.at[0]]) or k[:t.at[0]].endswith(norm(bare(t.field))))) and not any(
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
    ends, starts = {b: a for a, b in asking}, {a: b for a, b in asking}

    def talk(a, b):
        """Is this piece, with a few common words around it, only a way of speaking? เจ้า + นายถาม + ว่า"""
        if any(t.at[1] == a and t.text in begins.values() and t.text not in begins for t in got):  # คุณหนู beside คุณนก
            return False
        head = [a] + [m.start() for m in (HEAD.search(k[:a]), AFTER.search(k[:a])) if m]
        owned = [x for x in head if OWNER.search(k[:x])]  # ของรับประกัน: a name, though every word of it is common
        before, after = owned or [a, max(c for c in cuts if c <= a)], [b, min(c for c in cuts if c >= b)]
        x = a
        while not owned and x in ends and len(before) < 6:
            x = ends[x]
            before.append(x)
        x = b
        while x in starts and len(after) < 5:
            x = starts[x]
            after.append(x)
        return any((GOODS if owned else SAID).fullmatch(k, x, y) for x in before for y in after)
    for w, a, b in rest():  # part of a longer word: วีออส for a name written ผ้าเบรกวีออส
        if len(w) > 2 and not any(w in h for h in headings) and not talk(a, b) and not k.startswith("ไหม", b):  # not ห้อง of the heading ประเภทห้อง, nor ผ้าไหม for ผ้าเบรก
            for n, name in names.items():
                if w in plain(name):
                    add(w, n, "", -1)
            for f, cells in values.items():
                if not any(t.field == f and (t.at[0] == b or t.at[1] == a) for t in got):  # beside a whole value it adds nothing
                    for n, v in cells.items():
                        if w in plain(v):
                            add(w, n, f, 0)
    got = terms()
    if taken is not None:
        taken += [t.at for t in got]
    left = [(w, a, b) for w, a, b in rest() if re.search(r"[^\W\d_]", w) and not talk(a, b)]
    joined = {}  # a name that begins with a common word, put back together: มา + สด้า, at the start of a word or after ของ
    for w, a, b in left:
        for m in filter(None, [] if a in cuts or len(w) < 2 else [HEAD.search(k[:a]), AFTER.search(k[:a])]):
            if (m.re is HEAD and (m.start() in cuts or re.search("(?:มี|ดู|เช็ค|เช็ก|นับ|รวม|ยอด)$", k[:m.start()])) or OF.search(k[:m.start()])) and not any(t.at[0] < a and m.start() < t.at[1] for t in got):
                joined[a] = m[0] + w
    left = [(joined.get(a, w), a, b) for w, a, b in left]
    beside = lambda a, b: any(t.at[1] == a and not t.at[1] in cuts for t in got)
    kinds = [norm(bare(f)) for f in values]
    headed = lambda a: any(k[:a].endswith(h) for h in kinds if h) or SORT.search(k[:a])  # อาคารซี, สวนชุมพร
    lost = [w for w, a, b in left if len(w) > 1 and not any(w in h for h in headings) and (headed(a) or len(w) > 2 and OF.search(k[:a]) or a in joined or len(w) == 2 and re.fullmatch("[ก-ฮ][ก-ฮะ-ูแโ]", w) and (OF.search(k[:a]) or a in cuts and b in cuts) or beside(a, b) or re.search("[a-z]{3}", w) or re.fullmatch("[a-z]{2}", w) and (OF.search(k[:a]) or a in cuts and b in cuts))]
    odd = [w for w, a, b in left if len(w) > 2 and w not in lost and not any(w in h for h in headings)]
    lost += [m[0] for m in re.finditer(r"(?:รุ่น|รหัส|เบอร์|สาขา|หมวด|กลุ่ม|โซน)(?=(\d))\d+|(?<!\d)(?=(\d))\d+(?:กก|กิโล|กรัม|มล|ลิตร|นิ้ว|ซม|เมตร|วัตต์|แอมป์|kg|ml|mm|cm)", k) if not any(t.at[0] <= max(m.start(1), m.start(2)) < t.at[1] for t in got) and not inside(m.span(), fixed + aside)]

    part = {t.at: t for t in got if t.text in begins.values() and t.text not in begins and t.field == ""}  # names said only by their beginning: กรอง
    for (a, b), t in part.items():  # and run on into something else: กรองน้ำมัน is not กรองอากาศ and น้ำมันเครื่อง, nor ผ้าเบรกหลัง the front one
        other = next((o for o in got if o.at[0] == b and b not in cuts and o.at in part), None)
        side = next((m for i in (0, 1, 2) for m in [SIDE.match(k, b - i)] if m and m.end() > b), None) if b not in cuts else None
        if other and not any(k[a:other.at[1]] in plain(n) for n in names.values()):
            lost.append(k[a:other.at[1]])
            pieces.append(k[a:other.at[1]])
        elif side and side.end() in cuts and not any(k[a:side.end()] in plain(n) for n in names.values()):
            lost.append(k[a:side.end()])
    if lost or odd:
        for w, a, b in left:
            if joined.get(a, w) in lost or w in odd:
                for touch in part, {t.at: t for t in got}:  # with the known pieces it touches: มอนสเตอร + า
                    x, y, near = a - (len(joined[a]) - len(w) if a in joined else 0), b, True
                    while near:
                        near = False
                        for o in [*touch, *((c, d) for _, c, d in left)]:
                            if o[1] == x and x not in cuts:
                                x, near = o[0], True
                            if o[0] == y and y not in cuts:
                                y, near = o[1], True
                    pieces.append(k[x:y])
                pieces.append(joined.get(a, w))
                x = max([c for c in cuts if c <= a] + [e for e in range(a + 1) if OF.search(k[:e])])
                pieces.append(k[x:min(c for c in cuts if c >= b)])  # with common words inside it: คุ + กกี่ + เนยสด

    for h in filter(None, kinds):  # ชั้น 9 when there is no such floor
        lost += [m[0] for m in re.finditer(re.escape(h) + r"(\d+)", k) if not any(t.at[0] <= m.start(1) < t.at[1] for t in got) and m[0] not in lost]

    for m in NOT.finditer(k):
        if inside(m.span(), [t.at for t in got] + fixed) or re.match("(?:คำ)?(?:อธิบาย|รายละเอียด|ละเอียด|ซ้ำ|ทศนิยม|เศษ)", k[m.end():]):  # how to answer, not which rows
            continue
        after, end = [t for t in got if t.at[0] >= m.end()], m.end()
        chain = []
        for t in after:
            gap = k[end:t.at[0]]
            if chain and gap == "" and end in cuts and not (t.field and t.field == chain[-1].field or any(k[chain[0].at[0]:t.at[1]] in plain(n) for n in names.values())):
                break  # ไม่นับที่ยกเลิก ผัดไทยขายได้กี่จาน: what is left out ends at the space
            if not chain and re.fullmatch("(?:ของ|จาก|สินค้า|ที่|เป็น|รุ่น|ยี่ห้อ|สี|สาขา|หมวด|ผู้ขาย|พวก|กลุ่ม|ตัว|รายการ|from|the)*", gap) or chain and (gap == "" or ALSO.search(gap)):
                chain.append(t)
                end = t.at[1]
            else:
                break
        if not chain:
            return Scope(stop=f"the question leaves something out ({m[0]} ...), but no name or value in the file matches what follows", odd=odd)
        far = [t for t in after if t not in chain]
        if far and not NOT.search(k[end:far[0].at[0]]) and (late or end not in cuts):
            return Scope(stop=f"it is not clear whether '{far[0].text}' is also left out or is what to keep", odd=odd)
        for t in chain:
            t.out = True
    undone = next((m for m in UNDONE.finditer(k) if not inside(m.span(), [t.at for t in got]) and not NOT.match(k, m.start())), None)
    if undone and not any(t.at[0] <= undone.start() < t.at[1] for t in got):
        return Scope(stop=f"the condition '{undone[0]}' has not been worked out", odd=odd, unknown=[undone[0]])
    if got:  # plants that like แดดจัด: the value beside it chooses the rows
        lost, odd = ([w for w in some if not LIKES.fullmatch(w)] for some in (lost, odd))
    if lost:
        return Scope(stop=f"no name or value in the file matches '{', '.join(lost)}'", odd=odd, unknown=lost + odd)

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
    if odd:  # it may be a name the file does not have, or a condition: a figure without it would pass for the answer
        return Scope(stop=f"no name or value in the file matches '{', '.join(odd)}'", odd=odd, unknown=odd)
    if got and not rows:
        return Scope(stop=f"no row fits all of: {said}", odd=odd)
    return Scope(rows if rows != every else None, said, odd=odd, left_out=bool(some), each=[t.rows for t in got if not t.out])


# where a text may be cut, the best first: after a line, after a sentence, at a space, between two cells
BREAKS = [re.compile(x) for x in (r"\n+", r"(?<=[.!?ฯ])(?<!\d\.)\s+|(?<=[ก-๙])\s{2,}", r"(?<![\d๐-๙,.])\s+|\s+(?![\d๐-๙])", r"\|")]


def cut(text, limit, letters=False):
    """The text in parts of at most `limit` tokens (or letters) that together are the text itself: cut after a line, else a sentence, else a space, else between letters, but never inside a number or a Thai letter with its marks."""
    out, a = [], 0
    while a < len(text):
        b, used = a, 0.0
        while b < len(text) and used < limit:  # as ask.tokens counts
            used += 1 if letters else 1.19 if "\u0e00" <= text[b] <= "\u0e7f" else 0.37
            b += 1
        if b < len(text):
            b = b if letters else max(a + 1, b - 1)
            half, best = a + (b - a) // 2, 0
            for x in BREAKS:
                best = max((m.end() for m in x.finditer(text, half, b)), default=0)
                if best:
                    break
            if not best:
                best = b
                while best > half and (re.match(r"[\d๐-๙,.][\d๐-๙]|[\d๐-๙][,.]", text[best - 1:best + 1]) or re.match(r"[\u0E30-\u0E3A\u0E45\u0E47-\u0E4E]", text[best]) or "\u0e40" <= text[best - 1] <= "\u0e44"):
                    best -= 1
                best = best if best > half else b
            b = best
        out.append(text[a:b])
        a = b
    return out
