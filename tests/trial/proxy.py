"""The only process that holds the key. Tools speak to it on localhost; every request is counted, paced, logged and, when the service is busy, tried again the same way for all."""
import http.server, json, os, sys, threading, time, urllib.request, urllib.error
KEY=os.environ.pop("KEY","").strip(); URL=os.environ["REAL"]; MODEL=os.environ["REALMODEL"]; CAP=int(os.environ.get("CAP","400")); LOG=os.environ["LOG"]; GAP=float(os.environ.get("GAP","4.3"))
lock=threading.Lock(); S={"arm":"none","n":0,"next":0,"bad":0}; EACH={}; MOST=int(os.environ.get("MOST","130"))
class H(http.server.BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*a): pass
    def out(self,code,d,kind="application/json"):
        b=d if isinstance(d,bytes) else json.dumps(d,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/arm/"): S["arm"]=self.path[5:]; return self.out(200,{})
        if "/api/tags" in self.path: return self.out(200,{"models":[{"name":"m","model":"m","size":1,"details":{}}]})
        if "/models" in self.path: return self.out(200,{"object":"list","data":[{"id":"m","object":"model"}]})
        self.out(200,{})
    def do_POST(self):
        b=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        if self.path.endswith("/api/show"): return self.out(200,{"model_info":{},"parameters":"","details":{}})
        ol=self.path.endswith("/api/generate"); stream=b.pop("stream",False) if not ol else False; b.pop("stream_options",None)
        q={"model":MODEL,"messages":[{"role":"user","content":b["prompt"]}],"temperature":b.get("options",{}).get("temperature"),"reasoning_effort":"minimal"} if ol else {**b,"model":MODEL}
        if q.get("reasoning_effort") in (None,"none"): q["reasoning_effort"]="minimal"
        for k in ("thinking","think","enable_thinking","chat_template_kwargs","top_k","min_p","repeat_penalty","store","prompt_cache_key","prompt_cache_retention","safety_identifier","metadata","verbosity"): q.pop(k,None)
        code,raw=502,b"{}"
        for turn in range(4):
            with lock:
                if S["n"]>=CAP or S["bad"]>=8 or EACH.get(S["arm"],0)>=MOST: return self.out(429,{"error":{"message":"cap reached"}})
                S["n"]+=1; n=S["n"]; EACH[S["arm"]]=EACH.get(S["arm"],0)+1; at=max(time.time(),S["next"]); S["next"]=at+GAP
            time.sleep(max(0,at-time.time())); t=time.time()
            try:
                with urllib.request.urlopen(urllib.request.Request(URL+"/chat/completions",json.dumps(q).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+KEY}),timeout=120) as f: code,raw=200,f.read()
            except urllib.error.HTTPError as e: code,raw=e.code,e.read()
            except OSError as e: code,raw=503,json.dumps({"error":{"message":str(e)}}).encode()
            x=json.loads(raw) if code==200 else {}
            c=(x.get("choices") or [{}])[0]
            with lock:
                S["bad"]=0 if code==200 else S["bad"]+1; print(n,code,round(time.time()-t),flush=True)
                open(LOG,"a").write(json.dumps({"n":n,"arm":S["arm"],"try":turn,"status":code,"s":round(time.time()-t,1),"usage":x.get("usage"),"finish":c.get("finish_reason"),"req":q,"said":(c.get("message") or {}).get("content") if code==200 else raw.decode("utf-8","replace")[:600].replace(KEY or "\0","***")},ensure_ascii=False)+"\n")
            if code==200 or code in (400,401,403,404): break
            if code==429 and b"PerDay" in raw: S["bad"]=99
            if S["bad"]>=8: open(LOG+".dead","w").write(str(code)); break
            time.sleep(15*(turn+1))
        if code!=200: return self.out(code,raw)
        text=(c.get("message") or {}).get("content") or ""; u=x.get("usage") or {}
        if ol: return self.out(200,{"model":"m","response":text,"done":True,"done_reason":c.get("finish_reason") or "stop","prompt_eval_count":u.get("prompt_tokens"),"eval_count":u.get("completion_tokens")})
        if stream:
            d=[{"id":"x","object":"chat.completion.chunk","created":1,"model":"m","choices":[{"index":0,"delta":{"role":"assistant","content":text},"finish_reason":None}]},{"id":"x","object":"chat.completion.chunk","created":1,"model":"m","choices":[{"index":0,"delta":{},"finish_reason":c.get("finish_reason") or "stop"}],"usage":u}]
            return self.out(200,("".join("data: "+json.dumps(y)+"\n\n" for y in d)+"data: [DONE]\n\n").encode(),"text/event-stream")
        x["model"]="m"; self.out(200,x)
http.server.ThreadingHTTPServer(("127.0.0.1",11434),H).serve_forever()
