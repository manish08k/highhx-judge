from production import is_admin
import ast, hashlib, json, re, difflib, itertools, os, time
import platform_api

def init(c):
 c.executescript('''create table if not exists reviews(contest text, first text, second text, decision text, reason text, updated integer, primary key(contest,first,second)); create table if not exists appeals(id integer primary key, contest text, owner text, body text, status text default 'pending'); create table if not exists exclusions(contest text, owner text, reason text, primary key(contest,owner));''')

def signatures(code,language):
 tokens=re.findall(r'\w+|[^\s\w]',code); names={}
 import keyword
 normalized=[names.setdefault(t,str(len(names))) if t.isidentifier() and not keyword.iskeyword(t) else t for t in tokens]
 tree=None
 if language=='python':
  try: tree=[type(n).__name__ for n in ast.walk(ast.parse(code))]
  except SyntaxError: pass
 return tokens,normalized,tree

def evidence(c,contest):
 rows=c.execute('select id,name,problem,language,code from submissions where contest=? order by created desc limit 200',(contest,)).fetchall(); out=[]
 reviews={(a,b):(decision,reason) for a,b,decision,reason in c.execute('select first,second,decision,reason from reviews where contest=?',(contest,))}
 # Memoize signatures within this bounded review request; preserve pair order.
 cache={}
 def signature(row):
  if row[0] not in cache:cache[row[0]]=signatures(row[4],row[3])
  return cache[row[0]]
 for a,b in itertools.combinations(rows,2):
  if a[1]==b[1] or a[2:4]!=b[2:4]:continue
  x,y=signature(a),signature(b); exact=a[4]==b[4]
  if not exact and (min(len(x[0]),len(y[0]))<25 or max(len(x[0]),len(y[0]))>3000):continue
  scores=[round(difflib.SequenceMatcher(None,u,v).ratio(),3) if u and v else None for u,v in zip(x,y)]
  if exact or max(scores[0:2])>=.8:
   first,second=sorted((a[0],b[0])); review=reviews.get((first,second))
   out.append(dict(first=first,second=second,users=[a[1],b[1]],problem=a[2],exact=exact,token=scores[0],renamed=scores[1],structure=scores[2],review=review))
 return out

def clusters(c,contest):
 edges=evidence(c,contest); groups=[]
 for e in edges:
  members=set(e['users']); overlapping=[g for g in groups if g & members]
  for g in overlapping: members.update(g); groups.remove(g)
  groups.append(members)
 return [{'users':sorted(g),'pairs':[e for e in edges if set(e['users']) <= g]} for g in groups]

def handle(c,h,path,p):
 action=path[0]; contest=path[1]; owner=platform_api.user(c,h); admin=is_admin(h)
 if not c.execute('select 1 from contests where id=?',(contest,)).fetchone():return h.reply({'error':'Contest not found'},404)
 if action=='appeal' and h.command=='POST':
  if not owner:return h.reply({'error':'Sign in required'},401)
  if not c.execute('select 1 from exclusions where contest=? and owner=?',(contest,owner)).fetchone():return h.reply({'error':'No disqualification to appeal'},400)
  body=p['body'].strip(); assert 0<len(body)<=4000
  c.execute('insert into appeals(contest,owner,body) values (?,?,?)',(contest,owner,body));return h.reply({'ok':True})
 if action=='my-appeals' and h.command=='GET':
  if not owner:return h.reply({'error':'Sign in required'},401)
  exclusion=c.execute('select reason from exclusions where contest=? and owner=?',(contest,owner)).fetchone()
  return h.reply({'disqualification':exclusion[0] if exclusion else None,'appeals':[dict(id=i,body=b,status=s) for i,b,s in c.execute('select id,body,status from appeals where contest=? and owner=?',(contest,owner))]})
 if not admin:return h.reply({'error':'Admin required'},403)
 if action=='clusters' and h.command=='GET':return h.reply(clusters(c,contest))
 if action=='evidence' and h.command=='GET':return h.reply(evidence(c,contest))
 if action=='review' and h.command=='POST':
  first,second=sorted((p['first'],p['second'])); assert any(e['first']==first and e['second']==second for e in evidence(c,contest)); assert p['decision'] in ('dismissed','confirmed','pending'); reason=p['reason'].strip();assert 0<len(reason)<=4000
  c.execute('insert or replace into reviews values (?,?,?,?,?,?)',(contest,first,second,p['decision'],reason,int(time.time())));return h.reply({'ok':True})
 if action=='exclude' and h.command=='POST':
  assert c.execute('select 1 from registrations where contest=? and name=?',(contest,p['owner'])).fetchone();reason=p['reason'].strip();assert reason
  if p.get('restore'):c.execute('delete from exclusions where contest=? and owner=?',(contest,p['owner']))
  else:c.execute('insert or replace into exclusions values (?,?,?)',(contest,p['owner'],reason))
  return h.reply({'ok':True})
 if action=='appeals' and h.command=='GET':return h.reply([dict(id=r[0],owner=r[1],body=r[2],status=r[3]) for r in c.execute('select id,owner,body,status from appeals where contest=?',(contest,))])
 if action=='resolve' and h.command=='POST':
  assert p['status'] in ('accepted','rejected');r=c.execute('select owner from appeals where id=? and contest=? and status=\'pending\'',(p['id'],contest)).fetchone();assert r
  c.execute('update appeals set status=? where id=?',(p['status'],p['id']))
  if p['status']=='accepted':c.execute('delete from exclusions where contest=? and owner=?',(contest,r[0]))
  return h.reply({'ok':True})
 return h.reply({'error':'Unknown endpoint'},404)
