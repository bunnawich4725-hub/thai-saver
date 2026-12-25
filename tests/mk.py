"""Makes the test files. mk.py FOLDER (run with PYTHONUTF8=1)"""
import random,csv,json,openpyxl,datetime,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import xlsb
os.makedirs(sys.argv[1],exist_ok=True);random.seed(4);os.chdir(sys.argv[1])
K=['ผ้าเบรก','ไส้กรองน้ำมัน','หัวเทียน','แบตเตอรี่','สายพาน','โช้คอัพ','หลอดไฟหน้า','ยางปัดน้ำฝน'];C=['วีออส','อัลเมร่า','ซิตี้','แจ๊ส','รีโว่','ดีแมกซ์','ไทรทัน','ฟอร์จูนเนอร์'];M=['ของแท้','ของเทียบ']
H=['ชื่อสินค้า','ผู้ขาย','ต้นทุน','ราคาขาย','คงเหลือ','จุดสั่งซื้อ','ขายต่อเดือน']
R=[[f'{k} {c} {m}',random.choice(['เจริญยนต์','ไทยอะไหล่','รุ่งเรืองออโต้']),(b:=random.randint(50,3000)),int(b*1.4),random.randint(0,150),random.randint(5,40),random.randint(1,90)] for k in K for c in C for m in M]
def w(p,rows,enc='utf-8-sig',d=','):
    with open(p,'w',encoding=enc,newline='') as f:csv.writer(f,delimiter=d).writerows(rows)
w('parts.csv',[H]+R);w('parts874.csv',[H]+R,'cp874');w('semi.csv',[H]+R,'utf-8',';')
w('small.csv',[H]+R[:12]);w('title.csv',[['ร้านอะไหล่ทดสอบ'],['ข้อมูล ณ 1 ธ.ค. 2568'],H]+R+[['รวม','','','','9999','','']])
w('reviews.csv',[['id','รีวิว']]+[[f'r{i}',f'ของดีมาก ส่งไว ครั้งที่ {i}'] for i in range(160)]);w('reviews874.csv',[['id','รีวิว']]+[[f'r{i}',f'ของดีมาก ส่งไว ครั้งที่ {i}'] for i in range(60)],'cp874')
w('codes.csv',[['รหัส']+H]+[[f'A{i:04d}']+r for i,r in enumerate(R)])
w('no.csv',[['ลำดับ']+H]+[[i+1]+r for i,r in enumerate(R)])
w('ledger.csv',[['สินค้า','วันที่','จำนวน']]+[[random.choice(['ข้าวสาร','น้ำปลา','น้ำตาลทราย']),f'2025-11-{i%28+1:02d}',i%7+1] for i in range(300)])
open('menu.md','w').write('# ข้อมูลร้าน\n- เปิด 9 โมง\n\n'+'\n'.join(f'## เมนูที่ {i} แกง{random.choice(K)}\n- ราคา {40+i} บาท\n- ต้นทุน {20+i} บาท\n- หมายเหตุ เผ็ด{i%4}\n' for i in range(200))+'\n## เปลี่ยนล่าสุด\n- 2025-12-01 | เมนูที่ 3 แกงหัวเทียน | ราคา เป็น 99\n')
T=['ลาพักร้อน','คืนเงิน','เวลาเข้างาน','ค่าล่วงเวลา','เครื่องแบบ','ความปลอดภัย','การจ่ายเงินเดือน']
doc=lambda n:'\n\n'.join(f'## ข้อ {i} {T[i%7]}\n'+f'เรื่อง{T[i%7]}ต้องแจ้งล่วงหน้า {i+3} วัน และผู้จัดการอนุมัติเมื่อเกิน {i*50+100} บาท MARK{i} '+'พนักงานทุกคนต้องปฏิบัติตามระเบียบนี้อย่างเคร่งครัดเพื่อประโยชน์ของส่วนรวม '*8 for i in range(n))
open('doc.txt','w').write(doc(12));open('long79.txt','w').write(doc(79));open('long399.txt','w').write(doc(399));open('tiny.txt','w').write(doc(2))
open('chat.jsonl','w').write('\n'.join(json.dumps({'messages':[{'role':'user','content':f'ถามเรื่อง{T[i%7]} {i}'},{'role':'assistant','content':'ตอบ '*30}]},ensure_ascii=False) for i in range(33)))
json.dump([dict(ชื่อ=r[0],ราคา=r[3]) for r in R],open('list.json','w'),ensure_ascii=False)
def x(p,sheets):
    b=openpyxl.Workbook();b.remove(b.active)
    for n,rows in sheets:
        s=b.create_sheet(n)
        for r in rows:s.append(r)
    b.save(p);return b
x('parts.xlsx',[('Sheet1',[H]+R)])
x('two.xlsx',[('สต็อก',[H]+R[:64]),('ลูกค้า',[['ชื่อลูกค้า','โทร','ยอดค้าง']]+[[f'ลูกค้า{chr(0xe01+i)}{chr(0xe05+i)}',f'08{i:08d}',i*100] for i in range(40)]+[['อู่ช่างสมหมาย','0811111111',7777]])])
x('twosmall.xlsx',[('ก',[['ชื่อ','ราคา'],['ส้ม',10]]),('ข',[['ชื่อ','ราคา','หน่วย'],['ทุเรียน',250,'กก.']])])
x('months.xlsx',[(m,[['สินค้า','ยอดขาย']]+[[r[0],r[6]+j*1000] for r in R]+[['รวม',5]]) for j,m in enumerate(['มกราคม','กุมภาพันธ์','มีนาคม'])])
x('title.xlsx',[('S',[['รายงานสต็อก ร้านทดสอบ'],[],[None]+H]+[[None]+r for r in R]+[[None,'รวมทั้งหมด',None,None,None,sum(r[4] for r in R)]])])
b=openpyxl.Workbook();s=b.active;s.append(['ชื่อ','ราคา','จำนวน','รวมเงิน','วันที่','เวลา'])
for i in range(5):s.append([f'ของ{i}',10.5+i,i,f'=B{i+2}*C{i+2}',datetime.date(2025,12,i+1),datetime.time(9,30)])
h=b.create_sheet('ลับ');h.append(['a','b']);h.append([1,2]);h.sheet_state='hidden';b.save('formula.xlsx')
b=openpyxl.Workbook();s=b.active;s.append(['หมวด','ชื่อ','ราคา']);[s.append([['ผลไม้','ผัก'][i//2] if i%2==0 else None,f'ชื่อ{i}',i]) for i in range(4)];s.merge_cells('A2:A3');s.merge_cells('A4:A5');b.save('merge.xlsx')
x('onecol.xlsx',[('S',[['รีวิว']]+[[f'ดีมาก {i}'] for i in range(50)])])

# the same tables as .xlsb
xlsb.write('parts.xlsb',[('Sheet1',[H]+R)])
xlsb.write('two.xlsb',[('สต็อก',[H]+R[:64]),('ลูกค้า',[['ชื่อลูกค้า','โทร','ยอดค้าง']]+[[f'ลูกค้า{chr(0xe01+i)}{chr(0xe05+i)}',f'08{i:08d}',i*100] for i in range(40)]+[['อู่ช่างสมหมาย','0811111111',7777]])])
xlsb.write('months.xlsb',[(m,[['สินค้า','ยอดขาย']]+[[r[0],r[6]+j*1000] for r in R]+[['รวม',5]]) for j,m in enumerate(['มกราคม','กุมภาพันธ์','มีนาคม'])])
xlsb.write('title.xlsb',[('S',[['รายงานสต็อก ร้านทดสอบ'],[],[None]+H]+[[None]+r for r in R]+[[None,'รวมทั้งหมด',None,None,None,sum(r[4] for r in R)]])])
xlsb.write('kinds.xlsb',[('ชนิด',[['หมวด','ชื่อ','ราคา','วันที่','มีของ','รวม','หมายเหตุ']]+[['ผลไม้' if i==0 else 'ผัก' if i==2 else None,f'ชื่อ{i}',10.25+i,datetime.date(2025,12,i+1),i%2==0,('f',20.5*(i+1)),('f','ส่งแล้ว') if i else ('e',42)] for i in range(4)],{'merge':[(1,2,0,0),(3,4,0,0)]}),('ลับ',[['a','b'],[1,2]],{'hidden':True})])
xlsb.write('y1904.xlsb',[('S',[['ชื่อ','วันที่'],['ส้ม',datetime.date(2025,12,24)],['เงาะ',datetime.date(2025,12,25)]])],d1904=True)
