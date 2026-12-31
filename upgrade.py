import json,time,uuid,platform_api,community_hub
CATEGORIES=['Algorithms','Interview Experiences','Career','System Design','Projects','AI','Competitive Programming','General Discussions']
def init(c):
 c.executescript('''create table if not exists community(id text primary key,owner text,title text,body text,category text,created integer);create table if not exists comments(id text primary key,post text,parent text,owner text,body text,created integer);create table if not exists reactions(post text,owner text,value integer,primary key(post,owner));create table if not exists saved_posts(post text,owner text,primary key(post,owner));create table if not exists reports(post text,owner text,reason text,primary key(post,owner));''')
 community_hub.init(c)
def handle(c,h,path,p):
 owner=platform_api.user(c,h); a=path[0]; now=int(time.time()); write=h.command=='POST'
 if not owner and (write or a not in ('community','comments')): return h.reply({'error':'Sign in first'},401)
 if a=='community':
  if write:
   if p.get('category') not in CATEGORIES or not isinstance(p.get('title'),str) or not isinstance(p.get('body'),str) or not 0<len(p['title'].strip())<=200 or not 0<len(p['body'].strip())<=20000: return h.reply({'error':'Invalid title, category or discussion body'},400)
   c.execute('begin immediate')
   try: community_hub.quota(c,'community',owner,12)
   except community_hub.Invalid as exc: return h.reply({'error':str(exc)},exc.status)
   c.execute('insert into community values (?,?,?,?,?,?)',(uuid.uuid4().hex,owner,p['title'].strip(),p['body'].strip(),p['category'],now))
   c.commit()
  return h.reply([dict(id=r[0],owner=r[1],title=r[2],body=r[3],category=r[4],created=r[5],score=r[6],comments=r[7],vote=r[8],saved=bool(r[9])) for r in c.execute('select p.*,coalesce((select sum(value) from reactions where post=p.id),0),(select count(*) from comments where post=p.id and not exists(select 1 from community_comment_hidden h where h.comment=comments.id)),coalesce((select value from reactions where post=p.id and owner=?),0),exists(select 1 from saved_posts where post=p.id and owner=?) from community p where not exists(select 1 from community_hidden h where h.post=p.id) order by created desc,p.id desc limit 100',(owner,owner))])
 if a in ('comments','vote','save','report'):
  post=p.get('post') if write else path[1];
  try: community_hub.active(c,post)
  except community_hub.Invalid as exc: return h.reply({'error':str(exc)},exc.status)
  if a=='comments':
   if write:
    parent=p.get('parent'); assert not parent or c.execute('select 1 from comments where id=? and post=? and not exists(select 1 from community_comment_hidden h where h.comment=comments.id)',(parent,post)).fetchone();assert 0<len(p['body'].strip())<=10000
    c.execute('begin immediate')
    try: community_hub.active(c,post); community_hub.quota(c,'comments',owner,60)
    except community_hub.Invalid as exc: return h.reply({'error':str(exc)},exc.status)
    c.execute('insert into comments values (?,?,?,?,?,?)',(uuid.uuid4().hex,post,parent,owner,p['body'].strip(),now))
    c.commit()
   return h.reply([dict(id=r[0],parent=r[1],owner=r[2],body=r[3]) for r in c.execute('select id,parent,owner,body from comments where post=? and not exists(select 1 from community_comment_hidden h where h.comment=comments.id) order by created',(post,))])
  assert write
  if a=='vote':
   assert p['value'] in (-1,0,1);c.execute('insert or replace into reactions values (?,?,?)',(post,owner,p['value']))
   c.commit()
   return h.reply({'ok':True,'vote':p['value'],'score':c.execute('select coalesce(sum(value),0) from reactions where post=?',(post,)).fetchone()[0]})
  if a=='save':
   if p.get('saved',True):c.execute('insert or ignore into saved_posts values (?,?)',(post,owner))
   else:c.execute('delete from saved_posts where post=? and owner=?',(post,owner))
   c.commit()
   return h.reply({'ok':True,'saved':bool(p.get('saved',True))})
  if a=='report':
   assert 0<len(p['reason'])<=1000;c.execute('insert or replace into reports values (?,?,?)',(post,owner,p['reason']))
  return h.reply({'ok':True})
 if a=='unregister' and write:
  c.execute('delete from registrations where contest=? and name=? and start>?',(p['id'],owner,now));return h.reply({'ok':True})
 return h.reply({'error':'Unknown endpoint'},404)
