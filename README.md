# thai saver Demo 2.0

ถามเรื่องในไฟล์ภาษาไทย โดย AI ไม่ต้องอ่านทั้งไฟล์ โค้ดในเครื่องของคุณอ่าน คัด และคำนวณให้ก่อน แล้วส่งให้ AI เฉพาะส่วนที่ต้องใช้

จัดทำโดย **Bunnawich** · ใช้ฟรี **ห้ามใช้ในธุรกิจ** · **[English](#english)**

**[⬇ ดาวน์โหลด 2.0](https://github.com/bunnawich4725-hub/thai-saver/releases/latest)** · **[อ่านฉบับเต็ม (PDF)](docs/thai-saver-2.0-report-th.pdf)** · [คู่มือ](thai-saver/README.md) · [รุ่นก่อน 1.7](https://github.com/bunnawich4725-hub/thai-saver/releases/tag/demo-1.7)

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

## เทียบกับรุ่นก่อน

วัดกับชุดทดสอบสากล XQuAD, iapp-wiki-qa และ SQUALL เมื่อ 1 ม.ค. 2027 เป็นผลของสิ่งที่โค้ดเตรียมให้ AI ไม่ใช่คะแนนคำตอบของ AI

| | 1.7 | 2.0 |
|---|---|---|
| **ตาราง 3,088 ข้อ** โค้ดคำนวณถูกเอง | 288 | **382** |
| ผิดหรือขาดโดยไม่เตือน | 72 | **11** |
| คำนวณถูกเมื่อ AI ใส่คำใบ้ถูกทุกข้อ | ใช้ไม่ได้ | **2,217** |
| **Word 4,823 ข้อ** ส่วนที่ส่งมีคำตอบ | 4,766 | **4,811** |
| โทเคนต่อข้อ | **3,530** | 4,750 |
| **.txt 5,787 ข้อ** ส่วนที่ส่งมีคำตอบ | 5,319 | **5,703** |
| โทเคนต่อข้อ | **846** | 5,130 |

ข้อที่เหลือของตารางส่วนใหญ่โค้ดส่งข้อมูลให้ AI คิดเอง ส่วน 2,217 เป็นเพดาน เพราะคำใบ้มาจากเฉลย ใช้จริงจะได้น้อยกว่านี้ [กราฟและวิธีวัด](docs/details.md#ชุดทดสอบสากล-1-มค-2027)

## ควรรู้ก่อนโหลด

- **รายงาน PDF เขียนก่อนชุดที่ 3** ของใหม่ในชุดนี้ดูได้ที่[ประวัติรุ่น](docs/details.md#รุ่นที่ผ่านมา--changelog)
- **ยังมียอดผิดที่ไม่เตือน** เช่น ช่องหน่วยชื่อ บรรจุภัณฑ์ ทำให้กล่องกับขวดถูกรวมเป็นเลขเดียว ตัวเลขสำคัญต้องเทียบกับไฟล์เสมอ
- **คุ้มกับไฟล์ยาว** ไฟล์สั้นใช้โทเคนมากกว่าส่งทั้งไฟล์ และ 2.0 ใช้มากกว่า 1.7 อยู่ 22 ถึง 36%
- **ยังสรุปไม่ได้ว่าตอบถูกกว่า 1.7** ได้ 58 เทียบกับ 55 จาก 72 คำตอบ ที่เห็นชัดกว่าคือเตือนคำตอบที่ถูกอยู่แล้วน้อยลง จาก 17 เหลือ 7
- **ตัวเลขสองข้อนี้วัดก่อนการแก้ล่าสุด** โดยใช้ AI สองตัวที่ไม่ใช่ Claude กับไฟล์ที่แต่งขึ้น
- **อย่าใช้ไฟล์ส่วนตัวหรือข้อมูลลูกค้ากับ AI ตัวอื่น** ส่วนของไฟล์จะถูกส่งไปถึงบริษัทนั้น

## เงื่อนไข

ใช้ส่วนตัว เรียน ทดลอง โรงเรียน องค์กรการกุศล และหน่วยงานรัฐ ใช้ได้เลย ส่วนร้านค้าและบริษัท รวมถึงใช้กับสต็อกร้านตัวเอง หรือนำไปขาย ต้อง[ขอก่อน](https://github.com/bunnawich4725-hub/thai-saver/issues) สรุปใน [NOTICE.md](NOTICE.md) ฉบับเต็มคือ [PolyForm Noncommercial 1.0.0](LICENSE.md)

## รายงานฉบับเต็ม / Full report

กดที่ปกเพื่ออ่าน การทำงาน ทฤษฎี ผลทดลอง และข้อจำกัดทั้งหมด / *Press a cover to read.*

| ภาษาไทย | English |
|---|---|
| [<img src="docs/images/cover-th.jpg" width="200" alt="ปกรายงาน thai saver 2.0 ภาษาไทย">](docs/thai-saver-2.0-report-th.pdf) | [<img src="docs/images/cover-en.jpg" width="200" alt="Cover of the thai saver 2.0 report in English">](docs/thai-saver-2.0-report-en.pdf) |

อ่านเพิ่ม: [รายละเอียด ผลเทียบ และประวัติรุ่น](docs/details.md) · [White Paper](docs/whitepaper/thai-saver-white-paper-2.0.md)

---

## English

Ask about Thai files without the AI reading all of them. Code on your computer reads, selects and calculates first, then sends the AI only what the question needs. Questions and answers are in Thai.

![Six steps: you ask in Thai, code reads the file, selects or calculates, adds warnings, the AI answers, and code checks again with AIs other than Claude Code](docs/images/pipe-en.png)

Made by **Bunnawich** · free, **not for business use**

**[⬇ Download 2.0](https://github.com/bunnawich4725-hub/thai-saver/releases/latest)** · **[Full report (PDF)](docs/thai-saver-2.0-report-en.pdf)** · [Earlier version 1.7](https://github.com/bunnawich4725-hub/thai-saver/releases/tag/demo-1.7)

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

### Against the earlier version

Public test sets XQuAD, iapp-wiki-qa and SQUALL, 1 January 2027. This measures what code prepares for the AI, not the AI's answers.

| | 1.7 | 2.0 |
|---|---|---|
| **Tables, 3,088 questions:** worked out right by code | 288 | **382** |
| Wrong or missing without a warning | 72 | **11** |
| Right when the AI's hint is correct every time | not available | **2,217** |
| **Word, 4,823 questions:** the answer is in what was sent | 4,766 | **4,811** |
| Tokens per question | **3,530** | 4,750 |
| **.txt, 5,787 questions:** the answer is in what was sent | 5,319 | **5,703** |
| Tokens per question | **846** | 5,130 |

For most other table questions code sends the data and the AI works it out. 2,217 is a ceiling, because the hints came from the answer key. Real use will give less. [Chart and method](docs/details.md#english)

### Know before you download

- **The PDF report was written before the third set.** What is new is in the [changelog](docs/details.md#รุ่นที่ผ่านมา--changelog).
- **Some wrong totals still come without a warning.** For example, boxes and bottles are added into one figure when the unit column has a heading it does not know, such as บรรจุภัณฑ์. Always check important figures against the file.
- **It pays off on long files.** Short files cost more tokens than sending the whole file, and 2.0 uses 22 to 36% more than 1.7.
- **It is not shown to be right more often than 1.7:** 58 against 55 of 72 answers. The clearer gain is fewer warnings on answers that were right, 7 instead of 17.
- **The figures in the last two points were measured before the latest changes,** with two AIs other than Claude and made-up files.
- **Do not use private or customer files with another AI.** Parts of the file go to that company.

### Terms

Personal use, study, experiments, schools, charities and government need no permission. Shops and companies, your own shop's stock included, and anyone selling it [ask first](https://github.com/bunnawich4725-hub/thai-saver/issues). Full text: [PolyForm Noncommercial 1.0.0](LICENSE.md).

More: [details, comparison and changelog](docs/details.md#english) · [White Paper](docs/whitepaper/thai-saver-white-paper-2.0.md)
