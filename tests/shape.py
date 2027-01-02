# -*- coding: utf-8 -*-
"""Translated files that keep their shape: EPUB, Word, subtitles. python3 tests/shape.py thai-saver. A stand-in AI in this program, no account, and every file is made here."""
import io, os, re, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
S = os.path.join(os.path.abspath(sys.argv[1]), "scripts"); sys.path.insert(0, S); sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
TMP = tempfile.mkdtemp(); os.chdir(TMP); os.environ["THAI_SAVER_CACHE"] = os.path.join(TMP, "cache")
import ask, files, job, shaped
ok = bad = 0


def t(name, right, seen=""):
    global ok, bad
    ok, bad = ok + bool(right), bad + (not right)
    if not right: print("BAD", name, "|", str(seen)[:900])


def turn(s): return "".join(x if re.fullmatch(r"</?[a-z]{1,2}/?>", x) else re.sub("[A-Za-z]+", "คำ", x) for x in re.split(r"(</?[a-z]{1,2}/?>)", s))


class AI:
    model, pace = "stand-in", type("P", (), {"most": 0})
    def __init__(self, turn=turn): self.turn, self.sent, self.system = turn, [], ""
    def piece(self, change): return 3000

    def call(self, system, prompt, timeout, **how):
        if system.startswith("Check"): return "0", 0, 0, 1
        self.system = system; self.sent.append(prompt)
        return "\n".join(re.sub(r"^(\d+\|)(.*)", lambda m: m[1] + self.turn(m[2]), l) for l in prompt.split("LINES\n", 1)[1].split("\n\nAfter the last")[0].split("\n")) + "\nNAMES", 10, 0, 5


def run(name, ai=None, task="แปลทั้งไฟล์เป็นไทย"):
    job.API = ai = ai or AI()
    try: out = "\n".join(job.job(name, ask.load(name), task, ask_big=False))
    finally: job.API = None
    made = re.search(r"saved: (\S+)", out)
    return out, made and made[1], [l.split("|", 1)[1] for p in ai.sent for l in p.split("LINES\n", 1)[1].split("\n") if "|" in l], ai


# ---------------------------------------------------------------- EPUB
HEAD = '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en"><head><title>One</title><style>p { color: red }</style></head>\n'


def epub(name, *pages, more=()):
    items = "".join(f'<item id="p{i}" href="p%20{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(pages)))
    with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OPS/book.opf", f'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="u"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="u">x</dc:identifier><dc:title>The Lake</dc:title><dc:creator>Ann Lee</dc:creator><dc:language>en</dc:language></metadata><manifest><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/><item id="i" href="a.png" media-type="image/png"/>{items}</manifest><spine toc="ncx">' + "".join(f'<itemref idref="p{i}"/>' for i in range(len(pages))) + "</spine></package>")
        z.writestr("OPS/nav.xhtml", HEAD + '<body><nav epub:type="toc"><ol><li><a href="p%200.xhtml">One</a></li></ol></nav></body></html>')
        z.writestr("OPS/toc.ncx", '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><docTitle><text>The Lake</text></docTitle><navMap><navPoint id="n1" playOrder="1"><navLabel><text>One</text></navLabel><content src="p%200.xhtml"/></navPoint></navMap></ncx>')
        z.writestr("OPS/a.png", b"\x89PNG not really")
        for i, p in enumerate(pages): z.writestr(f"OPS/p {i}.xhtml", HEAD + f"<body>{p}</body></html>")
        for n, x in more: z.writestr(n, x)
    return name


def page(path, n="OPS/p 0.xhtml"):
    with zipfile.ZipFile(path) as z: return z.read(n).decode("utf-8")


def body(path, n="OPS/p 0.xhtml"): return page(path, n).split("<body>")[1].split("</body>")[0]


P = ('<section id="s"><h1 class="t"><a id="top"></a>One</h1>\n  <p>She <i>never</i> went to the <a href="p%201.xhtml#x"><b>old lake</b></a>.</p><p class="z"><span class="s">All of it is one.</span></p>'
     '<p>A fact<a epub:type="noteref" href="#n1"><sup>1</sup></a> of <em>two</em> boats &amp; 1,250 fish &lt; all.</p><pre>keep me</pre><p><img src="a.png" alt="x"/></p><p>Run <code>go_now</code> today</p></section>')
epub("a.epub", P, "<p>Last words.</p>")
out, made, sent, ai = run("a.epub")
t("an EPUB comes back as an EPUB", made and made.endswith("a-แปล.epub") and "INCOMPLETE" not in out, out)
b = body(made) if made else ""
t("words in italics and links stand where the translation has them", "<p>คำ <i>คำ</i> คำ คำ คำ <a href=\"p%201.xhtml#x\"><b>คำ คำ</b></a>.</p>" in b, b)
t("what wraps a whole line is not sent", '<p class="z"><span class="s">คำ คำ คำ คำ คำ.</span></p>' in b and "All of it is one." in sent, sent)
t("anchors stay", '<h1 class="t"><a id="top"></a>คำ</h1>' in b, b)
t("a note's link stays whole and is one mark", '<a epub:type="noteref" href="#n1"><sup>1</sup></a>' in b and any(re.match(r"A fact<a/> of <b>two</b> boats & 1,250 fish < all\.", l) for l in sent), sent)
t("signs of XML are written as such", "&amp; 1,250" in b and "&lt; " in b, b)
t("code and pre stay as they were", "<pre>keep me</pre>" in b and "<code>go_now</code>" in b, b)
t("heading, contents and title are asked for once", sent.count("One") == 1 and sent.count("The Lake") == 1, sent)
t("contents, title and language are translated, the writer's name is not", made and ">คำ</a>" in page(made, "OPS/nav.xhtml") and "<text>คำ คำ</text>" in page(made, "OPS/toc.ncx") and "<dc:title>คำ คำ</dc:title>" in page(made, "OPS/book.opf") and "Ann Lee" in page(made, "OPS/book.opf") and "<dc:language>th</dc:language>" in page(made, "OPS/book.opf"))
t("the page says that it is Thai, so that lines break well", made and 'xml:lang="th" lang="th"' in page(made), made and page(made)[:400])
with zipfile.ZipFile(made or "a.epub") as z, zipfile.ZipFile("a.epub") as y:
    t("the same files in the same order, mimetype first and not packed", z.namelist() == y.namelist() and z.infolist()[0].compress_type == 0 and z.read("OPS/a.png") == y.read("OPS/a.png") and z.testzip() is None)
t("every page is still XML", made and all(ET.fromstring(page(made, n)) is not None for n in ("OPS/p 0.xhtml", "OPS/p 1.xhtml", "OPS/nav.xhtml", "OPS/book.opf", "OPS/toc.ncx")))
t("everything but the words is as it was", re.sub("<body>.*", "", page("a.epub"), flags=re.S).replace("One", "").replace('"en"', "") == re.sub("<body>.*", "", page(made), flags=re.S).replace("คำ", "").replace('"th"', ""), page(made)[:300])
t("the AI is told of the marks", "Marks like" in ai.system and "<a>" in ai.system, ai.system)

epub("drop.epub", '<p><span class="drop">T</span>he boat came.</p><p>one<br/>two<br/>three</p><p>H<sub>2</sub>O is wet</p><p>&nbsp;</p><p>a soft&#173;ly b</p>')
out, made, sent, _ = run("drop.epub"); b = body(made)
t("a large first letter does not cut a word in two", "The boat came." in sent, sent)
t("lines of a poem stay lines", "<p>คำ<br/>คำ<br/>คำ</p>" in b, b)
t("a small figure inside a word stays", "<sub>2</sub>" in b, b)
t("an empty line stays as it was, and hidden hyphens go", "<p>&nbsp;</p>" in b and "a softly b" in sent, (b, sent))

epub("calibre.epub", '<p><span class="c7">The text is </span><span class="b">based</span><span class="c7"> on a very old one.</span></p><p>see <i> <b>Big Lake</b> </i>now<span class="x">©</span></p><pre>some code</pre>')
out, made, sent, _ = run("calibre.epub"); b = body(made)
t("the look of most of a line is no mark, as converted books wrap every word", "The text is <a>based</a> on a very old one." in sent and '<span class="c7">คำ คำ คำ </span><span class="b">คำ</span><span class="c7"> คำ คำ คำ คำ คำ.</span>' in b, (sent, b))
t("spaces inside a mark stand outside, two marks around the same words are one", any(re.match("see <a>Big Lake</a> now", l) for l in sent) and "<i><b>คำ คำ</b></i>" in b, (sent, b))
t("code that stays is told", "code" in out.split("Result")[0].split("shape of the original")[1], out)

epub("mixed.epub", "<p>ไทยอยู่แล้ว</p><p>Not yet.</p>"); out, made, sent, _ = run("mixed.epub"); t("a line that is in the language already is not called untranslated", "ยังไม่ได้แปล" not in out and "ไทยอยู่แล้ว" in body(made) and "ไทยอยู่แล้ว" not in sent, out)

epub("note.epub", '<p><a href="#r1">1</a>. The note says so.</p><p>ch001.xhtml</p>'); out, made, sent, _ = run("note.epub"); t("the point behind the number of a note stays with it, a name of a file is not sent", "The note says so." in sent and '<a href="#r1">1</a>. คำ คำ คำ คำ.' in body(made) and "ch001.xhtml" in body(made) and not any("xhtml" in l for l in sent), (sent, body(made)))

def forget(s): return re.sub(r"</?[a-z]/?>", "", turn(s))
out, made, sent, ai = run("a.epub", AI(forget)); b = body(made)
t("marks left out: asked for again", any(p.count("|") < 5 for p in ai.sent[1:]), len(ai.sent))
t("left out twice: told, the words are there, the note is not lost", "formatting" in out and "คำ คำ คำ" in b and 'href="#n1"' in b and ET.fromstring(page(made)) is not None, (out, b))
out, made, _, _ = run("a.epub", AI(lambda s: turn(s).replace("<a>", "<b>", 1) if "<a>" in s else turn(s))); t("marks that cross or are invented never break the page", ET.fromstring(page(made)) is not None, body(made))
out, made, _, _ = run("a.epub", AI(lambda s: turn(s) if "Last" not in s else "")); t("a line that never came: told, and marked in the book", out.startswith("INCOMPLETE") and "[ยังไม่ได้แปล] Last words." in body(made, "OPS/p 1.xhtml"), out)
out, made, _, _ = run("a.epub", task="แปลทั้งไฟล์เป็นไทย แบบสองภาษา"); b = body(made)
t("two languages: each translation under its own source, no name twice", "Last words.<br/>คำ คำ." in body(made, "OPS/p 1.xhtml") and len(re.findall('id="top"', b)) == 1 and len(re.findall('href="#n1"', b)) == 1, b)
epub("lock.epub", P, more=[("META-INF/encryption.xml", '<encryption xmlns:enc="http://www.w3.org/2001/04/xmlenc#"><enc:EncryptedData><enc:EncryptionMethod Algorithm="http://www.w3.org/2001/04/xmlenc#aes128-cbc"/><enc:CipherData><enc:CipherReference URI="OPS/p%200.xhtml"/></enc:CipherData></enc:EncryptedData></encryption>')])
try: run("lock.epub"); said = ""
except ValueError as e: said = str(e)
t("a book locked against copying is refused, not opened", "DRM" in said, said)
t("questions are answered from an EPUB too", "Last words" in ask.answer(["a.epub", "last words คืออะไร"]), ask.answer(["a.epub", "last words คืออะไร"]))
open("no.epub", "w").write("no"); 
try: ask.load("no.epub"); said = ""
except ValueError as e: said = str(e)
t("a damaged one is told", "EPUB" in said, said)

# ---------------------------------------------------------------- Word
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def docx(name, inner, **more):
    with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>"); z.writestr("_rels/.rels", '<Relationships><Relationship Id="r" Type="x/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {W}><w:body>{inner}<w:sectPr/></w:body></w:document>')
        z.writestr("word/styles.xml", f'<w:styles {W}><w:style w:type="paragraph" w:styleId="H"><w:name w:val="heading 1"/><w:rPr><w:b/><w:sz w:val="32"/></w:rPr></w:style></w:styles>')
        for n, x in more.items(): z.writestr(f"word/{n}.xml", x)
    return name


def r(text, pr=""): return f'<w:r>{f"<w:rPr>{pr}</w:rPr>" if pr else ""}<w:t xml:space="preserve">{text}</w:t></w:r>'
def p(*runs, pr=""): return f"<w:p>{pr}{''.join(runs)}</w:p>"
doc = lambda path, n="word/document.xml": page(path, n)
words = lambda x: "".join(re.findall(r"<w:t[ >][^<]*", x)).replace('<w:t xml:space="preserve">', "")
FLD = lambda k: f'<w:r><w:fldChar w:fldCharType="{k}"/></w:r>'
docx("b.docx", p(r("One"), pr='<w:pPr><w:pStyle w:val="H"/></w:pPr>') + p(r("The bo", '<w:lang w:val="en-US"/>'), '<w:proofErr w:type="spellStart"/>', r("at is "), r("very old", "<w:b/>"), r(" and "), f'<w:hyperlink r:id="r9">{r("sold", "<w:u/>")}</w:hyperlink>', r(" now"), '<w:r><w:footnoteReference w:id="2"/></w:r>', r(".")) + p(r("Name:"), "<w:r><w:tab/></w:r>", r("Ann Lee"))
     + "<w:tbl><w:tblPr/><w:tr><w:tc><w:tcPr/>" + p(r("In a cell")) + "</w:tc><w:tc>" + p(r("12,500")) + "</w:tc></w:tr></w:tbl>"
     + p(r("See "), FLD("begin"), '<w:r><w:instrText> REF x </w:instrText></w:r>', FLD("separate"), r("Table 4"), FLD("end"), r(" for more"))
     + p('<w:r><w:pict><w:txbxContent>' + p(r("In a box")) + '</w:txbxContent></w:pict></w:r>', r("Beside it")),
     footnotes=f'<w:footnotes {W}><w:footnote w:id="2">{p("<w:r><w:footnoteRef/></w:r>", r(" A note here"))}</w:footnote></w:footnotes>', header1=f'<w:hdr {W}>{p(r("Top of page"))}</w:hdr>')
out, made, sent, _ = run("b.docx"); d = doc(made) if made.endswith(".docx") else ""
t("a Word file comes back as a Word file", made.endswith("b-แปล.docx") and "INCOMPLETE" not in out and d, out)
t("runs that Word broke for its own sake are one, bold and links are marks", any(l == "The boat is <a>very old</a> and <b>sold</b> now<c/>." for l in sent), sent)
t("bold stays bold, also for Thai letters", '<w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space="preserve">คำ คำ</w:t>' in d, d)
t("the link and the note stand", f'<w:hyperlink r:id="r9"><w:r><w:rPr><w:u/></w:rPr><w:t xml:space="preserve">คำ</w:t></w:r></w:hyperlink>' in d and d.count("footnoteReference") == 1, d)
t("tables, text boxes, notes and the head of the page are translated", all(x in sent for x in ("In a cell", "In a box", "A note here", "Top of page")) and "12,500" in d and "คำ คำ คำ" in doc(made, "word/header1.xml"), sent)
t("a field is kept whole", "Table 4" in d and "REF x" in d and any("See <a/> for more" == l for l in sent), sent)
t("tabs divide a line", "Name:" in sent and "Ann Lee" in sent and "<w:tab/>" in d, sent)
t("styles too get their size and weight for Thai", '<w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/>' in doc(made, "word/styles.xml"), doc(made, "word/styles.xml"))
t("it is XML, with as many paragraphs", len(ET.fromstring(d.encode()).findall(".//{*}p")) == len(ET.fromstring(doc("b.docx").encode()).findall(".//{*}p")))
out, made, _, _ = run("b.docx", task="แปลทั้งไฟล์เป็นไทย แบบ 2 ภาษา"); d = doc(made); t("two languages in Word: one note, not two", d.count("footnoteReference") == 1 and "<w:br/>" in d and "very old" in d and ET.fromstring(d.encode()) is not None, d)
TOC = p(FLD("begin"), "<w:r><w:instrText> TOC </w:instrText></w:r>", FLD("separate"), f'<w:hyperlink w:anchor="t1">{r("One")}<w:r><w:tab/></w:r>{FLD("begin")}<w:r><w:instrText> PAGEREF t1 </w:instrText></w:r>{FLD("separate")}{r("7")}{FLD("end")}</w:hyperlink>') + p(FLD("end")) + p('<w:bookmarkStart w:id="1" w:name="t1"/>', r("One"), '<w:bookmarkEnd w:id="1"/>')
docx("toc.docx", TOC); out, made, sent, _ = run("toc.docx"); d = doc(made); t("contents made by Word: its words once, its fields whole", sent == ["One"] and d.count("<w:fldChar") == 6 and words(d) == "คำ7คำ" and d.index("t1\"/>") < d.rindex("คำ") < d.index("bookmarkEnd"), (sent, d))
docx("cap.docx", p(r("T"), pr='<w:pPr><w:framePr w:dropCap="drop" w:lines="3"/></w:pPr>') + p(r("he boat came")) + p(r("on"))); out, made, sent, _ = run("cap.docx"); t("the large first letter of Word belongs to its word", sent == ["The boat came", "on"] and words(doc(made)) == "คำ คำ คำคำ", (sent, words(doc(made))))
docx("gap.docx", p(r("She "), r("never ", "<w:b/>"), f'<w:hyperlink r:id="r9">{r("went", "<w:i/>")}</w:hyperlink>', r(" "), r("home. Sign here: "), r("       ", "<w:u/>"), r(" and go"))); out, made, sent, _ = run("gap.docx"); t("spaces carry no look, but a line of underlined ones to write on stays", sent == ["She <a>never</a> <b>went</b> home. Sign here: <c/> and go"] and '<w:u/></w:rPr><w:t xml:space="preserve">       </w:t>' in doc(made), (sent, doc(made)))
docx("del.docx", p(r("It is "), '<w:del w:id="1"><w:r><w:delText>not </w:delText></w:r></w:del>', r("here"))); out, made, sent, _ = run("del.docx"); t("words that were deleted are not translated, and told", sent == ["It is here"] and "delText" in doc(made) and "tracked" in out, (sent, out))

# ---------------------------------------------------------------- subtitles
SRT = "\ufeff1\r\n00:00:01,000 --> 00:00:04,000\r\n<i>The boat\r\ncame home.</i>\r\n\r\n2\r\n00:00:05,000 --> 00:00:05,500\r\n{\\an8}- Who is it?\r\n- It is <b>Ann</b>.\r\n\r\n3\r\n00:00:07,000 --> 00:00:09,000\r\n1999\r\n"
open("c.srt", "w", encoding="utf-8", newline="").write(SRT)
out, made, sent, _ = run("c.srt"); s = open(made, encoding="utf-8", newline="").read()
t("subtitles come back as subtitles", made.endswith("c-แปล.srt") and re.findall(".*-->.*", s) == re.findall(".*-->.*", SRT) and s.startswith("\ufeff1\r\n") and "1999" in s, s)
t("a sentence on two lines is sent as one", "The boat came home." in sent and "<i>คำ คำ คำ คำ.</i>" in s, (sent, s))
t("two speakers stay on two lines", "{\\an8}- คำ คำ คำ?\r\n- คำ คำ <b>คำ</b>.\r\n" in s, s)
long_ = "เรือลำเก่าของเขากลับมาถึงบ้านในตอนเย็นของวันที่ฝนตกหนักมาก"
out, made, _, _ = run("c.srt", AI(lambda s: long_ if "boat" in s else turn(s))); s = open(made, encoding="utf-8").read().split("\n"); two = [l for l in s[2:5] if l]
t("a long line is broken between two Thai words", len(two) == 2 and re.sub("<.*?>", "", "".join(two)) == long_ and all(len(re.sub("[ัิ-ฺ็-๎]|<.*?>", "", l)) <= 35 for l in two), two)
t("too fast to read: told with the time", "00:00:05" in out and "letters a second" in out, out)
open("d.vtt", "w", encoding="utf-8").write("WEBVTT\n\nNOTE keep this note\n\nintro\n00:01.000 --> 00:04.000 align:start\n<v Ann>Hello &amp; welcome\n"); out, made, sent, _ = run("d.vtt"); s = open(made, encoding="utf-8").read(); t("WebVTT", "NOTE keep this note" in s and "intro\n00:01.000 --> 00:04.000 align:start\n<v Ann>คำ &amp; คำ\n" in s and sent == ["Hello & welcome"], (s, sent))
open("th.srt", "wb").write(SRT.replace("\ufeff", "").replace("The boat", "เรือเก่า").replace("came home.", "กลับบ้านมาแล้วในตอนเช้า").encode("cp874")); out, made, sent, _ = run("th.srt", task="แปลทั้งไฟล์เป็นอังกฤษ"); t("old Thai coding is read", any("เรือเก่า" in l for l in sent), sent)
t("questions about subtitles", "boat" in ask.answer(["c.srt", "boat คืออะไร"]), ask.answer(["c.srt", "boat คืออะไร"]))
t("results are not taken for sources", all(re.search(files.MADE, n) for n in ("a-แปล.epub", "b-แปล-2.docx", "c-แปล.srt", "x-แปล.md", "x-สรุป.md")) and not re.search(files.MADE, "แปล.docx"))
print("shape", ok, "ok", bad, "bad"); sys.exit(bool(bad))
