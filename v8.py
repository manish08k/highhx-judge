from production import is_admin
import json,time,datetime,shutil,subprocess,os,secrets,random,difflib
import platform_api

def init(c):
 c.executescript('''create table if not exists revision(owner text,problem text,primary key(owner,problem)); create table if not exists rating_history(owner text,contest text,rating integer,created integer,primary key(owner,contest)); create table if not exists notices(id text primary key,body text,created integer);''')

def handle(c,h,path,p):
 a=path[0]; name=platform_api.user(c,h); now=int(time.time()); post=h.command=='POST'
 def require():
  if not name:raise ValueError('Sign in first')
 def admin():
  if not is_admin(h):raise ValueError('Admin key required')
 def reply(x):return h.reply(x)
 problems={i:json.loads(d) for i,d in c.execute('select id,data from problems')}; public={i:d for i,d in problems.items() if d.get('published')}
 rows=[dict(id=i,name=n,problem=q,language=l,created=t,contest=k,status=json.loads(d)['status']) for i,n,q,l,t,k,d in c.execute('select s.id,s.name,s.problem,s.language,s.created,s.contest,j.data from submissions s join jobs j on s.id=j.id') if q in public]
 def profile(n):
  rr=[r for r in rows if r['name']==n]; solved={r['problem'] for r in rr if r['status']=='accepted'};return dict(name=n,solved=len(solved),submissions=len(rr),topics={t:sum(t in public[q].get('topics',[]) for q in solved) for t in sorted({t for q in public.values() for t in q.get('topics',[])})},ratings=[dict(contest=k,rating=v,created=t) for k,v,t in c.execute('select contest,rating,created from rating_history where owner=? order by created',(n,))])
 if a=='calendar':
  require(); days={}; ids=sorted(public)
  for offset in range(30):
   day=now//86400-offset; date=datetime.datetime.fromtimestamp(day*86400,datetime.timezone.utc).date().isoformat(); q=ids[day%len(ids)] if ids else None;days[date]={'problem':q,'completed':any(r['name']==name and r['problem']==q and r['status']=='accepted' and r['created']//86400==day for r in rows)}
  return reply(days)
 if a=='revision':
  require()
  if post:
   assert p['problem'] in public
   if p.get('remove'):c.execute('delete from revision where owner=? and problem=?',(name,p['problem']))
   else:c.execute('insert or ignore into revision values (?,?)',(name,p['problem']))
  return reply([q for q, in c.execute('select problem from revision where owner=?',(name,)) if q in public])
 if a=='companies':return reply({t:[q for q,d in public.items() if t in d.get('companies',[])] for t in sorted({t for d in public.values() for t in d.get('companies',[])})})
 if a in ('profile','mastery','ratings','compare'):
  n=p.get('name',name);assert n and c.execute('select 1 from users where name=?',(n,)), 'Unknown user'
  return reply([profile(n),profile(p['other'])] if a=='compare' else profile(n))
 if a=='submissions':return reply(sorted([r for r in rows if all(not p.get(k) or r[k]==p[k] for k in ('name','problem','language','status'))],key=lambda r:-r['created'])[:200])
 if a=='languages':
  out=[]
  for lang,cmd in [('python','python3'),('javascript','node'),('typescript','node'),('c','cc'),('cpp','c++'),('java','javac'),('rust','rustc'),('go','go')]:
   try:v=subprocess.run([cmd,'version' if cmd=='go' else '-version' if cmd=='javac' else '--version'],capture_output=True,text=True,timeout=3); version=(v.stdout or v.stderr).splitlines()[0]
   except Exception:version=None
   out.append(dict(language=lang,version=version,execution_seconds=5,compile_seconds=30))
  return reply(out)
 if a=='standings':
  k=p['contest'];r=c.execute('select start,duration,problems from contests where id=?',(k,)).fetchone();assert r
  scores=[]
  for n,start,virtual in c.execute('select name,start,virtual from registrations where contest=?',(k,)):
   solved=penalty=0
   for q in json.loads(r[2]):
    attempts=sorted([x for x in rows if x['contest']==k and x['name']==n and x['problem']==q and start<=x['created']<start+r[1]],key=lambda x:x['created']); wrong=0
    for x in attempts:
     if x['status']=='accepted':solved+=1;penalty+=(x['created']-start)//60+20*wrong;break
     if x['status'] in ('wrong_answer','runtime_error','time_limit_exceeded'):wrong+=1
   scores.append(dict(name=n,solved=solved,penalty=penalty,virtual=bool(virtual)))
  return reply(sorted(scores,key=lambda x:(x['virtual'],-x['solved'],x['penalty'],x['name'])))
 if a=='notices':
  if post:admin();c.execute('insert into notices values (?,?,?)',(secrets.token_hex(12),p['body'][:4000],now))
  return reply([dict(body=b,created=t) for b,t in c.execute('select body,created from notices order by created desc limit 100')])
 if a=='package':
  admin()
  if post:
   items=p['problems'];assert isinstance(items,list) and len(items)<=500
   for d in items:
    assert d['title'].strip() and isinstance(d['cases'],list) and 0<len(d['cases'])<=200 and all(isinstance(x['input'],str) and isinstance(x['output'],str) and isinstance(x['hidden'],bool) for x in d['cases']);d['id']=d.get('id') or secrets.token_hex(12);c.execute('insert or replace into problems values (?,?)',(d['id'],json.dumps(d)))
   return reply({'imported':len(items)})
  return reply({'problems':list(problems.values())})
 if a=='generate':
  admin(); rng=random.Random(int(p.get('seed',0)));count=int(p.get('count',10));size=int(p.get('size',10));assert 1<=count<=200 and 1<=size<=10000
  return reply([{'input':json.dumps([rng.randint(-1000,1000) for _ in range(size)]),'hidden':True} for _ in range(count)])
 if a=='similarity':
  admin(); rr=list(c.execute('select id,name,code from submissions where problem=? limit 100',(p['problem'],)));return reply(sorted([dict(first=i,second=j,score=round(difflib.SequenceMatcher(None,a[:10000],b[:10000]).ratio(),3)) for idx,(i,n,a) in enumerate(rr) for j,m,b in rr[idx+1:] if n!=m],key=lambda x:-x['score'])[:100])
 return h.reply({'error':'Unknown endpoint'},404)
