import ast,json,secrets,time
import platform_api

def init(c):
 c.executescript('''create table if not exists shared_solutions(id text primary key,owner text); create table if not exists circles(id text primary key,title text,owner text,invite text); create table if not exists circle_members(id text,name text,primary key(id,name)); create table if not exists circle_posts(id text primary key,circle text,name text,body text,created integer);''')
def handle(c,h,path,p):
 a=path[0]; name=platform_api.user(c,h); post=h.command=='POST'
 def require():
  if not name:raise ValueError('Sign in first')
 def published():return {i:json.loads(d) for i,d in c.execute('select id,data from problems') if json.loads(d).get('published')}
 def accepted():
  for i,n,q,l,code,d in c.execute('select s.id,s.name,s.problem,s.language,s.code,j.data from submissions s join jobs j on s.id=j.id'):
   r=json.loads(d)
   if r['status']=='accepted' and q in published():yield i,n,q,l,code,r
 if a=='memory':
  vals=[]
  for i,n,q,l,code,r in accepted():
   if q==p['problem'] and l==p['language']:
    m=[x.get('memory_bytes') for x in r.get('results',[])];
    if m and all(x is not None for x in m):vals.append(max(m))
  return h.reply({'bytes':sorted(vals)})
 if a=='share':
  require();assert any(i==p['id'] and n==name for i,n,*_ in accepted()),'Only your accepted submissions can be shared'
  if p.get('remove'):c.execute('delete from shared_solutions where id=? and owner=?',(p['id'],name))
  else:c.execute('insert or ignore into shared_solutions values (?,?)',(p['id'],name))
  return h.reply({'ok':True})
 if a=='solutions':
  shared=set(c.execute('select id,owner from shared_solutions'));out=[]
  for i,n,q,l,code,r in accepted():
   if q==p['problem'] and (i,n) in shared:out.append(dict(owner=n,language=l,code=code,elapsed_ms=sum(x['elapsed_ms'] for x in r['results'])))
  return h.reply(sorted(out,key=lambda x:x['elapsed_ms'])[:100])
 if a=='complexity':
  if p['language']!='python':return h.reply({'message':'Static analysis currently supports Python only.'})
  tree=ast.parse(p['code']); depth=0; recursive=False
  def visit(n,d=0):
   nonlocal depth,recursive
   if isinstance(n,(ast.For,ast.While,ast.AsyncFor,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp)):d+=len(n.generators) if hasattr(n,'generators') else 1
   depth=max(depth,d)
   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
    recursive |= any(isinstance(x,ast.Call) and ((isinstance(x.func,ast.Name) and x.func.id==n.name) or (isinstance(x.func,ast.Attribute) and x.func.attr==n.name)) for x in ast.walk(n))
   for x in ast.iter_child_nodes(n):visit(x,d)
  visit(tree);return h.reply({'loop_depth':depth,'recursive':recursive,'message':'Structural heuristic only: loop nesting is not a proof of time complexity. Space complexity and library call costs are not inferred.'})
 if a=='circles':
  require()
  if post:
   if p.get('invite'):
    r=c.execute('select id from circles where invite=?',(p['invite'],)).fetchone();assert r,'Invalid invitation';i=r[0]
   else:
    assert 0<len(p['title'].strip())<=120;i=secrets.token_hex(12);c.execute('insert into circles values (?,?,?,?)',(i,p['title'],name,secrets.token_urlsafe(18)))
   c.execute('insert or ignore into circle_members values (?,?)',(i,name))
  return h.reply([dict(id=i,title=t,owner=o,invite=k if o==name else None) for i,t,o,k in c.execute('select c.* from circles c join circle_members m on c.id=m.id where m.name=?',(name,))])
 if a=='circle_posts':
  require();i=p['id'];assert c.execute('select 1 from circle_members where id=? and name=?',(i,name)).fetchone(),'Membership required'
  if 'body' in p:
   assert 0<len(p['body'].strip())<=10000;c.execute('insert into circle_posts values (?,?,?,?,?)',(secrets.token_hex(12),i,name,p['body'],int(time.time())))
  return h.reply([dict(name=n,body=b,created=t) for n,b,t in c.execute('select name,body,created from circle_posts where circle=? order by created desc limit 100',(i,))])
 if a=='public' and h.command=='GET':
  kind=path[1]
  if kind=='problems':return h.reply([{k:r.get(k) for k in ('id','title','difficulty','topics','rating')} for r in published().values()])
  if kind=='contests':return platform_api.handle(c,h,['contests'],{})
  if kind=='leaderboard':return platform_api.handle(c,h,['leaderboard'],{})
  if kind=='submissions':return h.reply([dict(id=i,problem=q,language=l,status=json.loads(d)['status']) for i,q,l,d in c.execute('select s.id,s.problem,s.language,j.data from submissions s join jobs j on s.id=j.id order by s.created desc limit 100') if q in published()])
 return h.reply({'error':'Unknown endpoint'},404)
