"""A local stand-in for the model service. Writes each request to LOG; answers from the script in REPLIES (json list) then OK."""
import base64, http.server, json, os, sys, threading
LOG=sys.argv[2]; lock=threading.Lock()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.send_response(404); self.end_headers()
    def do_HEAD(self): self.do_GET()
    def do_POST(self):
        b=json.loads(self.rfile.read(int(self.headers.get('content-length',0))) or b'{}')
        if 'count_tokens' in self.path:
            r=json.dumps({'input_tokens':10}).encode(); self.send_response(200); self.send_header('content-type','application/json'); self.send_header('content-length',str(len(r))); self.end_headers(); self.wfile.write(r); return
        with lock, open(LOG,'a',encoding='utf-8') as f: f.write(json.dumps({'path':self.path,'model':b.get('model'),'messages':b.get('messages'),'tools':[t.get('name') for t in b.get('tools') or []],'system':b.get('system')},ensure_ascii=False)+'\n')
        text='FAKE-ANSWER ผลลัพธ์ทดสอบ'
        m=json.dumps(b.get('messages'),ensure_ascii=False)
        msg={'id':'msg_1','type':'message','role':'assistant','model':b.get('model','x'),'content':[],'stop_reason':None,'stop_sequence':None,'usage':{'input_tokens':10,'output_tokens':1}}
        # scripted tool call: the test puts RUNTOOL<name>base64 of the jsonENDTOOL in the prompt
        import re
        t=re.search(r'RUNTOOL<(\w+)>(.*?)ENDTOOL',(b.get('messages') and next((x['text'] for q in b['messages'] if q['role']=='user' and isinstance(q['content'],list) for x in q['content'] if x.get('type')=='text' and 'RUNTOOL<' in x['text']),'')) or '',re.S)
        tool=t and 'tool_result' not in m
        if not b.get('stream'):
            msg.update(content=[{'type':'text','text':text}],stop_reason='end_turn'); r=json.dumps(msg).encode()
            self.send_response(200); self.send_header('content-type','application/json'); self.send_header('content-length',str(len(r))); self.end_headers(); self.wfile.write(r); return
        self.send_response(200); self.send_header('content-type','text/event-stream'); self.end_headers()
        def ev(n,d): self.wfile.write(f'event: {n}\ndata: {json.dumps({"type":n,**d})}\n\n'.encode())
        ev('message_start',{'message':msg})
        if tool:
            ev('content_block_start',{'index':0,'content_block':{'type':'tool_use','id':'toolu_1','name':t[1],'input':{}}})
            ev('content_block_delta',{'index':0,'delta':{'type':'input_json_delta','partial_json':base64.b64decode(t[2]).decode()}})
        else:
            ev('content_block_start',{'index':0,'content_block':{'type':'text','text':''}})
            ev('content_block_delta',{'index':0,'delta':{'type':'text_delta','text':text}})
        ev('content_block_stop',{'index':0})
        ev('message_delta',{'delta':{'stop_reason':'tool_use' if tool else 'end_turn','stop_sequence':None},'usage':{'output_tokens':5}})
        ev('message_stop',{})
http.server.ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
