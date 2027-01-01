# -*- coding: utf-8 -*-  (Python 3.9 on Windows cuts a long line inside a Thai letter without it)
"""Checks of a packaged thai saver with a stand-in claude. check.py SKILL_FOLDER FIXTURES [sh|powershell|pwsh]
Every question goes through ts.sh or ts.ps1, the way the skill calls it."""
import os,re,shutil,subprocess,sys,tempfile,csv,time,concurrent.futures as cf
HERE=os.path.dirname(os.path.abspath(__file__));S,FX=map(os.path.abspath,sys.argv[1:3]);SHELL=(sys.argv[3:] or ['sh'])[0];WIN=os.name=='nt';ok=bad=0
for x in (sys.stdout,sys.stderr):x.reconfigure(encoding='utf-8')
import builtins
open=(lambda p,m='r',**k:builtins.open(p,m,**{**({} if 'b' in m else {'encoding':'utf-8'}),**k}))
ROOT=tempfile.mkdtemp(prefix='ทดสอบ ช่องว่าง ');BIN=os.path.join(ROOT,'bin dir');os.mkdir(BIN)
if WIN: open(BIN+'/claude.cmd','w').write(f'@"{sys.executable}" "%~dp0fake_claude.py" %*\r\n');shutil.copy(HERE+'/fake_claude.py',BIN)
else:
    open(BIN+'/claude','w').write(f'#!{sys.executable}\n'+open(HERE+'/fake_claude.py').read().split('\n',1)[1]);os.chmod(BIN+'/claude',0o755)
SK=os.path.join(ROOT,'สมชาย ใจดี','.claude','skills','thai-saver');shutil.copytree(S,SK);S=SK
EXE=shutil.which(SHELL) or sys.exit('no '+SHELL)
if WIN and SHELL=='sh': EXE=r'C:\Program Files\Git\bin\sh.exe'
CLEAN=os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if not shutil.which('claude',path=p))
q=lambda x:"'"+x.replace("'","''")+"'"
EMPTY=tempfile.mkdtemp(dir=ROOT)  # PowerShell makes folders of its own in the home folder
def box(*f):
    d=tempfile.mkdtemp(dir=ROOT);[shutil.copy(os.path.join(FX,x),d) for x in f];return d
def run(d,line=None,args=(),NOCLAUDE=False,**env):
    e={**os.environ,'PATH':CLEAN if NOCLAUDE else BIN+os.pathsep+CLEAN,'CLAUDE_CODE_SESSION_ID':'','CLAUDE_CODE_EXECPATH':'','HOME':EMPTY,'USERPROFILE':EMPTY,'APPDATA':EMPTY,'FAKELOG':d+'/.calls',**env}
    if SHELL=='sh': c,i=[EXE,S+'/scripts/ts.sh',*args],line or ''
    else:
        import base64
        ps=f"& {q(S+'/scripts/ts.ps1')} "+' '.join(a if re.fullmatch(r'[\w,]+',a) or a.startswith('--') else q(a) for a in args) if args else f"& {q(S+'/scripts/ts.ps1')} --asked @'\n{line or ''}\n'@"
        c,i=[EXE,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-EncodedCommand',base64.b64encode(('$ProgressPreference="SilentlyContinue"\n'+ps).encode('utf-16-le')).decode()],None
    r=subprocess.run(c,input=i,stdin=None if i is not None else subprocess.DEVNULL,capture_output=True,encoding='utf-8',errors='replace',cwd=d,env=e)
    if r.returncode or 'Traceback' in r.stderr: print('   exit',r.returncode,r.stderr[-600:])
    return r.stdout
def t(name,cond):
    global ok,bad
    ok+=bool(cond);bad+=not cond;print('ok ' if cond else 'BAD',name)
Q='ผ้าเบรกวีออสของเทียบเหลือกี่ชุด';ROW='ผ้าเบรก วีออส ของเทียบ|'
t('1 second sheet',"7777" in run(box('two.xlsx'),'two.xlsx อู่ช่างสมหมายค้างเท่าไร'))
t('1 same-heading sheets joined',all(m in run(box('months.xlsx'),'months.xlsx '+Q) for m in('มกราคม','กุมภาพันธ์','มีนาคม')))
o=run(box('months.xlsx'),'months.xlsx --sheet มีนาคม top ยอดขาย');t('1 one sheet on request','of 128' in o and '#' not in o)
b=box('long79.txt','long399.txt')
t('2 long file asks first','BIG FILE' in run(b,'long79.txt สรุปทั้งไฟล์') and len(os.listdir(b))==2)
run(b,args=['big','long79.txt','สรุปทั้งไฟล์']);run(b,args=['big','long399.txt','แปลทั้งไฟล์'])
m=lambda f:len(set(re.findall(r'MARK\d+',open(b+'/'+f).read())))
t('2 all 79 and 399 parts read',(m('long79-สรุป.md'),m('long399-แปล.md'))==(79,399))
t('2 no other model: says incomplete','INCOMPLETE' in run(b,'long399.txt สรุปทั้งไฟล์',NOCLAUDE=True))
b=box('reviews.csv');open(b+'/result.csv','w').write('MINE')
o=run(b,args=['rows','reviews.csv','x','--labels','ดี,แย่'])
t('3 result.csv untouched',open(b+'/result.csv').read()=='MINE' and len(list(csv.reader(open(b+'/result-2.csv',encoding='utf-8-sig'))))==161)
b=box('reviews874.csv');o=run(b,args=['rows','reviews874.csv','x','--labels','ดี,แย่'])
t('4 old Thai csv rows',next(csv.DictReader(open(b+'/result.csv',encoding='utf-8-sig')))['รีวิว'].startswith('ของดีมาก'))
b=box('parts.csv');t('5 no log',ROW in run(b,Q) and os.listdir(b)==['parts.csv'])
run(b,Q,THAI_SAVER_LOG='1');t('5 log only when asked',os.path.exists(b+'/thai-saver-log.jsonl') and 'only data file' in run(b,Q))
t('6 mistyped name refused','NO DATA' in run(b,'partz.csv '+Q) and ROW not in run(b,'partz.csv '+Q))
o=subprocess.run([sys.executable,S+'/scripts/ask.py'],input=('parts.csv '+Q).encode(),capture_output=True,cwd=b,env={**os.environ,'PYTHONIOENCODING':'cp1252','PYTHONUTF8':'0'}).stdout
t('7 other screen encoding',ROW in o.decode())
for f in 'title.csv','title.xlsx':
    o=run(box(f),f+' '+Q);t('8 title row '+f,'ผู้ขาย|ต้นทุน|ราคาขาย' in o and ROW in o)
    t('8 total row not counted '+f,'count 128, total 9,107' in run(box(f),f+' sum คงเหลือ'))
t('9 uncalculated formula warned','WARNING' in run(box('formula.xlsx'),'formula.xlsx รวมเงินเท่าไร'))
t('10 guide in package',os.path.exists(S+'/README.md'))
t('call: file found by item','two.xlsx' in run(box('two.xlsx','reviews.csv','doc.txt'),'อู่ช่างสมหมายค้างเท่าไร').splitlines()[0])
t('call: unclear asks','pick one' in run(box('parts.csv','reviews.csv'),'อะไรดี'))
t('call: nothing typed shows help','HELP' in run(box('parts.csv')))
t('haiku on request','JOB DONE by haiku' in run(box('doc.txt'),'doc.txt สรุปทั้งไฟล์ --haiku') )
# odd files
d=tempfile.mkdtemp();W=lambda n,x:open(d+'/'+n,'wb').write(x)
W('ไฟล์ มี ช่องว่าง.csv','ชื่อ,หมายเหตุ,ราคา\nส้ม,"หวาน\nมาก",10\nเงาะ,"a, b",20\nมะม่วง,,30\n'.encode())
o=run(d,'ไฟล์ มี ช่องว่าง.csv มะม่วงกี่บาท');t('odd: spaces, line break in a cell','มะม่วง|-|30' in o)
W('u16.txt','ชื่อ\tราคา\nส้ม\t10\nเงาะ\t20\n'.encode('utf-16'));t('odd: utf-16','เงาะ|20' in run(d,'u16.txt เงาะ'))
W('prose.txt','สวัสดี, นี่คือบันทึก\nวันนี้ฝนตก, รถติด\nพรุ่งนี้ประชุม 10 โมง\nจบ\n'.encode());t('odd: prose stays prose','พรุ่งนี้ประชุม 10 โมง' in run(d,'prose.txt ประชุมกี่โมง'))
W('empty.csv',b'');W('head.csv','ก,ข\n'.encode());W('lock.xlsx',b'\xd0\xcf\x11\xe0'+b'0'*99);W('jag.csv','ก,ข,ค\n1,2\n3,4,5,6\n'.encode())
t('odd: headings only are shown as they are','ก,ข' in run(d,'head.csv ราคาเท่าไร'))
for f in 'empty.csv','lock.xlsx':t('odd: '+f,run(d,f+' ราคาเท่าไร').startswith('NO DATA'))
run(d,args=['rows','jag.csv','x']);r=list(csv.reader(open(d+'/result.csv',encoding='utf-8-sig')));t('odd: uneven rows keep columns aligned',len({len(x) for x in r})==1)
t('odd: apostrophe',"NO DATA" not in run(d,"u16.txt ส้ม 'ราคา"))
t('odd: code in a formula refused','NO DATA' in run(box('parts.csv'),args=['parts.csv','top','__import__("os").getcwd()']))
# new in v.1.2
P=lambda f:run(box(f),f+' '+Q)
t('xlsb: question',ROW in P('parts.xlsb') and P('parts.xlsb')==P('parts.xlsx').replace('.xlsx','.xlsb'))
t('xlsb: file found without its name',ROW in run(box('parts.xlsb'),Q))
t('xlsb: second sheet',"7777" in run(box('two.xlsb'),'two.xlsb อู่ช่างสมหมายค้างเท่าไร'))
t('xlsb: same-heading sheets joined',all(m in run(box('months.xlsb'),'months.xlsb '+Q) for m in('มกราคม','กุมภาพันธ์','มีนาคม')))
o=run(box('months.xlsb'),'months.xlsb --sheet มีนาคม top ยอดขาย');t('xlsb: one sheet on request','of 128' in o)
t('xlsb: total row not counted','count 128, total 9,107' in run(box('title.xlsb'),'title.xlsb sum คงเหลือ'))
o=run(box('kinds.xlsb'),args=['kinds.xlsb','table'])
t('xlsb: dates, formulas, errors, merged cells, hidden sheet',all(x in o for x in('ชื่อ1|ผลไม้|11.25|2025-12-02|FALSE|41|ส่งแล้ว','#N/A','hidden sheets not read: ลับ')))
t('xlsb: 1904 dates','2025-12-24' in run(box('y1904.xlsb'),args=['y1904.xlsb','table']))
b=box('parts.xlsb');o=run(b,args=['rows','parts.xlsb','x','--labels','ดี,แย่']);t('xlsb: one job on every row',len(list(csv.reader(open(b+'/result.csv',encoding='utf-8-sig'))))==129 and 'ดี 128' in o)
W('bad.xlsb',b'PK\x03\x04junk');t('xlsb: damaged file says so',run(d,'bad.xlsb ราคา').startswith('NO DATA'))
t('doc: old file says what to do','cannot read .doc' in run(d,'old.doc ราคา'));W('old.xls',b'junk');t('xls: what is no Excel file says so','not a readable Excel file' in run(d,'old.xls ราคา'))
t("quotes in the question",ROW in run(box('parts.csv'),"parts.csv it's \"ผ้าเบรก วีออส ของเทียบ\" $HOME `x` %PATH% เหลือกี่ชุด"))
t('absolute path',ROW in run(d,'"'+box('parts.xlsb')+os.sep+'parts.xlsb" '+Q))
t('expression with spaces',"ต้นทุน" in run(box('parts.csv'),args=['parts.csv','top','(ราคาขาย - ต้นทุน) * ขายต่อเดือน','-n','3']) )
# new in v.1.3: a formula is worked out in full or refused, and cells without a number are named
H='รหัส,ชื่อสินค้า,คงเหลือ,จุดสั่งซื้อ,ต้นทุน,สาขา\n'
def stock(name,edit={},n=40,**col):
    """n rows; stock i, reorder point 10 + i % 3, cost 100. edit: {row: stock cell}; col: a function of i for a whole column"""
    c={'left':lambda i:str(i),'point':lambda i:str(10+i%3),'cost':lambda i:'100' if i else '1,100',**col}
    W(name,(H+''.join(f'P{i:02},ของชิ้นที่{i:02},"{edit.get(i,c["left"](i))}","{c["point"](i)}","{c["cost"](i)}",{"กข"[i%2]}\n' for i in range(n))).encode());return name
A=lambda f,*a:run(d,args=[f,*a]);LOW='คงเหลือ <= จุดสั่งซื้อ'
o=A(stock('n1.csv'),'where',LOW);t('formula: clean file, nothing left out','12 of 40 rows' in o and 'LEFT OUT' not in o)
for k,x in ('dash','-'),('n/a','N/A'),('blank',''),('excel error','#N/A'):
    o=A(stock('n2.csv',{3:x,30:x}),'where',LOW);t('formula: '+k+' is left out and named','11 of 40 rows' in o and 'LEFT OUT: 2 of 40' in o and 'ของชิ้นที่03' in o.split('LEFT OUT')[1] and 'ของชิ้นที่30' in o.split('LEFT OUT')[1])
o=A(stock('n2.csv',{3:'-',30:'-'}),'sum','ต้นทุน * คงเหลือ');t('formula: sum over a column with dashes','count 38, total 74,700' in o and 'LEFT OUT: 2 of 40' in o)
o=A('n2.csv','top','คงเหลือ','--low','-n','2');t('formula: top says what is left out','ของชิ้นที่00: 0' in o and 'LEFT OUT: 2 of 40' in o)
o=A('n2.csv','where',LOW,'--in','ของชิ้นที่05');t('formula: nothing said about rows not asked for','1 of 1 rows' in o and 'LEFT OUT' not in o)
o=A(stock('n3.csv',{i:'-' for i in range(5,35)}),'where',LOW);t('formula: mostly dashes','5 of 40 rows' in o and 'LEFT OUT: 30 of 40' in o)
o=A(stock('n4.csv',{3:'หมด',30:'หมด'}),'where',LOW);t('formula: sold out in a stock column is 0','13 of 40 rows' in o and 'COUNTED AS 0: 2' in o and 'LEFT OUT' not in o)
o=A(stock('n4.csv',cost=lambda i:'หมด' if i==3 else '100'),'sum','ต้นทุน');t('formula: sold out in another column is not 0','count 39' in o and 'LEFT OUT: 1 of 40' in o)
o=A(stock('n5.csv',{3:'3 ชิ้น',30:'30 ชิ้น'}),'where',LOW);t('formula: unit in some cells','12 of 40 rows' in o and 'UNIT' in o and 'ของชิ้นที่03: คงเหลือ 3 ชิ้น' in o)
for k,x in ('two units',{3:'3 ชิ้น',4:'4 โหล'}),('dozen among bare numbers',{4:'4 โหล'}),('percent among bare numbers',{4:'4%'}):
    o=A(stock('n6.csv',x),'where',LOW);t('formula: '+k+' refused','NO DATA' in o and 'คงเหลือ' in o and 'unit' in o and 'rows:' not in o)
o=A(stock('n7.csv',cost=lambda i:'฿1,100' if i==0 else '฿100'),'sum','ต้นทุน * คงเหลือ');t('formula: ฿ in every cell','total 78,000' in o and 'count 40' in o)
o=A(stock('n7.csv',cost=lambda i:['฿100','100 บาท','100','100.-'][i%4]),'sum','ต้นทุน * คงเหลือ');t('formula: ฿, บาท and .- are one unit','total 78,000' in o and 'count 40' in o)
o=A(stock('n8.csv',point=lambda i:'10'),'where',LOW);t('formula: a column with one value in every row','11 of 40 rows' in o)
o=A(stock('n9.csv',{3:'รอนับ'}),'sum','คงเหลือ');t('formula: other words are left out','count 39, total 777' in o and 'รอนับ' in o)
for k,x,w in ('misspelled','คงเหลือ <= จุดสั่ง','จุดสั่งซื้อ'),('no such field','ต้นทุน * กำไร','กำไร'),('longer name','คงเหลือสุทธิ <= จุดสั่งซื้อ','สุทธิ'),('text field','สาขา * 2','สาขา'):
    for c in 'where','sum','top':
        o=A('n1.csv',c,x);t(f'formula: {k} refused ({c})',o.count('\n')<=2 and 'NO DATA' in o and w in o)
t('formula: where needs a comparison','NO DATA' in A('n1.csv','where','คงเหลือ'))
o=run(d,'n2.csv ตัวไหนคงเหลือน้อยกว่าจุดสั่งซื้อ',ASK_WHOLE='1');t('question: left-out rows are named','LEFT OUT: 2 of 40' in o and 'คงเหลือ < จุดสั่งซื้อ: 11 rows' in o)
o=run(d,stock('n6.csv',{3:'3 ชิ้น',4:'4 โหล'})+' คงเหลือรวมเท่าไร',ASK_WHOLE='1');t('question: units that differ are said','NOT CALCULATED' in o and 'คงเหลือ: count' not in o)
# new in v.1.4: totals per group
W('g1.csv',('รหัส,ชื่อสินค้า,ผู้ขาย,หมวด,ต้นทุน,คงเหลือ\n'+''.join(f'P{i:03},ของชิ้นที่{i:03},{["ร้านเอ","ร้านบี","ร้านซี"][i%3]},{["ยาง","เบรก"][i%2]},{10+i%5},{"-" if i in(4,7) else i}\n' for i in range(200))).encode())
G={k:sum((10+i%5)*i for i in range(200) if i%3==j and i not in(4,7)) for j,k in enumerate(['ร้านเอ','ร้านบี','ร้านซี'])}
has=lambda o:all(re.search(rf'^{k}\|.*{v:,}',o,re.M) for k,v in G.items())
o=A('g1.csv','sum','ต้นทุน * คงเหลือ','--by','ผู้ขาย');t('group: a formula per seller',has(o) and f'{sum(G.values()):,}' in o and '65 of 67' in o and 'LEFT OUT: 2 of 200' in o)
o=A('g1.csv','sum','คงเหลือ','--by','ผู้ขาย','--in','เบรก');t('group: with --in','100 rows' in o and f'{sum(i for i in range(200) if i%6==3):,}' in o)
o=A('g1.csv','sum','--by','หมวด');t('group: only a count','ยาง|100' in o and 'เบรก|100' in o)
for x in 'ผู้ขา','จังหวัด':
    o=A('g1.csv','sum','คงเหลือ','--by',x);t('group: unknown field refused '+x,'NO DATA' in o and 'ผู้ขาย' in o)
for x in 'รวมมูลค่าสต็อกตามทุนแยกตามผู้ขาย','มูลค่าสต็อก (ต้นทุน x คงเหลือ) แยกผู้ขาย','แต่ละผู้ขายมีมูลค่าสต็อกรวมเท่าไร','ผู้ขายไหนมีมูลค่าสต็อกมากที่สุด':
    o=run(d,'g1.csv '+x);t('group: asked in words, '+x,has(o) and 'LEFT OUT: 2' in o and len(o)<1800)
o=run(d,'g1.csv คงเหลือรวมแยกหมวด');t('group: a column called หมวด is no row job','ROW JOB' not in o and 'ยาง|100' in o)
o=run(d,'g1.csv แยกหมวดทุกแถว ดี แย่');t('group: a row job stays one','ROW JOB' in o)
o=run(d,'g1.csv ของชิ้นที่005 ของผู้ขายเจ้าไหน คงเหลือเท่าไร');t('group: a question about one item stays one','GROUPS' not in o and 'ของชิ้นที่005|' in o)
for x in 'ผู้ขายไหนขายถูกสุด รวมทุกรายการ','แต่ละผู้ขายมีของใกล้หมดกี่รายการ','แต่ละผู้ขายมีสินค้าไหนมูลค่าสูงสุด','แต่ละผู้ขายที่คงเหลือน้อยกว่า 20 มีกี่ตัว','คงเหลือรวมแยกผู้ขาย เฉพาะของใหม่':
    t('group: totals are not given for '+x,'GROUPS' not in run(d,'g1.csv '+x))
o=run(d,'g1.csv คงเหลือรวมของหมวดเบรก แยกตามผู้ขาย');t('group: only the rows of a kind','เบรก' in o and 'only:' in o and '(all)|100|' in o)
W('g2.csv',('สินค้า,วันที่,จำนวน\n'+''.join(f'{["น้ำปลา","ข้าวสาร"][i%2]},2025-11-{i%28+1:02},{i}\n' for i in range(300))).encode())
o=run(d,'g2.csv แต่ละสินค้าขายจำนวนรวมเท่าไร');t('group: repeated names in the first column','น้ำปลา|150|22,350' in o and 'ข้าวสาร|150|22,500' in o)
o=A('g2.csv','sum','จำนวน','--by','สินค้า');t('group: first column by command','น้ำปลา|150|22,350' in o)
W('g3.csv',('ชื่อ,ผู้ขาย,คงเหลือ\n'+''.join(f'ก{i:03},{["เอ","บี","","เอ "][i%4]},{"-" if i%4==1 else i}\n' for i in range(80))).encode())
o=A('g3.csv','sum','คงเหลือ','--by','ผู้ขาย');t('group: blank group named, group without numbers is not 0','เอ|40|' in o and '(blank)|20|' in o and re.search(r'^บี\|20\|no number',o,re.M))
W('g4.csv',('ชื่อ,ผู้ขาย,คงเหลือ\n'+''.join(f'ก{i:03},ร้าน{i//2:03},{i}\n' for i in range(300))).encode())
o=A('g4.csv','sum','คงเหลือ','--by','ผู้ขาย');t('group: many groups are cut with a total for the rest','more groups' in o and '44,850' in o and o.count('\n')<70)
# new in v.1.4: what the question asks for is worked out at once
import random
rr=random.Random(3);Z=[(f'{["ผ้าเบรก","สายพาน","หัวเทียน"][i%3]} รุ่น{i:03}',rr.randint(100,3000),rr.randint(0,60) if i%29 else 0,rr.randint(3,30),rr.randint(0,70)) for i in range(190)]
Z=[(n,c,c+rr.randint(20,900),k,p,m) for n,c,k,p,m in Z]
W('w1.csv',('สินค้า,ต้นทุน,ราคาขาย,คงเหลือ,จุดสั่งซื้อ,ขายต่อเดือน\n'+''.join(','.join(map(str,z))+'\n' for z in Z)).encode())
F=lambda x:f'{x:,}';ask=lambda f,x:run(d,f'{f} {x}');cost=sum(z[1]*z[3] for z in Z);sale=sum(z[2]*z[3] for z in Z);out=[z[0] for z in Z if z[3]==0];low=[z[0] for z in Z if z[3]<z[4]]
for x in 'มูลค่าสต็อกรวมทั้งหมดเท่าไหร่','ของในร้านตอนนี้มูลค่าเท่าไร':o=ask('w1.csv',x);t('at once: both values when unclear, '+x,'ต้นทุน * คงเหลือ: count 190, total '+F(cost) in o and 'ราคาขาย * คงเหลือ: count 190, total '+F(sale) in o)
o=ask('w1.csv','มูลค่าสต็อกตามราคาทุนรวมเท่าไร');t('at once: value at cost only',F(cost) in o and F(sale) not in o)
for x in 'มีสินค้าหมดสต็อกกี่รายการ','ตัวไหนหมดแล้วบ้าง','สินค้าไหนคงเหลือ 0':o=ask('w1.csv',x);t('at once: sold out, '+x,f'คงเหลือ = 0: {len(out)} of 190' in o and all(n in o for n in out))
o=ask('w1.csv','ราคารวมทั้งหมดเท่าไร มีอันไหนใกล้หมดอายุ');t('at once: ทั้งหมด and หมดอายุ are not sold out','= 0:' not in o)
for x in 'ตัวไหนใกล้หมดบ้าง','ต้องสั่งอะไรเพิ่มบ้าง','รายการที่คงเหลือต่ำกว่าจุดสั่งซื้อ':o=ask('w1.csv',x);t('at once: below the reorder point, '+x,f'คงเหลือ < จุดสั่งซื้อ: {len(low)} rows' in o and all(n in o for n in low))
top=sorted(Z,key=lambda z:z[1]-z[2])
for x in 'สินค้าไหนกำไรต่อชิ้น (ราคาขาย - ต้นทุน) สูงสุด 3 อันดับแรก','กำไรต่อชิ้นมากที่สุดคือตัวไหน':
    o=ask('w1.csv',x);t('at once: best profit, '+x,all(f'{z[0]} {F(z[2]-z[1])} (' in o.split('highest: ')[1] for z in top[:3]))
o=ask('w1.csv','กำไรต่อชิ้นน้อยที่สุดคือตัวไหน');t('at once: least profit',f'lowest: {top[-1][0]}' in o and 'highest: ' not in o)
o=ask('w1.csv','กำไรต่อเดือนรวมเท่าไร');t('at once: profit a month',F(sum((z[2]-z[1])*z[5] for z in Z)) in o)
for x,f in('ราคาขายเกิน 2,000 บาทมีกี่ตัว',lambda z:z[2]>2000),('ตัวไหนคงเหลือไม่ถึง 5',lambda z:z[3]<5),('ต้นทุนไม่เกิน 500 มีอะไรบ้าง',lambda z:z[1]<=500),('คงเหลือตั้งแต่ 50 มีกี่รายการ',lambda z:z[3]>=50),('คงเหลือน้อยกว่าหรือเท่ากับ 5 มีกี่ตัว',lambda z:z[3]<=5):
    o=ask('w1.csv',x);t('at once: '+x,re.search(rf': {sum(map(f,Z))} rows',o))
t('at once: a scale word is not dropped','ราคาขาย > 2:' not in ask('w1.csv','ราคาขายเกิน 2 พัน มีกี่ตัว'))
W('w3.csv',('สินค้า,ต้นทุน,ราคาขาย\n'+''.join(f'ของ{i:03},{i+1},{i+11}\n' for i in range(190))).encode())
o=run(d,'w3.csv กำไรต่อชิ้นสูงสุดตัวไหน',ASK_WHOLE='1');t('at once: many equal rows are counted, not listed','185 more' in o and len(o)<900)
br=[z for z in Z if z[0].startswith('ผ้าเบรก')]
o=ask('w1.csv','มูลค่าสต็อกตามทุนของผ้าเบรกรวมเท่าไร');t('at once: one kind only',f'only the {len(br)} rows' in o and F(sum(z[1]*z[3] for z in br)) in o)
o=ask('w1.csv',Z[5][0]+' เหลือเท่าไร');t('at once: a question about one item stays short','worked out' not in o and Z[5][0]+'|' in o)
u=[(f'ของ{i:03}',f'{i%4+1} โหล' if i%11==0 else str(i%40+1)) for i in range(150)];W('w2.csv',('สินค้า,คงเหลือ\n'+''.join(f'{a},{b}\n' for a,b in u)).encode())
total=sum(int(b.split()[0])*(12 if 'โหล' in b else 1) for a,b in u)
for w in '','1':
    for x in 'คงเหลือรวมทุกรายการกี่ชิ้น (1 โหล = 12 ชิ้น)','รวมคงเหลือทั้งหมดเป็นชิ้น โหลละ 12 ชิ้น':o=run(d,'w2.csv '+x,**({'ASK_WHOLE':w} if w else {}));t(f'at once: dozens as the question says{w}, '+x,f'count 150, total {F(total)}' in o and 'NOT CALCULATED' not in o)
    o=run(d,'w2.csv คงเหลือรวมกี่ชิ้น',**({'ASK_WHOLE':w} if w else {}));t('at once: dozens are not guessed'+w,"14 rows in 'โหล', total" in o and F(total) not in o)
sys.path.insert(0,S+'/scripts');import job
t('job: numbers kept',job.numbers_kept('ลา ๖ วัน 1,200 บาท','6 days, 1200 baht').startswith('Checked by code: all 2'))
t('job: numbers lost are named','(6)' in job.numbers_kept('ลา 6 วัน 1200 บาท','six days, 1,200 baht'))
o=run(box('doc.txt'),'doc.txt แปลทั้งไฟล์เป็นอังกฤษ');t('job: says that the whole file is covered','covers the whole file' in o and 'Checked by code' in o)
desc=open(S+'/SKILL.md').read().split('---')[1]
t('description: whole-file translating is named','แปลทั้งไฟล์' in desc and len(re.search(r'description: (.*)',desc)[1])<=1024)
t('not for code: said in the description','code' in open(S+'/SKILL.md').read().split('---')[1])
sys.path.insert(0,S+'/scripts')
try:
    import job
    os.environ.update(PATH=BIN+os.pathsep+CLEAN,FAIL='slow',FAKELOG=os.devnull);s=time.time()
    try: job.call('haiku','x','x',3);r=''
    except ValueError as e: r=str(e)
    t('slow model stopped on time','too long' in r and time.time()-s<15);os.environ['FAIL']=''
    if hasattr(job,'claude'):
        h=tempfile.mkdtemp(dir=ROOT);os.makedirs(h+'/.local/bin');n='claude.exe' if WIN else 'claude';open(h+'/.local/bin/'+n,'w').write('');os.environ.update(PATH=CLEAN,HOME=h,USERPROFILE=h,APPDATA=h,CLAUDE_CODE_EXECPATH='')
        t('claude found outside PATH',os.path.basename(job.claude())==n)
except Exception as e: t('job checks: '+repr(e),False)
print(SHELL,sys.platform,sys.version.split()[0],ok,'ok',bad,'bad');sys.exit(bad>0)
