import sys,os,json,subprocess,shutil,re
import docx
B='/home/user/token-round/tests/token_round/files/'; ask=json.load(open(B+'ask.json')); W='/tmp/cnt/w'; shutil.rmtree(W,ignore_errors=True); I={}
def code(v,path,q):
    c="import sys;sys.path.insert(0,'/home/user/bench/b');from ver import *;sys.stdout.write(answer(sys.argv[1],sys.argv[2]))"
    p=subprocess.run([sys.executable,'-c',c,path,q],env={**os.environ,'VER':v,'HOME':'/tmp/hcal'},capture_output=True,encoding='utf-8')
    assert p.returncode==0,p.stderr[-500:]; return p.stdout
name=['txt','docx','csv','csv-hint','pdf']
for i,(q,_) in enumerate(ask,1):
    f=B+f'{i}/'+os.listdir(B+f'{i}')[0]
    for v in('old','new'): I[f'full|{name[i-1]}|{v}']=code(v,f,q)
T=open(B+'1/ระเบียบ.txt',encoding='utf-8').read(); I['full|txt|raw']=T
I['full|docx|raw']='\n'.join(p.text for p in docx.Document(B+'2/ระเบียบ.docx').paragraphs)
I['full|pdf|raw']=subprocess.run(['pdftotext','-layout',B+'5/ระเบียบ.pdf','-'],capture_output=True,encoding='utf-8').stdout
C=open(B+'3/ขายทั้งปี.csv',encoding='utf-8-sig').read(); I['full|csv|raw']=C
I['template']=re.search(r'prompt\s*=\s*("""|\'\'\')(.*?)\1',open('/home/user/token-round/thai-saver/COMMAND-gemini.toml',encoding='utf-8').read(),re.S)[2]
L=T.strip().split('\n'); cl=[L[i:i+2] for i in range(0,len(L),2)]; k=next(i for i,c in enumerate(cl) if 'การลาป่วย' in c[0])
os.makedirs(W)
for n in (1,2,3,4,6,8,10,15,20,30,50):
    a=max(0,k-n//2); part=cl[a:a+n]; assert cl[k] in part; t='\n'.join(x for c in part for x in c)+'\n'; d=f'{W}/d{n}'; os.makedirs(d)
    open(d+'/a.txt','w',encoding='utf-8').write(t); D=docx.Document(); [D.add_paragraph(x) for x in t.strip().split('\n')]; D.save(d+'/a.docx')
    I[f'doc{n}|raw']=t
    for v in('old','new'):
        for e in('txt','docx'): I[f'doc{n}|{e}|{v}']=code(v,f'{d}/a.{e}',ask[0][0])
R=C.strip().split('\n')
for n in (3,5,8,12,20,40,80,200,1000):
    d=f'{W}/t{n}'; os.makedirs(d); t='\n'.join(R[:n+1])+'\n'; open(d+'/a.csv','w',encoding='utf-8-sig').write(t); I[f'tab{n}|raw']=t
    for h,q in (('no',ask[2][0]),('hint',ask[3][0])):
        for v in('old','new'): I[f'tab{n}|{h}|{v}']=code(v,d+'/a.csv',q)
json.dump(I,open('/tmp/cnt/items.json','w'),ensure_ascii=False)
tk=lambda s:round(sum('\u0e00'<=x<='\u0e7f' for x in s)*1.19+sum(not'\u0e00'<=x<='\u0e7f' for x in s)*.37)
for a,b in I.items(): print(a,len(b),tk(b),end=' ; ')
