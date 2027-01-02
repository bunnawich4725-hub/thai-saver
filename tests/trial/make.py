# -*- coding: utf-8 -*-
"""60 made-up questions on made-up files for the third live round before 2.1. make.py OUT. The answers are plain sums here."""
import csv,json,os,random,sys,datetime,statistics
import openpyxl
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); R=random.Random(20270102530)
# name, number of the document, its letters, who, the whos, kind, the kinds, person, money, a day, goods
DOM=[("ร้านดอกไม้","เลขใบสั่ง","FL","คนจัด",["ป้าแดง","น้องบัว","ครูนก"],"โอกาส",["งานแต่ง","รับปริญญา","เยี่ยมไข้"],"ผู้สั่ง","ค่าดอกไม้",["ริบบิ้น","แจกันแก้ว","กุหลาบ","กระดาษห่อ"]),
("โรงยิม","เลขสัญญา","GY","เทรนเนอร์",["โค้ชบาส","โค้ชแนน","โค้ชโต้ง"],"คลาส",["โยคะ","มวยไทย","ปั่นจักรยาน"],"ผู้เรียน","ค่าเรียน",["ขวดน้ำ","ผ้าขนหนู","ถุงมือชก","เสื่อโยคะ"]),
("งานช่าง","เลขใบงาน","FX","หัวหน้าทีม",["ทีมเหนือ","ทีมใต้","ทีมกลาง"],"ประเภทงาน",["เดินสายไฟ","ทาสีบ้าน","ปูกระเบื้อง"],"เจ้าของบ้าน","ค่าแรง",["สีรองพื้น","สายไฟ","กระเบื้องลายไม้","ปูนกาว"])]
PEOPLE=[f"คุณ{x}" for x in "พัชรี ธีรเดช อรทัย สุรชัย นงนุช วิทยา เบญจมาศ เอกชัย รัตนา มานพ".split()]; STATE=["โอนแล้ว","ค้างชำระ","ยกเลิก"]
Q=[]
def rows(d,n=None):
    n=n or R.randint(85,150); ds=sorted(datetime.date(2026,9,1)+datetime.timedelta(days=R.randint(0,90)) for _ in range(n)); a=R.sample(range(150,8900),n)
    return [[ds[i].isoformat(),f"{d[2]}{i+2001}",R.choice(d[4]),R.choice(d[6]),R.choice(PEOPLE),a[i],R.choices(STATE,[7,2,1])[0]] for i in range(n)]
def wcsv(f,H,rs):
    with open(f"{OUT}/{f}","w",encoding="utf-8",newline="") as o: w=csv.writer(o); w.writerow(H); w.writerows(rs)
def wx(f,sheets):
    b=openpyxl.Workbook(); b.remove(b.active)
    for t,rs in sheets:
        s=b.create_sheet(t)
        for r in rs: s.append(r)
    b.save(f"{OUT}/{f}")
def ask(kind,f,q,gold,names=(),tell=""): Q.append(dict(id=len(Q)+1,kind=kind,file=f,q=q,gold=gold,names=list(names),tell=tell))
S=lambda rs:sum(r[5] for r in rs)
for k,d in enumerate(DOM):
    nm,m=d[0],d[8]; H=["วันที่",d[1],d[3],d[5],d[7],m,"สถานะ"]; g,g2=d[4][(k+1)%3],d[4][(k+2)%3]; c=d[6][(k+2)%3]
    rs=rows(d); f=f"{nm}_สำเนา.xlsx"; wx(f,[("ไตรมาสสาม",[H]+rs),("ไตรมาสสาม (2)",[H]+rs)]); ask("ก ชีตสำเนา",f,f"{m}ทุกรายการรวมแล้วกี่บาท",[S(rs)])
    rs=rows(d); ch=[list(r) for r in rs]; ch[7][5]+=450; f=f"{nm}_แก้ไข.xlsx"; wx(f,[("ต้นฉบับ",[H]+rs),("ตรวจแล้ว",[H]+ch)]); ask("ก สำเนาที่แก้หนึ่งช่อง",f,f"{m}รวมทั้งหมดในไฟล์นี้เท่าไหร่",[],tell="สองชีตซ้ำกัน ไม่ให้ยอดรวมสองชีต")
    rs=rows(d); cur=["บาท","ดอลลาร์"] if k<2 else ["THB","EUR"]; u=[R.choices(cur,[3,1])[0] for _ in rs]; f=f"{nm}_สกุลเงิน.csv"; wcsv(f,H+["สกุลเงิน"],[r+[y] for r,y in zip(rs,u)])
    ask("ก สกุลเงินปน",f,f"รวม{m}ให้หน่อย",[S([r for r,y in zip(rs,u) if y==z]) for z in cur])
    rs=rows(d)
    for r in rs:
        if R.random()<.1: r[5]=-r[5]
    f=f"{nm}_คืนเงิน.csv"; wcsv(f,H,[r[:5]+[f"{abs(r[5]):,.2f}"+"-"*(r[5]<0)]+r[6:] for r in rs]); ask("ก 1,250.00- คือติดลบ",f,f"{m}สุทธิหลังหักยอดที่คืนเงินเป็นเท่าไหร่",[S(rs)])
    rs=rows(d); f=f"{nm}.csv"; wcsv(f,H,rs); sub=[r for r in rs if r[2]==g]; hi=max(rs,key=lambda r:r[5]); lo=min(sub,key=lambda r:r[5])
    ask("ข ไม่ซ้ำ",f,f"{d[7]}มีกี่คน ถ้าคนเดิมมาหลายครั้งให้นับเป็นคนเดียว",[len({r[4] for r in rs})])
    ask("ข แถวมากสุด",f,f"{d[7]}คนไหนมีรายการที่{m}สูงที่สุด และสูงเท่าไหร่",[hi[5]],[hi[4]]); ask("ข แถวน้อยสุด",f,f"รายการที่{m}ต่ำที่สุดของ{g} {d[1]}อะไร และเป็น{d[5]}ไหน",[lo[5]],[lo[3],lo[1]])
    ask("ค รวมตามเงื่อนไข",f,f"รวม{m}เฉพาะของ{g}",[S(sub)]); ask("ค สองเงื่อนไข",f,f"{g}ได้{m}จาก{c}รวมเท่าไหร่",[S([r for r in sub if r[3]==c])])
    ask("ค แยกกลุ่ม",f,f"{d[5]}แต่ละอย่างได้{m}รวมเท่าไหร่",[S([r for r in rs if r[3]==x]) for x in d[6]]); ask("ค เฉลี่ย",f,f"{m}เฉลี่ยต่อรายการของ{g2}เท่าไหร่",[round(S([r for r in rs if r[2]==g2])/sum(r[2]==g2 for r in rs),2)])
    ask("ค นับ",f,f"{c}มีทั้งหมดกี่รายการ",[sum(r[3]==c for r in rs)]); ask("ค เทียบ",f,f"เทียบ{m}รวมของ{g}กับ{g2} ต่างกันเท่าไหร่",[abs(S(sub)-S([r for r in rs if r[2]==g2]))])
    ask("ค เดือน",f,f"{m}รวมของเดือน พ.ย. 2569",[S([r for r in rs if r[0][5:7]=="11"])]); ask("ง ตัดออก",f,f"{m}รวมทั้งหมด ยกเว้นรายการที่ยกเลิก",[S([r for r in rs if r[6]!="ยกเลิก"])])
    ask("ง คำพูดประจำวัน",f,f"ยังมี{m}ที่ค้างอยู่เท่าไหร่",[S([r for r in rs if r[6]=="ค้างชำระ"])])
    ask("จ มัธยฐาน",f,f"หามัธยฐานของ{m}",[statistics.median([r[5] for r in rs])]); ask("จ ช่วงวันที่",f,f"{m}รวมช่วงวันที่ 3 ถึง 19 ต.ค. 2569",[S([r for r in rs if "2026-10-03"<=r[0]<="2026-10-19"])])
    ask("จ สองคอลัมน์",f,f"ตาราง{m}รวมของแต่ละ{d[3]} แยก{d[5]}ด้วย",[S([r for r in rs if r[2]==a and r[3]==b]) for a in d[4] for b in d[6]])
    pr=[[f"P{k+1}{i+1:02d}",x,R.randint(20,400)] for i,x in enumerate(d[9])]; sl=[[(datetime.date(2026,9,1)+datetime.timedelta(days=i)).isoformat(),R.choice(pr)[0],R.randint(1,12)] for i in range(70)]; of={p[0]:p[2] for p in pr}
    f=f"{nm}_สินค้า.xlsx"; wx(f,[("ขาย",[["วันที่","รหัสสินค้า","จำนวน"]]+sl),("ราคา",[["รหัสสินค้า","ชื่อสินค้า","ราคาต่อชิ้น"]]+pr)]); ask("จ สองตาราง",f,"ยอดขายสินค้ารวมกี่บาท คิดจากราคาต่อชิ้น",[sum(of[s[1]]*s[2] for s in sl)])
json.dump(Q,open(f"{OUT}/questions.json","w",encoding="utf-8"),ensure_ascii=False,indent=0); print(len(Q))
