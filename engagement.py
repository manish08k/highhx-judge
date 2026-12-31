"""Engagement endpoints and recurring contest maintenance."""
import datetime as dt
import json
import time
import platform_api
import contest_storage
import v18


def init(c):
    c.execute('create table if not exists engagement_finalized (contest text primary key)')


def accepted(c, name):
    return [(q, t) for q,t,data in c.execute('select s.problem,s.created,j.data from submissions s join jobs j on j.id=s.id where s.name=?',(name,)) if json.loads(data).get('status')=='accepted']


def streak(rows, today):
    days={dt.datetime.fromtimestamp(t,dt.timezone.utc).date() for _,t in rows}
    current=today if today in days else today-dt.timedelta(days=1)
    count=0
    while current in days:
        count+=1; current-=dt.timedelta(days=1)
    return count


def published(c):
    return [(q,data) for q,data in c.execute('select id,data from problems order by id') if json.loads(data).get('published')]


def maintain(c, now=None):
    now=int(time.time() if now is None else now)
    week=604800; anchor=3*86400 # Sunday 00:00 UTC
    start=((now-anchor)//week+1)*week+anchor
    key='weekly-'+str(start)
    if c.execute('select 1 from contests where id=?',(key,)).fetchone():
        return
    c.execute('begin immediate')
    # Check again under the existing lock; concurrent maintenance must not duplicate.
    if not c.execute('select 1 from contests where id=?',(key,)).fetchone():
        pool=published(c)
        if pool:
            offset=(start//week*4)%len(pool)
            chosen=(pool[offset:]+pool[:offset])[:4]
            contest=(key,'HIGHHX Weekly '+dt.datetime.fromtimestamp(start,dt.timezone.utc).date().isoformat(),start,7200,json.dumps([q for q,_ in chosen]))
            options=(key,1,'Open',0,'',0)
            snapshots=[(key,q,data) for q,data in chosen]
            contest_storage.save('create',[(contest,options,snapshots)])
            c.execute('insert into contests values (?,?,?,?,?)',contest)
            c.execute('insert into contest_options values (?,?,?,?,?,?)',options)
            for row in snapshots:
                c.execute('insert into contest_problem_snapshot values (?,?,?)',row)
    c.commit()


def handle(c,h,path,p):
    if h.command!='GET': return h.reply({'error':'Method not allowed'},405)
    action=path[0] if path else ''
    if action=='feed':
        rows=[]
        for n,q,l,t,data in c.execute('select s.name,s.problem,s.language,s.created,j.data from submissions s join jobs j on j.id=s.id where s.contest is null order by s.created desc limit 1000'):
            if json.loads(data).get('status')=='accepted': rows.append(dict(name=n,problem=q,language=l,created=t))
            if len(rows)==50: break
        return h.reply(rows)
    name=platform_api.user(c,h)
    if not name:return h.reply({'error':'Sign in first'},401)
    now=int(time.time()); today=dt.datetime.fromtimestamp(now,dt.timezone.utc).date()
    rows=accepted(c,name)
    if action=='progress':
        pool=[q for q,_ in published(c)]; offset=(today.year*12+today.month)*10
        goals=[pool[(offset+i)%len(pool)] for i in range(min(10,len(pool)))] if pool else []
        solved={q for q,t in rows if dt.datetime.fromtimestamp(t,dt.timezone.utc).date().replace(day=1)==today.replace(day=1)}
        history=[dict(contest=k,rating=r,created=t) for k,r,t in c.execute('select contest,rating,created from ratings18 where name=? order by created,rowid',(name,))]
        return h.reply(dict(streak=streak(rows,today),challenge=goals,completed=[q for q in goals if q in solved],history=history))
    if action=='notifications':
        friends=[dict(type='friend',message='Friend request from '+sender) for sender, in c.execute("select sender from friendships where (a=? or b=?) and sender<>? and state='pending'",(name,name,name))]
        contests=[dict(type='contest',message=title+' starts '+dt.datetime.fromtimestamp(start,dt.timezone.utc).isoformat()) for title,start in c.execute('select c.title,c.start from contests c join registrations r on r.contest=c.id where r.name=? and r.virtual=0 and c.start between ? and ?',(name,now,now+86400))]
        return h.reply(friends+contests)
    return h.reply({'error':'Unknown endpoint'},404)
