from production import is_admin
import json,time,secrets,os,platform_api,arena,contest_storage

def init(c):
 c.execute('create table if not exists contest_options(id text primary key, rated integer, division text, private integer, invite text, freeze integer)')
 c.execute("create table if not exists contest_problem_snapshot(contest text, problem text, data text, primary key(contest,problem))")
 c.execute('create table if not exists clarifications(id text primary key, contest text, owner text, question text, answer text)')

def handle(c,h,path,p):
 init(c); action=path[0]; name=platform_api.user(c,h); admin=is_admin(h); now=int(time.time())
 if action=='submissions':
  assert name,'Sign in required'
  return h.reply([dict(id=a,problem=b,language=d,created=e,status=json.loads(f)['status']) for a,b,d,e,f in c.execute('select s.id,s.problem,s.language,s.created,j.data from submissions s join jobs j on j.id=s.id where s.contest=? and s.name=? order by s.created desc',(path[1],name))])
 if action=='standings':
  id=path[1]; opt=c.execute('select private from contest_options where id=?',(id,)).fetchone(); assert admin or not opt or not opt[0] or c.execute('select 1 from registrations where contest=? and name=?',(id,name)).fetchone(),'Registration required'
  return h.reply(__import__('contest24').board(c,id,admin))
 if action=='finalize' and h.command=='POST' and admin:
  return h.reply({'rated_users':__import__('v18').finalize(c,p['id'])})
 if action=='list':
  rows=[]
  for id,title,start,duration,problems,rated,division,private,invite,freeze in c.execute('select c.*,o.rated,o.division,o.private,o.invite,o.freeze from contests c left join contest_options o on c.id=o.id order by start'):
   joined=bool(c.execute('select 1 from registrations where contest=? and name=?',(id,name)).fetchone())
   rows.append(dict(server_time=time.time(),id=id,title=title,start=start,duration=duration,rated=bool(rated),division=division,private=bool(private),joined=joined,problems=json.loads(problems) if now>=start and (not private or joined or admin) else [],phase='upcoming' if now<start else 'live' if now<start+duration else 'finished'))
  return h.reply(rows)
 if action=='create' and h.command=='POST' and admin:
  start=int(p['start']); duration=int(p['duration']); count=int(p.get('count',1)); interval=int(p.get('interval',7))*86400; ids=p['problems']; freeze=int(p.get('freeze',0)); assert 60<=duration<=604800 and 1<=count<=52 and interval in (604800,1209600) and 0<=freeze<duration and ids and all(c.execute('select 1 from problems where id=?',(i,)).fetchone() for i in ids)
  assert p.get('division','Open') in __import__('contest24').DIVISIONS,'Invalid division'
  created=[]; events=[]
  for n in range(count):
   id=secrets.token_hex(12); invite=secrets.token_urlsafe(12) if p.get('private') else ''; c.execute('insert into contests values(?,?,?,?,?)',(id,p['title']+(f' #{n+1}' if count>1 else ''),start+n*interval,duration,json.dumps(ids))); c.execute('insert into contest_options values(?,?,?,?,?,?)',(id,int(bool(p.get('rated'))),p.get('division','Open'),int(bool(invite)),invite,freeze)); c.execute('insert into contest18 values (?,?)',(id,int(bool(p.get('rated'))))); created.append(dict(id=id,invite=invite))
   contest=c.execute('select * from contests where id=?',(id,)).fetchone(); opt=c.execute('select * from contest_options where id=?',(id,)).fetchone()
   snapshots=[(id,i,c.execute('select data from problems where id=?',(i,)).fetchone()[0]) for i in ids]
   c.executemany('insert into contest_problem_snapshot values(?,?,?)',snapshots); events.append((contest,opt,snapshots))
  contest_storage.save('create',events); c.commit()
  return h.reply(created)
 if action=='join' and h.command=='POST' and name:
  id=p['id']; r=c.execute('select start,duration from contests where id=?',(id,)).fetchone(); assert r; opt=c.execute('select private,invite from contest_options where id=?',(id,)).fetchone(); assert not opt or not opt[0] or secrets.compare_digest(opt[1],p.get('invite','')),'Invalid invitation'; virtual=now>=sum(r); division=c.execute('select division from contest_options where id=?',(id,)).fetchone(); assert virtual or __import__('contest24').eligible(c,name,division[0] if division else 'Open'),'Rating outside division'; c.execute('insert or ignore into registrations values(?,?,?,?)',(id,name,now if virtual else r[0],int(virtual))); row=c.execute('select * from registrations where contest=? and name=?',(id,name)).fetchone(); contest_storage.save('join',[row]); c.commit(); return h.reply({'joined':True,'virtual':bool(row[3])})
 if action=='questions':
  id=path[1]; assert admin or c.execute('select 1 from registrations where contest=? and name=?',(id,name)).fetchone(),'Registration required'
  if h.command=='POST':
   if admin and p.get('id'): c.execute('update clarifications set answer=? where id=? and contest=?',(p['answer'][:4000],p['id'],id))
   else: c.execute('insert into clarifications values(?,?,?,?,?)',(secrets.token_hex(12),id,name,p['question'][:4000],''))
  return h.reply([dict(id=a,owner=b,question=d,answer=e) for a,b,d,e in c.execute('select id,owner,question,answer from clarifications where contest=? and (owner=? or answer<>\'\' or ?)',(id,name,int(admin)))])
 return h.reply({'error':'Unauthorized or unknown action'},403)
