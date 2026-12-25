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
t('xls: old file says what to do','cannot read .xls' in run(d,'old.xls ราคา'))
t("quotes in the question",ROW in run(box('parts.csv'),"parts.csv it's \"ผ้าเบรก วีออส ของเทียบ\" $HOME `x` %PATH% เหลือกี่ชุด"))
t('absolute path',ROW in run(d,'"'+box('parts.xlsb')+os.sep+'parts.xlsb" '+Q))
t('expression with spaces',"ต้นทุน" in run(box('parts.csv'),args=['parts.csv','top','(ราคาขาย - ต้นทุน) * ขายต่อเดือน','-n','3']) )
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
