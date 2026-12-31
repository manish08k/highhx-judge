import seo
import collaboration
import battles
import projects
import lld
import engagement
import social
import community_hub
import user_profiles
import practice_library
import remote_runner
import scale_queue
import free_mode
import judge_health
import docker_runner
import sql_runner
import durable_jobs
from runtime_controls import LIMITER, record, metrics, compress, accepts_gzip
import catalog_cache, performance_indexes, submission_requests
import wasm_runner
import cloud_records
import snapshot
import billing
from production import is_admin
import json, sqlite3, uuid, subprocess, tempfile, pathlib, time, os, signal, threading, shutil, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from judge import compare, wrap
import platform_api, extras, v7, v8, v9, upgrade
import progression
import sys, arena, v18, v20, v21, integrity, contest23
from concurrent.futures import ThreadPoolExecutor
# With a queue these threads only wait for workers; everything else stays in the database.
DISPATCH=free_mode.limit("HIGHHX_DISPATCH",2,64) if scale_queue.enabled() else free_mode.limit("HIGHHX_WORKERS",2,4)
MAX_BACKLOG=free_mode.limit("HIGHHX_MAX_BACKLOG",200,5000)
POOL=ThreadPoolExecutor(max_workers=DISPATCH)
SLOTS=threading.BoundedSemaphore(DISPATCH if scale_queue.enabled() else free_mode.limit("HIGHHX_QUEUE_SLOTS", 4 if free_mode.enabled() else 16, 64))
ROOT=pathlib.Path(__file__).resolve().parent
from production import Settings, SQLiteRepository
CONFIG=Settings()
DB=CONFIG.database
if os.getenv('HIGHHX_DATABASE_URL'):
    from postgres_repository import PostgresRepository
    REPOSITORY=PostgresRepository(os.environ['HIGHHX_DATABASE_URL'])
else:
    snapshot.restore(DB)
    REPOSITORY=SQLiteRepository(DB)
def db(): return REPOSITORY.connect()
with db() as c: c.execute('create table if not exists problems(id text primary key,data text)'); c.execute('create table if not exists jobs(id text primary key,token text,data text)')
with db() as c:
    c.execute('create table if not exists settings(key text primary key)')
    if not c.execute("select 1 from settings where key='seeded'").fetchone():
        if not c.execute('select 1 from problems limit 1').fetchone():
            c.execute('insert into problems values (?,?)',('two-sum',(ROOT/'default-problem.json').read_text()))
        c.execute("insert into settings values ('seeded')")
with db() as c:
    c.execute('create table if not exists posts(id text primary key, problem text, data text)')
    if not c.execute("select 1 from settings where key='catalog-v4'").fetchone():
        for problem in json.loads((ROOT/'catalog.json').read_text()):
            c.execute('insert or ignore into problems values (?,?)',(problem['id'],json.dumps(problem)))
        c.execute("insert into settings values ('catalog-v4')")
with db() as c: durable_jobs.init(c); platform_api.init(c); social.init(c); extras.init(c); v7.init(c); v8.init(c); v9.init(c); upgrade.init(c); v18.init(c); v20.init(c); integrity.init(c)
with db() as c:
    for problem in json.loads((ROOT/"catalog.json").read_text()):
        if problem.get("category"): c.execute("insert or ignore into problems values (?,?)",(problem["id"],json.dumps(problem)))
with db() as c: practice_library.seed(c); lld.init(c); projects.init(c); battles.init(c); collaboration.init(c); billing.init(c)
def execute(lang,code,stdin):
    if CONFIG.production or scale_queue.enabled() or remote_runner.available_languages():
        return remote_runner.execute(lang,code,stdin)
    if CONFIG.production or os.environ.get('HIGHHX_TRUSTED_LOCAL')!='1':return 'error','Execution disabled. Enable trusted local mode explicitly.',None
    if lang=="sql": return sql_runner.execute(code,stdin)
    # Local development uses the same sandbox as production; code never runs directly on the host.
    return docker_runner.execute_batch(lang,[(code,stdin)])[0][:3]
def job(id,token,lang,code,cases,owner=None):
    with durable_jobs.fenced(db,id,owner) as c:c.execute('update jobs set data=? where id=?',(json.dumps({'status':'running'}),id))
    results=[]; overall='accepted'

    batch = None
    if CONFIG.production or scale_queue.enabled() or remote_runner.available_languages():
        def progress(rows):
            with durable_jobs.fenced(db,id,owner) as c: c.execute('update jobs set data=? where id=?',(json.dumps({'status':'running','completed':len(rows),'total':len(cases)}),id))
        try:
            items = [(wrap(lang,code,c),c['input']) for c in cases]
            batch = scale_queue.execute_batch(lang, items) if scale_queue.enabled() else remote_runner.execute_batch(lang, items, progress)
        except Exception:
            if scale_queue.enabled(): raise  # the dispatcher retries abandoned work
            batch = [('error', 'Judge infrastructure failed', None, 0)] * len(cases)
    for index, case in enumerate(cases):
        start=time.monotonic()
        try:
            if batch is None: status,out,memory=execute(lang,wrap(lang,code,case),case['input'])
            else: status,out,memory,elapsed=batch[index]
            if status=='finished' and case.get('output') is not None:status='accepted' if compare(out,case['output'],case.get('checker')) else 'wrong_answer'
        except Exception as e:status,out,memory='error',str(e),None
        r=dict(memory_bytes=memory,status=status,hidden=case.get('hidden',False),elapsed_ms=batch[index][3] if batch is not None else round((time.monotonic()-start)*1000))
        if not r['hidden']:r.update(input=case['input'],output=out,expected=case.get('output'))
        results.append(r)
        if status not in ('accepted','finished') and overall=='accepted':overall=status
    if overall=='accepted' and all(r['status']=='finished' for r in results):overall='finished'
    result=dict(status=overall,results=results,passed=sum(r['status']=='accepted' for r in results),total=len(results))
    with durable_jobs.fenced(db,id,owner) as c:
        row=c.execute('select * from submissions where id=?',(id,)).fetchone()
        if row:
            try: cloud_records.save({'submission':list(row),'result':result})
            except Exception:
                result={'status':'error','error':'Permanent submission storage unavailable; please retry','results':[],'passed':0,'total':len(results)}
        c.execute('update jobs set data=? where id=?',(json.dumps(result),id))
        if row: progression.problem_reward(c,row[1],row[2],result)
with db() as c:
    import contest_storage
    contest23.init(c); contest_storage.restore(c); cloud_records.restore(c); social.restore(c); user_profiles.restore(c); engagement.init(c)

with db() as c: progression.init(c); performance_indexes.init(c); catalog_cache.init(c); submission_requests.init(c)
PUBLIC_CATALOG = catalog_cache.CatalogCache()

class Server(ThreadingHTTPServer):
    request_queue_size=1024  # the default of 5 drops connections when hundreds submit together
    daemon_threads=True

class Handler(BaseHTTPRequestHandler):
    def reply(self,data,status=200):
        b=json.dumps(data).encode()
        b, zipped=compress(b,self.headers.get('Accept-Encoding',''))
        return self.reply_bytes(b,status,zipped)
    def reply_bytes(self,b,status=200,zipped=False,etag=None):
        record(status)
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Vary','Accept-Encoding')
        if etag: self.send_header('ETag',etag)
        if zipped: self.send_header('Content-Encoding','gzip')
        if status==429: self.send_header('Retry-After','60')
        if status!=304:self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        if status!=304:self.wfile.write(b)
    def within_limit(self,path):
        # Signed-in users are limited per account. Guests are limited per forwarded
        # client address, with a shared ceiling because that header can be forged.
        name=None
        if self.headers.get('Authorization') not in (None,'','Bearer '):
            with db() as c: name=platform_api.user(c,self)
        ip=self.headers.get('X-Forwarded-For','').split(',')[0].strip()[:64] or self.client_address[0]
        who='user:'+name if name else 'ip:'+ip
        if path[:1]==['check']: return LIMITER.allow('check:'+who,600)
        if path[:1]==['platform'] and path[-1] in ('login','register','recover','reset-password'):
            if not LIMITER.allow('auth:'+ip,20): return False
        if not name and not LIMITER.allow('guests',3000): return False
        return LIMITER.allow(who,300)
    def handle_api(self):
        path=self.path.split('?')[0].split('/')[2:]; method=self.command
        if not self.within_limit(path):
            self.close_connection=True
            return self.reply({'error':'Too many requests. Please wait a minute.'},429)
        if path==['admin','metrics'] and method=='GET':
            return self.reply(metrics()) if is_admin(self) else self.reply({'error':'Forbidden'},403)
        try:
            n=int(self.headers.get('Content-Length',0));
            if not 0<=n<=4_000_000:return self.reply({'error':'Invalid request size'},413)
            self.raw_body=self.rfile.read(n) if n else b''
            p=json.loads(self.raw_body) if n else {}
            if path[0]=='admin' and not is_admin(self):return self.reply({'error':'Invalid admin key'},403)
            with db() as c:
                if path==['languages']:return self.reply(remote_runner.available_languages() if CONFIG.production or scale_queue.enabled() or os.getenv("HIGHHX_TRUSTED_LOCAL") != "1" else list(remote_runner.LANGUAGES))
                if method=='GET' and path==['problem-index']:
                    value=PUBLIC_CATALOG.get(c)
                    requested=self.headers.get('If-None-Match','')
                    if value.etag in [x.strip() for x in requested.split(',')] or requested.strip()=='*':
                        return self.reply_bytes(b'',304,etag=value.etag)
                    encoding=self.headers.get('Accept-Encoding','')
                    zipped=value.compressed is not None and accepts_gzip(encoding)
                    return self.reply_bytes(value.compressed if zipped else value.body,200,zipped,etag=value.etag)
                if path==['local-preview']:return self.reply({'error':'Preview login disabled'},410)
                if path==['platform','me']:
                    name=platform_api.user(c,self)
                    return self.reply(user_profiles.public(c,name,True) if name else {'error':'Sign in required'},200 if name else 401)
                if path[0]=="xp":return progression.handle(c,self,path[1:])
                if path[0]=="billing":return billing.handle(c,self,path[1:],p,lambda: None if os.getenv("HIGHHX_DATABASE_URL") else snapshot.save(DB))
                if path[0]=="lld":return lld.handle(c,self,path[1:],p,execute)
                if path[0]=="projects":return projects.handle(c,self,path[1:],p)
                if path[0]=="battles":return battles.handle(c,self,path[1:],p)
                if path[0]=="collaboration":return collaboration.handle(c,self,path[1:],p)
                if path[0]=="engagement":return engagement.handle(c,self,path[1:],p)
                if path[0]=="social":return social.handle(c,self,path[1:],p)
                if path[0]=="community":return community_hub.handle(c,self,path[1:],p)
                if path[:2]==["admin","community"]:return community_hub.moderate(c,self,path[2:],p)
                if path[0]=="contest23":return contest23.handle(c,self,path[1:],p)
                if path[0]=="integrity":return integrity.handle(c,self,path[1:],p)
                # Contest problems remain available, but authored help is embargoed
                # for everyone during the live round (including anonymous callers).
                now=time.time()
                embargo={pid for (ids,) in c.execute('select problems from contests where start<=? and start+duration>?',(now,now)) for pid in json.loads(ids)}
                if not is_admin(self):
                    if path[0]=='posts' and len(path)==2 and path[1] in embargo:
                        return self.reply({'error':'Discussion and solutions unlock after the contest'},403)
                    if path==['v7','solutions'] and p.get('problem') in embargo:
                        return self.reply({'error':'Solutions unlock after the contest'},403)
                if path[0]=='v21':return v21.handle(c,self,path[1:],p)
                if path[0]=='v20':return v20.handle(c,self,path[1:],p)
                if path[0]=='v18':return v18.handle(c,self,path[1:],p)
                if path[0]=='arena':return arena.handle(c,self,path[1:],p)
                if path[0]=='upgrade':return upgrade.handle(c,self,path[1:],p)
                if path[0]=='v9':return v9.handle(c,self,path[1:],p)
                if path[0]=='v8':return v8.handle(c,self,path[1:],p)
                if path[0]=='v7':return v7.handle(c,self,path[1:],p)
                if path[0]=='extras':return extras.handle(c,self,path[1:],p)
                if path[0]=='platform':return platform_api.handle(c,self,path[1:],p)
                if path[0]=='posts' and len(path)==2:
                    row=c.execute('select data from problems where id=?',(path[1],)).fetchone()
                    if not row or not json.loads(row[0]).get('published'):return self.reply({},404)
                    if method=='GET':return self.reply([json.loads(r[0]) for r in c.execute('select data from posts where problem=? order by rowid desc limit 100',(path[1],))])
                    if method=='POST':
                        name=platform_api.user(c,self)
                        if not name:return self.reply({'error':'Sign in required'},401)
                        p['name']=name
                        assert p['kind'] in ('discussion','solution') and 0<len(p['body'].strip())<=100000 and 0<len(p['name'].strip())<=80
                        post=dict(kind=p['kind'],name=p['name'].strip(),body=p['body'].strip(),date=time.strftime('%Y-%m-%d %H:%M'))
                        c.execute('insert into posts values (?,?,?)',(str(uuid.uuid4()),path[1],json.dumps(post)));return self.reply(post,201)
                if method=='GET' and len(path)==2 and path[0]=='problem-detail':
                    from urllib.parse import unquote
                    row=c.execute('select data from problems where id=?',(unquote(path[1]),)).fetchone()
                    if not row:return self.reply({'error':'Problem not found'},404)
                    item=json.loads(row[0])
                    if not item.get('published'):return self.reply({'error':'Problem not found'},404)
                    item['cases']=[x for x in item.get('cases',[]) if not x.get('hidden')]
                    item.pop('reference',None)
                    if item['id'] in embargo and not is_admin(self):
                        for field in ('editorial','hints','solution','solutions'):item.pop(field,None)
                    return self.reply(item)
                if method=='GET' and path in (['problems'],['admin','problems']):
                    rows=[json.loads(r[0]) for r in c.execute('select data from problems')]
                    if path==['problems']:
                        rows=[{**r,'cases':[x for x in r['cases'] if not x['hidden']]} for r in rows if r.get('published')];[r.pop('reference',None) for r in rows]; [r.setdefault('rating',{'Easy':800,'Medium':1400,'Hard':2200}.get(r.get('difficulty'),1200)) for r in rows]
                    if path==['problems'] and not is_admin(self):
                        for r in rows:
                            if r['id'] in embargo:
                                for field in ('editorial','hints','solution','solutions'):r.pop(field,None)
                    return self.reply(rows)
                if path==['admin','snapshot'] and method=='POST':
                    if os.getenv('HIGHHX_DATABASE_URL') or not cloud_records.enabled(): return self.reply({'error':'SQLite cloud snapshots not enabled'},409)
                    return self.reply({'snapshot':snapshot.save(DB),'verified':True})
                if path==['admin','problems'] and method=='POST':
                    assert p['title'].strip() and 0<len(p['cases'])<=1000
                    assert all(isinstance(x['input'],str) and isinstance(x['output'],str) and isinstance(x['hidden'],bool) for x in p['cases'])
                    p['id']=p.get('id') or str(uuid.uuid4());c.execute('insert or replace into problems values (?,?)',(p['id'],json.dumps(p)));return self.reply({'id':p['id']})
                if path[:2]==['admin','problems'] and method=='DELETE':c.execute('delete from problems where id=?',(path[2],));return self.reply({'deleted':True})
                if path[0]=='check':
                    r=c.execute('select data from jobs where id=? and token=?',(path[1],path[2])).fetchone();return self.reply(json.loads(r[0]) if r else {},200 if r else 404)
                if path[0] in ('run','submit','precheck') and method=='POST':
                    name=platform_api.user(c,self)
                    if not name:return self.reply({'error':'Sign in required'},401)
                    request_key=submission_requests.normalize(self.headers.get('Idempotency-Key')) if path[0]=='submit' else None
                    digest=submission_requests.fingerprint(p) if request_key else None
                    if request_key:
                        try: previous=submission_requests.find(c,name,request_key,digest)
                        except submission_requests.Conflict as e:return self.reply({'error':str(e)},409)
                        if previous:return self.reply(previous)
                    if CONFIG.production and not remote_runner.enabled():return self.reply({'error':'Remote execution not configured'},503)
                    if not p.get('contest') and billing.locked(c,name,p['language']):return self.reply({'error':'This language needs Pro. See Subscription.'},402)
                    r=c.execute('select data from problems where id=?',(p['problem_id'],)).fetchone();assert r
                    if p.get('contest'):
                        reg=c.execute('select r.start,c.duration,c.problems from registrations r join contests c on r.contest=c.id where r.name=? and r.contest=?',(name,p['contest'])).fetchone()
                        assert reg and reg[0]<=time.time()<reg[0]+reg[1] and p['problem_id'] in json.loads(reg[2]),'Contest not active or registration missing'
                        r=c.execute('select data from contest_problem_snapshot where contest=? and problem=?',(p['contest'],p['problem_id'])).fetchone() or r
                    problem=json.loads(r[0]);assert problem.get('published');cases=problem['cases']
                    if path[0]=='precheck':cases=[x for x in cases if not x['hidden']]
                    if path[0]=='run' and p.get('custom_cases'):
                        assert isinstance(p['custom_cases'],list) and 1<=len(p['custom_cases'])<=20
                        cases=[{'input':str(x['input']),'output':str(x['output']) if x.get('output') is not None else None} for x in p['custom_cases']]
                    elif path[0]=='run':cases=[{'input':p.get('stdin','')}] if p.get('custom') else [x for x in cases if not x['hidden']]
                    if free_mode.enabled(): free_mode.validate(p['code'], cases)
                    assert cases and len(p['code'])<=65536
                    assert p['language'] in ('python','javascript','typescript','c','cpp','rust','go','java','sql','shell')
                    if (CONFIG.production or scale_queue.enabled() or os.getenv('HIGHHX_TRUSTED_LOCAL') != '1') and p['language'] not in remote_runner.available_languages():return self.reply({'error':'Execution backend unavailable for this language'},503)
                    assert not problem.get('languages') or p['language'] in problem['languages']
                    if problem.get('mode')=='function':assert p['language'] in ('python','javascript','typescript','c','cpp','java','rust','go')
                    cases=[{**x,**{k:problem.get(k) for k in ('mode','function','checker')}} for x in cases]
                    id,token=str(uuid.uuid4()),str(uuid.uuid4())
                    if request_key:
                        # First write atomically claims the key; a concurrent
                        # retry sees the committed job, not a second execution.
                        try: previous=submission_requests.reserve(c,name,request_key,digest,id)
                        except submission_requests.Conflict as e:
                            c.rollback();return self.reply({'error':str(e)},409)
                        if previous:
                            c.rollback();return self.reply(previous)
                    c.execute('insert into jobs values (?,?,?)',(id,token,json.dumps({'status':'queued'})))
                    if path[0]=='submit' and name:
                        contest=p.get('contest'); now=int(time.time())
                        if contest:
                            reg=c.execute('select r.start,c.duration,c.problems from registrations r join contests c on r.contest=c.id where r.name=? and r.contest=?',(name,contest)).fetchone();assert reg and reg[0]<=now<reg[0]+reg[1] and p['problem_id'] in json.loads(reg[2]),'Invalid contest submission'
                        c.execute('insert into submissions values (?,?,?,?,?,?,?)',(id,name,p['problem_id'],p['language'],p['code'],now,contest))
                    if scale_queue.enabled():
                        if c.execute('select count(*) from judge_outbox').fetchone()[0]>=MAX_BACKLOG:
                            c.rollback();return self.reply({'error':'Judge queue full'},429)
                        durable_jobs.enqueue(c,id,token,p['language'],p['code'],cases)
                        c.commit()
                        return self.reply({'id':id,'token':token})
                    if not SLOTS.acquire(blocking=False):
                        c.rollback();return self.reply({'error':'Judge queue full'},429)
                    try:
                        c.commit()
                        future=POOL.submit(job,id,token,p['language'],p['code'],cases)
                    except Exception:
                        SLOTS.release()
                        raise
                    future.add_done_callback(lambda _:SLOTS.release())
                    return self.reply({'id':id,'token':token})
            self.reply({},404)
        except Exception as e:self.reply({'error':str(e)},400)
    def do_GET(self):
        if self.path.split('?')[0]=='/metrics':
            import hmac
            if not CONFIG.admin_key or not hmac.compare_digest(self.headers.get('Authorization',''), 'Bearer '+CONFIG.admin_key): return self.reply({'error':'Forbidden'},403)
            body = ('# TYPE highh_http_responses_total counter\n' + ''.join(f'highh_http_responses_total{{status="{k}"}} {v}\n' for k,v in metrics()['http_responses'].items())).encode()
            self.send_response(200); self.send_header('Content-Type','text/plain; version=0.0.4'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path.split('?')[0]=='/health':
            health={'status':'ok','execution_enabled':remote_runner.enabled() if CONFIG.production or scale_queue.enabled() else os.getenv('HIGHHX_TRUSTED_LOCAL')=='1'}
            if remote_runner.judge_http_client.enabled(): health['judge']={'mode':'http','languages':remote_runner.available_languages()}
            elif remote_runner.docker_backend() and scale_queue.enabled(): health['judge']=judge_health.status()
            return self.reply(health)
        if self.path.startswith('/api/'): return self.handle_api()
        import mimetypes
        from urllib.parse import urlsplit, unquote
        from workspace_routes import workspace_file, legacy_redirect
        parts=urlsplit(self.path)
        path=parts.path
        redirect=legacy_redirect(path)
        if redirect:
            self.send_response(308)
            self.send_header('Location',redirect+('?' + parts.query if parts.query else ''))
            self.send_header('Content-Length','0')
            self.end_headers()
            return
        root=(ROOT/'frontend'/'public-build').resolve()
        def not_found():
            page=root/'404.html'
            return seo.send(self,page.read_text() if page.is_file() else '<!doctype html><title>Not found</title><h1>Page not found</h1>',status=404)
        thread=re.fullmatch(r'/community/post/([a-f0-9]{32})/?',path)
        if thread:
            with db() as c:
                try: community_hub.active(c,thread[1])
                except community_hub.Invalid: return not_found()
        workspace=workspace_file(path)
        if not workspace and seo.handle(self,db,path): return
        decoded=unquote(path)
        if not workspace and (decoded.startswith('/_pages/') or decoded.endswith('.html')):
            return not_found()
        target=(root/(workspace or decoded.lstrip('/'))).resolve()
        if not target.is_relative_to(root): return not_found()
        if not workspace and (target.suffix=='.html' or target.is_relative_to(root/'_pages')): return not_found()
        if workspace and not target.is_file():
            return seo.send(self,'<!doctype html><title>Frontend unavailable</title><h1>Frontend build unavailable</h1><p>Run npm ci --include=dev and npm run build in frontend.</p>',status=503)
        if not target.is_file(): return not_found()
        data=target.read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(target.name)[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(data)));
        if path.startswith('/problems/') or thread or re.fullmatch(r'/(system-design|low-level-design)/[^/]+/?',path):
            self.send_header('X-Robots-Tag','noindex, follow')
        self.end_headers();self.wfile.write(data)
    do_POST=do_DELETE=handle_api
def xp_backfill():
    import logging
    try:
        with db() as c: owners=[n for n, in c.execute('select name from users')]
        for owner in owners:
            try:
                with db() as c: progression.sync(c,owner)
            except Exception: logging.exception('XP history synchronization failed')
    except Exception: logging.exception('XP backfill failed')

def engagement_loop():
    import logging
    while True:
        try:
            with db() as c: engagement.maintain(c)
        except Exception: logging.exception('Weekly contest maintenance failed')
        time.sleep(60)

if __name__=='__main__':
    threading.Thread(target=engagement_loop,daemon=True).start()
    threading.Thread(target=xp_backfill,daemon=True).start()
    if scale_queue.enabled():
        threading.Thread(target=durable_jobs.drain,args=(db,job,POOL,SLOTS),kwargs={'ready':lambda: not remote_runner.docker_backend() or judge_health.status()['workers']>0},daemon=True).start()
    if not os.getenv("HIGHHX_DATABASE_URL"): snapshot.start(DB)
    Server((CONFIG.host,CONFIG.port),Handler).serve_forever()
