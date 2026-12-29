"""The same thing said another way, by family, and faults that look like it: for the rules on rephrasings in translated.meaning. Sentences of our own, Dec 29."""
RIGHT = {
"hardly": [
    ("I barely slept last night.", "เมื่อคืนฉันแทบไม่ได้นอน"), ("She seldom eats meat.", "เธอไม่ค่อยกินเนื้อ"), ("It rarely rains in January.", "เดือนมกราคมฝนแทบไม่ตก"), ("Few people know this beach.", "มีคนไม่มากที่รู้จักหาดนี้"),
    ("There is little parking near the temple.", "แถววัดแทบไม่มีที่จอดรถ"), ("แถวนี้ไม่ค่อยมีรถเมล์", "Buses are rare around here."), ("เขาแทบไม่พูดกับใครเลย", "He scarcely speaks to anyone."), ("ร้านนี้คนไม่ค่อยเยอะ", "This shop is seldom busy."),
    ("Scarcely any of the seeds came up.", "เมล็ดแทบไม่งอกเลย"), ("แทบไม่มีใครมาประชุม", "Almost nobody came to the meeting.")],
"exception": [
    ("The pool is open every day except Mondays.", "สระว่ายน้ำเปิดทุกวัน หยุดวันจันทร์"), ("ร้านเปิดทุกวันยกเว้นวันพุธ", "We are open all week and closed on Wednesdays."), ("ทุกคนต้องจ่ายค่าเข้า ยกเว้นเด็กเล็ก", "Everyone pays to get in, but small children do not."),
    ("ห้ามเข้าพื้นที่ เว้นแต่มีเจ้าหน้าที่ไปด้วย", "Do not enter the area without a member of staff."), ("Unless you hear from us, come at nine.", "ถ้าเราไม่ได้ติดต่อไป ให้มาตอนเก้าโมง"), ("Do not remove the seal unless told to.", "ห้ามแกะซีลหากไม่ได้รับคำสั่ง"),
    ("รถเมล์วิ่งทุกวัน เว้นวันอาทิตย์", "Buses run daily, but not on Sundays."), ("No one may leave early unless the teacher agrees.", "ห้ามกลับก่อนเวลาโดยไม่ได้รับอนุญาตจากครู"), ("ไม่คืนเงินทุกกรณี เว้นแต่สินค้าชำรุด", "Money is only refunded if the goods are damaged."),
    ("All staff work on Friday except the cooks.", "พนักงานทุกคนทำงานวันศุกร์ ส่วนพ่อครัวหยุด")],
"limit": [
    ("ความเร็วไม่เกิน 80 กม./ชม.", "The speed limit is 80 km/h."), ("กู้ได้สูงสุด 200,000 บาท", "Loans are capped at 200,000 baht."), ("The spending limit is 5,000 baht per person.", "ใช้จ่ายได้ไม่เกินคนละ 5,000 บาท"), ("กระเป๋าต้องหนักไม่เกิน 7 กิโลกรัม", "Bags over 7 kg are not accepted."),
    ("Nobody under 18 is allowed in.", "ต้องมีอายุอย่างน้อย 18 ปีจึงเข้าได้"), ("ผู้สมัครต้องอายุไม่ต่ำกว่า 21 ปี", "Applicants under 21 will not be considered."), ("The room takes 30 people at most.", "ห้องนี้จุได้เต็มที่ 30 คน"), ("แนบไฟล์ได้ไม่เกิน 25 เมกะไบต์", "The ceiling for attachments is 25 MB."),
    ("Orders of less than 300 baht cannot be delivered.", "สั่งขั้นต่ำ 300 บาทจึงจะจัดส่ง"), ("Stay as long as 30 days.", "อยู่ได้ไม่เกิน 30 วัน")],
"only": [
    ("You can enter only with a badge.", "ต้องมีบัตรจึงจะเข้าได้"), ("The lift is for staff only.", "ลิฟต์นี้สงวนไว้สำหรับพนักงาน"), ("ไม่มีบัตร ไม่ให้เข้า", "Entry is only with a card."), ("เปิดเครื่องได้ก็ต่อเมื่อปิดฝาแล้ว", "The machine starts only when the lid is closed."),
    ("จ่ายได้เฉพาะเงินสด", "Payment must be in cash."), ("ผู้มีตั๋วเท่านั้นที่เข้าได้", "No one can enter without a ticket."), ("We only reply to signed letters.", "จดหมายต้องลงชื่อ เราถึงจะตอบ"), ("The pass works only after you activate it.", "บัตรจะใช้ไม่ได้ถ้ายังไม่ได้เปิดใช้งาน"),
    ("ต้องสอบผ่านก่อนจึงจะได้ใบขับขี่", "You get the licence only after passing the test."), ("รับเฉพาะสมาชิก", "Reserved for members.")],
"no and its opposite": [
    ("ร้านยังไม่ปิด", "The shop is still open."), ("The price is not lower than last year.", "ราคาสูงกว่าหรือเท่ากับปีที่แล้ว"), ("อย่าเปิดเครื่องจนกว่าไฟจะเป็นสีเขียว", "Turn the machine on only when the light is green."), ("The lights must not be left on.", "ต้องปิดไฟ"),
    ("ถ้าไม่มีบัตรประชาชน จะเปิดบัญชีไม่ได้", "You need an ID card to open an account."), ("Tickets are sold only at the station.", "ตั๋วไม่มีขายที่อื่นนอกจากสถานี"), ("ทุกร้านปิดวันอาทิตย์ ยกเว้นร้านยา", "On Sunday only the pharmacy is open."), ("Meet at 4:15 p.m.", "เจอกันบ่ายสี่โมงสิบห้า")],
"not and the opposite word": [
    ("ร้านนี้ราคาไม่แพง", "This shop is cheap."), ("The station is not far.", "สถานีอยู่ใกล้ๆ"), ("แกงนี้ไม่เผ็ด", "This curry is mild."), ("The exam wasn't difficult.", "ข้อสอบง่าย"), ("หมอไม่ว่างตอนเช้า", "The doctor is busy in the morning."), ("The lift is not working.", "ลิฟต์เสีย"), ("ถนนเส้นนี้ไม่ปลอดภัยตอนกลางคืน", "This road is dangerous at night."), ("พิมพ์เกิน 20 หน้าต้องจ่ายเพิ่ม", "Printing is free up to 20 pages.")],
"small ways of speaking": [
    ("The lesson starts at half past three.", "เรียนเริ่มบ่ายสามครึ่ง"), ("ไม่ว่าจะแพงหรือไม่ เราก็ต้องซื้อ", "We have to buy it, however much it costs."), ("The bus stops at every village.", "รถเมล์จอดทุกหมู่บ้าน"), ("บ่อนี้ไม่ลึก", "This pond is shallow."), ("Seats for over-70s.", "ที่นั่งสำหรับคนอายุเกิน 70 ปี"), ("ฉันไม่ได้เอาแว่นมา", "I forgot my glasses.")],
"sides": [
    ("The landlord must be told by the tenant.", "ผู้เช่าต้องแจ้งผู้ให้เช่า"), ("The buyer gets the keys from the seller.", "ผู้ขายมอบกุญแจให้ผู้ซื้อ"), ("ผู้ซื้อต้องแจ้งผู้ขายภายในสามวัน", "The buyer must inform the seller within three days."), ("If the tenant agrees, the landlord may enter.", "ผู้ให้เช่าเข้าได้ถ้าผู้เช่ายินยอม"),
    ("ลูกจ้างได้รับค่าจ้างจากนายจ้างทุกสิ้นเดือน", "The employer pays the employee at the end of each month.")]}
WRONG = {
"hardly": [("Hardly anyone uses the back door.", "ทุกคนใช้ประตูหลัง"), ("She rarely calls home.", "เธอโทรกลับบ้านบ่อย"), ("Many people know this beach.", "แทบไม่มีคนรู้จักหาดนี้"), ("เขากินผักทุกมื้อ", "He does not eat vegetables at every meal.")],
"exception": [("The pool is open every day except Mondays.", "สระว่ายน้ำเปิดทุกวัน"), ("ร้านปิดทุกวันยกเว้นวันเสาร์", "The shop is closed every day."), ("Unless you hear from us, come at nine.", "ให้มาตอนเก้าโมง"), ("ทุกคนต้องจ่ายค่าเข้า ยกเว้นเด็กเล็ก", "Everyone pays to get in, even small children."), ("ห้ามเข้าพื้นที่ เว้นแต่มีเจ้าหน้าที่ไปด้วย", "Do not enter the area.")],
"limit": [("ความเร็วไม่เกิน 80 กม./ชม.", "The speed is over 80 km/h."), ("กระเป๋าต้องหนักไม่เกิน 7 กิโลกรัม", "Bags over 7 kg are accepted."), ("Nobody under 18 is allowed in.", "ผู้มีอายุต่ำกว่า 18 ปีเข้าได้"), ("The spending limit is 5,000 baht per person.", "ต้องใช้จ่ายอย่างน้อยคนละ 5,000 บาท"), ("ผู้สมัครต้องอายุไม่ต่ำกว่า 21 ปี", "Applicants over 21 will not be considered.")],
"only": [("You can enter only with a badge.", "เข้าได้โดยใช้บัตร"), ("The lift is for staff only.", "ลิฟต์นี้พนักงานใช้ได้"), ("ไม่มีบัตร ไม่ให้เข้า", "You can enter without a card."), ("ผู้มีตั๋วเท่านั้นที่เข้าได้", "People with a ticket can enter.")],
"no and its opposite": [("ร้านยังไม่ปิด", "The shop is closed."), ("Turn the machine on only when the light is green.", "เปิดเครื่องตอนไฟเป็นสีแดง"), ("ถ้าไม่มีบัตรประชาชน จะเปิดบัญชีไม่ได้", "You can open an account without an ID card."), ("เปิดทุกวัน ยกเว้นวันจันทร์", "Open only on Mondays."), ("Meet at 4:15 p.m.", "เจอกันบ่ายสี่โมงสี่สิบห้า")],
"not and the opposite word": [("ร้านนี้ราคาไม่แพง", "This shop is expensive."), ("The station is not far.", "สถานีอยู่ไกล"), ("แกงนี้ไม่เผ็ด", "This curry is spicy."), ("หมอไม่ว่างตอนเช้า", "The doctor is free in the morning."), ("The lift is not working.", "ลิฟต์ใช้งานได้"), ("ถนนเส้นนี้ไม่ปลอดภัยตอนกลางคืน", "This road is safe at night.")],
"small ways of speaking": [("The lesson starts at half past three.", "เรียนเริ่มบ่ายสองครึ่ง"), ("รถเมล์ไม่จอดทุกหมู่บ้าน", "The bus stops at every village."), ("The train leaves at a quarter to nine.", "รถไฟออก 9.15 น.")],
"sides": [("The landlord must repair the roof for the tenant.", "ผู้เช่าต้องซ่อมหลังคาให้ผู้ให้เช่า"), ("ผู้ซื้อต้องแจ้งผู้ขายภายในสามวัน", "The seller must inform the buyer within three days."), ("The employer insures every employee.", "ลูกจ้างทำประกันให้นายจ้าง")]}
