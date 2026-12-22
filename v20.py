"""Persistent practice dashboard and searchable catalog."""
import json, datetime, secrets
import platform_api, v18

def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS practice20(owner TEXT, problem TEXT, bookmarked INTEGER DEFAULT 0, note TEXT DEFAULT '', PRIMARY KEY(owner,problem));''')

def catalog(c, name=None, query='', difficulty='', topic='', status='', company=''):
 attempts={}
 for q,d in c.execute('SELECT s.problem,j.data FROM submissions s JOIN jobs j ON s.id=j.id WHERE s.name=?',(name,)):
  state=json.loads(d)['status']
  if state=='accepted': attempts[q]='solved'
  elif state not in ('queued','running','error') and q not in attempts: attempts[q]='attempted'
 stats=v18.stats(c); result=[]
 for q,d in c.execute('SELECT id,data FROM problems ORDER BY id'):
  p=json.loads(d)
  if not p.get('published'):continue
  tags=p.get('topics',p.get('tags',[])); tags=[tags] if isinstance(tags,str) else tags
  state=attempts.get(q,'unsolved')
  if query.casefold() not in (q+' '+p['title']).casefold():continue
  if difficulty and p.get('difficulty','').casefold()!=difficulty.casefold():continue
  if topic and topic.casefold() not in [str(t).casefold() for t in tags]:continue
  if status and state!=status:continue
  if company and company.casefold() not in [str(t).casefold() for t in p.get('companies',[])]:continue
  result.append(dict(id=q,title=p['title'],difficulty=p.get('difficulty'),topics=tags,status=state,rating=p.get('rating',{'Easy':800,'Medium':1400,'Hard':2200}.get(p.get('difficulty'),1200)),acceptance=stats.get(q,{}).get('rate')))
 return result

def dashboard(c,name):
 rows=catalog(c,name); solved=[p for p in rows if p['status']=='solved']; heat={}; recent=[]
 for q,l,t,d in c.execute('SELECT s.problem,s.language,s.created,j.data FROM submissions s JOIN jobs j ON s.id=j.id WHERE s.name=? ORDER BY s.created DESC',(name,)):
  day=datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat();heat[day]=heat.get(day,0)+1
  if len(recent)<10:recent.append(dict(problem=q,language=l,created=t,status=json.loads(d)['status']))
 today=datetime.datetime.now(datetime.timezone.utc).date(); day=today if today.isoformat() in heat else today-datetime.timedelta(days=1); streak=0
 while day.isoformat() in heat:streak+=1;day-=datetime.timedelta(days=1)
 topics={}
 for p in rows:
  for t in p['topics']:
   a=topics.setdefault(t,dict(total=0,solved=0));a['total']+=1;a['solved']+=p['status']=='solved'
 return dict(solved=len(solved),difficulty={d:sum(p['difficulty']==d for p in solved) for d in ('Easy','Medium','Hard')},heatmap=heat,streak=streak,recent=recent,topics=topics,needs_practice=[p['id'] for p in rows if p['status']=='attempted'],bookmarks=[q for q, in c.execute('SELECT problem FROM practice20 WHERE owner=? AND bookmarked=1',(name,))])

def handle(c,h,path,p):
 name=platform_api.user(c,h); action=path[0]
 if action=='catalog' and h.command=='GET':
  from urllib.parse import parse_qs,urlsplit
  args=parse_qs(urlsplit(h.path).query);return h.reply(catalog(c,name,**{k:args[k][0] for k in ('query','difficulty','topic','status','company') if k in args}))
 if not name:return h.reply({'error':'Sign in required'},401)
 if action=='dashboard' and h.command=='GET':return h.reply(dashboard(c,name))
 if action=='practice':
  if h.command=='POST':
   q=p['problem']; assert c.execute('SELECT 1 FROM problems WHERE id=?',(q,)).fetchone(); assert len(p.get('note',''))<=20000
   c.execute('INSERT INTO practice20 VALUES (?,?,?,?) ON CONFLICT(owner,problem) DO UPDATE SET bookmarked=excluded.bookmarked,note=excluded.note',(name,q,int(bool(p.get('bookmarked'))),p.get('note','')))
  return h.reply([dict(problem=q,bookmarked=bool(b),note=n) for q,b,n in c.execute('SELECT problem,bookmarked,note FROM practice20 WHERE owner=?',(name,))])
 return h.reply({'error':'Unknown endpoint'},404)
