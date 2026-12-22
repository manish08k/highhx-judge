from production import is_admin
import json, os, sqlite3, time
import platform_api
CATEGORIES=['Algorithms','SQL','Shell','Pandas','Concurrency','Mathematics','Language practice']
def init(c):
 c.executescript('create table if not exists lessons(id text primary key,data text); create table if not exists learning(owner text,lesson text,primary key(owner,lesson));')
 for x in json.load(open(os.path.join(os.path.dirname(__file__),'lessons.json'))): c.execute('insert or ignore into lessons values (?,?)',(x['id'],json.dumps(x)))
def sql(code, data):
 c=sqlite3.connect(':memory:'); c.executescript(data); c.execute('pragma query_only=on'); deadline=time.monotonic()+3; c.set_progress_handler(lambda:int(time.monotonic()>deadline),1000)
 c.set_authorizer(lambda action,*args: sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_RECURSIVE) else sqlite3.SQLITE_DENY)
 try:
  cur=c.execute(code); rows=cur.fetchmany(10001)
  if len(rows)>10000: raise ValueError('Too many rows')
  return 'finished',json.dumps(rows),None
 except sqlite3.Error as e:return 'runtime_error',str(e),None
 finally:c.close()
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
  return h.reply([x[0] for x in c.execute('select lesson from learning where owner=?',(name,))])
 return h.reply({},404)
