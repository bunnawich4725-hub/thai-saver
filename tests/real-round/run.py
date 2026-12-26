"""python3 run.py SKILL_FOLDER WORK_FOLDER CAP_USD   needs key.json and files/ beside it, and a signed-in claude. Writes results.jsonl; runs already there are skipped."""
import json,os,shutil,subprocess,sys,time,threading
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__)); SKILL,WORK,CAP=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]),float(sys.argv[3])
Q={x["id"]:x for x in json.load(open(H+"/key.json"))}; M=("haiku","sonnet"); OUT=H+"/results.jsonl"
P="t1 t3 t4 t7 t9 d1 d3 d4 p1 p2".split(); S="t3 t9 d1 d4 p1".split()
plan=[(i,"skill",m) for i in Q for m in M]+[(i,"plain",m) for i in P for m in M]+[(i,"short",m) for i in S for m in M]
done=[json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []; have={(d["id"],d["arm"],d["model"]) for d in done if not d["error"]}
spent=sum(d["cost"] for d in done); bad=0; lock=threading.Lock()
def one(j):
    global spent,bad
    i,arm,m=j
    if j in have or spent>=CAP or bad>=3: return
    d=f"{WORK}/{i}-{arm}-{m}"; shutil.rmtree(d,ignore_errors=True); os.makedirs(d+"/shop"); os.makedirs(d+"/cfg"); shutil.copy(f"{H}/files/{Q[i]['file']}",d+"/shop")
    if arm=="skill": shutil.copytree(SKILL,d+"/cfg/skills/thai-saver")
    env={a:b for a,b in os.environ.items() if a not in("CLAUDE_CODE_SYNC_SKILLS","CLAUDE_CODE_SYNC_PLUGINS")}; env["CLAUDE_CONFIG_DIR"]=d+"/cfg"; env["HOME"]=d
    t=time.time(); text=f"{Q[i]['file']}: {Q[i]['q']}"+(" ตอบสั้นๆ" if arm=="short" else "")
    try: o=subprocess.run(["claude","-p",text,"--model",m,"--setting-sources","user","--strict-mcp-config","--output-format","stream-json","--verbose","--permission-mode","acceptEdits","--allowedTools","Bash,Read,Skill,Glob,Grep,Write"],cwd=d+"/shop",env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=300).stdout
    except subprocess.TimeoutExpired as e: o=(e.stdout or b"").decode() if isinstance(e.stdout,bytes) else (e.stdout or "")
    ev=[json.loads(l) for l in o.splitlines() if l.startswith("{") and l.endswith("}")]; end=next((e for e in reversed(ev) if e.get("type")=="result"),{})
    use=list(end.get("modelUsage",{}).values()); calls=[(c["name"],json.dumps(c["input"],ensure_ascii=False)[:300]) for e in ev if e.get("type")=="assistant" for c in e["message"]["content"] if c["type"]=="tool_use"]
    r=dict(id=i,arm=arm,model=m,answer=end.get("result",""),error=bool(end.get("is_error",True)),tokens=sum(u["inputTokens"]+u["cacheReadInputTokens"]+u["cacheCreationInputTokens"]+u["outputTokens"] for u in use),
      new=sum(u["inputTokens"]+u["cacheCreationInputTokens"] for u in use),out=sum(u["outputTokens"] for u in use),cost=end.get("total_cost_usd",0) or 0,secs=round(time.time()-t,1),turns=end.get("num_turns",0),skill=any("thai-saver" in b or "ts.sh" in b for _,b in calls),calls=calls,models=list(end.get("modelUsage",{})))
    with lock:
        spent+=r["cost"]; bad=bad+1 if r["error"] else 0
        open(OUT,"a").write(json.dumps(r,ensure_ascii=False)+"\n"); print(i,arm,m,"ERROR" if r["error"] else "ok",r["tokens"],round(spent,2),flush=True)
with ThreadPoolExecutor(4) as p: list(p.map(one,plan))
print("DONE","spent",round(spent,2),"stopped early" if spent>=CAP or bad>=3 else "")
