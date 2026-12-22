import json,time,uuid
import platform_api

def init(c):
 c.executescript('''create table if not exists follows(owner text,target text,primary key(owner,target)); create table if not exists submission_notes(owner text,id text,note text,primary key(owner,id)); create table if not exists arena(id text primary key,owner text,data text);''')

def handle(c,h,path,p):
 a=path[0]; name=platform_api.user(c,h); post=h.command=='POST'
 def require():
  if not name: raise ValueError('Sign in first')
 def rows():
  return [dict(id=i,name=n,problem=q,language=l,created=t,**json.loads(d)) for i,n,q,l,t,d in c.execute('select s.id,s.name,s.problem,s.language,s.created,j.data from submissions s join jobs j on s.id=j.id order by s.created desc limit 2000')]
 if a=='stream': return h.reply([{k:r[k] for k in ('id','name','problem','language','created','status')} for r in rows()][:100])
 if a=='restore':
  require(); r=c.execute('select code from submissions where name=? and problem=? and language=? order by created desc limit 1',(name,p['problem'],p['language'])).fetchone();return h.reply({'code':r[0] if r else None})
 if a=='performance':
  r=[x for x in rows() if x['problem']==p['problem'] and x['language']==p['language'] and x['status']=='accepted'];return h.reply({'elapsed_ms':[sum(t['elapsed_ms'] for t in x.get('results',[])) for x in r], 'memory_bytes':[]})
 if a=='journal':
  require(); assert c.execute('select 1 from submissions where id=? and name=?',(p['id'],name)).fetchone(),'Not your submission'
  if 'note' in p:
   assert len(p['note'])<=20000;c.execute('insert or replace into submission_notes values (?,?,?)',(name,p['id'],p['note']))
  r=c.execute('select note from submission_notes where owner=? and id=?',(name,p['id'])).fetchone();return h.reply({'note':r[0] if r else ''})
 if a=='network':
  require()
  if post:
   target=p['target'];assert target!=name and c.execute('select 1 from users where name=?',(target,)).fetchone(),'Unknown user';
   if p.get('remove'):c.execute('delete from follows where owner=? and target=?',(name,target))
   else:c.execute('insert or ignore into follows values (?,?)',(name,target))
  targets={r[0] for r in c.execute('select target from follows where owner=?',(name,))}; scores={n:set() for n in targets|{name}}
  for r in rows():
   if r['name'] in scores and r['status']=='accepted':scores[r['name']].add(r['problem'])
  return h.reply({'following':sorted(targets),'users':[r[0] for r in c.execute('select name from users order by name')],'rankings':[{'name':n,'solved':len(v)} for n,v in sorted(scores.items(),key=lambda x:-len(x[1]))]})
 if a=='arena':
  if post:
   require(); assert 0<len(p['title'].strip())<=120; assert p['tier'] in ['Beginner','Intermediate','Advanced','Elite']; assert p['kind'] in ['Competition','Learning round']; ids=p['problems'];assert isinstance(ids,list) and 0<len(ids)<=100
   published={i for i,d in c.execute('select id,data from problems') if json.loads(d).get('published')};assert set(ids)<=published
   start=int(p['start']);duration=int(p['duration']);assert 60<=duration<=86400*7
   i=uuid.uuid4().hex; data=dict(id=i,title=p['title'],tier=p['tier'],kind=p['kind'],problems=ids,start=start,duration=duration,announcement=str(p.get('announcement',''))[:4000]);c.execute('insert into arena values (?,?,?)',(i,name,json.dumps(data)));c.execute('insert into contests values (?,?,?,?,?)',(i,data['title'],start,duration,json.dumps(ids)))
  return h.reply([dict(owner=n,**json.loads(d)) for n,d in c.execute('select owner,data from arena order by rowid desc')])
 return h.reply({'error':'Unknown endpoint'},404)
