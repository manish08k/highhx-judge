"""Server-owned lifetime XP with stable, per-activity deduplication."""
import datetime as dt
import json
import platform_api

REWARDS={'easy':20,'medium':50,'hard':100}
TITLES=('Beginner','Apprentice','Coder','Specialist','Expert','Master','Grandmaster','Elite','Legend','Immortal')
KINDS=('Problems','LLD','Engineering','Contests','Battles','Learn','Consistency')
MILESTONES=((5,'Bronze emblem'),(10,'Silver accent'),(20,'Gold accent'),(30,'Jade emblem'),(50,'Sapphire emblem'),(70,'Amethyst emblem'),(100,'Immortal emblem'),(150,'Mythical emblem'))

def init(c):
    c.execute('create table if not exists xp_events (owner text, kind text, source text, xp integer not null, primary key(owner,kind,source))')

def award(c,owner,kind,source,xp):
    if not owner or owner=='local_preview' or not source or kind not in KINDS or xp<=0: return
    init(c)
    c.execute('insert or ignore into xp_events values (?,?,?,?)',(owner,kind,source,xp))

def problem_reward(c,owner,pid,result):
    if result.get('status')!='accepted' or result.get('total',0)<=0 or result.get('passed')!=result.get('total'): return
    row=c.execute('select data from problems where id=?',(pid,)).fetchone()
    if row: award(c,owner,'Problems',pid,REWARDS.get(str(json.loads(row[0]).get('difficulty')).lower(),20))

def sync(c,owner):
    # Collect completions from server records, never from client XP claims.
    init(c)
    earned={(kind,source) for kind,source in c.execute('select kind,source from xp_events where owner=?',(owner,))}
    def missing(kind,source,xp):
        if (kind,source) not in earned:
            award(c,owner,kind,source,xp)
            earned.add((kind,source))
    first={}
    for pid,t,result in c.execute('select s.problem,s.created,j.data from submissions s join jobs j on j.id=s.id where s.name=? order by s.created,s.id',(owner,)):
        r=json.loads(result)
        if r.get('status')=='accepted' and r.get('total',0)>0 and r.get('passed')==r['total']:
            if pid not in first:
                if ('Problems',pid) not in earned:problem_reward(c,owner,pid,r)
                first[pid]=t
    for key,result in list(c.execute('select challenge,result from lld_submissions where owner=?',(owner,))):
        if json.loads(result).get('accepted') is True: missing('LLD',key,150)
    for key,result in list(c.execute('select project,result from engineering_progress where owner=?',(owner,))):
        r=json.loads(result)
        if r.get('total',0)>0 and r.get('completed')==r['total']: missing('Engineering',key,200)
    for key, in list(c.execute('select contest from ratings18 where name=?',(owner,))):
        missing('Contests',key,100)
    for a,b in list(c.execute("select a,b from battle_match where ranked=1 and state='finished' and winner=? and ((a=? and verdict_a='accepted') or (b=? and verdict_b='accepted'))",(owner,owner,owner))):
        missing('Battles',b if a==owner else a,100)
    for key, in list(c.execute('select l.lesson from learning l join lessons t on t.id=l.lesson where l.owner=?',(owner,))):
        missing('Learn',key,40)
    # Only distinct UTC dates of first accepted problems count toward streak rewards.
    dates=sorted({dt.datetime.fromtimestamp(t,dt.timezone.utc).date() for t in first.values()})
    longest=run=0; prev=None
    for day in dates:
        run=run+1 if prev and (day-prev).days==1 else 1
        longest=max(longest,run); prev=day
    for days,xp in ((7,100),(30,500),(100,2000),(365,10000)):
        if longest>=days: missing('Consistency',str(days),xp)

def level(total):
    n=1
    while True:
        target=round(100*n**1.5)
        if total<target:
            return dict(level=n,xp=total,next_xp=target,title=TITLES[min((n-1)//10,9)] if n<=100 else ('Mythical' if n<=150 else 'Infinity'))
        total-=target; n+=1

def profile(c,owner):
    init(c)
    metrics={k:{'xp':0,'completed':0} for k in KINDS}
    for k,xp,count in c.execute('select kind,sum(xp),count(*) from xp_events where owner=? group by kind',(owner,)):
        if k in metrics: metrics[k]={'xp':xp,'completed':count}
    total=sum(x['xp'] for x in metrics.values())
    p=dict(total_xp=total,metrics=metrics,**level(total))
    p['milestones']=[dict(level=n,reward=label,unlocked=p['level']>=n) for n,label in MILESTONES]
    return p

def identity(c,owner):
    # Expose only public profile data, not email, Google subject or session keys.
    import user_profiles
    p=user_profiles.public(c,owner)
    if p['handle'].startswith('google_') and p['handle']==owner:
        return dict(handle='',display_name='HIGHH member',avatar='')
    return {k:p[k] for k in ('handle','display_name','avatar')}

def handle(c,h,path):
    if h.command!='GET': return h.reply({'error':'Method not allowed'},405)
    owner=platform_api.user(c,h)
    if path==['me']:
        if not owner:return h.reply({'error':'Sign in required'},401)
        sync(c,owner)
        return h.reply({**profile(c,owner),**identity(c,owner)})
    if len(path)==2 and path[0]=='profile':
        import social
        from urllib.parse import unquote
        name=unquote(path[1])
        row=c.execute('select name from user_profiles where handle=?',(name,)).fetchone()
        if row:name=row[0]
        if not social.exists(c,name):return h.reply({'error':'User not found'},404)
        return h.reply({**profile(c,name),**identity(c,name)})
    if path==['leaderboard']:
        rows=list(c.execute('select owner,sum(xp) from xp_events group by owner order by sum(xp) desc,owner limit 100'))
        return h.reply([dict(**identity(c,n),total_xp=x,level=level(x)['level'],title=level(x)['title']) for n,x in rows])
    return h.reply({'error':'Unknown endpoint'},404)
