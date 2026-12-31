import json, random, statistics
import platform_api, v20

def submissions(c, owner, problem='', language='', status=''):
    rows=[]
    sql='SELECT s.id,s.problem,s.language,s.code,s.created,s.contest,j.data FROM submissions s JOIN jobs j ON s.id=j.id WHERE s.name=?'
    args=[owner]
    if problem: sql+=' AND s.problem=?'; args.append(problem)
    if language: sql+=' AND s.language=?'; args.append(language)
    for i,q,l,code,t,contest,d in c.execute(sql+' ORDER BY s.created DESC,s.id',tuple(args)):
        r=json.loads(d)
        if status and r['status']!=status: continue
        rows.append(dict(id=i,problem=q,language=l,code=code,created=t,contest=contest,**r))
    return rows

def distribution(rows):
    elapsed=[]; memory=[]
    for r in rows:
        if r['status']!='accepted': continue
        cases=r.get('results',[])
        if cases and all(isinstance(x.get('elapsed_ms'),(int,float)) for x in cases): elapsed.append(sum(x['elapsed_ms'] for x in cases))
        if cases and all(isinstance(x.get('memory_bytes'),(int,float)) for x in cases): memory.append(max(x['memory_bytes'] for x in cases))
    def summary(values):
        return dict(count=len(values),min=min(values),median=statistics.median(values),max=max(values)) if values else dict(count=0,min=None,median=None,max=None)
    return dict(elapsed_ms=summary(elapsed),memory_bytes=summary(memory))

def random_problem(c,owner,**filters):
    rows=v20.catalog(c,owner,**filters)
    return random.choice(rows) if rows else None

def handle(c,h,path,p):
    from urllib.parse import parse_qs,urlsplit
    owner=platform_api.user(c,h)
    if not owner:return h.reply({'error':'Sign in required'},401)
    args={k:v[0] for k,v in parse_qs(urlsplit(h.path).query).items()}
    if h.command!='GET':return h.reply({'error':'Method not allowed'},405)
    if path==['random']:return h.reply(random_problem(c,owner,**{k:v for k,v in args.items() if k in ('query','difficulty','topic','status','company')}))
    if path in (['submissions'],['distribution']):
        rows=submissions(c,owner,**{k:v for k,v in args.items() if k in ('problem','language','status')})
        return h.reply(rows if path==['submissions'] else distribution(rows))
    return h.reply({'error':'Unknown endpoint'},404)
