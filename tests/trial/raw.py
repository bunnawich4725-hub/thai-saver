"""The whole file in one message, as in a chat with a file; "go on" while the answer is cut."""
import json,sys,urllib.request
f,out=sys.argv[1:3]; t=open(f,encoding="utf-8").read(); M=[{"role":"user","content":"แปลทั้งไฟล์นี้เป็นไทย ให้ครบทุกบรรทัด ตอบเฉพาะคำแปล\n\n"+t}]; all_=""
for i in range(6):
    r=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/v1/chat/completions",json.dumps({"model":"m","messages":M,"max_tokens":60000}).encode(),{"Content-Type":"application/json"}),timeout=900))
    c=r["choices"][0]; s=c["message"]["content"] or ""; all_+=s; print(i,c["finish_reason"],len(s))
    if c["finish_reason"]!="length": break
    M+=[{"role":"assistant","content":s},{"role":"user","content":"ต่อ"}]
open(out,"w",encoding="utf-8").write(all_)
