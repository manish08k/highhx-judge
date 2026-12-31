"""Public statistics and authenticated, durable friendship transitions."""
import datetime, json, time, re, uuid
from urllib.parse import urlencode
import cloud_records
from appwrite_cloud import AppwriteClient

def init(c):
    c.execute('create table if not exists friendships(a text,b text, sender text,state text, primary key(a,b))')

def persist(a,b,sender,state):
    if not cloud_records.enabled(): return
    fid=uuid.uuid4().hex; boundary=uuid.uuid4().hex
    data=json.dumps([a,b,sender,state,time.time_ns(),fid]).encode()
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="social-{fid}.json"\r\nContent-Type: application/json\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
    client=AppwriteClient(); client.request('POST',cloud_records.base(),body,content_type='multipart/form-data; boundary='+boundary)

def restore(c):
    if not cloud_records.enabled(): return
    client=AppwriteClient(); cursor=None; events=[]
    while True:
        qs=[{'method':'limit','values':[100]}]
        if cursor: qs.append({'method':'cursorAfter','values':[cursor]})
        files=client.request('GET',cloud_records.base()+'?'+urlencode([('queries[]',json.dumps(q)) for q in qs]))['files']
        for f in files:
            if f.get('name')=='social-'+f['$id']+'.json': events.append(json.loads(client.request('GET',cloud_records.base()+'/'+f['$id']+'/download',raw=True)))
        if len(files)<100: break
        cursor=files[-1]['$id']
    for a,b,sender,state,_,_ in sorted(events,key=lambda e:(e[4],e[5])):
        for n in (a,b): c.execute('insert or ignore into users values (?,?,?)',(n,'appwrite',''))
        c.execute('insert or replace into friendships values(?,?,?,?)',(a,b,sender,state))

def exists(c,n):
    if not isinstance(n,str) or not re.fullmatch('[a-z0-9_]{3,32}',n) or n=='local_preview': return False
    if c.execute('select 1 from users where name=?',(n,)).fetchone(): return True
    from appwrite_cloud import enabled, CloudError
    if enabled():
        try: account=AppwriteClient().request('GET','/users/'+n)
        except CloudError as e:
            if 'HTTP 404' in str(e): return False
            raise
        return account.get('$id')==n and account.get('status',True)
    return False

def stats(c,n):
    solved=set(); days={}; accepted=total=0
    for problem,created,data in c.execute('select s.problem,s.created,j.data from submissions s join jobs j on s.id=j.id where s.name=?',(n,)):
        status=json.loads(data).get('status')
        if status in (None,'queued','running','error'): continue
        total+=1
        if status=='accepted': accepted+=1; solved.add(problem)
        day=datetime.datetime.fromtimestamp(created,datetime.timezone.utc).date().isoformat(); days[day]=days.get(day,0)+1
    badges=[label for count,label in [(1,'First Solve'),(10,'Ten Solves'),(50,'Fifty Solves'),(100,'Century')] if len(solved)>=count]
    if len(days)>=7: badges.append('Seven Active Days')
    import engagement, v18
    rows=engagement.accepted(c,n)
    today=datetime.datetime.now(datetime.timezone.utc).date()
    dates=sorted({datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date() for _,t in rows})
    longest=run=0; previous=None
    for day in dates:
        run=run+1 if previous and (day-previous).days==1 else 1
        longest=max(longest,run); previous=day
    history=[dict(contest=k,rating=r,created=t) for k,r,t in c.execute('select contest,rating,created from ratings18 where name=? order by created,rowid',(n,))]
    rating=history[-1]['rating'] if history else None
    return dict(streak=engagement.streak(rows,today),longest=longest,history=history,rating=rating,tier=v18.tier(rating) if rating is not None else 'Unrated',name=n,solved=len(solved),submissions=total,accepted=accepted,acceptance=round(100*accepted/total,1) if total else 0,heatmap=days,badges=badges)

def handles(c,names):
    # Public labels only, using one parameterized query for up to 100 owners.
    names=list(dict.fromkeys(n for n in names if re.fullmatch('[a-z0-9_]{3,32}',n) and n!='local_preview'))
    if not names:return {}
    sql='select u.name,coalesce(p.handle,u.name) from users u left join user_profiles p on p.name=u.name where u.name in ('+','.join('?' for _ in names)+')'
    return dict(c.execute(sql,tuple(names)))

def handle(c,h,path,p):
    from platform_api import user
    action=path[0] if path else ''
    if action=='handles' and h.command=='GET':
        from urllib.parse import parse_qs,urlsplit
        names=parse_qs(urlsplit(h.path).query).get('names',[''])[0].split(',')
        if len(names)>100 or any(len(n)>32 for n in names):return h.reply({'error':'Too many or invalid names'},400)
        return h.reply(handles(c,names))
    me=user(c,h)
    if action=='profile' and h.command=='GET' and len(path)==2:
        n=path[1]
        import user_profiles
        user_profiles.init(c)
        alias=c.execute('select name from user_profiles where handle=?',(n,)).fetchone()
        if alias: n=alias[0]
        if not exists(c,n): return h.reply({'error':'User not found'},404)
        import user_profiles
        return h.reply({**stats(c,n),**user_profiles.public(c,n)})
    if not me: return h.reply({'error':'Sign in first'},401)
    if action in ('friends','leaderboard') and h.command=='GET':
        rows=[dict(name=b if a==me else a,state=state,incoming=sender!=me) for a,b,sender,state in c.execute("select * from friendships where (a=? or b=?) and state!='removed'",(me,me))]
        if action=='friends': return h.reply(rows)
        return h.reply(sorted([stats(c,n) for n in [me]+[r['name'] for r in rows if r['state']=='accepted']],key=lambda r:(-r['solved'],r['name'])))
    if action in ('request','accept','remove') and h.command=='POST':
        n=p.get('name')
        if n==me or not exists(c,n): return h.reply({'error':'Invalid user'},400)
        a,b=sorted([me,n]); c.execute('begin immediate')
        row=c.execute('select sender,state from friendships where a=? and b=?',(a,b)).fetchone()
        if action=='request' and (not row or row[1]=='removed'): sender,state=me,'pending'
        elif action=='accept' and row and row[1]=='pending' and row[0]!=me: sender,state=row[0],'accepted'
        elif action=='remove' and row and row[1]!='removed': sender,state=me,'removed'
        else: return h.reply({'error':'Invalid friendship transition'},409)
        persist(a,b,sender,state); c.execute('insert or replace into friendships values(?,?,?,?)',(a,b,sender,state)); return h.reply({'ok':True})
    return h.reply({'error':'Unknown social endpoint'},404)
