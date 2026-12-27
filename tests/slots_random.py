"""Random slots over six tables, every figure worked out here from the csv: slots_random.py SKILL_FOLDER [HOW_MANY] [SEED]

A question whose slots agree with it must give the figure, with no doubt that is wrong; with one slot dropped the question has to do it
or the answer must say so, and with another value in it the answer must say so. The second half has names written in one, such as ผ้าเบรกวีออสของเทียบ."""
import collections,csv,os,random,re,sys,tempfile
for x in (sys.stdout,sys.stderr): x.reconfigure(encoding="utf-8")
sys.dont_write_bytecode=True; os.environ["THAI_SAVER_CACHE"]="0"; sys.path.insert(0,os.path.join(os.path.abspath(sys.argv[1]),"scripts")); import ask
os.chdir(tempfile.mkdtemp()); R=random.Random(5)
def w(n,h,rows):
    with open(n,"w",newline="",encoding="utf-8") as f: csv.writer(f).writerows([h,*rows])
w("คลินิก.csv",["วันนัด","ชื่อคนไข้","หมอ","บริการ","ค่ารักษา (บาท)","ชำระ"],[(f"2569-{R.randint(9,12):02}-{R.randint(1,28):02}",R.choice(["สมชาย ใจดี","มาลี ศรีสุข","วิชัย"]),R.choice(["หมอเอ","หมอบี"]),R.choice(["ขูดหินปูน","อุดฟัน","ถอนฟัน","จัดฟัน"]),R.randint(5,40)*100,R.choice(["จ่ายแล้ว","ค้างจ่าย"])) for _ in range(90)])
w("กาแฟ.csv",["เดือน","สาขา","เมนู","แก้ว","ยอดขาย","ต้นทุน"],[(m,s,k,c:=R.randint(20,90),c*55,c*20) for m in ["มกราคม","กุมภาพันธ์","มีนาคม"] for s in ["บางนา","รังสิต"] for k in ["ลาเต้","ชาไทย","ชาเขียว","ชา","มอคค่า"]])
w("ห้อง.csv",["ห้อง","ชั้น","ผู้เช่า","ค่าเช่า","ค่าน้ำ","ค่าไฟ","สถานะ"],[(100*f+i,f,f"ผู้เช่า {f}{i}",R.choice([3500,4200]),R.randint(80,300),R.randint(300,1500),R.choice(["เช่าอยู่","ว่าง"])) for f in (1,2,3) for i in range(1,11)])
w("สต.csv",["สินค้า","ยี่ห้อ","คงเหลือ","จุดสั่งซื้อ","ต้นทุน","ราคาขาย","ขายต่อเดือน"],[(f"{a} {b}",b,R.randint(0,40),R.randint(5,15),c:=R.randint(50,500),c+80,R.randint(1,30)) for a in ["ผ้าเบรก","ไส้กรอง","น้ำมันเครื่อง","หัวเทียน"] for b in ["โตโยต้า","ฮอนด้า","อีซูซุ","นิสสัน"]])
N,seed=int((sys.argv[2:] or [400])[0]),int((sys.argv[3:] or [1])[0]); R=random.Random(seed)
Rr=random.Random(77)
w("ขนส่ง.csv",["เลขพัสดุ","วันส่ง","ปลายทาง","ขนส่ง","น้ำหนัก (กก.)","ค่าส่ง","สถานะ"],[(f"TH{i:04}",f"{Rr.randint(1,28)}/{Rr.randint(1,6)}/2569",Rr.choice(["กรุงเทพ","ขอนแก่น","ภูเก็ต","เชียงใหม่"]),Rr.choice(["Flash","Kerry","ไปรษณีย์ไทย"]),Rr.randint(1,20),Rr.randint(30,200),Rr.choice(["ส่งแล้ว","ตีกลับ","ระหว่างทาง"])) for i in range(200)])
w("สวน.csv",["แปลง","พืช","อำเภอ","พื้นที่ (ไร่)","ผลผลิต (กก.)","รายได้","ปุ๋ย"],[(f"แปลง {i}",Rr.choice(["ทุเรียน","มังคุด","ลองกอง"]),Rr.choice(["เมือง","ท่าใหม่","ขลุง"]),Rr.randint(2,30),Rr.randint(200,5000),Rr.randint(10,300)*1000,Rr.choice(["อินทรีย์","เคมี"])) for i in range(1,70)])
w("วิ่ง.csv",["Name","Team","Distance (km)","Fee","Shirt size","Paid"],[(f"Runner {i}",Rr.choice(["Red","Blue","Green"]),Rr.choice([5,10,21]),Rr.choice([500,800,1200]),Rr.choice(["S","M","L"]),Rr.choice(["yes","no"])) for i in range(120)])
# file: words columns, {measure: ([slot words],[question words], f, unit question)}, noun
f=lambda k: (lambda x: float(x[k]))
T={"คลินิก.csv":(["ชื่อคนไข้","หมอ","บริการ","ชำระ"],{"เงิน":(["เงิน","ค่ารักษา","รายได้","ยอดเงิน"],["ได้เงินเท่าไร","เป็นเงินกี่บาท"],f("ค่ารักษา (บาท)"))},"วันนัด"),
"กาแฟ.csv":(["สาขา","เมนู","เดือน"],{"แก้ว":(["แก้ว","กี่แก้ว","จำนวนแก้ว"],["ขายได้กี่แก้ว"],f("แก้ว")),"ขาย":(["ยอดขาย","เงิน"],["ยอดขายเท่าไร","ขายได้กี่บาท"],f("ยอดขาย")),"กำไร":(["กำไร","ยอดขาย - ต้นทุน"],["กำไรเท่าไร"],lambda x:float(x["ยอดขาย"])-float(x["ต้นทุน"]))},""),
"ขนส่ง.csv":(["ปลายทาง","ขนส่ง","สถานะ"],{"ค่าส่ง":(["ค่าส่ง","ค่าส่งรวม"],["ค่าส่งเท่าไร","จ่ายค่าส่งไปกี่บาท"],f("ค่าส่ง")),"หนัก":(["น้ำหนัก","น้ำหนักรวม"],["หนักรวมกี่กิโล","น้ำหนักเท่าไร"],f("น้ำหนัก (กก.)")),"ชิ้น":(["กี่รายการ","จำนวนรายการ","นับรายการ"],["มีกี่รายการ","กี่กล่อง"],None)},"วันส่ง"),
"สวน.csv":(["พืช","อำเภอ","ปุ๋ย"],{"ไร่":(["พื้นที่","กี่ไร่"],["มีกี่ไร่","พื้นที่เท่าไร"],f("พื้นที่ (ไร่)")),"ผล":(["ผลผลิต"],["ผลผลิตเท่าไร","ได้ผลผลิตกี่กิโล"],f("ผลผลิต (กก.)")),"รายได้":(["รายได้","เงิน"],["รายได้เท่าไร"],f("รายได้")),"แปลง":(["กี่แปลง","กี่รายการ"],["มีกี่แปลง"],None)},""),
"วิ่ง.csv":(["Team","Shirt size"],{"fee":(["Fee","ค่าสมัคร" if 0 else "fee"],["Fee เท่าไร"],f("Fee")),"คน":(["กี่คน"],["มีกี่คน"],None)},""),
"สต.csv":(["ยี่ห้อ"],{"มูล":(["มูลค่าทุน","ต้นทุน*คงเหลือ"],["มูลค่าทุนเท่าไร"],lambda x:float(x["ต้นทุน"])*float(x["คงเหลือ"])),"เหลือ":(["คงเหลือ"],["คงเหลือเท่าไร"],f("คงเหลือ")),"ขาย":(["ยอดขาย"],["ยอดขายต่อเดือนเท่าไร"],lambda x:float(x["ราคาขาย"])*float(x["ขายต่อเดือน"]))},"")}
FM="มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม".split(); SM="ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()
def mon(x,c):
    v=x[c]; return int(v.split("-")[1]) if "-" in v else int(v.split("/")[1])
def fm(v): v=round(v,2); return f"{v:,.2f}".rstrip("0").rstrip(".")
def has(out,v): return re.search(rf"(?<![\d,.]){re.escape(fm(v))}(?![\d]|,\d|\.\d)",out)
S=collections.Counter(); shown=collections.Counter()
def bad(kind,l,o,want=""):
    S[kind]+=1
    if shown[kind]<6 : shown[kind]+=1; print("**",kind,"|",l,"| want",want); print("    "+"\n    ".join(x[:260] for x in o.split("\n")[1:7]))
for _ in range(N):
    file=R.choice(list(T)); cols,ms,dc=T[file]; rows=list(csv.DictReader(open(file,encoding="utf-8")))
    m=R.choice(list(ms)); sw,qw,fn=ms[m]; g=fn or (lambda x:1)
    keep=lambda x:True; only=[]; outs=[]; used=set(); qk=[]; tests=[]
    for c in R.sample(cols,R.choice([0,1,1,2]) if len(cols)>1 else R.choice([0,1])):
        vals=sorted({x[c] for x in rows}); k=R.choice([1,1,2]) if len(vals)>2 else 1; vs=R.sample(vals,k); used.add(c)
        tests.append((c,set(vs),True)); word=[(v if R.random()<.8 or len(v)<3 else f"{c}{R.choice(['','='])}{v}") for v in vs]
        only.append(R.choice([","," และ ","กับ"]).join(word)); qk.append("กับ".join(vs))
    if dc and R.random()<.3:
        mm=sorted({mon(x,dc) for x in rows}); k=R.choice(mm); tests.append(("#",{k},True)); only.append(R.choice([FM[k-1],SM[k-1],"เดือน"+FM[k-1]])); qk.append("เดือน"+R.choice([FM[k-1],SM[k-1]]))
    rest=[c for c in cols if c not in used and len({x[c] for x in rows})>1]
    qo=""
    if rest and R.random()<.4:
        c=R.choice(rest); v=R.choice(sorted({x[c] for x in rows})); tests.append((c,{v},False)); outs.append(R.choice([v,v,"ที่"+v])); qo=R.choice([f"ไม่นับ{v}",f"ไม่รวม{v}",f"ยกเว้น{v}",f"ตัด{v}ออก",f"ไม่เอา{v}"]); used.add(c)
    ok=lambda x: all(((mon(x,dc) if c=="#" else x[c]) in vs)==yes for c,vs,yes in tests)
    left=[x for x in rows if ok(x)]
    if not left: continue
    kind=R.choice(["plain","plain","group","compare","share","mean"]); q=[]; sl=[]; want=[]
    rest=[c for c in cols if c not in used]
    if kind in("group","compare") and not rest: kind="plain"
    if kind=="mean" and not fn: kind="plain"
    if kind=="share" and not only: kind="plain"
    a=R.choice(sw); body=" ".join([R.choice(["","ขอ"])+" ".join(qk),qo]).strip()
    if kind=="plain": want=[sum(map(g,left))]; Q=f"{body} {R.choice(qw)}"
    if kind=="mean": want=[sum(map(g,left))/len(left)]; a=R.choice([a+"เฉลี่ย","เฉลี่ย"+a]) if "-" not in a and "*" not in a and not a.startswith("กี่") else a; Q=f"{body} {R.choice(qw)} โดยเฉลี่ย"
    if kind=="group":
        c=R.choice(rest); G=collections.defaultdict(float)
        for x in left: G[x[c]]+=g(x)
        want=list(G.values()); sl.append("แยก="+R.choice([c,"แต่ละ"+c,"ราย"+c])); Q=f"{body} แต่ละ{c} {R.choice(qw)}"
    if kind=="compare":
        c=R.choice(rest); vs=sorted({x[c] for x in left})
        if len(vs)<2: continue
        u,v=R.sample(vs,2); y=[sum(g(x) for x in left if x[c]==k) for k in(u,v)]; want=[*y]+([abs(y[0]-y[1])] if y[0]!=y[1] else []); sl.append(f"เทียบ={u}{R.choice([',',' กับ ',' และ '])}{v}"); Q=f"{body} {u}กับ{v} {R.choice(qw)} ต่างกันเท่าไร"
    if kind=="share":
        whole=[x for x in rows if all(((mon(x,dc) if c=="#" else x[c]) in vs)==yes for c,vs,yes in tests if not yes)]
        want=[]; pct=f"{sum(map(g,left))*100/sum(map(g,whole)):.1f}%"; a="สัดส่วน"+a if fn and not a.startswith("กี่") and "*" not in a and "-" not in a else a
        if not a.startswith("สัดส่วน"): continue
        Q=f"{body} คิดเป็นกี่เปอร์เซ็นต์ {qw[0]}"
    oo=[]
    if only: oo.append("เฉพาะ="+R.choice([",",", "]).join(only))
    if outs: oo.append("ไม่นับ="+outs[0])
    sl=[f"ขอ={a}"]+oo+sl; R.shuffle(sl); l=f"{file} {Q} // {' '.join(sl)}"
    o=ask.answer([l]); b=o.split("\n",1)[-1]; S["n "+kind]+=1
    if "NOT CALC" in o or "NO DATA" in o: bad("refused",l,o,want)
    elif not all(has(b,v) for v in want) or kind=="share" and pct not in b: bad("WRONG",l,o,want or pct)
    elif re.search("(?m)^(CHECK|NOT APPLIED)",o) : bad("false doubt",l,o)
    if oo and kind!="share":
        k=R.choice(oo); l2=l.replace(k,"",1) ; o=ask.answer([l2]); S["dropped"]+=1
        if len({ok(x) for x in rows})<2 and 0: continue
        if not re.search("(?m)^(CHECK|NOT APPLIED|NOT CALC|NO DATA)",o): 
            if not all(has(o,v) for v in want): bad("SILENT",l2,o,want)
            else: S["dropped, still right"]+=1
    if kind in("plain","mean") and oo:
        l3=re.sub(r"ขอ=\S+( - \S+)?","",l); o=ask.answer([l3]); S["no want"]+=1
        if not re.search("(?m)^(CHECK|NOT APPLIED|NOT CALC|NO DATA|READ)",o) and not all(has(o,v) for v in want): bad("SILENT no want",l3,o,want)
    if only and tests[0][0]!="#":  # another value than the question says
        c,vs,_=tests[0]; other=[v for v in sorted({x[c] for x in rows}) if v not in vs and not any(v in z or z in v for z in vs)]
        if other:
            v=R.choice(other); l4=f"{file} {Q} // "+" ".join(z if not z.startswith("เฉพาะ") else "เฉพาะ="+v for z in sl); o=ask.answer([l4]); S["other value"]+=1
            if not re.search("(?m)^(CHECK|NOT APPLIED|NOT CALC|NO DATA)",o): bad("SILENT other",l4,o,want)
# names written in one: a question names some of their parts, and any of the slots may be missing or hold only a part of a name
SHOPS={"อะไหล่":(["ผ้าเบรก","กรองอากาศ","น้ำมันเครื่อง","หัวเทียน","ไส้กรองน้ำมัน","โช้คอัพ"],["วีออส","ซีวิค","แจ๊ส","ยาริส","ดีแมกซ์"],["ของแท้","ของเทียบ"]),
"เสื้อผ้า":(["เสื้อยืด","เสื้อเชิ้ต","กางเกงยีนส์","กระโปรง"],["สีดำ","สีขาว","สีกรมท่า","ลายสก็อต"],["ผู้ชาย","ผู้หญิง","เด็ก"]),
"ขนม":(["คุกกี้","บราวนี่","เค้กโรล","โดนัท"],["ช็อกโกแลต","ใบเตย","ส้มยูซุ","มัทฉะ"],["กล่องเล็ก","กล่องใหญ่"]),
"วัสดุ":(["ท่อพีวีซี","ข้องอ","สีทาบ้าน","ปูนฉาบ"],["ตราช้าง","ตราเสือ","ตรานกยูง"],["เกรดเอ","เกรดบี"])}
for i,(shop,(a,b,c)) in enumerate(SHOPS.items()):
    R4=random.Random(40+i); w(f"{shop}.csv",[["ชื่อสินค้า","รายการ","สินค้า","ชื่อ"][i],["คงเหลือ","สต็อก","เหลือ","จำนวนคงเหลือ"][i],"ราคา"],[(x+y+z,R4.randint(0,120),R4.randint(20,900)) for x in a for y in b for z in c if R4.random()<.95])
for _ in range(N):
    shop=R.choice(list(SHOPS)); file=shop+".csv"; rows=list(csv.reader(open(file,encoding="utf-8")))[1:]; groups=SHOPS[shop]
    head=next(csv.reader(open(file,encoding="utf-8")))[1]; picks=[R.random()<p for p in (.8,.6,.35)]
    if not any(picks): continue
    vals=[R.choice(g) if on else None for g,on in zip(groups,picks)]; two=None
    if vals[1] and not vals[2] and R.random()<.25: two=R.choice([v for v in groups[1] if v!=vals[1]])
    out=R.choice([v for v in groups[2]]) if not vals[2] and R.random()<.35 else None; over=R.choice([10,20,60,90]) if R.random()<.25 else None; less=R.random()<.5
    ok=lambda x: all(not v or v in x[0] or two and v==vals[1] and two in x[0] for v in vals) and not(out and out in x[0]) and (over is None or (int(x[1])<over if less else int(x[1])>over))
    left=[x for x in rows if ok(x)]
    if not left: continue
    name=(vals[0] or "")+(R.choice(["","ของ" if shop=="อะไหล่" else ""]) if vals[0] and vals[1] else "")+(vals[1] or "")+(R.choice(["กับ","และ"])+two if two else "")+(vals[2] or "")
    count=R.random()<.4; want=[len(left)] if count else [sum(int(x[1]) for x in left)]
    lim=(f"ที่{head}{'ไม่ถึง' if less else 'เกิน'} {over}" if over is not None else "")
    Q=" ".join(x for x in [R.choice(["","ขอ","ช่วยดู","พี่ครับ "])+name+lim, R.choice([f"ไม่รวม{out}",f"ไม่นับ{out}",f"ยกเว้น{out}",f"ไม่เอา{out}"]) if out else "", R.choice(["มีกี่รายการ","มีกี่ตัว"]) if count else R.choice(["เหลือกี่ชิ้น","เหลือเท่าไร","คงเหลือรวมเท่าไร","มีทั้งหมดกี่ชิ้น"])] if x)
    sl=[]
    first=(vals[1]+","+two if two else vals[1]) if vals[1] else None
    full=[x for x in ([ (vals[0] or "")+(vals[1] or "") ] if vals[0] and vals[1] and not two and R.random()<.4 else [vals[0],first]) if x]+[x for x in [vals[2]] if x]
    sl=[("ขอ=กี่รายการ" if count else f"ขอ={R.choice([head,'จำนวน'])}")]+(["เฉพาะ="+",".join(full+([f"{head} {'<' if less else '>'} {over}"] if over is not None else []))] if full else [])+([f"ไม่นับ={out}"] if out else [])
    for drop in range(3):
        some=[x for x in sl if x.startswith("ขอ") or drop==0 or R.random()<.5]
        if drop==2 and len(some)>1 and "เฉพาะ" in some[1]: some[1]="เฉพาะ="+R.choice(full)
        l=f"{file} {Q} // {' '.join(some)}"; o=ask.answer([l]); b=o.split("\n",1)[-1]; S["n name"]+=1
        good=all(has(b,v) for v in want); mark=re.search("(?m)^(CHECK|NOT APPLIED|NOT CALC|NO DATA)",o)
        if not good and not mark: bad("SILENT name",l,o,want)
        elif not good: bad("refused" if drop==0 else "marked name",l,o,want)
        elif re.search("(?m)^NOT APPLIED|^CHECK: (?!.*begins some)",o): bad("false doubt",l,o)
wrong=sum(v for k,v in S.items() if k in ("refused","WRONG","false doubt") or k.startswith("SILENT"))
print(dict(S)); print("random slots",sum(v for k,v in S.items() if k.startswith("n ") or k in ("dropped","no want","other value"))-wrong,"ok",wrong,"bad"); sys.exit(wrong>0)
