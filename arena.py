from production import is_admin
import json, re, difflib, os, platform_api

def fingerprint(code):
    tokens=re.findall(r'\w+|[^\s\w]',code)
    names={}; keywords=set('if else elif for while return def class int void public static new in import from break continue print true false None const let var'.split())
    return [names.setdefault(t,'id'+str(len(names))) if t.isidentifier() and t not in keywords else t for t in tokens]

def standings(c, contest, cutoff=None):
    import integrity; integrity.init(c)
    rows=c.execute('select s.name,s.problem,s.created,j.data,r.start from submissions s join jobs j on j.id=s.id join registrations r on r.contest=s.contest and r.name=s.name where s.contest=? and r.virtual=0 and not exists(select 1 from exclusions e where e.contest=s.contest and e.owner=s.name) order by s.created,s.id',(contest,))
    scores={n:[0,0] for n, in c.execute("select name from registrations r where contest=? and virtual=0 and not exists(select 1 from exclusions e where e.contest=r.contest and e.owner=r.name)",(contest,))}; solved=set(); wrong={}
    for name,problem,created,data,start in rows:
        if cutoff is not None and created>=cutoff:continue
        status=json.loads(data)['status']; key=(name,problem)
        if key in solved or status in ('queued','running','finished','error'):continue
        score=scores.setdefault(name,[0,0])
        if status=='accepted':
            solved.add(key);score[0]+=1;score[1]+=max(0,(created-start)//60)+20*wrong.get(key,0)
        elif status in ('wrong_answer','runtime_error','time_limit_exceeded'):wrong[key]=wrong.get(key,0)+1
    return [dict(name=n,solved=s[0],penalty=s[1]) for n,s in sorted(scores.items(),key=lambda x:(-x[1][0],x[1][1],x[0]))]

def handle(c,h,path,p):
    if path[0]=='standings' and h.command=='GET':return h.reply(__import__('contest24').board(c,path[1],is_admin(h))['standings'])
    if path[0]=='integrity' and h.command=='GET':
        if not is_admin(h):return h.reply({'error':'Admin required'},403)
        rows=c.execute('select id,name,problem,language,code from submissions where contest=? order by created desc limit 200',(path[1],)).fetchall(); pairs=[]; signatures={}
        for i,a in enumerate(rows):
            for b in rows[i+1:]:
                if a[1]==b[1] or a[2:4]!=b[2:4]:continue
                if a[0] not in signatures:signatures[a[0]]=fingerprint(a[4])
                if b[0] not in signatures:signatures[b[0]]=fingerprint(b[4])
                x,y=signatures[a[0]],signatures[b[0]];
                if min(len(x),len(y))<25 or max(len(x),len(y))>3000:continue
                score=difflib.SequenceMatcher(None,x,y,autojunk=True).ratio()
                if score>=.8:pairs.append(dict(first=a[0],second=b[0],users=[a[1],b[1]],problem=a[2],similarity=round(score,3)))
        return h.reply(sorted(pairs,key=lambda x:-x['similarity'])[:100])
    return h.reply({'error':'Unknown endpoint'},404)
