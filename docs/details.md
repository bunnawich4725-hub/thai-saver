# thai saver 2.0: รายละเอียด / Details

หน้านี้คือเนื้อหาเต็มที่เคยอยู่ในหน้าแรก เริ่มใช้งานให้ดู[หน้าแรก](../README.md) วิธีใช้ทุกคำสั่งอยู่ใน[คู่มือ](../thai-saver/README.md) / *The full text that used to be the front page. To start, see the [front page](../README.md#english).*

หน้านี้มี: [ทำงานอย่างไร](#ทำงานอย่างไร) · [ทฤษฎี](#ทฤษฎี) · [จุดเด่น](#จุดเด่นของ-20) · [จุดอ่อน](#จุดอ่อนของ-20) · [เทียบรุ่น](#เทียบรุ่น) · [ใช้กับบริการ AI ตัวอื่น](#ใช้กับ-ai-ตัวอื่น-ทดลอง) · [English](#english) · [รุ่นที่ผ่านมา](#รุ่นที่ผ่านมา--changelog) · [ทดสอบเอง](#ทดสอบเอง)

## ทำอะไรได้บ้าง / What it does

- **ถามจากไฟล์:** ราคา สต็อก รายชื่อ หรือกฎในคู่มือและสัญญา พิมพ์ถามเป็นภาษาไทยได้เลย
- **คำนวณ:** ยอดรวม มูลค่าสต็อก กำไร ของหมด ของใกล้หมด และรวมยอดแยกตามผู้ขายหรือหมวด
- **ถามเฉพาะบางรายการ:** เช่น "มูลค่าสต็อกของวีออส" "ยกเว้นผ้าเบรก" หรือ "ไม่ใช่ของเจริญยนต์"
- **ถามตามวันที่:** เช่น "ยอดขายเดือน พ.ย. 69" "ไตรมาส 3" "7 วันที่ผ่านมา" หรือ "ยอดขายรายเดือน"
- **ถามเป็นช่วง:** เช่น "ราคา 100 ถึง 700" "ไม่เกิน 2 พัน" หรือ "แพงกว่าหมื่นห้า"
- **ถามจาก Word และ PDF:** เช่น "ลาป่วยกี่วันต้องมีใบรับรองแพทย์" "ข้อ 12 ว่าอย่างไร" หรือ "งบรวมทุกสาขา" คำตอบบอกหน้าหรือหัวข้อที่มา
- **สรุปหรือแปลทั้งไฟล์:** ให้โมเดลที่ถูกกว่าทำ แล้วเก็บเป็นไฟล์ใหม่ให้
- **แปลแล้วคงรูปแบบ:** .epub .docx .srt .vtt ได้ไฟล์ชนิดเดิม และ .pdf ได้ PDF ที่รูป เส้น สี และสูตรอยู่ตามเดิม ใช้ได้เมื่อแปลเป็นไทยหรือภาษาอักษรละติน เพิ่มคำว่า สองภาษา จะได้ต้นฉบับคู่กับคำแปล จุดที่วางไม่ได้คงต้นฉบับไว้ บอกเลขหน้า และมีคำแปลครบในไฟล์ .md ข้างๆ PDF ที่เป็นภาพสแกนหรือสร้างมาแปลกๆ จะได้เป็น .md
- **แยกหมวดทีละแถว:** เช่น แยกรีวิวเป็น สินค้า ราคา จัดส่ง แล้วเก็บเป็น result.csv
- **ถามยอดเดียวจากหลายไฟล์ (ทดลอง):** เช่น ยอดขายที่แยกไฟล์ตามเดือน ใช้กับตารางที่หัวคอลัมน์ชุดเดียวกัน ไฟล์ที่ซ้ำ เหลื่อมกัน หรือใช้คนละหน่วย จะไม่ให้ยอดรวมและบอกเหตุผล
- **ไฟล์ที่อ่านได้:** .xlsx .xlsm .xlsb .xls .ods .csv .tsv .docx .pptx .pdf .epub .srt .vtt .txt .md .json .jsonl

## ทำงานอย่างไร

โค้ดในเครื่องของคุณอ่านไฟล์ก่อน แล้วส่งเฉพาะส่วนที่คำถามต้องใช้ให้ AI

![หกขั้นตอน: ถามเป็นภาษาไทย โค้ดอ่านไฟล์ โค้ดเลือกหรือคำนวณ โค้ดใส่คำเตือน AI ตอบ และโค้ดตรวจคำตอบเมื่อใช้กับ AI ตัวอื่น](images/how-it-works.png)

- **ตาราง:** โค้ดบวกและคูณให้ แล้วส่งผลพร้อมบอกว่านับแถวไหน AI จึงไม่ต้องคิดเลขเองในเรื่องที่โค้ดคำนวณได้
- **เอกสาร:** ฉบับสั้นส่งทั้งฉบับ ฉบับยาวส่งเฉพาะส่วนที่ใกล้คำถามที่สุด ราว 4,000 โทเคน พร้อมบอกหน้าหรือหัวข้อ
- **คำใบ้:** AI เติมคำที่เอกสารน่าจะใช้ได้ เช่น ถามว่า "ใครคุม" เติม "หัวหน้า ผู้รับผิดชอบ" แล้วโค้ดค้นด้วยคำนั้น
- **คำเตือน:** ถ้าหาชื่อไม่เจอ ใช้เงื่อนไขไม่ได้ หรือข้อมูลอาจไม่ครบ โค้ดเขียนเตือนไว้ให้ AI บอกคุณ

### ช่องหลังเครื่องหมาย //

AI เขียนต่อท้ายคำถามได้ว่าเข้าใจอะไร แล้วโค้ดคำนวณตามนั้น เช่น

`parts.csv ผ้าเบรกวีออสเหลือกี่ชุด // ขอ=คงเหลือ เฉพาะ=ผ้าเบรก,วีออส ไม่นับ=ของเทียบ`

- ช่องที่มี: `ขอ=` ตัวเลขที่ต้องการ `เฉพาะ=` แถวที่เอา `ไม่นับ=` แถวที่ตัดออก `แยก=` แยกยอดตามอะไร `เทียบ=` เทียบสองอย่าง
- นับเฉพาะแถวที่ตรงทั้งคำถามและช่อง ช่องไม่ทำให้คำถามกว้างขึ้น คำตอบบอกว่าคำถามเลือกกี่แถว และช่องเลือกอะไร
- ใส่ชื่อแค่บางส่วนได้ เช่น วีออส หรือ ของเทียบ ระบบบอกว่าตรงกี่ชื่อกี่แถว ถ้าคำนั้นอยู่ในหลายคอลัมน์จะถามกลับ
- คำถามกับช่องขัดกัน หรือมีคำที่อาจเป็นเงื่อนไขแต่ใช้ไม่ได้ เช่น "ใกล้หมด" ในไฟล์ที่ไม่มีจุดสั่งซื้อ ระบบจะเตือนหรือไม่ให้ยอด

## ทฤษฎี

ห้าข้อที่ใช้ตัดสินใจตอนออกแบบ สูตรและที่มาเต็มอยู่ใน [White Paper](whitepaper/thai-saver-white-paper-2.0.md)

1. **ภาษาไทยกินโทเคนมากกว่า:** บทความเดียวกัน 48 เรื่อง ฉบับไทยใช้โทเคน 1.94 เท่าของฉบับอังกฤษ (ชุดข้อมูล XQuAD ตัวนับ o200k, 28 ธ.ค. 2026)
2. **ส่งน้อยแต่ตรง ดีกว่าส่งหมด:** งานวิจัยพบว่า AI ใช้ข้อมูลที่อยู่กลางข้อความยาวๆ ได้ไม่ดีเท่าต้นหรือท้าย (Liu และคณะ อ้างอิงใน White Paper)
3. **งานคิดเลขเป็นของโค้ด:** โค้ดบวกกี่แถวก็ได้ผลเดิมทุกครั้ง AI มีหน้าที่เข้าใจคำถามและเรียบเรียงคำตอบ
4. **ผิดเงียบอันตรายที่สุด:** คำตอบที่ผิดแต่ไม่เตือน เกิดจากสองทาง คือโค้ดส่งข้อมูลไม่ครบแล้วไม่บอก กับ AI อ่านข้อมูลที่ครบแล้วแต่ตอบผิด โค้ดลดได้เฉพาะทางแรก จึงไม่มีทางถูกครบทุกข้อ
5. **มีจุดคุ้มทุน:** ไฟล์ต้องยาวกว่าส่วนที่เลือกส่ง จึงจะประหยัด ในการวัดของเรา จุดนี้อยู่ราว 3,200 ถึง 4,700 โทเคนสำหรับเอกสาร (28 ธ.ค. 2026)

โปรเจคนี้ให้คำตอบที่ถูกมาก่อนการประหยัด รุ่น 2.0 จึงยอมใช้โทเคนเพิ่ม เพื่อส่งข้อความรอบคำตอบมากขึ้นและตรวจคำตอบเพิ่ม

## จุดเด่นของ 2.0

**ทุกการใช้งาน รวมถึงใน Claude Code**

- **อ่านตารางได้หลายแบบขึ้น:** หัวหลายแถว วันเรียงเป็นคอลัมน์ และชีตแยกเดือน ถ้าอ่านหัวไม่ออกจะบอก
- **ถามเลขข้อในข้อสอบได้ตรงขึ้น:** ถามว่าข้อ 1 ถามอะไร รุ่น 1.7 ส่งข้อความผิดส่วน รุ่น 2.0 ส่งข้อ 1 พร้อมเฉลย
- **แก้ยอดที่ 1.7 ให้ผิดโดยไม่เตือน:** เช่น ถามมูลค่าสต็อกในตารางที่หัวช่องเขียนว่า จำนวน หรือ Qty แล้วได้แค่ผลบวกของราคา
- **หน่วยปนกันไม่ถูกรวมเป็นเลขเดียว:** ถ้าช่องหน่วยมีทั้งชิ้นและลิตร จะได้ยอดแยกตามหน่วย เช่น 12 ชิ้น กับ 5 ลิตร ส่วนยอดเงินยังรวมกันได้ รุ่น 1.7 รวมเป็น 17 โดยไม่เตือน
- **AI บอกได้ว่าเข้าใจคำถามอย่างไร:** ผ่านช่องหลัง // แล้วโค้ดคำนวณตามนั้น
- **ไฟล์ยาวยังประหยัดมาก:** ระเบียบหนึ่งเล่มใช้เฉลี่ย 4,400 โทเคนต่อคำถาม เทียบกับราว 12,500 ถ้าส่งทั้งไฟล์ (วัดกับ AI ตัวอื่น 1 ม.ค. 2027)

**เมื่อใช้กับ AI ตัวอื่น**

ส่วนนี้มีโค้ดตรวจคำตอบ ซึ่งไม่ทำงานใน Claude Code ตัวเลขมาจากการถาม AI จริงสองตัว รวม 72 คำตอบต่อรุ่น (1 ม.ค. 2027)

- **ลังเลผิดๆ น้อยลง:** คำตอบที่ถูกแต่ขึ้นเตือนว่าไม่แน่ใจ ลดจาก 17 เหลือ 7
- **ถูกและไม่ลังเลมากขึ้น:** จาก 38 เป็น 51 คำตอบ
- **บอกแถวที่ใช้:** คำตอบจากตารางบอกว่ามาจากแถวไหน จึงเปิดไฟล์ตรวจตามได้

## จุดอ่อนของ 2.0

- **ใช้โทเคนมากกว่า 1.7:** มากกว่า 36% กับ AI ตัว A และ 22% กับ AI ตัว C ในการสอบ 1 ม.ค. 2027 ส่วนใน Claude Code ยังไม่ได้วัด
- **ยังมีคำตอบที่ผิดโดยไม่เตือน:** 9 จาก 72 คำตอบ (1.7 มี 12) ตัวเลขสำคัญต้องเทียบกับไฟล์เสมอ
- **ไฟล์สั้นไม่คุ้ม:** ไฟล์ไม่กี่แถวหรือไม่กี่หน้า ใช้โทเคนมากกว่าส่งทั้งไฟล์ และตารางเล็กตอบถูกน้อยกว่าด้วย ในการสอบเดียวกันเป็นแบบนี้ 4 จาก 7 ไฟล์
- **ยังไม่ได้สอบใหญ่กับ Claude จริงและเอกสารจริง:** ผลในหน้านี้ที่เทียบ 1.7 กับ 2.0 มาจาก AI ตัวอื่น ไฟล์เราแต่งขึ้นเอง และคำตอบตรวจโดยผู้ช่วย AI ของโปรเจค ไม่ใช่คนนอก
- **ชื่อเดือนที่เขียนไม่เหมือนกัน:** ถามว่า "พฤศจิกายน" แต่ชีตชื่อ "พ.ย. 69" อาจตอบว่าไม่มีข้อมูล ให้พิมพ์ชื่อเดือนตามชื่อชีต เช่น "ยอดขายรวม พ.ย. 69"
- **เทียบยอดรวมระหว่างกลุ่ม:** ถามว่า "สาขาไหนเหลือเยอะสุด" อาจได้แถวที่มากสุดแทนยอดรวมของสาขา ให้ถามว่า "รวมคงเหลือแยกตามสาขา"
- **ยอดรวมของคอลัมน์ในตารางหัวสองแถว:** เช่น เป้ากับจริง โค้ดรวมให้แค่สี่คอลัมน์แรก ที่เหลือ AI บวกเองซึ่งผิดได้
- **ช่องหน่วยที่ระบบยังไม่รู้จัก:** ถ้าช่องชื่อ นับเป็น หน่วยบรรจุ ชนิดหน่วย หรือ บรรจุภัณฑ์ มีช่องหน่วยสองช่อง (หน่วยซื้อ หน่วยขาย) หรือใช้แต่หน่วยที่ระบบไม่รู้จัก เช่น ปี๊บ ยอดยังรวมเป็นเลขเดียวโดยไม่เตือน เช่น 20 กล่อง + 30 ขวด + 5 กล่อง ได้ 55 ให้เหลือช่องหน่วยช่องเดียว ชื่อ หน่วยนับ ก่อนถาม
- **ไม่แปลงหน่วย:** กรัมกับกิโลกรัมแยกเป็นคนละยอด และตารางที่หน่วยปนกันใช้โทเคนมากขึ้น ไฟล์ 1,500 แถวที่มี 8 หน่วยเพิ่มจาก 68 เป็น 341
- **เอกสารยาวอาจได้ไม่ครบ:** ถ้าถามด้วยคำที่ไม่ตรงกับในเอกสารและไม่มีคำใบ้ ข้อสอบชุดหนึ่งขาดราวหนึ่งในสาม ส่วนใหญ่มีคำเตือนแต่ไม่ทุกข้อ (28 ธ.ค. 2026)
- **สิ่งที่เอกสารไม่ได้เขียนไว้:** อาจไม่เตือนว่าไม่มี
- **รวมแถวเดียวข้ามหลายวัน:** ตารางที่วันที่ 1 ถึง 30 เป็นคอลัมน์ โค้ดคำนวณให้แค่สี่วันแรก ที่เหลือ AI บวกเอง
- **คำว่า "เอาแต่ ก กับ ข":** อาจนับแค่ ก โดยไม่เตือน ให้ดูบรรทัดที่บอกว่านับแถวไหน
- **ข้อสอบ:** ถามว่า "มีกี่ข้อ" ต้องให้ AI อ่านทั้งไฟล์ และเฉลยที่เป็นตารางแยกไม่ถูกส่งมาพร้อมข้อ
- **หัวตารางบรรทัดเดียวใน .txt:** เช่น `[ไตรมาส 1: เป้า | จริง]` ชื่อคอลัมน์อาจเพี้ยน
- **งานทีละแถว สรุป และแปล:** แยกหมวด 160 แถวถูก 97.5 ถึง 99.4% ส่วนสรุปและแปล ระบบตรวจแค่ว่าตัวเลขครบ ไม่ได้ตรวจสำนวน
- **ไฟล์ที่อ่านไม่ได้:** PDF ที่สแกนหรือล็อก รูปภาพ .doc .ppt รุ่นเก่า .xls ก่อน Excel 5 และไฟล์ใส่รหัส ระบบจะบอกและไม่เดา
- **ไฟล์ที่แจกแจงของชุดเดียวกันหลายแบบ** เช่น ทั้งหมด ชาย และหญิงในคอลัมน์เดียว โค้ดให้ยอดแยกแต่ละแบบและไม่ให้ยอดรวม เมื่อแบบหนึ่งเท่ากับแบบอื่นรวมกันพอดีและมีอย่างน้อย 6 กลุ่ม เช่น 6 เดือน นอกจากนี้ยังนับซ้ำโดยไม่เตือน
- **ตัวเลขที่เขียนไม่เหมือนปกติ:** ราคา `12,50` หรือ `12 500` อ่านได้สองแบบ โค้ดจึงไม่คำนวณคอลัมน์นั้นและบอกเหตุผล ส่วน `12.500` ยังอ่านเป็นสิบสองจุดห้า
- **คอลัมน์ที่มีคำเกินครึ่ง:** เช่น "รอนับ" ถ้าไม่มีคำใบ้ อาจได้ยอดของคอลัมน์อื่นโดยไม่เตือน ให้ใส่ `ขอ=ชื่อคอลัมน์`
- **ยังผิดโดยไม่เตือน:** ตัวเลขที่ลบอยู่ท้าย เช่น `200-` ไฟล์ที่มีชีตสำเนาของข้อมูลเดิม และ CSV ที่เขียน 1,200 โดยไม่มีเครื่องหมายคำพูด ดูตารางที่ 9.1 ใน[รายงาน](thai-saver-2.0-report-th.pdf)
- **แถวยอดย่อยที่ไม่มีคำว่า "รวม" นำหน้า:** โค้ดดูจากผลบวกของแถวข้างบน ถ้าตรงตั้งแต่สองคอลัมน์จะไม่นับซ้ำ ถ้ามีหลักฐานแค่คอลัมน์เดียว โค้ดยังนับและขึ้น CHECK
- **ไฟล์ .txt ยาว:** ค้นแบบเดียวกับ Word พลาดน้อยลงมาก แต่ใช้ราว 5,100 โทเคนต่อคำถาม จากเดิมราว 850
- **ถามหลายไฟล์:** ใช้ได้เฉพาะตาราง ยังใช้ผ่าน `wrap.py` ไม่ได้ และยังจับฉบับร่างกับฉบับแก้ไม่ได้ถ้ายอดต่างกันและไม่มีเลขที่บิล
- **เงื่อนไขที่เป็นคำอาจถูกข้าม:** เช่น "เฉพาะงานแอร์ที่เสร็จแล้ว" โค้ดไม่กรองคำว่าเสร็จและไม่เตือน
- **เงื่อนไขว่าตัวเลข "เป็น" เท่าไร:** เช่น "จำนวนเป็น 12 รวมราคาเท่าไหร่" ถ้าไม่มีคำใบ้ โค้ดอาจไม่กรองและไม่เตือน
- **ช่วงปีในคำถาม:** อาจถูกใช้กับคอลัมน์ผิดแล้วได้ 0 แถว
- **ค่าที่ต่างกันแค่เครื่องหมาย:** เช่น @MIN กับ MIN ถูกนับรวมกัน
- **คำว่า "แปล" ในคำถาม:** เช่น "ใครเป็นผู้แปล" ถูกอ่านเป็นคำสั่งแปลทั้งไฟล์ ระบบจะถามก่อนทำ
- **ไฟล์ใหญ่ช้า:** ตาราง 3 ไฟล์รวม 61,867 แถว ใช้ ราว 31 วินาที
- **ใช้ในแชทธรรมดาไม่ได้:** ต้องใช้ใน Claude Code, ในโปรแกรม AI ที่รันคำสั่งได้ หรือผ่านคำสั่งในเครื่องที่ใช้ key ของบริการ AI นั้น
- **ไม่ช่วยลดโทเคนในงานเขียนโค้ด**
- **Windows ที่ไม่มี Git:** ใน Claude Code ต้องกดอนุญาตก่อน และใช้โทเคนเพิ่มอีกหนึ่งรอบ

## เทียบรุ่น

**เลือกรุ่นไหนดี:** ถ้าไฟล์มีหัวตารางซับซ้อน เป็นข้อสอบ หรือใช้กับ AI ตัวอื่น ใช้ 2.0 ถ้าโทเคนสำคัญที่สุดและไฟล์เป็นตารางธรรมดา 1.7 ก็พอ

### 1.7 กับ 2.0 เมื่อให้ AI จริงตอบ (1 ม.ค. 2027)

คำถาม 36 ข้อบนไฟล์ที่เราแต่งขึ้น 7 ไฟล์ ถามข้อละครั้งกับ AI สองตัว ผู้ช่วย AI ของโปรเจคอ่านตรวจทุกคำตอบ คำตอบที่ไม่ครบนับว่าผิด การสอบนี้ทำก่อนแก้เรื่องหน่วยปนกัน ซึ่งไม่เปลี่ยนสิ่งที่โค้ดส่งให้ AI ใน 36 ข้อนี้

![จำนวนคำตอบที่ถูก ถูกแต่เตือน ผิดแต่เตือน และผิดไม่เตือน ของรุ่น 1.7 และ 2.0 กับ AI สองตัว](images/answers-1.7-2.0.png)

| | AI ตัว A: 1.7 | AI ตัว A: 2.0 | AI ตัว C: 1.7 | AI ตัว C: 2.0 |
|---|---|---|---|---|
| ถูก จาก 36 | 27 | 27 | 28 | 31 |
| ในข้อที่ถูก เตือนว่าไม่แน่ใจ | 9 | 5 | 8 | 2 |
| ผิด แต่มีคำเตือน | 4 | 4 | 1 | 1 |
| ผิดและไม่เตือน | 5 | 5 | 7 | 4 |
| โทเคนรวม | 72,935 | 99,396 | 66,883 | 81,458 |

- **ยังสรุปไม่ได้ว่า 2.0 ตอบถูกมากกว่า:** รวมแล้วถูก 58 เทียบกับ 55 จาก 72 ต่างกันแค่ 3 และ AI ตัว A ถูกเท่าเดิม อาจเป็นความบังเอิญ
- **ที่ต่างชัดกว่าคือการลังเลผิดๆ** ซึ่งลดจาก 17 เหลือ 7
- **ชื่อ AI:** ใช้ A และ C แบบเดียวกับใน White Paper เพราะตารางนี้เทียบรุ่นของ thai saver ไม่ได้จัดอันดับ AI ส่วนตัว B ไม่อยู่ในรอบนี้ เพราะคีย์ที่ใช้ทดสอบใช้ไม่ได้แล้ว จึงไม่มีคำตอบ

![โทเคนเฉลี่ยต่อคำถาม: AI ตัว A 2,026 เป็น 2,761 และ AI ตัว C 1,858 เป็น 2,263 ถ้าส่งทั้งไฟล์ราว 5,923](images/tokens-1.7-2.0.png)

### คุ้มเมื่อไหร่

![โทเคนต่อคำถามของเจ็ดไฟล์ เทียบส่งทั้งไฟล์กับรุ่น 2.0 ไฟล์ยาวสามไฟล์ใช้น้อยลง ไฟล์สั้นสี่ไฟล์ใช้มากขึ้น](images/when-it-saves.png)

แท่งสีเทาคือขนาดเนื้อหาของไฟล์ที่เรานับเองด้วยตัวนับ o200k ส่วนสีน้ำเงินคือที่บริการ AI แจ้ง รวมคำสั่งและการตรวจซ้ำ ตัวนับไม่เหมือนกันจึงเทียบได้คร่าวๆ

### ถามยอดจากตาราง ตั้งแต่ 1.3 ถึง 2.0

![43 คำถาม: รุ่น 1.3 ถูก 5 รุ่น 1.4 ถูก 23 รุ่น 1.7 และ 2.0 ถูก 41 ผิดไม่เตือน 16, 4, 0 และ 0](images/versions-tables.png)

| รุ่น | ถูก จาก 43 | ไม่ให้ยอด | ผิดและไม่เตือน | โทเคนเฉลี่ยต่อคำถาม |
|---|---|---|---|---|
| 1.3 | 5 | 22 | 16 | 1,076 |
| 1.4 | 23 | 16 | 4 | 1,268 |
| 1.7 | 41 | 2 | 0 | 646 |
| 2.0 | 41 | 2 | 0 | 693 |
| ส่งทั้งไฟล์ | | | | 4,659 |

ตรวจเฉพาะยอดที่โค้ดคำนวณ ไม่ได้ให้ AI ตอบ คำถามแต่งเมื่อ 26 ธ.ค. 2026 และรันทั้งสี่รุ่นซ้ำเมื่อ 1 ม.ค. 2027

### แต่ละรุ่นทำอะไรได้

| | 1.3 | 1.4 | 1.7 | 2.0 |
|---|---|---|---|---|
| ยอดเฉพาะรายการ หรือ "ยกเว้น" | อาจผิด | ได้ | ได้ | ได้ |
| ถามตามวันที่และช่วงราคา | อาจผิด | อาจผิด | ได้ | ได้ |
| Word และ PDF | ไม่ได้ | ไม่ได้ | ได้ | ได้ รวมหัวและท้ายกระดาษ |
| ตารางหัวสองแถว | ไม่รวมยอดให้ | ไม่รวมยอดให้ | ไม่รวมยอดให้ | รวมยอดให้บางคอลัมน์ |
| ช่องหน่วยมีหลายหน่วย | ไม่รวมยอดให้ | รวมปนกัน | รวมปนกัน | แยกยอดตามหน่วย |
| ใช้กับ AI ตัวอื่น ผ่านคำสั่งในเครื่อง | ไม่ได้ | ไม่ได้ | ได้ | ได้ พร้อมบอกแถวที่ใช้ |

### ถามจริง 100 ข้อ (1 ม.ค. 2027)

ให้ AI สองตัวตอบคำถามเดียวกัน 100 ข้อสองวิธี คือส่งทั้งไฟล์ และผ่าน thai saver 2.0 ชุดที่ 3 โดยไม่มีคำใบ้ ถามวิธีละครั้ง รวม 400 คำตอบ

![ผลของ 100 ข้อ: X ส่งทั้งไฟล์ ถูก 82 ผิดไม่เตือน 16, X ผ่าน thai saver ถูก 79 ผิดไม่เตือน 3, Y ส่งทั้งไฟล์ ถูก 75 ผิดไม่เตือน 21, Y ผ่าน thai saver ถูก 79 ผิดไม่เตือน 8](images/hundred-th.png)

| | X ทั้งไฟล์ | X thai saver | Y ทั้งไฟล์ | Y thai saver |
|---|---|---|---|---|
| ถูก จาก 100 | 82 | 79 | 75 | 79 |
| ผิดโดยไม่เตือน | 16 | **3** | 21 | **8** |
| โทเคนรับเข้า | 1,106,245 | **177,705** | 1,495,481 | **239,793** |
| **ตารางไทยใหญ่** ถูก จาก 20 | 6 | **16** | 7 | **16** |
| **เอกสารไทย** ถูก จาก 45 | **45** | 41 | **44** | 43 |
| **ตารางเล็กอังกฤษ** ถูก จาก 35 | **31** | 22 | **24** | 20 |
| ตอบว่าไม่พบหรือไม่ได้คำนวณ | 2 | 18 | 4 | 13 |
| โทเคนคำตอบ | 1,357 | 5,195 | 2,643 | 6,508 |

![ร้อยละที่ถูก ส่งทั้งไฟล์เทียบ thai saver: ตารางไทยใหญ่ X 30 เป็น 80 Y 35 เป็น 80, เอกสารไทย X 100 เป็น 91 Y 98 เป็น 96, ตารางเล็กอังกฤษ X 89 เป็น 63 Y 69 เป็น 57](images/kinds-th.png)

- **ข้อสอบ:** สุ่มก่อนถาม จาก XQuAD 30 ข้อ (10 ข้อไฟล์ไม่มีคำตอบ), iapp-wiki-qa 15, WikiTableQuestions 25, [TAT-QA](https://github.com/NExTplusplus/TAT-QA) 10 และตารางไทย 440 กับ 520 แถวที่เราแต่งขึ้น 20 ข้อ
- **นัยสำคัญ (McNemar):** จำนวนข้อที่ถูก p = 0.69 (X) และ 0.52 (Y) จึงยังไม่ต่างกันชัดเจน ส่วนผิดโดยไม่เตือน p = 0.002 และ 0.007
- **ตารางเล็ก:** ผลของ X ต่างชัด (p = 0.01) ของ Y ไม่ชัด (p = 0.34) และ thai saver ใช้โทเคนมากกว่า เช่น 33,074 เทียบกับ 23,495 ของ X การแยกกลุ่มทำหลังเห็นผล
- **ทำไมไม่ถูก:** ในตัวละ 21 ข้อ ส่วนใหญ่โค้ดไม่ได้คำนวณหรือหาไม่เจอ (12 และ 13) มีหนึ่งข้อที่โค้ดให้ยอดผิดโดยไม่เตือน คือถาม "เฉพาะงานแอร์ที่เสร็จแล้ว" แต่โค้ดไม่ได้กรองคำว่าเสร็จ ได้ 12,550 แทน 10,450 ยังไม่ได้แก้
- **คำสั่งภายในหลุดในคำตอบ:** 15 ข้อของ X และ 1 ข้อของ Y
- **ข้อจำกัด:** ผู้ช่วย AI ของโปรเจคเป็นผู้ตรวจ ข้อสอบสาธารณะอาจอยู่ในข้อมูลฝึกของ AI และเราเขียนตารางไทยเอง
- **ชื่อ AI:** X กับ Y ตั้งแยกจาก A ถึง C ที่ใช้ด้านบน โทเคนของสองตัวนับต่างกัน ให้เทียบเฉพาะสองวิธีใน AI ตัวเดียวกัน

### ชุดทดสอบสากล (1 ม.ค. 2027)

วัดสิ่งที่โค้ดส่งให้ AI ไม่ได้ให้ AI ตอบ จึงไม่ใช่คะแนนของคำตอบสุดท้าย และเทียบกับคะแนนของโมเดลในงานอื่นไม่ได้

| ชุด | สิ่งที่วัด | ผล |
|---|---|---|
| XQuAD ไทย และ iapp-wiki-qa | คำตอบอยู่ในส่วนที่ส่ง: Word | 4,811 จาก 4,823 |
| | PDF (สุ่ม) | 642 จาก 646 |
| | .txt | ชุดที่ 3: 5,703 จาก 5,787 โดย 7 ข้อขาดและไม่เตือน (ชุดที่ 2: 5,331 และ 245) |
| SQUALL บน WikiTableQuestions | คำนวณถูก เมื่อคำใบ้ถูกต้องทุกข้อ | ชุดที่ 3: 2,217 จาก 3,088 (ชุดที่ 2: 2,221) |
| | ตัวเลขผิดและไม่เตือน | 5 จาก 3,088 และ 9 เมื่อไม่มีคำใบ้ |

**เทียบกับการส่งทั้งไฟล์ นับโทเคนด้วย Gemini** นับอย่างเดียว ส่วนแบบใดตอบถูกกว่า ดู[ถามจริง 100 ข้อ](#ถามจริง-100-ข้อ-1-มค-2027)

![โทเคนที่ Gemini นับ ส่งทั้งไฟล์เทียบ 2.0 ชุดที่ 2 และ 3: ตาราง 20,000 แถว 547,050 เหลือ 112, PDF 36,425 เหลือ 1,616, Word 34,494 เหลือ 1,434, .txt 34,495 เหลือ 289 และ 1,392](images/raw-th.png)

**เทียบรุ่นก่อนๆ ตาราง 3,088 ข้อชุดเดียวกัน**

![ผลของตาราง 3,088 ข้อ แยกตามรุ่น](images/intl-th.png)

| รุ่น | คำใบ้ | ถูก | ให้ AI คิดเอง | ไม่ครบ ไม่คำนวณ หรือเตือน | ผิดหรือขาดโดยไม่เตือน |
|---|---|---|---|---|---|
| รุ่นแรก | ไม่มี | 3 | 3,065 | 0 | 20 |
| 1.4 | ไม่มี | 288 | 2,577 | 142 | 81 |
| 1.7 | ไม่มี | 288 | 2,476 | 252 | 72 |
| 2.0 ชุดแรก | ไม่มี | 350 | 2,420 | 292 | 26 |
| **2.0 ชุดที่ 2** | ไม่มี | **382** | 2,438 | 257 | **11** |
| 2.0 ชุดแรก | ถูกทุกข้อ | 2,202 | 7 | 870 | 9 |
| **2.0 ชุดที่ 2** | ถูกทุกข้อ | **2,221** | 7 | 855 | **5** |
| **2.0 ชุดที่ 3** | ถูกทุกข้อ | **2,217** | 7 | 859 | **5** |

**เทียบกับ 1.7 ในเอกสารไทย**

| | 1.7 | 2.0 |
|---|---|---|
| Word: ส่วนที่ส่งมีคำตอบ จาก 4,823 | 4,766 | 4,811 |
| Word: โทเคนเฉลี่ยต่อข้อ | 3,530 | 4,750 (เพิ่ม 35%) |
| .txt: ส่วนที่ส่งมีคำตอบ จาก 5,787 | 5,319 | 5,331 |

- คำใบ้สร้างจากเฉลย ผล 2,221 จึงเป็นเพดาน และรุ่นก่อน 2.0 ใช้คำใบ้ไม่ได้ เมื่อมีคำใบ้ โทเคนที่ส่งเหลือราว 11% ของทั้งไฟล์ ถ้าไม่มีราว 82%
- SQUALL ถูกใช้ระหว่างแก้โค้ดด้วย จึงลองกับ 204 ข้อจาก 54 ตารางที่ไม่เคยใช้ ผิดโดยไม่เตือนลดจาก 80 เหลือ 0
- ชุดแรกของ 2.0 อ่านตารางที่มีแถวชื่อ "-" ไม่ได้ 40 จาก 4,448 ข้อ ชุดที่ 2 อ่านได้แล้ว ยังเหลือ 1 ข้อที่แจ้งว่าอ่านไม่ได้ คือคำใบ้ที่หัวคอลัมน์มีตัวเลขและเครื่องหมายเท่ากับ
- ไม่มีข้อที่ชุดแรกของ 2.0 ตอบถูกแล้วชุดที่ 2 ตอบผิด ส่วนที่ 1.7 ตอบถูก มี 4 ข้อที่ชุดที่ 2 ไม่คำนวณให้

- ประโยคไทยของชุดตารางมาจากแม่แบบ และตารางเป็นภาษาอังกฤษ ผลจากคำถามที่คนพิมพ์จริงน่าจะต่ำกว่านี้
- ข้อที่คำนวณไม่ถูกส่วนใหญ่ไม่ให้ตัวเลขและบอกเหตุผล (532) หรือบอกค่าสูงสุดต่ำสุดโดยไม่บอกชื่อ (308)
- เมื่อเอกสารไม่มีคำตอบ โค้ดเตือนไม่เกิน 13% ของ 238 ข้อ ที่เหลือต้องให้ AI บอกเองว่าไม่พบ
- ที่มา: [XQuAD](https://github.com/google-deepmind/xquad), [iapp-wiki-qa-dataset](https://github.com/iapp-technology/iapp-wiki-qa-dataset), [WikiTableQuestions](https://github.com/ppasupat/WikiTableQuestions), [SQUALL](https://github.com/tzshi/squall)

### กับ Claude จริง (วัดก่อนรุ่น 2.0)

| เมื่อไหร่ | โค้ด | ผล |
|---|---|---|
| 25 ธ.ค. 2026 | หลังรุ่น 1.4, 8 งาน | โทเคนลดลง 25% กับ Sonnet และ 47% กับ Haiku |
| 26 ธ.ค. 2026 | 1.8 ที่ไม่ได้ปล่อย, 10 คำถาม | เอกสารยาวลดลง 55% ส่วนตารางและแชตพอๆ กับไม่ใช้ |
| 26 ธ.ค. 2026 | 1.8 ที่ไม่ได้ปล่อย, 54 คำถาม | Sonnet ถูก 50 ไม่ครบ 1 ผิดโดยไม่เตือน 3 |

ไฟล์และงานต่างกันในแต่ละรอบ จึงเอาตัวเลขมาเทียบกันตรงๆ ไม่ได้ รุ่น 2.0 ยังไม่ได้วัดกับ Claude จริง

## ใช้กับ AI ตัวอื่น (ทดลอง)

**โปรแกรมอย่าง Gemini CLI, Codex, Copilot CLI, Cursor และ Antigravity** ติดตั้งด้วยคำสั่งเดียวและไม่ต้องตั้ง key เพิ่ม ดู[คู่มือ](../thai-saver/README.md) ส่วนข้างล่างนี้คือการถามบริการ AI ผ่านคำสั่งในเครื่อง

โค้ดคำนวณจากไฟล์ในเครื่องก่อน แล้วส่งเฉพาะผลไม่กี่บรรทัดให้ AI ตอบ ใช้ได้กับ Typhoon และบริการที่รับคำขอแบบ OpenAI

1. ขอ key จากเว็บของ Typhoon แล้วเก็บในตัวแปร `TYPHOON_API_KEY` ของเครื่อง อย่าพิมพ์ key ในแชตหรือในคำสั่ง
2. ดูก่อนว่าจะส่งอะไรออกไป โดยไม่ส่งจริง:

```
python thai-saver/scripts/wrap.py --show stock.csv "คงเหลือรวมของวีออสเท่าไหร่"
```

3. ถามจริง: ใช้คำสั่งเดิมโดยไม่มี `--show`

เลือก AI ตัวอื่นในรายการ: เติม `--api sealion` หรือ `--api gemini` ถ้าจะใช้ตัวนั้นเป็นหลัก ตั้งตัวแปร `THAI_SAVER_API` เป็นชื่อนั้น

| ชื่อ | key เก็บในตัวแปร | ทดสอบกับของจริง |
|---|---|---|
| `typhoon` | `TYPHOON_API_KEY` | แล้ว |
| `sealion` | `SEALION_API_KEY` | แล้ว |
| `gemini` | `GEMINI_API_KEY` | แล้ว |

**Gemini แบบฟรี ใช้กับไฟล์สมมติเท่านั้น:** เงื่อนไขของ Google (อ่านเมื่อ 26 ธ.ค. 2026) ให้นำสิ่งที่ส่งไปพัฒนาผลิตภัณฑ์ และอาจมีคนอ่าน ระบบจะไม่ส่งไป Gemini เองถ้าคุณไม่ได้เลือก

บริการอื่น: เติม `--api ที่อยู่ --model ชื่อรุ่น --room โทเคนที่รับได้` และเก็บ key ใน `THAI_SAVER_KEY`

**ถ้า Typhoon ตอบช้า:** รอ 30 วินาทีแล้วถามใหม่หนึ่งครั้ง ถ้ายังไม่ตอบ จะแสดงสิ่งที่โค้ดหาได้จากไฟล์แทน

**ตรวจคำตอบจาก Word และ PDF:** เมื่อใช้กับ AI ตัวอื่น AI ต้องยกข้อความในเอกสารมาด้วย โค้ดตรวจว่าข้อความมีจริง ตัวเลขตรง และอยู่ในหัวข้อที่ถาม จากนั้นถาม AI ตัวเดิมสั้นๆ อีกครั้งว่าข้อความนั้นตอบคำถามจริงไหม แล้วแสดงข้อความพร้อมที่มา ถ้าไม่ผ่านจะขึ้นต้นว่า "ยังไม่แน่ใจคำตอบนี้" พร้อมจุดที่ควรดู ถ้า AI ยกข้อความจริงมาแต่ตีความผิด ระบบจับไม่ได้ทุกครั้ง จึงควรอ่านข้อความที่แสดงด้วย และบางครั้งคำตอบที่ถูกอยู่แล้วก็ขึ้นว่ายังไม่แน่ใจ

**ขนาดที่ส่ง:** เอกสารสั้นส่งทั้งฉบับ เอกสารยาวส่งเฉพาะส่วนที่ใกล้คำถาม ราว 4,000 โทเคน ถ้าเอกสารยาวมาก จะส่งเฉพาะคำถามไปถาม AI ก่อนหนึ่งครั้งว่าเอกสารน่าจะใช้คำไหน แล้วโค้ดค้นด้วยคำนั้น

**ตัวสำรอง SEA-LION:** ปิดอยู่จนกว่าจะเก็บ key ใน `SEALION_API_KEY` เมื่อเปิดแล้ว ข้อที่ Typhoon ไม่ตอบใน 30 วินาทีจะถูกส่งไปที่ SEA-LION หนึ่งครั้ง และคำตอบจะบอกว่ามาจากตัวไหน ปิดเป็นครั้งๆ ได้ด้วย `--no-backup` เงื่อนไขของ SEA-LION (อ่านเมื่อ 26 ธ.ค. 2026) ให้ใช้ข้อความที่ส่งไปพัฒนาบริการได้

**ข้อมูลไปที่ไหน:** ผลที่ได้จากไฟล์ถูกส่งไปที่บริการนั้น ถ้าสั่งสรุปหรือแปล จะส่งเนื้อหาทั้งไฟล์ เงื่อนไขของ Typhoon (อ่านเมื่อ 26 ธ.ค. 2026) ให้บริษัทใช้ข้อความที่ส่งไปพัฒนาโมเดลได้ และห้ามส่งข้อมูลส่วนบุคคล จึงอย่าใช้กับรายชื่อลูกค้าหรือข้อมูลลับ

ผลสอบรอบล่าสุดกับ AI จริงอยู่ในหัวข้อ[เทียบรุ่น](#เทียบรุ่น) ส่วนรอบก่อนหน้าอยู่ใน White Paper

## เอกสารวิชาการ / White Paper

[White Paper 2.0 (ภาษาอังกฤษ)](whitepaper/thai-saver-white-paper-2.0.md): แนวคิด ทฤษฎี ผลทดสอบ สิ่งที่ลองแล้วไม่ได้ผล และข้อจำกัด มี[ไฟล์ PDF](whitepaper/thai-saver-white-paper-2.0.pdf) ด้วย

## English

thai saver Demo by **Bunnawich** is a skill for Claude Code. Code on your computer picks the lines of a file that a question needs, or works out the figure, so Claude does not read the whole file. Questions and answers are in Thai.

### What it does

- **Answers from files:** prices, stock, contacts, or rules in a manual or contract.
- **Works out figures:** totals, stock value, profit, by supplier, by month or within a range.
- **Reads Word and PDF text:** and names the page or heading of the answer.
- **Handles whole files:** a cheaper Claude model summarises, translates, or labels every row. A translated .epub, .docx, .srt or .vtt comes back as the same kind of file; a .pdf comes back with its own pages (into Thai or a language in Latin letters). What can't be set there stays in the original, is told with its page, and is in the .md file next to it.
- **One total from several files (trial):** tables with the same headings. Files that overlap or use other units get no total, and the reason is told.
- **File types:** .xlsx .xlsm .xlsb .xls .ods .csv .tsv .docx .pptx .pdf .epub .srt .vtt .txt .md .json .jsonl

### How it works

1. You ask in Thai. The calling AI may add how it read the question.
2. Code on your computer reads the file.
3. Code works out the figure from a table, or picks the closest parts of a document.
4. Code adds a warning when a name is not found or something may be missing.
5. The AI answers from those lines, not from the whole file.
6. With an AI other than Claude, code checks the answer once more.

### Theory

- **Thai costs more tokens:** the same 48 articles took 1.94 times the tokens in Thai as in English (XQuAD, o200k, 28 Dec 2026).
- **Less text, better chosen:** models use information less reliably in the middle of a long input.
- **Arithmetic belongs to code:** it gives the same total every time.
- **A silent error is the worst result:** it comes from missing evidence that nobody mentions, or from an AI misreading complete evidence. Code can only reduce the first.
- **There is a break-even size:** about 3,200 to 4,700 tokens for a document in our tests. Shorter files cost more this way.

Formulas and sources are in the [White Paper](whitepaper/thai-saver-white-paper-2.0.md).

### Strengths of 2.0

In every use, Claude Code included:

- **Reads more kinds of tables:** several heading rows, days as columns, monthly sheets.
- **Finds numbered exam questions** and brings the answer from a key at the end of the file.
- **Mends silent faults of 1.7,** such as a stock value that was only the sum of the prices.
- **Keeps mixed units apart:** when a unit column holds pieces and litres, each unit gets its own total, such as 12 ชิ้น and 5 ลิตร. Money still adds up. Version 1.7 gave 17 with no warning.
- **Long files still save much:** about 4,400 tokens per question on a book of rules, against about 12,500 for the whole file (other AIs, 1 Jan 2027).

With an AI other than Claude, where code also checks the answer. Two live models gave 72 answers per version on 1 January 2027:

- **Fewer needless doubts:** right answers marked as uncertain fell from 17 to 7.
- **More right answers without a doubt:** 51, up from 38.
- **Shows its rows:** an answer from a table names the rows it used.

### Weaknesses of 2.0

- **Uses more tokens than 1.7:** 36% more with model A and 22% more with model C. Not measured inside Claude Code.
- **Still gives wrong answers without a warning:** 9 of 72 (12 with 1.7). Check important figures against the file.
- **Short files cost more** than sending the whole file, and small tables were answered right less often. This was so for 4 of the 7 test files.
- **Not tested at scale with live Claude or real documents.** The comparison of 1.7 and 2.0 used other AIs and made-up files, and was graded by the AI assistants of the project, not by an outsider.
- **Month names written differently,** such as "พฤศจิกายน" for a sheet named "พ.ย. 69", may be answered with "no data".
- **"Which branch has the most"** may give the largest row, not the largest branch total.
- **Tables with many number columns,** as under a two-row heading: code totals only the first four, and the AI may add the others up wrongly.
- **Unit columns it does not recognise:** under the headings นับเป็น, หน่วยบรรจุ, ชนิดหน่วย or บรรจุภัณฑ์, with two unit columns (หน่วยซื้อ and หน่วยขาย), or when it knows none of the units (ปี๊บ), the total is still one figure with no warning, such as 55 for 20 boxes + 30 bottles + 5 boxes. Keep one unit column and call it หน่วยนับ before asking.
- **Units are not converted:** grams and kilograms get a total each. Tables with mixed units use more tokens: 68 became 341 on a file of 1,500 rows with 8 units.
- **Long documents can come back incomplete** when the question uses other words and there are no hints, about a third in one test set, mostly but not always with a warning (28 Dec 2026).
- **Something the document does not say** may get no warning.
- **Adding up one row over many days:** code works out only the first four days and the AI adds the rest.
- **"เอาแต่ ก กับ ข" (only A and B)** may count only A without a warning.
- **Exams:** "how many questions" needs the whole file, and an answer key laid out as its own table is not sent along.
- **A heading on one line of a .txt file,** such as `[ไตรมาส 1: เป้า | จริง]`, can get broken column names.
- **The same things broken down in several ways in one column,** such as all, men and women: code gives each a figure and no total when one is exactly the sum of others and there are at least 6 groups, such as 6 months. Otherwise they are still counted twice with no warning.
- **Figures written in an unusual way:** `12,50` and `12 500` can be read in two ways, so code leaves that column uncalculated and says why. `12.500` is still twelve and a half.
- **Subtotal rows without the word for total in front:** code goes by the sums of the rows above. With two columns that agree the row is not counted twice; with only one it is still counted, with a CHECK line.
- **Long .txt files** are searched the way of Word: far fewer misses, for about 5,100 tokens a question instead of about 850.
- **One question over several files** works on tables only, not through `wrap.py`, and misses a draft beside its final version when the totals differ and there is no bill number.
- **A condition in words may be skipped,** such as "only finished air-conditioner jobs", without a warning.
- **A figure that "is" some number,** such as the total price where จำนวน is 12: without a hint, code may not apply the condition and does not say so.
- **A range of years in the question** may be applied to the wrong column and give 0 rows.
- **Values that differ only by a sign,** such as @MIN and MIN, are counted together.
- **Large files are slow:** 3 tables with 61,867 rows took about 31 seconds.
- **Not for an ordinary chat:** it needs Claude Code, an AI program that can run commands, or the command on your computer with a key of an AI service.
- **Scanned or locked PDFs** can't be read, and coding tasks are not helped.

### Comparison

| Live models, 36 questions each, 1 Jan 2027 | A: 1.7 | A: 2.0 | C: 1.7 | C: 2.0 |
|---|---|---|---|---|
| Right | 27 | 27 | 28 | 31 |
| of these, doubted | 9 | 5 | 8 | 2 |
| Wrong with a warning | 4 | 4 | 1 | 1 |
| Wrong without a warning | 5 | 5 | 7 | 4 |
| Tokens in all | 72,935 | 99,396 | 66,883 | 81,458 |

- **Measured before the mixed-unit fix,** which changes nothing in what code sends for these 36 questions.
- **This does not show that 2.0 is right more often.** 58 against 55 of 72 may be chance. The fall in needless doubts is clearer.
- **Whole files** would take about 213,000 tokens for the 36 questions, by our own count.
- **The letters** are those of the White Paper. This table compares versions of thai saver and does not rank the models. Model B is missing because the test key no longer works.
- **Table totals worked out by code,** 43 questions, no AI, right / silently wrong: 1.3 5 / 16, 1.4 23 / 4, 1.7 41 / 0, 2.0 41 / 0.

#### 100 live questions, 1 Jan 2027

Two AIs answered the same 100 questions in two ways: with the whole file, and through the third set of thai saver 2.0 without hints. Each was asked once, 400 answers in all.

![Results of 100 questions: X whole file 82 right, 16 silently wrong; X thai saver 79 and 3; Y whole file 75 and 21; Y thai saver 79 and 8](images/hundred-en.png)

| | X, whole file | X, thai saver | Y, whole file | Y, thai saver |
|---|---|---|---|---|
| Right, of 100 | 82 | 79 | 75 | 79 |
| Wrong without a warning | 16 | **3** | 21 | **8** |
| Input tokens | 1,106,245 | **177,705** | 1,495,481 | **239,793** |
| **Large Thai tables:** right, of 20 | 6 | **16** | 7 | **16** |
| **Thai documents:** right, of 45 | **45** | 41 | **44** | 43 |
| **Small English tables:** right, of 35 | **31** | 22 | **24** | 20 |
| Said not found or not calculated | 2 | 18 | 4 | 13 |
| Output tokens | 1,357 | 5,195 | 2,643 | 6,508 |

![Percentage right, whole file against thai saver: large Thai tables X 30 to 80, Y 35 to 80; Thai documents X 100 to 91, Y 98 to 96; small English tables X 89 to 63, Y 69 to 57](images/kinds-en.png)

- **Questions,** drawn before asking: XQuAD 30 (10 with no answer in the file), iapp-wiki-qa 15, WikiTableQuestions 25, [TAT-QA](https://github.com/NExTplusplus/TAT-QA) 10, and 20 on two Thai tables of 440 and 520 rows that we made up.
- **McNemar's test:** right answers p = 0.69 (X) and 0.52 (Y), so no clear difference. Wrong without a warning p = 0.002 and 0.007.
- **Small tables:** the loss is clear for X (p = 0.01) and not for Y (p = 0.34). thai saver used more tokens there, 33,074 against 23,495 for X. The groups were made after seeing the results.
- **Why answers were not right:** of 21 per AI, in 12 and 13 the code did not calculate or found nothing. In one the code gave a wrong total without a warning: asked for "only finished air-conditioner jobs", it did not select on "finished" and gave 12,550 instead of 10,450. Not mended yet.
- **Inner instructions leaked** into 15 answers of X and 1 of Y.
- **Limits:** graded by the AI assistant of the project. The public questions may be in the AIs' training data, and we wrote the Thai tables.
- **The letters X and Y** are separate from A to C above. The two count tokens differently, so compare only the two ways within one AI.

**Public test sets, 1 Jan 2027.** This measures what code sends to the AI, not the AI's final answers.

- **Thai documents** (XQuAD and iapp-wiki-qa): the answer was in what was sent for 4,811 of 4,823 questions with Word, 642 of 646 with PDF and, in the third set, 5,703 of 5,787 with .txt, where 7 were missing without a warning (second set: 5,331 and 245).
- **Tables** (SQUALL on WikiTableQuestions, Thai sentences from templates, correct hints for every question): 2,217 of 3,088 worked out right in the third set and 2,221 in the second, 5 wrong without a warning, 9 when there were no hints.

**Against sending the whole file, tokens counted by Gemini.** This is a count only. For which way is right more often, see [100 live questions](#100-live-questions-1-jan-2027).

![Tokens counted by Gemini, whole file against the second and third sets of 2.0: table of 20,000 rows 547,050 to 112, PDF 36,425 to 1,616, Word 34,494 to 1,434, .txt 34,495 to 289 and 1,392](images/raw-en.png)

![Results on 3,088 table questions, by version](images/intl-en.png)

| Version | Hints | Right | Left to the AI | Partial, declined or warned | Wrong or missing, no warning |
|---|---|---|---|---|---|
| First version | none | 3 | 3,065 | 0 | 20 |
| 1.4 | none | 288 | 2,577 | 142 | 81 |
| 1.7 | none | 288 | 2,476 | 252 | 72 |
| 2.0, first set | none | 350 | 2,420 | 292 | 26 |
| **2.0, second set** | none | **382** | 2,438 | 257 | **11** |
| 2.0, first set | all correct | 2,202 | 7 | 870 | 9 |
| **2.0, second set** | all correct | **2,221** | 7 | 855 | **5** |
| **2.0, third set** | all correct | **2,217** | 7 | 859 | **5** |

- **Thai documents against 1.7:** Word 4,811 against 4,766 of 4,823, for 4,750 tokens a question against 3,530 (35% more). .txt 5,331 against 5,319 of 5,787.
- **The hints came from the answer key,** so 2,221 is a ceiling. Versions before 2.0 take no hints. With hints, about 11% of the file's tokens are sent, without them about 82%.
- **SQUALL was also used while mending the code.** On 204 questions from 54 tables not used before, wrong figures without a warning fell from 80 to 0.
- **The first set of 2.0 failed on tables with a row called "-",** 40 of 4,448 questions. The second set reads them. One question still gives "no data", a hint naming a column whose heading holds a number and an equals sign.
- **Nothing the first set of 2.0 had right is wrong now.** Of those 1.7 had right, 4 are no longer worked out.

The charts are in the [Thai part](#เทียบรุ่น).

### Where your data goes

- A single question puts the matching part of the file into your own Claude Code chat. Small files go in whole.
- Summaries, translations and row labels send the file's content to Claude through your own account.
- If you choose another AI yourself, parts of the file go to that company. Do not use private or customer data there.
- Text of Word and PDF files that took over 1 second to read is kept on your computer. Set `THAI_SAVER_CACHE=0` before starting Claude Code to turn that off.
- The author receives nothing.

### Terms

Copyright 2026 Bunnawich. From 2.0-beta on, and so in 2.0, free for noncommercial use under [PolyForm Noncommercial 1.0.0](../LICENSE.md).

- **No need to ask:** personal use, study, experiments, hobbies, schools, charities and government.
- **Ask first:** use in a shop or company, your own shop's stock included, and selling it. Open an [issue](https://github.com/bunnawich4725-hub/thai-saver/issues), which everyone can see.
- **Passing it on:** for noncommercial use, with the author's name and the terms kept.

The examples on this page use shop files only to show what it does. The White Paper is not covered by these terms.

## รุ่นที่ผ่านมา / Changelog

### 2.0 (1 ม.ค. 2027) รุ่นหลัก

**ชุดที่ 3 (1 ม.ค. 2027)** ใช้ชื่อรุ่นเดิมแต่ไฟล์ใหม่ บรรทัดแรกของ README.md ในโฟลเดอร์เขียนว่า "ชุดที่ 3"

- อ่าน .ods, .xls รุ่นเก่า (Excel 5 ขึ้นไป) และ .pptx ได้
- ไฟล์ .txt ยาวค้นแบบเดียวกับ Word พบคำตอบ 5,703 จาก 5,787 ข้อ จากเดิม 5,331 แต่ใช้ราว 5,130 โทเคนต่อข้อ จากเดิม 845 (ค่าประเมินในโค้ด)
- ตัวเลขที่อ่านได้สองแบบ เช่น `125,00` หรือ `12 500` ไม่ถูกเดา โค้ดไม่คำนวณคอลัมน์นั้นและบอกเหตุผล
- แถวยอดย่อยที่เท่ากับผลบวกของแถวข้างบนตั้งแต่สองคอลัมน์ไม่ถูกนับซ้ำ
- ถ้าคอลัมน์ที่ถามมีตัวเลขที่อ่านไม่ชัด ไม่เอายอดของคอลัมน์อื่นมาตอบแทน แต่ถ้าคอลัมน์นั้นมีคำเกินครึ่งและไม่มีคำใบ้ ยังได้ยอดของคอลัมน์อื่นโดยไม่เตือน
- อ่านหน่วยและสกุลเงินที่อยู่ในรูปแบบช่องของ Excel บอกจำนวนแถวที่ซ่อนไว้ และอ่านกล่องข้อความในตาราง Word
- เมื่อคำใบ้ถูกทุกข้อ ตารางคำนวณถูก 2,217 จาก 3,088 ข้อ จากเดิม 2,221 สี่ข้อที่หายเป็นคอลัมน์ที่ใช้จุลภาคแทนจุดทศนิยม ตอนนี้ไม่ตอบแทนที่จะเดา

**ชุดที่ 2 (1 ม.ค. 2027)** ใช้ชื่อรุ่นเดิมแต่ไฟล์ใหม่ เพิ่มและแก้ตามนี้ คนที่มีชุดแรกดูได้จากบรรทัดแรกของ README.md ในโฟลเดอร์ ชุดแรกไม่มีคำว่า "ชุดที่ 2"

- ใช้กับ Gemini CLI, Codex, Copilot CLI, Cursor และ Antigravity ได้ (ทดลอง)
- ถามยอดเดียวจากหลายไฟล์ได้ (ทดลอง)
- ตารางราว 30,000 แถวที่ AI ใส่คำใบ้มา เคยค้างเกินหนึ่งนาที ตอนนี้ราว 2 วินาที
- ตารางที่คอลัมน์แรกเป็นตัวเลข เช่น อันดับ เลขบิล หรือห้อง ถาม "จำนวนมากกว่า 10" เคยนับแค่แถวที่ชื่อ 10 โดยไม่เตือน แก้แล้ว
- ตารางที่มีแถวชื่อ "-" ชุดแรกแจ้งว่าอ่านไม่ได้ ตอนนี้อ่านได้แล้ว
- ไฟล์ที่แจกแจงของชุดเดียวกันหลายแบบในคอลัมน์เดียว ได้ยอดแยกแต่ละแบบแทนยอดรวมที่นับซ้ำ เมื่อโค้ดพิสูจน์จากตัวเลขได้

**ชุดแรก (1 ม.ค. 2027)**

- ชื่อสั้นในตารางไม่ปนกับคำอื่นที่มีตัวอักษรเดียวกัน ยอดรวมจึงถูกขึ้น
- อ่านตารางที่หัวหลายแถวหรือมีวันเรียงเป็นคอลัมน์ได้มากขึ้น ถ้าอ่านหัวไม่ออกจะส่งตารางตามจริงและบอก
- ถามเลขข้อในข้อสอบได้ตรงขึ้น ไม่ปนกับเลขตัวเลือก และส่งเฉลยท้ายไฟล์มาพร้อมข้อ
- เลือกชีตรายเดือนตามเดือนที่ถามได้ แม้ชื่อชีตไม่มีปี เช่น Jan หรือ Nov
- ถามเอกสารยาวด้วยภาษาพูดได้ข้อมูลครบขึ้น แต่ถ้าไม่มีคำใบ้จะใช้โทเคนมากขึ้น
- เมื่อใช้กับ AI ตัวอื่น จับคำตอบที่กลับความหมายหรือหยิบตัวเลขผิดช่องได้มากขึ้น แต่ไม่ทุกครั้ง
- ช่องหน่วยที่มีหลายหน่วย ได้ยอดแยกตามหน่วย ไม่รวมเป็นเลขเดียว ส่วนยอดเงินรวมกันตามเดิม

### 2.0-beta (28 ธ.ค. 2026) รุ่นทดลอง รวม 1.8 ที่ไม่ได้ปล่อยแยก

- ใส่ชื่อผู้จัดทำและเงื่อนไขการใช้งาน: ใช้ฟรี ห้ามใช้ในธุรกิจ
- เอกสารสั้นส่งทั้งฉบับ เอกสารยาวส่งข้อความรอบคำตอบมากขึ้น จึงครบขึ้นแต่ใช้โทเคนมากขึ้น
- ช่อง `ขอ= เฉพาะ= ไม่นับ= แยก= เทียบ=` ให้ AI บอกความต้องการ แล้วโค้ดคำนวณ (ไฟล์ใหม่ `slots.py`)
- แก้จุดผิดของรุ่นทดลองวันที่ 26 ธ.ค.: ใส่แค่ `ขอ=คงเหลือ` แล้วเงื่อนไขในคำถามหาย จนรวมทั้งไฟล์ ตอนนี้ใช้คำถามและช่องร่วมกันเสมอ (ไฟล์ใหม่ `heard.py`)
- ใส่ชื่อแค่บางส่วนในช่องได้
- แยกโค้ดเป็นไฟล์ย่อยตามหน้าที่ แต่ละไฟล์ทำอะไรอยู่ใน [ARCHITECTURE.md](../ARCHITECTURE.md)
- รันข้อสอบทั้งหมดได้ด้วยคำสั่งเดียว

### 1.8 (รวมอยู่ใน 2.0-beta)

- หาส่วนที่ถูกในเอกสาร 50 ถึง 500 หน้าได้ดีขึ้น โดยดูชื่อบท และชนิดของสิ่งที่ถาม เช่น ถามว่านานไหมก็ให้น้ำหนักกับส่วนที่มีจำนวนวัน
- AI ช่วยบอกคำที่เอกสารน่าจะใช้ แล้วโค้ดค้นให้ คำถามแบบภาษาพูดจึงหาเจอมากขึ้น
- จำ Word และ PDF ที่เคยอ่านไว้ในเครื่องของคุณ ถามซ้ำไม่ต้องอ่านใหม่ ลบหรือปิดได้
- เอกสารสั้นที่มีตาราง ไม่ส่งยอดที่คำนวณไว้เมื่อคำถามไม่ได้ใช้
- อ่านหัวกระดาษและท้ายกระดาษของ Word และ PDF เช่น เลขที่เอกสาร และบอกว่ามาจากตรงนั้น รุ่น 1.7 ข้ามไปโดยไม่เตือน
- ย่อหน้าหรือแถวที่ยาวมากถูกแบ่งเป็นส่วน ไม่ตัดกลางตัวเลข และตอนถามก็ไม่ส่งไปทั้งก้อน
- งานสรุปหรือแปลไฟล์ยาวกับ AI ตัวอื่น รอตามจำนวนครั้งต่อนาทีที่บริการรับได้ ถ้าทำไม่ทันจะบอกก่อนเริ่ม
- ไฟล์ JSON ที่จัดหลายบรรทัด หรือมีรายการอยู่ใต้ชื่ออย่าง items คำนวณแบบตารางได้ บรรทัดที่เสียจะบอกว่าเป็นบรรทัดไหน
- ถามด้วยหมายเลขในเอกสารยาวได้ตรงขึ้น เช่น "ห้องหมายเลข 17" และถ้าเอกสารไม่มีหมายเลขนั้นจะบอก

### 1.7 (26 ธ.ค. 2026) รวม 1.5 และ 1.6 ที่ไม่ได้ปล่อยแยก

- อ่านไฟล์ Word (.docx) และ PDF ที่เป็นข้อความได้ ตอบพร้อมบอกหน้าหรือหัวข้อที่มา และรวมยอดจากตารางในเอกสารได้
- เอกสารยาวส่งเฉพาะส่วนที่ใกล้คำถาม ราว 4,000 โทเคน
- เมื่อใช้กับ AI ตัวอื่น แสดงข้อความจริงในเอกสารประกอบคำตอบ หรือบอกว่ายังไม่แน่ใจ
- เลือกได้ว่าจะใช้ Typhoon, SEA-LION หรือ Gemini
- PDF ที่สแกนมาหรือล็อกไว้ ระบบบอกตรงๆ ว่าอ่านไม่ได้

### 1.6 (รวมอยู่ใน 1.7)

- ใช้กับ AI ตัวอื่นได้ เริ่มที่ Typhoon ดูหัวข้อ "ใช้กับ AI ตัวอื่น"
- ถ้า AI ตอบตัวเลขที่ไม่มีในผลคำนวณ จะมีคำเตือนต่อท้ายคำตอบ (เฉพาะทางนี้)

### 1.5 (รวมอยู่ใน 1.7)

- ถามตามวันที่ได้: เดือนไทย พ.ศ. ค.ศ. ไตรมาส "เดือนที่แล้ว" และแยกยอดรายเดือน
- ถามเป็นช่วงได้: "100 ถึง 700" "แพงกว่า" "2 พัน" "หมื่นห้า" รุ่น 1.4 อาจให้ยอดของทั้งไฟล์โดยไม่เตือนในคำถามแบบนี้
- ชื่อที่พิมพ์ผิดหนึ่งตัว หรือเขียนคนละภาษา เช่น vios กับ วีออส หาให้และบอกว่าอ่านเป็นคำไหน ถ้าแค่เสียงใกล้กัน เช่น ฮุนได กับ Honda จะไม่คำนวณ แต่ถามกลับว่าหมายถึงชื่อนั้นไหม
- "ขายได้กี่แก้ว" หาช่องจำนวนให้เอง และบอกว่าใช้ช่องไหน
- "เฉลี่ยต่อวัน" "ต่อเดือน" "ต่อสาขา" หารให้ถูกจำนวน รุ่นก่อนให้ค่าเฉลี่ยต่อแถว
- คำถามที่ต้องการแค่ยอด จะไม่ส่งแถวทั้งหมดไปด้วย จึงใช้โทเคนน้อยลง

### 1.4 (26 ธ.ค. 2026)

- แก้ยอดรวมผิด: ถามเฉพาะบางรุ่นหรือ "ยกเว้น..." จะรวมเฉพาะแถวที่ถาม รุ่น 1.3 อาจให้ยอดของทั้งไฟล์
- ถามชื่อที่ไม่มีในไฟล์ จะบอกว่ารวมไม่ได้ แทนการให้ยอดทั้งไฟล์
- รวมยอดแยกกลุ่ม มูลค่าสต็อก และกำไรได้ในคำถามเดียว
- แยกหมวด: ตรวจทุกคำตอบว่าเป็นของแถวนั้นจริง ถ้าป้ายเลื่อนแถวจะถามใหม่
- บอกได้ว่าเครื่องหมายในช่องแปลว่าอะไร เช่น "ขีดคือหมด" แล้วระบบจะนับเป็นของหมดให้
- แถวรวมท้ายตาราง เช่น "ยอดรวมสุทธิ" ไม่ถูกนับซ้ำ
- ช่องที่เขียน "ชิ้น" "ตัว" "อัน" หรือมีแต่ตัวเลข รวมกันได้และบอกว่านับรวมแบบไหน ส่วนโหลรวมกับชิ้นให้เมื่อบอกว่า 1 โหลเท่ากับกี่ชิ้น

### 1.3 (25 ธ.ค. 2026)

- คำนวณสูตรครบทั้งสูตร ถ้าอ่านไม่ครบจะบอกว่าคำนวณไม่ได้
- บอกว่าแถวไหนไม่มีตัวเลข และไม่คำนวณคอลัมน์ที่หน่วยปนกัน

### Demo (25 ธ.ค. 2026)

- เปลี่ยนชื่อเป็น thai saver Demo และอ่านไฟล์ .xlsb ได้

### V.1 (25 ธ.ค. 2026)

- รุ่นแรกที่ให้ลองใช้

## ทดสอบเอง

ต้องมี Python 3.8 ขึ้นไป ไม่ใช้คีย์ ไม่เรียก AI และไม่ใช้อินเทอร์เน็ต ส่วนข้อสอบไฟล์ Excel ต้องมี openpyxl (`python3 -m pip install openpyxl`)

```
python3 tests/all.py
```

- เครื่องที่หยุดคำสั่งยาวๆ แบ่งรันทีละส่วนได้: `python3 tests/all.py --part 1/8` ไปจนถึง `8/8`
- รันเฉพาะเรื่อง: `python3 tests/all.py slots`
- ชุดเดียวกันรันบน GitHub ทุกครั้งก่อนปล่อยรุ่น รุ่นที่เลขลงท้ายด้วย `-dev` จะไม่ถูกปล่อย ส่วน `-beta` ปล่อยเป็นรุ่นทดลองและไม่แทนรุ่นหลัก

## เงื่อนไขการใช้งาน / Terms

Copyright 2026 Bunnawich ใช้ฟรีได้ถ้าไม่ใช่งานธุรกิจ ตามสัญญา [PolyForm Noncommercial 1.0.0](../LICENSE.md) สรุปภาษาไทยอยู่ใน [NOTICE.md](../NOTICE.md)

- **ใช้ได้เลย:** เรื่องส่วนตัว เรียน ทดลอง งานอดิเรก โรงเรียน องค์กรการกุศล และหน่วยงานรัฐ
- **ต้องขอก่อน:** ใช้ในร้านค้าหรือบริษัท รวมถึงเช็กสต็อกร้านตัวเอง และการนำไปขาย ขอได้ที่[หน้า Issues](https://github.com/bunnawich4725-hub/thai-saver/issues)
- **ส่งต่อได้:** ในงานที่ไม่ใช่ธุรกิจ โดยคงชื่อผู้จัดทำและแนบเงื่อนไขไปด้วย

ตัวอย่างในหน้านี้ใช้ไฟล์ของร้านค้าเพื่อให้เห็นภาพ ไม่ได้แปลว่าร้านค้าใช้ได้โดยไม่ต้องขอ เงื่อนไขนี้เริ่มที่รุ่น 2.0-beta และไม่รวม White Paper
