"""A stand-in for the service: turns each word into Thai, keeps signs, answers JSON requests with an empty list."""
import http.server,json,re
def th(s): return re.sub(r"[A-Za-z]+(?:'[a-z]+)?",lambda m:"คำ" if not re.search(r"[<>\[\]]",m[0]) else m[0],s)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        b=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); p=b["messages"][-1]["content"]
        if not isinstance(p,str): p=" ".join(x.get("text","") for x in p)
        allp=" ".join(str(m["content"]) for m in b["messages"])
        if "JSON array" in allp and "span" in allp: t="[]"
        elif "schema_ok" in json.dumps(b): t='{"probe":"schema_ok"}'
        elif "<SOURCE_TEXT>" in p: t="<TRANSLATION>\n"+th(p.split("<SOURCE_TEXT>\n")[1].split("\n</SOURCE_TEXT>")[0])+"\n</TRANSLATION>"
        elif re.search(r"(?m)^1\|",p) and "=|" not in p: t="\n".join(l.split("|",1)[0]+"|"+th(l.split("|",1)[1]) for l in p.split("\n") if re.match(r"\d+\|",l))
        elif "=|" in p: t="0"
        else: t=th(p.split("TEXT TO TRANSLATE:")[-1])
        r=json.dumps({"id":"x","object":"chat.completion","created":1,"choices":[{"index":0,"message":{"role":"assistant","content":t},"finish_reason":"stop"}],"usage":{"prompt_tokens":len(allp)//4,"completion_tokens":len(t)//2,"total_tokens":len(allp)//4+len(t)//2}},ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(r))); self.end_headers(); self.wfile.write(r)
http.server.ThreadingHTTPServer(("127.0.0.1",9009),H).serve_forever()
