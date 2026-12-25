"""Found by running real Claude: the way it words a request is not the way a person types one. It names the file twice, or by its full path."""
import os, random
random.seed(77)
H = ['ชื่อสินค้า', 'ผู้ขาย', 'ต้นทุน', 'ราคาขาย', 'คงเหลือ', 'จุดสั่งซื้อ']
PARTS = [dict(zip(H, (f'{a} {b} {c}', random.choice(['เจริญยนต์', 'ไทยอะไหล่', 'รุ่งเรืองออโต้']), x := random.randint(50, 900), int(x * 1.4), random.choice([0, 5, 40, 90]), 20))) for a in ('ผ้าเบรก', 'ไส้กรอง', 'หัวเทียน', 'แบตเตอรี่') for b in ('วีออส', 'ซิตี้', 'รีโว่', 'แจ๊ส') for c in ('ของแท้', 'ของเทียบ')]
vios = lambda r: 'วีออส' in r['ชื่อสินค้า']
left, cost, sale = (lambda r: r['คงเหลือ']), (lambda r: r['ต้นทุน'] * r['คงเหลือ']), (lambda r: r['ราคาขาย'] * r['คงเหลือ'])
gain = lambda r: (r['ราคาขาย'] - r['ต้นทุน']) * r['คงเหลือ']
other = lambda r: r['ผู้ขาย'] != 'เจริญยนต์'
A = [
    ('ดูไฟล์ shop.csv คงเหลือรวมของวีออส', vios, left), ('มูลค่าสต็อกเฉพาะวีออส คิดตามทุน ในไฟล์ shop.csv', vios, cost),
    ('จากไฟล์ "shop.csv" มูลค่าสต็อกตามทุนที่ไม่ใช่ของเจริญยนต์', other, cost), ('ในไฟล์shop.csvคงเหลือรวมของวีออส', vios, left),
    ('ดูไฟล์ ./shop.csv คงเหลือรวมทุกรายการ', lambda r: True, left), ('SHOP.CSV คงเหลือรวมของวีออส', vios, left),
    ('/home/ร้าน/งาน/shop.csv คงเหลือรวมของวีออส', vios, left),
    ('คงเหลือรวมของวีออส (shop.csv)', vios, left), ('เทียบกับ other.csv คงเหลือรวมของวีออส', None, left),
    ('ถ้าขายของวีออสหมดสต็อกจะได้เงินเท่าไหร่', vios, sale), ('ถ้าขายวีออสหมดจะได้เงินกี่บาท', vios, sale), ('ขายของทั้งร้านหมดสต็อกจะได้เงินเท่าไร', lambda r: True, sale),
    ('ถ้าขายของวีออสหมดสต็อกจะได้กำไรเท่าไหร่', vios, gain), ('หากขายของที่ไม่ใช่เจริญยนต์หมด จะได้เงินรวมเท่าไร', other, sale),
]
if os.name == 'nt': A.append((r'C:\Users\ร้าน\shop.csv คงเหลือรวมของวีออส', vios, left))
T = 'ชื่อ,ผู้ขาย,ราคา,คงเหลือ\n' + ''.join(f'ของ{i},ก{i % 3},{i},{i % 4}\n' for i in range(1, 41))
SETS = [('worded by Claude', H, PARTS, A)]
CHECKS = [
    ('sold out is still sold out', {'a.csv': T}, 'a.csv ของหมดสต็อกมีอะไรบ้าง', (), lambda o: 'คงเหลือ = 0: 10 of 40 rows' in o),
    ('sold out, asked with ขาย', {'a.csv': T}, 'a.csv ของที่ขายหมดแล้วมีกี่รายการ', (), lambda o: 'คงเหลือ = 0: 10 of 40 rows' in o),
    ('sold out, value to order again', {'a.csv': T}, 'a.csv ถ้าของหมดสต็อกต้องสั่งอะไรบ้าง', (), lambda o: 'คงเหลือ = 0: 10 of 40 rows' in o),
    ('sells out, per maker', {'a.csv': T}, 'a.csv ถ้าขายหมดสต็อกจะได้เงินรวมเท่าไร แยกตามผู้ขาย', (), lambda o: 'ราคา * คงเหลือ' in o and '(all)|40|1,220' in o),
    ('sold already, money', {'a.csv': T}, 'a.csv ของที่ขายหมดแล้วได้เงินเท่าไร', (), lambda o: 'ราคา * คงเหลือ' not in o),
    ('the file twice, and a list', {'a.csv': T}, 'a.csv ดูไฟล์ a.csv ของหมดสต็อกมีอะไรบ้าง', (), lambda o: 'คงเหลือ = 0: 10 of 40 rows' in o and 'NOT' not in o),
    ('the file twice, name with spaces', {'ของ ร้าน.csv': T}, '"ของ ร้าน.csv" ดูไฟล์ "ของ ร้าน.csv" คงเหลือรวมกี่ชิ้น', (), lambda o: 'total 60' in o and 'NOT' not in o),
    ('the file twice, plain writing', {'a.txt': 'คู่มือร้าน\n\nคืนเงินใน 7 วัน\n'}, 'a.txt ดูไฟล์ a.txt คืนเงินกี่วัน', (), lambda o: 'คืนเงินใน 7 วัน' in o),
]
