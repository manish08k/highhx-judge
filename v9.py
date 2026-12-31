from production import is_admin
import json, os, sqlite3, time
import platform_api
CATEGORIES=['Algorithms','SQL','Shell','Pandas','Concurrency','Mathematics','Language practice']
def init(c):
 c.executescript('create table if not exists lessons(id text primary key,data text); create table if not exists learning(owner text,lesson text,primary key(owner,lesson));')
 with open(os.path.join(os.path.dirname(__file__),'lessons.json'),encoding='utf-8') as source:
  for x in json.load(source): c.execute('insert or ignore into lessons values (?,?)',(x['id'],json.dumps(x)))
from sql_runner import query as sql
def handle(c,h,path,p):
 a=path[0]; name=platform_api.user(c,h)
 if a=='lessons':
  if h.command=='POST':
   assert is_admin(h),'Admin key required'
   assert all(isinstance(p[k],str) and p[k].strip() for k in ('id','title','track','body'));c.execute('insert or replace into lessons values (?,?)',(p['id'],json.dumps(p)));return h.reply({'ok':True})
  return h.reply([json.loads(x[0]) for x in c.execute('select data from lessons order by rowid')])
 if a=='progress':
  assert name,'Sign in first'
  if h.command=='POST':
   assert c.execute('select 1 from lessons where id=?',(p['id'],)).fetchone();c.execute('insert or ignore into learning values (?,?)',(name,p['id']))
  if h.command=='POST':
   import progression
   progression.award(c,name,'Learn',p['id'],40)
  return h.reply([x[0] for x in c.execute('select lesson from learning where owner=?',(name,))])
 return h.reply({},404)
