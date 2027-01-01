#!/usr/bin/env python3
"""A stand-in for the claude command: no model, no sign-in."""
import sys,json,os,re,time
for x in (sys.stdin,sys.stdout):x.reconfigure(encoding='utf-8')
a=sys.argv; m=a[a.index('--model')+1]; p=sys.stdin.read(); s=open(a[a.index('--system-prompt-file')+1],encoding='utf-8').read() if '--system-prompt-file' in a else a[a.index('--system-prompt')+1]
open(os.environ.get('FAKELOG',os.devnull),'a',encoding='utf-8').write(json.dumps([m,s[-200:],p[:300],len(p),re.findall(r'MARK\d+',p)],ensure_ascii=False)+'\n')
f=os.environ.get('FAIL','')
if f=='slow': time.sleep(60)
if f=='all': print(json.dumps(dict(is_error=True,usage=dict(input_tokens=0,output_tokens=0),result='usage limit reached')));sys.exit(1)
if f and re.search(f,p): print(json.dumps(dict(is_error=True,usage=dict(input_tokens=0,output_tokens=0),result='broken')));sys.exit(1)
if 'NUMBER<tab>' in s:
    r='\n'.join('\t'.join([l.split(chr(9))[0],*l.split(chr(9))[2:]])+'\t'+('A' if 'one letter' in s else 'ตอบ') for l in p.split('ITEMS:\n')[1].splitlines())
elif '\nLINES\n' in '\n'+p: r='\n'.join(re.sub(r'^(\d+)\|',r'\1|ผล ',l) for l in p.split('LINES\n',1)[1].split('\n'))
else: r='ผลลัพธ์ '+' '.join(re.findall(r'MARK\d+',p))
print(json.dumps(dict(is_error=False,stop_reason='end_turn',total_cost_usd=.001,usage=dict(input_tokens=len(p)//3,output_tokens=len(r)//3),result=r),ensure_ascii=False))
