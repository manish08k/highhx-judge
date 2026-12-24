"""Single-flight HTTP judge. The platform terminates TLS; never expose raw HTTP publicly."""
import hmac, json, os, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import docker_runner, sql_runner, judge_selftest

MAX_BODY=4*1024*1024
MAX_OUTPUT=2*1024*1024
KEY=os.environ.get('HIGHHX_JUDGE_API_KEY','')
RUN=threading.BoundedSemaphore(1)  # runner uses fixed build paths and UIDs
LANG=[]

def validate(data):
    lang=data['language']; sources=data['sources']; cases=data['cases']
    if lang not in LANG or not isinstance(sources,list) or not 1<=len(sources)<=1000 or not isinstance(cases,list) or not 1<=len(cases)<=1000: raise ValueError()
    if any(not isinstance(s,str) or len(s.encode())>65536 for s in sources): raise ValueError()
    items=[]; total=0
    for i,s in cases:
        if type(i) is not int or not 0<=i<len(sources) or not isinstance(s,str) or len(s.encode())>65536: raise ValueError()
        total+=len(s.encode()); items.append((sources[i],s))
    if total>2*1024*1024 or sum(len(s.encode()) for s in sources)>1024*1024: raise ValueError()
    # Multiple distinct compilations would defeat the submission-wide time budget.
    if len({c for c,_ in items})>1 and lang!='sql': raise ValueError('Multiple source variants unsupported')
    return lang,items

def execute(lang,items):
    if lang!='sql': return docker_runner.execute_batch(lang,items)
    rows=[]; deadline=time.monotonic()+int(os.getenv('HIGHHX_SUBMISSION_BUDGET','120'))
    for code,stdin in items:
        start=time.monotonic()
        rows.append((*sql_runner.execute(code,stdin),round((time.monotonic()-start)*1000)) if start<deadline else ('time_limit_exceeded','Submission budget exhausted',None,0))
    return rows

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data):
        raw=json.dumps(data,separators=(',',':')).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.send_header('Connection','close'); self.end_headers(); self.wfile.write(raw)
    def authorized(self):
        if not hmac.compare_digest(self.headers.get('Authorization','').encode(), ('Bearer '+KEY).encode()):
            self.reply(401,{'error':'Unauthorized'}); return False
        return True
    def do_GET(self):
        if self.path=='/health': return self.reply(200 if LANG else 503,{'status':'ready' if LANG else 'unavailable'})
        if not self.authorized(): return
        if self.path=='/languages': return self.reply(200,{'languages':LANG})
        self.reply(404,{'error':'Not found'})
    def do_POST(self):
        if not self.authorized(): return
        if self.path!='/execute': return self.reply(404,{'error':'Not found'})
        if not RUN.acquire(False): return self.reply(429,{'error':'Judge busy'})
        try:
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=MAX_BODY or self.headers.get('Transfer-Encoding'): raise ValueError()
                lang,items=validate(json.loads(self.rfile.read(n)))
            except (ValueError,TypeError,KeyError,UnicodeError,OverflowError): return self.reply(400,{'error':'Invalid batch'})
            rows=execute(lang,items); total=0; bounded=[]
            for status,out,mem,ms in rows:
                total+=len(out.encode()); bounded.append((status,out,mem,ms) if total<=MAX_OUTPUT else ('error','Batch output limit exceeded',None,ms))
            self.reply(200,{'rows':bounded})
        finally: RUN.release()

class Server(ThreadingMixIn,HTTPServer):
    daemon_threads=True
    request_queue_size=16
    slots=threading.BoundedSemaphore(8)
    def process_request(self,request,address):
        if not self.slots.acquire(False): self.shutdown_request(request); return
        try: super().process_request(request,address)
        except BaseException: self.slots.release(); raise
    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: self.slots.release()
    def get_request(self):
        sock,addr=super().get_request(); sock.settimeout(10); return sock,addr

def main():
    if len(KEY)<32 or not docker_runner.in_container() or os.getuid()!=0 or not os.access('/opt/jail',os.X_OK): raise SystemExit('Judge requires key and Linux sandbox')
    LANG.extend(judge_selftest.working_languages())
    if not LANG: raise SystemExit('No working languages')
    Server(('0.0.0.0',int(os.getenv('PORT','8080'))),Handler).serve_forever()

if __name__=='__main__': main()
