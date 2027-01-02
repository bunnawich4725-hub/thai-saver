"""Second live round before 2.1. Each version is used as it is released: the AI writes the arguments from that version's description, then answers from that version's SKILL.md with what its code printed. run.py OLD NEW; everything printed is sealed by the workflow. Requests with the same text are sent once."""
import hashlib,json,os,re,subprocess,sys,tempfile,threading,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); CODE=dict(old=os.path.abspath(sys.argv[1]),new=os.path.abspath(sys.argv[2])); KEY=os.environ.pop("KEY","").strip(); BASE=os.environ.get("BASE") or "https://generativelanguage.googleapis.com"; GAP=float(os.environ.get("GAP","4.5"))
if not KEY: sys.exit("no key: nothing asked")
D=tempfile.mkdtemp(); subprocess.run([sys.executable,HERE+"/make.py",D],check=True)
if hashlib.sha256(open(D+"/questions.json","rb").read()).hexdigest()!=open(HERE+"/questions.sha256").read().split()[0]: sys.exit("not the locked questions")
ONLY=set(json.load(open(HERE+"/only.json"))) if os.path.exists(HERE+"/only.json") else None
Q=[x for x in json.load(open(D+"/questions.json",encoding="utf-8")) if not ONLY or x["id"] in ONLY]; ORDER=sorted(Q,key=lambda x:hashlib.md5(str(x["id"]).encode()).hexdigest())
def call(path,body=None):
    r=urllib.request.Request(BASE+path,json.dumps(body).encode() if body else None,{"Content-Type":"application/json","User-Agent":"thai-saver","x-goog-api-key":KEY})
    try:
        with urllib.request.urlopen(r,timeout=170) as f: return json.load(f)
    except urllib.error.HTTPError as e: return {"error":e.code,"said":e.read().decode("utf-8","replace")[:900].replace(KEY,"***")}
    except OSError as e: return {"error":"no answer","said":str(e)[:200]}
names=[m["name"].split("/")[-1] for m in call("/v1beta/models?pageSize=200").get("models",[])]
want=[h for h in open(HERE+"/service.txt").read().split()]; M=[n for h in want for n in names if hashlib.sha256(n.encode()).hexdigest()==h]
turn,last,had=threading.Lock(),[0.0],{}; over=threading.Event(); sent=[0]
def say(text):
    if text in had: return had[text]
    for i in range(5):
        if over.is_set(): return "",dict(tin=0,out=0,think=0,error="stopped",said="")
        with turn:
            time.sleep(max(0,GAP-(time.time()-last[0]))); last[0]=time.time(); sent[0]+=1
        x=call(f"/v1beta/models/{MODEL}:generateContent",{"contents":[{"role":"user","parts":[{"text":text}]}],"generationConfig":{"temperature":0}})
        a="".join(p.get("text","") for c in x.get("candidates",[]) for p in c.get("content",{}).get("parts",[]) if not p.get("thought")); u=x.get("usageMetadata",{})
        if "PerDay" in x.get("said",""): over.set()
        if a: break
        time.sleep(20*(i+1))
    got=a.strip(),dict(tin=u.get("promptTokenCount",0),out=u.get("candidatesTokenCount",0),think=u.get("thoughtsTokenCount",0),error=x.get("error"),said=x.get("said","")[:400])
    if a: had[text]=got
    return got
MODEL=""
for n in M:
    MODEL=n; a,u=say("ตอบคำเดียวว่า พร้อม"); print("TRY",n,a[:40],u,flush=True)
    if a: break
else: sys.exit("none of them answers")
def skill(S):
    s=open(S+"/SKILL.md",encoding="utf-8").read(); return re.search(r"(?m)^description: (.*)$",s)[1],re.sub(r"```!.*?```","<<RESULT>>",s.split("---",2)[2],flags=re.S)
SK={w:skill(S) for w,S in CODE.items()}
def run(S,args):
    try: p=subprocess.run([sys.executable,S+"/scripts/ask.py"],input=args,text=True,encoding="utf-8",capture_output=True,cwd=D,timeout=100,env={"PATH":os.environ["PATH"],"PYTHONUTF8":"1","THAI_SAVER_CACHE":"0","HOME":D}); return (p.stdout+p.stderr).strip()
    except subprocess.TimeoutExpired: return "TIMEOUT"
def one(x):
    args,u0,res,got={},{},{},{}
    for w in ("old","new"):
        about,body=SK[w]
        a,u0[w]=say(f"You can call one skill, and nothing else. Its description:\n{about}\n\nFile in the folder: {x['file']}\nThe user writes: {x['q']} (ไฟล์ {x['file']})\n\nReply with the arguments for the skill only, on one line: FILE exact request // hint")
        if not a: continue
        args[w]=a.strip("`\n ").split("\n")[-1].strip("` "); res[w]=run(CODE[w],args[w])
        got[w]=say(f"The user writes: {x['q']} (ไฟล์ {x['file']})\n\nThe skill thai-saver was called with: {args[w]}\n{body.replace('<<RESULT>>',res[w]).replace('$ARGUMENTS',args[w])}\n\nYou have no tools now. Write the answer to the user.")
    with turn: print("ROW "+json.dumps(dict(x,args=args,u0=u0,res=res,got=got),ensure_ascii=False),flush=True)
with ThreadPoolExecutor(int(os.environ.get("AT_ONCE","4"))) as p: list(p.map(one,ORDER))
print("END",sent[0])
