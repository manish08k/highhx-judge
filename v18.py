from production import is_admin
import ast, json, time, math, datetime, difflib
from bisect import bisect_right
import platform_api, arena

def init(c):
 c.executescript('''create table if not exists profiles18(name text primary key,country text,college text); create table if not exists ratings18(name text,contest text,rating integer,created integer,primary key(name,contest)); create table if not exists contest18(id text primary key,rated integer);''')

def tier(r):
 return next(n for b,n in [(3000,'Legend'),(2400,'Grandmaster'),(2100,'Master'),(1900,'Candidate Master'),(1600,'Expert'),(1400,'Specialist'),(1200,'Pupil'),(0,'Newbie')] if r>=b)

def ast_signature(code):
 try:
  tree=ast.parse(code)
 except SyntaxError:return None
 return [type(n).__name__ for n in ast.walk(tree)]

def stats(c):
 out={}
 for q,d in c.execute('select s.problem,j.data from submissions s join jobs j on s.id=j.id'):
  status=json.loads(d)['status']
  if status in ('queued','running','error'):continue
  a=out.setdefault(q,[0,0]);a[0]+=status=='accepted';a[1]+=1
 return {q:dict(accepted=a,total=b,rate=round(100*a/b,2)) for q,(a,b) in out.items()}

def finalize(c,contest):
 row=c.execute('select start,duration from contests where id=?',(contest,)).fetchone()
 if not row or time.time()<sum(row):raise ValueError('Contest not finished')
 __import__('contest23').init(c)
 if not c.execute('select 1 from contest18 where id=? and rated=1 union select 1 from contest_options where id=? and rated=1',(contest,contest)).fetchone():raise ValueError('Not a rated contest')
 if c.execute('select 1 from ratings18 where contest=?',(contest,)).fetchone():raise ValueError('Already rated')
 if any(json.loads(d)['status'] in ('queued','running') for d, in c.execute('select j.data from jobs j join submissions s on s.id=j.id where s.contest=?',(contest,))):raise ValueError('Judging pending')
 scores=arena.standings(c,contest); ratings={s['name']:c.execute('select rating from ratings18 where name=? order by created desc limit 1',(s['name'],)).fetchone() for s in scores}; ratings={n:r[0] if r else 1200 for n,r in ratings.items()}
 for a in scores:
  n=a['name']; delta=0
  for b in scores:
   m=b['name']
   if n==m:continue
   x=(a['solved'],-a['penalty']);y=(b['solved'],-b['penalty']);actual=1 if x>y else .5 if x==y else 0
   delta+=actual-1/(1+10**((ratings[m]-ratings[n])/400))
  c.execute('insert into ratings18 values (?,?,?,?)',(n,contest,max(0,round(ratings[n]+32*delta/max(1,len(scores)-1))),int(time.time())))
  import progression
  progression.award(c,n,'Contests',contest,100)
 return len(scores)

def rankings(c):
 # One indexed join instead of two queries per rated user. Keep all history
 # in the response (existing API contract). A stable tie order is explicit.
 grouped={}
 for n,k,r,t,country,college in c.execute("select u.name,r.contest,r.rating,r.created,case when p.name is null then '' else p.country end,case when p.name is null then '' else p.college end from users u join ratings18 r on r.name=u.name left join profiles18 p on p.name=u.name order by u.name,r.created,r.rowid"):
  item=grouped.setdefault(n,dict(name=n,history=[],country=country,college=college))
  item['history'].append(dict(contest=k,rating=r,created=t))
 rows=list(grouped.values())
 for x in rows:
  r=x['history'][-1]['rating']
  x.update(rating=r,tier=tier(r),best=max(y['rating'] for y in x['history']))
 rows.sort(key=lambda x:(-x['rating'],x['name']))
 ratings=sorted(x['rating'] for x in rows)
 for x in rows:x['percentile']=round(100*bisect_right(ratings,x['rating'])/len(rows),2)
 return rows

def submission_index(c,name):
 # Routine dashboard polling needs verdicts and timing, not source code,
 # input/output, or full judge details. Full submissions remain on their API.
 rows=[]
 for i,q,l,t,d in c.execute('select s.id,s.problem,s.language,s.created,j.data from submissions s join jobs j on s.id=j.id where s.name=? order by s.created desc',(name,)):
  r=json.loads(d)
  item=dict(id=i,problem=q,language=l,created=t,status=r['status'])
  if isinstance(r.get('results'),list):item['results']=[{'elapsed_ms':x.get('elapsed_ms')} for x in r['results']]
  rows.append(item)
 return rows

def handle(c,h,path,p):
 a=path[0];name=platform_api.user(c,h)
 if a=='stats':return h.reply(stats(c))
 if a=='submission-index':
  if h.command!='GET':return h.reply({'error':'Method not allowed'},405)
  if not name:return h.reply({'error':'Sign in required'},401)
  return h.reply(submission_index(c,name))
 if a=='submissions':
  if not name:return h.reply({'error':'Sign in required'},401)
  return h.reply([dict(id=i,problem=q,language=l,code=code,created=t,**json.loads(d)) for i,q,l,code,t,d in c.execute('select s.id,s.problem,s.language,s.code,s.created,j.data from submissions s join jobs j on s.id=j.id where s.name=? order by s.created desc',(name,))])
 if a=='profile':
  if not name:return h.reply({'error':'Sign in required'},401)
  if h.command=='POST':c.execute('insert or replace into profiles18 values (?,?,?)',(name,str(p.get('country',''))[:80],str(p.get('college',''))[:120]))
  r=c.execute('select country,college from profiles18 where name=?',(name,)).fetchone() or ('','');return h.reply(dict(country=r[0],college=r[1]))
 if a=='rankings':return h.reply(rankings(c))
 if a in ('rated','finalize'):
  import os
  if h.command!='POST' or not is_admin(h):return h.reply({'error':'Admin required'},403)
  if a=='rated':
   row=c.execute('select start from contests where id=?',(p['contest'],)).fetchone()
   if not row or row[0]<=time.time():raise ValueError('Only upcoming contests can be configured')
   c.execute('insert or replace into contest18 values (?,?)',(p['contest'],int(bool(p['rated']))));return h.reply({'ok':True})
  return h.reply({'rated_users':finalize(c,p['contest'])})
 return h.reply({'error':'Unknown endpoint'},404)
