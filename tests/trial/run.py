"""Live round before 2.1. For each question the AI first writes the arguments of the skill, as it does in an agent program; then it answers from what the old and the new code print for them. run.py OLD NEW; everything printed is sealed by the workflow."""
import hashlib,json,os,re,subprocess,sys,tempfile,time,urllib.error,urllib.request
HERE=os.path.dirname(os.path.abspath(__file__)); OLD,NEW=map(os.path.abspath,sys.argv[1:3]); KEY=os.environ.pop("KEY","").strip(); BASE=os.environ.get("BASE") or "https://generativelanguage.googleapis.com"; GAP=float(os.environ.get("GAP","4.5"))
if not KEY: sys.exit("no key: nothing asked")
D=tempfile.mkdtemp(); subprocess.run([sys.executable,HERE+"/make.py",D],check=True)
if hashlib.sha256(open(D+"/questions.json","rb").read()).hexdigest()!=open(HERE+"/questions.sha256").read().split()[0]: sys.exit("not the locked questions")
Q=json.load(open(D+"/questions.json",encoding="utf-8")); ORDER=sorted(Q,key=lambda x:hashlib.md5(str(x["id"]).encode()).hexdigest()); ONLY={3,5,10,18,34,39,44,46,49,53}; ORDER=[x for x in ORDER if x["id"] in ONLY]  # had no answer the first time
def call(path,body=None):
    r=urllib.request.Request(BASE+path,json.dumps(body).encode() if body else None,{"Content-Type":"application/json","User-Agent":"thai-saver","x-goog-api-key":KEY})
    try:
        with urllib.request.urlopen(r,timeout=170) as f: return json.load(f)
    except urllib.error.HTTPError as e: return {"error":e.code,"said":e.read().decode("utf-8","replace")[:900].replace(KEY,"***")}
    except OSError as e: return {"error":"no answer","said":str(e)[:200]}
names=[m["name"].split("/")[-1] for m in call("/v1beta/models?pageSize=200").get("models",[])]; print("MODELS",names)
want=[h for h in open(HERE+"/service.txt").read().split()]; M=[n for h in want for n in names if hashlib.sha256(n.encode()).hexdigest()==h]
last=0
def say(text,small=False):
    global last
    for i in range(4):
        time.sleep(max(0,GAP-(time.time()-last))); last=time.time(); x=call(f"/v1beta/models/{MODEL}:generateContent",{"contents":[{"role":"user","parts":[{"text":text}]}],"generationConfig":{"temperature":0}})
        a="".join(p.get("text","") for c in x.get("candidates",[]) for p in c.get("content",{}).get("parts",[]) if not p.get("thought")); u=x.get("usageMetadata",{})
        if a or "PerDay" in x.get("said",""): break
        time.sleep(20*(i+1))
    return a.strip(),dict(tin=u.get("promptTokenCount",0),out=u.get("candidatesTokenCount",0),think=u.get("thoughtsTokenCount",0),s=round(time.time()-last,1),error=x.get("error"),said=x.get("said","")[:400])
MODEL=""
for n in M:
    MODEL=n; a,u=say("ตอบคำเดียวว่า พร้อม"); print("TRY",n,a[:40],u,flush=True)
    if a: break
else: sys.exit("none of them answers")
skill=open(NEW+"/SKILL.md",encoding="utf-8").read(); about=re.search(r"(?m)^description: (.*)$",skill)[1]; body=skill.split("---",2)[2]; body=re.sub(r"```!.*?```","<<RESULT>>",body,flags=re.S)
def run(S,args):
    try: p=subprocess.run([sys.executable,S+"/scripts/ask.py"],input=args,text=True,encoding="utf-8",capture_output=True,cwd=D,timeout=100,env={"PATH":os.environ["PATH"],"PYTHONUTF8":"1","THAI_SAVER_CACHE":"0","HOME":D}); return (p.stdout+p.stderr).strip()
    except subprocess.TimeoutExpired: return "TIMEOUT"
bad=0
for x in ORDER:
    a,u0=say(f"You can call one skill, and nothing else. Its description:\n{about}\n\nFile in the folder: {x['file']}\nThe user writes: {x['q']} (ไฟล์ {x['file']})\n\nReply with the arguments for the skill only, on one line: FILE exact request // hint")
    args=a.strip("`\n ").split("\n")[-1].strip("` ")
    res={w:run(S,args) for w,S in (("old",OLD),("new",NEW))} if a else {}; got={}
    for w in ("old","new"):
        if not a: break
        if w=="new" and res["old"]==res["new"]: got["new"]=got["old"]; break
        got[w]=say(f"The user writes: {x['q']} (ไฟล์ {x['file']})\n\nThe skill thai-saver was called with: {args}\n{body.replace('<<RESULT>>',res[w]).replace('$ARGUMENTS',args)}\n\nYou have no tools now. Write the answer to the user.")
    print("ROW "+json.dumps(dict(x,args=args,u0=u0,res=res,got=got),ensure_ascii=False),flush=True)
    bad=0 if got.get("new",("",))[0] else bad+1
    if bad>=5: sys.exit("STOPPED: three in a row without an answer")
print("END")
