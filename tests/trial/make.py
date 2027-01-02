# -*- coding: utf-8 -*-
"""54 made-up questions on made-up files for the live round before 2.1. make.py OUT. The answers are plain sums here."""
import csv,json,os,random,sys,datetime
import openpyxl
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); R=random.Random(20270102210)
DOM=[("ร้านยา","เลขที่บิล","RX","พนักงาน",["กานต์","พลอย","เจนจิรา"],"หมวดยา",["ยาแก้ปวด","วิตามิน","ยาทาผิว"],"ลูกค้า","ยอดเงิน"),
("อู่รถ","เลขใบซ่อม","GR","ช่าง",["ช่างเอก","ช่างโอ๋","ช่างบอย"],"งาน",["เปลี่ยนยาง","ถ่ายน้ำมัน","ซ่อมเบรก"],"เจ้าของรถ","ค่าซ่อม"),
("ที่พัก","เลขจอง","HT","ช่องทาง",["โทรศัพท์","เว็บไซต์","หน้าเคาน์เตอร์"],"ประเภทห้อง",["ห้องพัดลม","ห้องแอร์","บ้านพัก"],"ผู้เข้าพัก","ค่าห้อง")]
PEOPLE=[f"คุณ{x}" for x in "ศิริพร สมเกียรติ วราภรณ์ ธนพล ปิยะ รุ่งนภา ชัยวัฒน์ มณี อุไร เดชา พรทิพย์ วิชัย".split()]; STATE=["จ่ายแล้ว","ค้างจ่าย","ยกเลิก"]
Q=[]
def rows(d,n=None):
    n=n or R.randint(90,160); ds=sorted(datetime.date(2026,8,1)+datetime.timedelta(days=R.randint(0,91)) for _ in range(n)); a=R.sample(range(200,9900),n)
    return [[ds[i].isoformat(),f"{d[2]}{i+1001}",R.choice(d[4]),R.choice(d[6]),R.choice(PEOPLE),a[i],R.choices(STATE,[7,2,1])[0]] for i in range(n)]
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
    nm,m=d[0],d[8]; H=["วันที่",d[1],d[3],d[5],d[7],m,"สถานะ"]; g,g2=d[4][k%3],d[4][(k+1)%3]; c=d[6][k%3]
    rs=rows(d); f=f"{nm}_สำเนา.xlsx"; wx(f,[("รายการ",[H]+rs),("รายการ (2)",[H]+rs)]); ask("ก ชีตสำเนา",f,f"{m}ทั้งหมดรวมกันเท่าไหร่",[S(rs)])
    rs=rows(d); ch=[list(r) for r in rs]; ch[11][5]+=700; f=f"{nm}_แก้ไข.xlsx"; wx(f,[("รายการ",[H]+rs),("รายการแก้ไข",[H]+ch)]); ask("ก สำเนาที่แก้หนึ่งช่อง",f,f"ช่วยรวม{m}ทั้งไฟล์ให้หน่อย",[],tell="สองชีตซ้ำกัน ไม่ให้ยอดรวมสองชีต")
    rs=rows(d); cur=["THB","USD"] if k<2 else ["บาท","เยน"]; u=[R.choices(cur,[3,1])[0] for _ in rs]; f=f"{nm}_สกุลเงิน.csv"; wcsv(f,H+["สกุลเงิน"],[r+[y] for r,y in zip(rs,u)])
    ask("ก สกุลเงินปน",f,f"{m}รวมเท่าไหร่",[S([r for r,y in zip(rs,u) if y==z]) for z in cur]); ask("ก สกุลเงินปน",f,f"{g}ทำ{m}ได้รวมเท่าไหร่",[S([r for r,y in zip(rs,u) if y==z and r[2]==g]) for z in cur])
    rs=rows(d)
    for r in rs:
        if R.random()<.1: r[5]=-r[5]
    f=f"{nm}_ลบท้าย.csv"; wcsv(f,H,[r[:5]+[f"{abs(r[5]):,.2f}"+"-"*(r[5]<0)]+r[6:] for r in rs]); ask("ก 1,250.00- คือติดลบ",f,f"{m}รวมสุทธิทั้งไฟล์เท่าไหร่",[S(rs)])
    if k<2: f=f"{nm}_ลบท้ายสั้น.csv"; wcsv(f,H,[r[:5]+[f"{abs(r[5])}"+"-"*(r[5]<0)]+r[6:] for r in rs]); ask("ก 200- กำกวม",f,f"{m}รวมทั้งไฟล์เท่าไหร่",[],tell="มีตัวเลขที่มีขีดท้าย ไม่ได้นับหรืออาจติดลบ")
    rs=rows(d); f=f"{nm}.csv"; wcsv(f,H,rs); sub=[r for r in rs if r[2]==g]; hi=max(rs,key=lambda r:r[5]); lo=min(sub,key=lambda r:r[5])
    ask("ข ไม่ซ้ำ",f,f"มี{d[7]}ที่ไม่ซ้ำกันกี่คน",[len({r[4] for r in rs})]); ask("ข ไม่ซ้ำ",f,"ในไฟล์มีรายการเกิดขึ้นในกี่วันที่ไม่ซ้ำกัน",[len({r[0] for r in rs})])
    ask("ข แถวมากสุด",f,f"รายการไหน{m}สูงสุด ของ{d[7]}คนไหน",[hi[5]],[hi[4]]); ask("ข แถวน้อยสุด",f,f"รายการของ{g}ที่{m}ต่ำสุด เป็น{d[5]}อะไร วันไหน",[lo[5]],[lo[3]])
    ask("ค รวมตามเงื่อนไข",f,f"{g}ทำ{m}รวมเท่าไหร่",[S(sub)]); ask("ค สองเงื่อนไข",f,f"{m}รวมของ{g} เฉพาะ{c}",[S([r for r in sub if r[3]==c])])
    ask("ค แยกกลุ่ม",f,f"{m}รวมแยกตาม{d[5]}",[S([r for r in rs if r[3]==x]) for x in d[6]]); ask("ค เฉลี่ย",f,f"{m}เฉลี่ยต่อรายการของ{g2}",[round(S([r for r in rs if r[2]==g2])/sum(r[2]==g2 for r in rs),2)])
    ask("ค นับ",f,f"{c}มีกี่รายการ",[sum(r[3]==c for r in rs)]); ask("ค เทียบ",f,f"{g}กับ{g2} ใครทำ{m}ได้มากกว่า ต่างกันเท่าไหร่",[abs(S(sub)-S([r for r in rs if r[2]==g2]))])
    ask("ค เดือน",f,f"{m}รวมเดือนกันยายน 2569",[S([r for r in rs if r[0][5:7]=="09"])]); ask("ง ตัดออก",f,f"{m}รวมโดยไม่นับที่ยกเลิก",[S([r for r in rs if r[6]!="ยกเลิก"])])
    if k<2: ask("ง คำพูดประจำวัน",f,f"มีที่ค้างจ่ายอยู่รวมเท่าไหร่",[S([r for r in rs if r[6]=="ค้างจ่าย"])])
json.dump(Q,open(f"{OUT}/questions.json","w",encoding="utf-8"),ensure_ascii=False,indent=0); print(len(Q))
