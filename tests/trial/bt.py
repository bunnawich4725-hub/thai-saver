"""Drives book-translator through its own web API: Prepare, Start, Continue, as its README tells."""
import json,sys,requests,sqlite3
f,out,port=sys.argv[1:4]; B=f"http://127.0.0.1:{port}"; form=dict(sourceLanguage="en",targetLanguage="Thai",model="m",genre="unknown")
def sse(r):
    last={}
    for l in r.iter_lines():
        if l.startswith(b"data:"):
            try: last=json.loads(l[5:])
            except ValueError: continue
            if last.get("error"): print("ERR",str(last)[:400])
    return last
up=lambda: {"file":("book.txt",open(f,"rb").read())}
r=requests.post(B+"/prepare",data=form,files=up(),stream=True); d=sse(r); g=d.get("glossary",""); print("GLOSSARY",json.dumps(g,ensure_ascii=False))
r=requests.post(B+"/translate",data={**form,"glossary":g},files=up(),stream=True); print(r.status_code); print("START",str(sse(r))[:300])
i=requests.get(B+"/translations").json(); i=(i if isinstance(i,list) else i["translations"])[0]["id"]
r=requests.post(f"{B}/refine/{i}",json={"model":"m","mode":"auto"},stream=True); print(r.status_code); print("REFINE",str(sse(r))[:600])
open(out,"wb").write(requests.get(f"{B}/download/{i}").content)
