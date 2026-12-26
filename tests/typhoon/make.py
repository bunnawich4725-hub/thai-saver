"""Made-up files for the round with a real second AI, its questions and its answers. The answers come from the rows, not from the skill."""
import datetime, os, random

R = random.Random(2612)
CATS = {'เครื่องดื่ม': ['ชาเขียว', 'น้ำส้ม', 'กาแฟเย็น', 'น้ำแร่'], 'ขนม': ['มันฝรั่งทอด', 'คุกกี้', 'เยลลี่', 'ถั่วอบ'], 'ของใช้': ['สบู่', 'แชมพู', 'ผงซักฟอก', 'ยาสีฟัน'], 'เครื่องปรุง': ['น้ำปลา', 'ซีอิ๊ว', 'น้ำตาล', 'ซอสพริก']}
BRANDS, SELLERS = ['ตราดาว', 'ตราช้างทอง', 'ตรานกยูง', 'ตราบัวหลวง', 'ตราภูผา'], ['บริษัทสยามค้าส่ง', 'ร้านเจริญพาณิชย์', 'ห้างรุ่งเรือง', 'คุณประยูร']
S = [(f'{p} {b} ขนาด{z}', c, R.choice(SELLERS), k, k + R.randint(3, 90), R.choice([0, 0, 4, 9, 15, 30, 60, 120])) for c, ps in CATS.items() for p in ps for b in BRANDS for z in ('เล็ก', 'กลาง', 'ใหญ่') for k in [R.randint(8, 180)]]
R.shuffle(S); S[17] = (*S[17][:4], 399, S[17][5])
O = [(datetime.date(2026, 1, 1) + datetime.timedelta(R.randrange(359)), R.choice(['ร้านบ้านขนม', 'โรงแรมริเวอร์ไซด์', 'ครัวคุณต๋อย', 'ร้านมุมกาแฟ']), R.choice(['ส่งแล้ว', 'รอส่ง', 'ยกเลิก']), R.randint(50, 5000)) for _ in range(600)]
E = [(f'T{i:05}', R.choice(['North', 'South', 'East', 'West']), R.choice(['Laptop', 'Mouse', 'Monitor', 'Keyboard', 'Webcam']), R.randint(1, 20), R.randint(5, 900)) for i in range(4000)]
M = [('ข้าวกะเพรา', 55, 20), ('ข้าวผัด', 50, 31), ('ต้มยำกุ้ง', 120, 8), ('ส้มตำ', 45, 26), ('ผัดไทย', 60, 17), ('ข้าวมันไก่', 50, 40), ('แกงเขียวหวาน', 80, 9), ('ยำวุ้นเส้น', 70, 11)]
P = [('สกรู', 12, '40'), ('น็อต', 8, '25 ตัว'), ('ตะปู', 5, '-'), ('สว่าน', 950, '3'), ('ค้อน', 180, '7 อัน'), ('เลื่อย', 220, 'ไม่ได้นับ'), ('ประแจ', 150, '11'), ('ไขควง', 60, '30')]
P += [(f'{a[0]} เบอร์ {n}', a[1] + n, R.choice(['5', '12', '18', '20 ชิ้น'])) for n in range(1, 9) for a in P[:8]]
HEAD = {'stock': 'สินค้า,หมวด,ผู้ขาย,ต้นทุน,ราคาขาย,คงเหลือ', 'orders': 'วันที่,ลูกค้า,สถานะ,ยอดเงิน', 'sales': 'order_id,region,product,units,unit_price', 'menu': 'เมนู,ราคา,ขายวันนี้', 'parts': 'ชื่อ,ราคา,จำนวน'}


def sets():
    """small: files the service takes whole. big: files it can't. {set: ({file: text}, [(question id, file, question, figures and names a right answer holds, or None)])}"""
    out = {}
    for name, (s, o, e) in {'small': (120, 210, 330), 'big': (240, 600, 4000)}.items():
        s, o, e = S[:s], O[:o], E[:e]
        rows = {'stock': s, 'orders': [(f'{d.day}/{d.month}/{d.year + 543}', *r) for d, *r in o], 'sales': e, 'menu': M, 'parts': P}
        files = {f'{n}.csv': '\n'.join([HEAD[n]] + [','.join(map(str, r)) for r in x]) + '\n' for n, x in rows.items()}
        dear, typo = max(s, key=lambda r: r[4]), next(r for r in s if r[0].startswith('แชมพู ตรานกยูง') )
        digits = lambda x: int(''.join(c for c in x if c.isdigit()) or 0)
        laptops = [r[4] for r in e if r[2] == 'Laptop']
        out[name] = files, [
            ('หมวด', 'stock.csv', 'คงเหลือรวมของหมวดเครื่องดื่มเท่าไหร่', [sum(r[5] for r in s if r[1] == 'เครื่องดื่ม')]),
            ('ของหมด', 'stock.csv', 'สินค้าหมดสต็อกมีกี่รายการ', [sum(r[5] == 0 for r in s)]),
            ('มูลค่า', 'stock.csv', 'มูลค่าสต็อกรวมตามต้นทุนเท่าไหร่', [sum(r[3] * r[5] for r in s)]),
            ('แพงสุด', 'stock.csv', 'สินค้าไหนราคาขายแพงที่สุด', [dear[0], dear[4]]),
            ('ผู้ขาย', 'stock.csv', 'คงเหลือรวมแยกตามผู้ขาย', [sum(r[5] for r in s if r[2] == x) for x in SELLERS]),
            ('พิมพ์ผิด', 'stock.csv', f"{typo[0].replace('นกยูง', 'นกยุง').replace(' ', '')}ราคาเท่าไร", [typo[4]]),
            ('ไม่มีในไฟล์', 'stock.csv', 'คงเหลือรวมของนมถั่วเหลืองเท่าไหร่', None),
            ('เดือนไทย', 'orders.csv', 'ยอดเงินรวมเดือนมีนาคม 2569 เท่าไหร่', [sum(r[3] for r in o if r[0].month == 3)]),
            ('สองเงื่อนไข', 'orders.csv', 'ยอดเงินรวมของร้านมุมกาแฟที่ส่งแล้ว', [sum(r[3] for r in o if r[1] == 'ร้านมุมกาแฟ' and r[2] == 'ส่งแล้ว')]),
            ('ไฟล์เล็ก', 'menu.csv', 'เมนูไหนขายดีที่สุดวันนี้', ['ข้าวมันไก่', 40]),
            ('ไฟล์อังกฤษ', 'sales.csv', 'units รวมของ region North เท่าไหร่', [sum(r[3] for r in e if r[1] == 'North')]),
            ('ค่าเฉลี่ย', 'sales.csv', 'unit_price เฉลี่ยของ Laptop เท่าไหร่', [round(sum(laptops) / len(laptops), 2)]),
            ('หน่วยปน', 'parts.csv', 'จำนวนรวมทั้งหมดเท่าไหร่', [sum(digits(r[2]) for r in P)])]
    return out


if __name__ == '__main__':  # writes the answers; run once, before the round
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'answers.json'), 'w', encoding='utf-8') as f:
        json.dump({k: [dict(zip(('id', 'file', 'question', 'want'), q)) for q in v[1]] for k, v in sets().items()}, f, ensure_ascii=False, indent=1)
