from appwrite_cloud import AppwriteClient, enabled, CloudError
from production import is_admin
import hashlib, secrets, hmac, json, time, datetime, re

def init(c):
 c.executescript('''create table if not exists users(name text primary key, salt text, password text); create table if not exists sessions(token text primary key, name text, expires integer); create table if not exists submissions(id text primary key, name text, problem text, language text, code text, created integer, contest text); create table if not exists collections(id text primary key, owner text, title text, problems text, public integer); create table if not exists contests(id text primary key, title text, start integer, duration integer, problems text); create table if not exists registrations(contest text,name text,start integer,virtual integer,primary key(contest,name)); create table if not exists votes(post text,name text,primary key(post,name)); create table if not exists replies(id text primary key,post text,name text,body text);''')
def digest(password,salt):return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
def user(c,h):
 token=h.headers.get('Authorization','').removeprefix('Bearer '); r=c.execute('select name from sessions where token=? and expires>?',(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone();return r[0] if r and r[0]!='local_preview' else None
def handle(c,h,path,p):
 method=h.command; now=int(time.time()); name=user(c,h); action=path[0]
 def reply(x):return h.reply(x)
 def require():
  if not name:raise ValueError('Sign in first')
 if action in ('reset-config','recover','reset-password'):
  import password_reset
  return password_reset.handle(c,h,action,p)
 if action in ('google-config','google-login'):
  import google_login
  return google_login.handle(c,h,action,p)
 if action=='profile-settings' and method=='POST':
  import user_profiles
  return user_profiles.edit(c,h,name,p)
 if action in ('register','login') and method=='POST':
  n=p['name'].strip().lower(); pw=p['password']; assert re.fullmatch('[a-z0-9_]{3,32}',n) and 8<=len(pw)<=256,'Invalid username or password length'
  import user_profiles
  user_profiles.init(c)
  if action=='register' and not user_profiles.available(c,n,n):return h.reply({'error':'Username unavailable'},409)
  if n=='local_preview':return h.reply({'error':'Reserved username'},400)
  if enabled():
   email=p.get('email','').strip()
   if not email or len(email)>254 or '@' not in email: return h.reply({'error':'Email required'},400)
   if action=='register':
    if c.execute('select 1 from users where name=?',(n,)).fetchone():return h.reply({'error':'Username unavailable'},409)
    AppwriteClient().register(n,email,pw)
   account=AppwriteClient().authenticate(email,pw)
   if account.get('$id')!=n or not account.get('status',True):return h.reply({'error':'Invalid credentials'},401)
   existing=c.execute('select salt from users where name=?',(n,)).fetchone()
   if existing and existing[0]!='appwrite':return h.reply({'error':'Existing local account requires migration'},409)
   c.execute('insert or ignore into users values (?,?,?)',(n,'appwrite',''))
  elif action=='register':
   if c.execute('select 1 from users where name=?',(n,)).fetchone():return h.reply({'error':'Username unavailable'},409)
   salt=secrets.token_hex(16);c.execute('insert into users values (?,?,?)',(n,salt,digest(pw,salt)))
  else:
   r=c.execute('select salt,password from users where name=?',(n,)).fetchone();assert r and r[0] not in ('appwrite','google') and hmac.compare_digest(digest(pw,r[0]),r[1]),'Invalid credentials'
  token=secrets.token_urlsafe(32);c.execute('insert into sessions values (?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),n,now+86400*7));return reply({'token':token,'name':n})
 if action=='logout' and method=='POST':
  c.execute('delete from sessions where token=?',(hashlib.sha256(h.headers.get('Authorization','').removeprefix('Bearer ').encode()).hexdigest(),));return reply({'ok':True})
 if action in ('profile','submissions','leaderboard'):
  if action=='leaderboard':
   # Stream only the required fields; never retain full result JSON for all users.
   scores={}
   for n,q,d in c.execute('select s.name,s.problem,j.data from submissions s join jobs j on s.id=j.id'):
    if json.loads(d)['status']=='accepted':scores.setdefault(n,set()).add(q)
   return reply([dict(name=n,solved=len(v)) for n,v in sorted(scores.items(),key=lambda x:(-len(x[1]),x[0]))])
  # Authorization and owner filtering happen before materializing any rows.
  require()
  mine=[dict(id=r[0],name=r[1],problem=r[2],language=r[3],created=r[4],contest=r[5],**json.loads(r[6])) for r in c.execute('select s.id,s.name,s.problem,s.language,s.created,s.contest,j.data from submissions s join jobs j on s.id=j.id where s.name=? order by s.created desc',(name,))]
  if action=='submissions':return reply(mine)
  days={}
  for r in mine:
   day=datetime.datetime.fromtimestamp(r['created'],datetime.timezone.utc).date().isoformat();days[day]=days.get(day,0)+1
  return reply(dict(name=name,solved=len({r['problem'] for r in mine if r['status']=='accepted'}),submissions=len(mine),heatmap=days))
 if action=='daily':
  ids=[r[0] for r in c.execute('select id,data from problems order by id') if json.loads(r[1]).get('published')];return reply({'problem':ids[(now//86400)%len(ids)] if ids else None})
 if action=='collections':
  if method=='POST':
   require(); ids=p['problems'];assert isinstance(ids,list) and len(ids)<=500 and 0<len(p['title'])<=100;c.execute('insert into collections values (?,?,?,?,?)',(secrets.token_hex(12),name,p['title'],json.dumps(ids),int(bool(p.get('public')))));return reply({'ok':True})
  return reply([dict(id=r[0],owner=r[1],title=r[2],problems=json.loads(r[3]),public=bool(r[4])) for r in c.execute('select * from collections where public=1 or owner=?',(name,))])
 if action=='contests':
  return __import__('contest23').handle(c,h,['create' if method=='POST' else 'list'],p)
 if action=='join' and method=='POST':
  import contest23; contest23.init(c); return contest23.handle(c,h,['join'],p)
  require();return __import__('contest23').handle(c,h,['join'],p)
 if action in ('vote','reply') and method=='POST':
  require();assert c.execute('select 1 from posts where id=?',(p['post'],)).fetchone()
  if action=='vote':c.execute('insert or ignore into votes values (?,?)',(p['post'],name))
  else:assert 0<len(p['body'])<=10000;c.execute('insert into replies values (?,?,?,?)',(secrets.token_hex(12),p['post'],name,p['body']))
  return reply({'ok':True})
 return h.reply({'error':'Unknown endpoint'},404)
