# thai saver Demo 2.1

ถามเรื่องในไฟล์ภาษาไทย โดย AI ไม่ต้องอ่านทั้งไฟล์ โค้ดในเครื่องของคุณอ่าน คัด และคำนวณให้ก่อน แล้วส่งให้ AI เฉพาะส่วนที่ต้องใช้

จัดทำโดย **Bunnawich** · ใช้ฟรี **ห้ามใช้ในธุรกิจ** · **[English](#english)**

**[⬇ ดาวน์โหลด 2.1](https://github.com/bunnawich4725-hub/thai-saver/releases/latest)** · **[อ่านฉบับเต็ม (PDF)](docs/thai-saver-2.1-report-th.pdf)** · [คู่มือ](thai-saver/README.md) · [รุ่นก่อน 1.7](https://github.com/bunnawich4725-hub/thai-saver/releases/tag/demo-1.7)

![หกขั้นตอน: ผู้ใช้ถามเป็นภาษาไทย โค้ดอ่านไฟล์ คัดหรือคำนวณ ใส่คำเตือน AI ตอบ และโค้ดตรวจซ้ำเมื่อใช้กับ AI ที่ไม่ใช่ Claude Code](docs/images/pipe-th.png)

## ทำอะไรได้

- **ถามและคำนวณจากตาราง:** ยอดรวม มูลค่าสต็อก กำไร แยกตามกลุ่ม ตามเดือน หรือเฉพาะบางรายการ
- **ถามจาก Word และ PDF:** คำตอบบอกหน้าหรือหัวข้อที่มา
- **ทำทั้งไฟล์:** สรุป แปล หรือแยกหมวดทุกแถว
- **ใหม่ (ทดลอง):** ถามยอดเดียวจากหลายไฟล์ และใช้กับโปรแกรม AI ตัวอื่นได้

อ่านได้: .xlsx .xlsm .xlsb .xls .ods .csv .tsv .docx .pptx .pdf .txt .md .json .jsonl

## เริ่มใช้

ต้องมี Python 3.8 ขึ้นไป กดดาวน์โหลด เลือกไฟล์ .zip ใต้ Assets แล้วแตกไฟล์ จะได้โฟลเดอร์ `thai-saver`

| ใช้กับ | ติดตั้ง | พิมพ์ถาม |
|---|---|---|
| Claude Code | ย้ายโฟลเดอร์ไปไว้ใน `.claude/skills/` ของโฟลเดอร์ผู้ใช้ | `/thai-saver stock.xlsx ตัวไหนใกล้หมด` |
| Gemini CLI | รัน `python3 thai-saver/scripts/agent.py install` | `/thai stock.xlsx ตัวไหนใกล้หมด` |
| Codex, Copilot CLI, Cursor, Antigravity | คำสั่งเดียวกับ Gemini CLI | ดู[คู่มือ](thai-saver/README.md#ใช้กับโปรแกรม-ai-ตัวอื่น-ทดลอง) |

Windows พิมพ์ `python` แทน `python3` ปิดแล้วเปิดโปรแกรมใหม่ก่อนใช้ โปรแกรมอื่นนอกจาก Claude Code ลองกับ AI จริงแล้วเฉพาะ Gemini CLI ถ้ามีโฟลเดอร์ `thai-saver` เก่าให้ลบก่อน

## ใหม่ใน 2.1: ยอดที่เคยผิดโดยไม่เตือน

- **ชีตที่เป็นสำเนา** ไม่ถูกนับซ้ำ และ**บาทกับดอลลาร์**ในไฟล์เดียวกันแยกเป็นคนละยอด
- **เลขลบที่เขียนเครื่องหมายไว้ท้าย** เช่น `1,250.00-` อ่านเป็นลบ ถ้าไม่แน่ใจ โค้ดไม่นับและบอก
- **เงื่อนไขในคำถามที่ใช้ไม่ได้** มีคำเตือนเป็นส่วนใหญ่ แทนที่จะถูกข้ามไปเฉยๆ
- **ถามว่าใครมากที่สุด** ได้ชื่อมาพร้อมตัวเลข เมื่อ AI ใส่คำใบ้
- **ทำได้เพิ่ม:** ค่ามัธยฐาน และยอดจากสองตารางที่มีรหัสตรงกัน เช่น จำนวนอยู่ชีตหนึ่ง ราคาอยู่อีกชีต เมื่อ AI ใส่คำใบ้
- **ถามช่วงวันที่ แยกตามสองคอลัมน์ หรือคูณสองคอลัมน์** ได้ผลถูกแม้ไม่มีคำใบ้
- **ตาราง 300,000 แถว** จาก 128 วินาที เหลือ 15 วินาที และโทเคนต่อข้อที่ถูกลดลง 22 ถึง 42% เมื่อมีคำใบ้

![ข้อสอบล็อกสามชุด ผิดไม่เตือนจาก 80 เหลือ 4 จาก 90 เหลือ 0 และจาก 27 เหลือ 0](docs/images/exam21-th.png)

เราแต่งข้อสอบและล็อกไว้ก่อนแก้โค้ด ผลนี้วัดสิ่งที่โค้ดเตรียมให้ AI [รายละเอียด](docs/details.md#ใหม่ใน-21)

**ถาม AI จริง 60 ข้อใหม่ที่ล็อกไว้ก่อน** (2 ม.ค. 2027 ไฟล์ที่แต่งขึ้น AI หนึ่งตัว)

![ถามจริง 60 ข้อ 2.0 ถูก 26 ผิดไม่เตือน 8 รุ่น 2.1 ถูก 48 ผิดไม่เตือน 1](docs/images/live21-th.png)

- โทเคนรับเข้าลดลง 39% จาก 85,918 เหลือ 52,679
- ดีขึ้นในเรื่องที่ตั้งใจแก้ คำถามทั่วไป 21 ข้อได้เท่าเดิม และมี 2 ข้อที่ 2.0 ตอบถูกแต่ 2.1 บอกว่าตอบไม่ได้
- ยังไม่ได้วัดกับ Claude จริงและเอกสารจริง

## ใหม่ใน 2.1: แปลหนังสือทั้งเล่ม (ทดลอง)

พิมพ์ `/thai-saver หนังสือ.docx แปลเป็นไทย` ใช้กับ .txt .md .docx และ .pdf

![ห้าขั้น: ตั้งชื่อก่อน แปลทีละช่วง โค้ดตรวจบรรทัดที่หาย AI อ่านทวนเฉพาะใน Claude Code และโค้ดแก้จุดที่พบ](docs/images/book-th.png)

- **ไม่มีบรรทัดหายเงียบ** ในทุกรอบที่สอบ ทุกบรรทัดมีเลขกำกับ ถ้าขาดจะถูกขอใหม่หรือบอกคุณ
- **หยุดกลางทางแล้วทำต่อได้** โดยไม่แปลส่วนเดิมซ้ำ
- **ผิดน้อยลง:** 2 จาก 105 บรรทัดที่สุ่มตรวจ ส่วนการให้ AI ตัวเดียวกันแปลทั้งไฟล์ในครั้งเดียวผิด 12
- **แต่ใช้โทเคนราว 2 เท่า** (159,454 กับ 79,891) และส่ง 189 คำขอแทน 3 ถ้าต้องการประหยัด ให้ AI แปลทั้งไฟล์ตรงๆ
- **ยังทดลองอยู่** เพราะไม่ผ่านเกณฑ์เรื่องโทเคน และชื่อในบทความตรง 44 จาก 49 แบบที่ Claude Code ใช้แปลเองยังไม่ได้สอบ

ผู้ตรวจคือผู้ช่วย AI ของโปรเจค ไม่ใช่นักแปล งานสำคัญควรให้คนอ่านก่อน [ผลรายรอบ](docs/details.md#แปลหนังสือทั้งเล่ม)

## เทียบกับเครื่องมืออื่น

เครื่องมือ T คือเครื่องมือตารางสำหรับ AI อีกตัว เราไม่ระบุชื่อ ทั้งสองฝั่งได้รับความเข้าใจคำถามที่ถูกต้องไว้ก่อน และไม่ได้ถาม AI จริง

| | thai saver 2.1 | T ใช้ตรงๆ | T ใช้อย่างระวัง |
|---|---|---|---|
| **ไฟล์ไทยแบบที่ใช้จริง 162 ข้อ** ถูก / ผิดไม่เตือน | **154 / 0** | 76 / 78 | 132 / 30 |
| **SQUALL 3,088 ข้อ** ถูก / ผิดไม่เตือน | 2,928 / **6** | 2,595 / 437 | **2,933** / 100 |
| **งานวิเคราะห์ 72 ข้อ** ถูก / ผิดไม่เตือน | 64 / **0** | 68 / 4 | **72 / 0** |
| ตาราง 300,000 แถว (วัดคนละเครื่อง) | 15 วินาที | **3.8 วินาที** | |

- **เราดีกว่า:** ผิดโดยไม่เตือนน้อยกว่า และใช้โทเคนต่อข้อที่ถูกน้อยกว่า ถามไฟล์ละข้อใช้ 1,063 ถึง 1,213 เทียบ 13,620 ถึง 27,603 ถามสิบข้อในไฟล์เดียวใช้ 5,272 เทียบ 8,890 ต่อข้อ
- **T ดีกว่า:** งานวิเคราะห์ เช่น เลือกกลุ่มที่ยอดรวมเกินเกณฑ์ และความเร็ว
- **ไม่เป็นกลางทั้งหมด:** เราสร้างข้อสอบ 162 กับ 72 ข้อเอง และใช้ผลรอบแรกกับ SQUALL เลือกสิ่งที่จะแก้

## เทียบกับการส่งทั้งไฟล์ให้ AI

ถาม AI จริงสองตัว คำถามเดียวกัน 100 ข้อ ทั้งสองวิธี เมื่อ 1 ม.ค. 2027 วัดกับรุ่น 2.0

![ผลของ 100 ข้อ: X ส่งทั้งไฟล์ ถูก 82 ผิดไม่เตือน 16, X ผ่าน thai saver ถูก 79 ผิดไม่เตือน 3, Y ส่งทั้งไฟล์ ถูก 75 ผิดไม่เตือน 21, Y ผ่าน thai saver ถูก 79 ผิดไม่เตือน 8](docs/images/hundred-th.png)

| | X ทั้งไฟล์ | X thai saver | Y ทั้งไฟล์ | Y thai saver |
|---|---|---|---|---|
| ถูก จาก 100 | 82 | 79 | 75 | 79 |
| ผิดโดยไม่เตือน | 16 | **3** | 21 | **8** |
| โทเคนรับเข้า | 1,106,245 | **177,705** | 1,495,481 | **239,793** |
| **ตารางไทยใหญ่** ถูก จาก 20 | 6 | **16** | 7 | **16** |
| **เอกสารไทย** ถูก จาก 45 | **45** | 41 | **44** | 43 |
| **ตารางเล็กอังกฤษ** ถูก จาก 35 | **31** | 22 | **24** | 20 |

- **ใช้โทเคนรับเข้าน้อยลง 84%** และคำตอบที่ผิดโดยไม่เตือนลดลงชัดเจน
- **ยังสรุปไม่ได้ว่าตอบถูกมากกว่า** คะแนนรวมคลาดเคลื่อนได้ราว 8 ข้อ
- **ตารางเล็กควรส่งทั้งไฟล์** thai saver ตอบถูกน้อยกว่าและใช้โทเคนมากกว่า

X กับ Y ใช้เทียบสองวิธี ไม่ได้จัดอันดับ AI ตารางไทยใหญ่เราแต่งขึ้นเอง [วิธีวัดและสาเหตุที่ผิด](docs/details.md#ถามจริง-100-ข้อ-1-มค-2027)

## เทียบกับรุ่นก่อน

วัดกับชุดทดสอบสากล XQuAD, iapp-wiki-qa และ SQUALL เมื่อ 1 ถึง 2 ม.ค. 2027 เป็นผลของสิ่งที่โค้ดเตรียมให้ AI ไม่ใช่คะแนนคำตอบของ AI

| | 1.7 | 2.0 | 2.1 |
|---|---|---|---|
| **ตาราง 3,088 ข้อ** โค้ดคำนวณถูกเอง | 288 | **382** | **382** |
| ผิดหรือขาดโดยไม่เตือน | 72 | 11 | **10** |
| คำนวณถูกเมื่อ AI ใส่คำใบ้ถูกทุกข้อ | ใช้ไม่ได้ | 2,217 | **2,928** |
| **Word 4,823 ข้อ** ส่วนที่ส่งมีคำตอบ | 4,766 | **4,811** | เท่าเดิม |
| โทเคนต่อข้อ | **3,530** | 4,750 | |
| **.txt 5,787 ข้อ** ส่วนที่ส่งมีคำตอบ | 5,319 | **5,703** | เท่าเดิม |
| โทเคนต่อข้อ | **846** | 5,130 | |

ข้อที่เหลือของตารางส่วนใหญ่โค้ดส่งข้อมูลให้ AI คิดเอง ส่วน 2,928 เป็นเพดาน เพราะคำใบ้มาจากเฉลย ใช้จริงจะได้น้อยกว่านี้ [กราฟและวิธีวัด](docs/details.md#ชุดทดสอบสากล-1-มค-2027)

## ควรรู้ก่อนโหลด

- **ยังมียอดผิดที่ไม่เตือน** เช่น ช่องหน่วยชื่อ บรรจุภัณฑ์ ทำให้กล่องกับขวดถูกรวมเป็นเลขเดียว หรือคอลัมน์ที่ถามมีคำเกินครึ่ง แล้วได้ยอดของคอลัมน์อื่นแทน ตัวเลขสำคัญต้องเทียบกับไฟล์เสมอ
- **คำถามบางแบบยังถูกเข้าใจผิดโดยไม่เตือน** เช่น ถามว่าใครมีรายการที่แพงที่สุด อาจได้ยอดรวมของแต่ละคนแทนราคาของรายการนั้น
- **CSV ที่เขียน 1,200 โดยไม่มีเครื่องหมายคำพูด** ยังได้ยอดผิดโดยไม่เตือน
- **งานแปลได้ไฟล์ข้อความ** การคงรูปแบบ EPUB หรือหน้า PDF เดิมยังทดลองอยู่ ไม่อยู่ในรุ่นนี้
- **คุ้มกับไฟล์ยาว** ไฟล์สั้นใช้โทเคนมากกว่าส่งทั้งไฟล์ 2.0 ใช้มากกว่า 1.7 อยู่ 22 ถึง 36% และ 2.1 ส่งข้อความจากตารางมากกว่า 2.0 อยู่ 4 ถึง 20% แต่คำสั่งประจำใน Claude Code สั้นลงราวครึ่งหนึ่ง
- **ยังสรุปไม่ได้ว่าตอบถูกกว่า 1.7** ได้ 58 เทียบกับ 55 จาก 72 คำตอบ ที่เห็นชัดกว่าคือเตือนคำตอบที่ถูกอยู่แล้วน้อยลง จาก 17 เหลือ 7
- **ตัวเลขที่เทียบกับ 1.7 ในสองข้อนี้วัดก่อนการแก้ล่าสุด** โดยใช้ AI สองตัวที่ไม่ใช่ Claude กับไฟล์ที่แต่งขึ้น
- **อย่าใช้ไฟล์ส่วนตัวหรือข้อมูลลูกค้ากับ AI ตัวอื่น** ส่วนของไฟล์จะถูกส่งไปถึงบริษัทนั้น

## เงื่อนไข

ใช้ส่วนตัว เรียน ทดลอง โรงเรียน องค์กรการกุศล และหน่วยงานรัฐ ใช้ได้เลย ส่วนร้านค้าและบริษัท รวมถึงใช้กับสต็อกร้านตัวเอง หรือนำไปขาย ต้อง[ขอก่อน](https://github.com/bunnawich4725-hub/thai-saver/issues) สรุปใน [NOTICE.md](NOTICE.md) ฉบับเต็มคือ [PolyForm Noncommercial 1.0.0](LICENSE.md)

## รายงานฉบับเต็ม / Full report

กดที่ปกเพื่ออ่าน การทำงาน ทฤษฎี ผลทดลอง และข้อจำกัดทั้งหมด / *Press a cover to read.*

| ภาษาไทย | English |
|---|---|
| [<img src="docs/images/cover-th.jpg" width="200" alt="ปกรายงาน thai saver 2.1 ภาษาไทย">](docs/thai-saver-2.1-report-th.pdf) | [<img src="docs/images/cover-en.jpg" width="200" alt="Cover of the thai saver 2.1 report in English">](docs/thai-saver-2.1-report-en.pdf) |

อ่านเพิ่ม: [รายละเอียด ผลเทียบ และประวัติรุ่น](docs/details.md) · [White Paper](docs/whitepaper/thai-saver-white-paper-2.0.md)

---

## English

Ask about Thai files without the AI reading all of them. Code on your computer reads, selects and calculates first, then sends the AI only what the question needs. Questions and answers are in Thai.

![Six steps: you ask in Thai, code reads the file, selects or calculates, adds warnings, the AI answers, and code checks again with AIs other than Claude Code](docs/images/pipe-en.png)

Made by **Bunnawich** · free, **not for business use**

**[⬇ Download 2.1](https://github.com/bunnawich4725-hub/thai-saver/releases/latest)** · **[Full report (PDF)](docs/thai-saver-2.1-report-en.pdf)** · [Earlier version 1.7](https://github.com/bunnawich4725-hub/thai-saver/releases/tag/demo-1.7)

### What it does

- **Tables:** totals, stock value and profit, by group, by month or for chosen items.
- **Word and PDF:** the answer names its page or heading.
- **Whole files:** summarise, translate or label every row.
- **New (trial):** one total from several files, and use with other AI programs.

### Start

You need Python 3.8 or newer. Download the .zip under Assets and unzip it to get the folder `thai-saver`.

| Use with | Install | Ask |
|---|---|---|
| Claude Code | Move the folder into `.claude/skills/` in your user folder | `/thai-saver stock.xlsx ตัวไหนใกล้หมด` |
| Gemini CLI | Run `python3 thai-saver/scripts/agent.py install` | `/thai stock.xlsx ตัวไหนใกล้หมด` |
| Codex | The same command | `$thai-saver stock.xlsx ตัวไหนใกล้หมด` |
| Copilot CLI, Cursor, Antigravity | The same command | `ใช้ thai-saver stock.xlsx ตัวไหนใกล้หมด` |

The example asks which items are running low. On Windows type `python` instead of `python3`. Restart the program before use, and delete any older `thai-saver` folder first. Only Gemini CLI was tried with a live AI among the other programs.

### New in 2.1: totals that were wrong without a warning

- **Copied sheets** are not counted twice, and **baht and dollars** in one file get a total each.
- **A minus sign at the end,** as in `1,250.00-`, is read as minus. If it is not clear, the figure is left out and you are told.
- **Conditions that cannot be used** now mostly bring a warning instead of being skipped.
- **"Who has the most"** gives the name with the figure, when the AI adds a hint.
- **New figures:** the median, and totals that need two tables with a shared code, such as quantities in one sheet and prices in another, when the AI adds a hint.
- **A span of days, two group columns or a product of two columns** now come out right without a hint.
- **A table of 300,000 rows** takes 15 seconds, down from 128, and tokens per right answer fell by 22 to 42% with hints.

![Three locked exams: silent errors fell from 80 to 4, from 90 to 0 and from 27 to 0](docs/images/exam21-en.png)

We wrote the questions and locked them before changing the code. This measures what code prepares for the AI. [Details](docs/details.md#new-in-21)

**60 new live questions, locked first** (2 January 2027, made-up files, one AI)

![60 live questions: 2.0 had 26 right and 8 silently wrong, 2.1 had 48 right and 1 silently wrong](docs/images/live21-en.png)

- Input tokens fell by 39%, from 85,918 to 52,679.
- The gain is in what we meant to mend. 21 ordinary questions stayed the same, and 2 that 2.0 got right, 2.1 says it cannot answer.
- Not yet measured with live Claude or real documents.

### New in 2.1: whole books translated (experimental)

Type `/thai-saver book.docx แปลเป็นไทย` (translate into Thai). It works with .txt, .md, .docx and .pdf.

![Five steps: names first, translate part by part, code checks for missing lines, the AI reads again only inside Claude Code, and code mends what was found](docs/images/book-en.png)

- **No line was lost silently** in any exam round. Every line has a number, and a missing one is asked for again or reported.
- **It can stop and go on** without translating the same part twice.
- **Fewer errors:** 2 wrong of 105 lines read, against 12 when the same AI translated the whole file at once.
- **But about twice the tokens** (159,454 against 79,891) and 189 requests instead of 3. To save tokens, have the AI translate the whole file directly.
- **Still an experiment:** it missed our limits for tokens and for names in the article (44 of 49 kept), and the way Claude Code translates by itself has not been examined.

The grader was the project's AI assistant, not a translator. Have a person read important work. [Results by round](docs/details.md#whole-books)

### Against another tool

Tool T is another table tool for AIs, which we do not name. Both sides were given a right understanding of each question, and no live AI was asked.

| | thai saver 2.1 | T, plain use | T, careful use |
|---|---|---|---|
| **Real-life Thai file shapes, 162:** right / silently wrong | **154 / 0** | 76 / 78 | 132 / 30 |
| **SQUALL, 3,088:** right / silently wrong | 2,928 / **6** | 2,595 / 437 | **2,933** / 100 |
| **Analysis jobs, 72:** right / silently wrong | 64 / **0** | 68 / 4 | **72 / 0** |
| Table of 300,000 rows (different machines) | 15 seconds | **3.8 seconds** | |

- **We do better** on silent errors, and on tokens: 1,063 to 1,213 per right answer against 13,620 to 27,603 with one question per file, and 5,272 against 8,890 per question with ten on one file.
- **T does better** on analysis such as choosing groups whose total passes a limit, and on speed.
- **Not fully neutral:** we made the 162 and 72 questions, and used the first results and SQUALL to choose what to mend.

### Against sending the whole file

Two live AIs answered the same 100 questions both ways on 1 January 2027, with version 2.0.

![Results of 100 questions: X whole file 82 right, 16 silently wrong; X thai saver 79 and 3; Y whole file 75 and 21; Y thai saver 79 and 8](docs/images/hundred-en.png)

| | X, whole file | X, thai saver | Y, whole file | Y, thai saver |
|---|---|---|---|---|
| Right, of 100 | 82 | 79 | 75 | 79 |
| Wrong without a warning | 16 | **3** | 21 | **8** |
| Input tokens | 1,106,245 | **177,705** | 1,495,481 | **239,793** |
| **Large Thai tables:** right, of 20 | 6 | **16** | 7 | **16** |
| **Thai documents:** right, of 45 | **45** | 41 | **44** | 43 |
| **Small English tables:** right, of 35 | **31** | 22 | **24** | 20 |

- **84% fewer input tokens,** and clearly fewer wrong answers without a warning.
- **Not shown to be right more often.** The totals may be off by about 8 questions.
- **Send small tables whole.** There thai saver was right less often and used more tokens.

X and Y are for comparing the two ways, not for ranking AIs. We made up the large Thai tables ourselves. [Method and causes of errors](docs/details.md#100-live-questions-1-jan-2027)

### Against the earlier version

Public test sets XQuAD, iapp-wiki-qa and SQUALL, 1 and 2 January 2027. This measures what code prepares for the AI, not the AI's answers.

| | 1.7 | 2.0 | 2.1 |
|---|---|---|---|
| **Tables, 3,088 questions:** worked out right by code | 288 | **382** | **382** |
| Wrong or missing without a warning | 72 | 11 | **10** |
| Right when the AI's hint is correct every time | not available | 2,217 | **2,928** |
| **Word, 4,823 questions:** the answer is in what was sent | 4,766 | **4,811** | not changed |
| Tokens per question | **3,530** | 4,750 | |
| **.txt, 5,787 questions:** the answer is in what was sent | 5,319 | **5,703** | not changed |
| Tokens per question | **846** | 5,130 | |

For most other table questions code sends the data and the AI works it out. 2,928 is a ceiling, because the hints came from the answer key. Real use will give less. [Chart and method](docs/details.md#english)

### Know before you download

- **Some wrong totals still come without a warning.** For example, boxes and bottles are added into one figure when the unit column has a heading it does not know, such as บรรจุภัณฑ์. If more than half of the column you ask about is words, you may get the total of another column. Always check important figures against the file.
- **Some questions are still misread without a warning.** "Who has the single most expensive item" may come back as each person's total instead.
- **A CSV with 1,200 written without quotation marks** still gives a wrong total without a warning.
- **Translations come as a text file.** Keeping the shape of an EPUB or of PDF pages is still a trial and not in this version.
- **It pays off on long files.** Short files cost more tokens than sending the whole file, 2.0 uses 22 to 36% more than 1.7, and 2.1 sends 4 to 20% more text from tables than 2.0, while its standing orders in Claude Code are about half as long.
- **It is not shown to be right more often than 1.7:** 58 against 55 of 72 answers. The clearer gain is fewer warnings on answers that were right, 7 instead of 17.
- **The comparisons with 1.7 in the last two points were measured before the latest changes,** with two AIs other than Claude and made-up files.
- **Do not use private or customer files with another AI.** Parts of the file go to that company.

### Terms

Personal use, study, experiments, schools, charities and government need no permission. Shops and companies, your own shop's stock included, and anyone selling it [ask first](https://github.com/bunnawich4725-hub/thai-saver/issues). Full text: [PolyForm Noncommercial 1.0.0](LICENSE.md).

More: [details, comparison and changelog](docs/details.md#english) · [White Paper](docs/whitepaper/thai-saver-white-paper-2.0.md)
