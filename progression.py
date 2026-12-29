"""Server-derived, idempotent lifetime XP. Never accepts client reward claims."""
import json, math
import platform_api

REWARDS={'Easy':20,'Medium':50,'Hard':100}
TITLES=('Beginner','Apprentice','Coder','Specialist','Expert','Master','Grandmaster','Elite','Legend','Immortal')

def init(c):
    c.execute('create table if not exists xp_events (owner text, kind text, source text, xp integer not null, primary key(owner,kind,source))')

def award(c,owner,kind,source,xp):
    c.execute('insert or ignore into xp_events values (?,?,?,?)',(owner,kind,source,xp))

def sync(c,owner):
    for pid,data,result in c.execute('select s.problem,p.data,j.data from submissions s join jobs j on j.id=s.id join problems p on p.id=s.problem where s.name=?',(owner,)):
        r=json.loads(result)
        if r.get('status')=='accepted' and r.get('total',0)>0 and r.get('passed')==r.get('total'):
            award(c,owner,'Problems',pid,REWARDS.get(json.loads(data).get('difficulty'),20))
    for key,result in c.execute('select challenge,result from lld_submissions where owner=?',(owner,)):
        if json.loads(result).get('accepted') is True: award(c,owner,'LLD',key,150)
    for key,result in c.execute('select project,result from engineering_progress where owner=?',(owner,)):
        r=json.loads(result)
        if r.get('total',0)>0 and r.get('completed')==r['total']: award(c,owner,'Engineering',key,200)
    for key, in c.execute('select contest from ratings18 where name=?',(owner,)):
        award(c,owner,'Contests',key,100)
    # One reward per distinct opponent, preventing repeated pair farming.
    for a,b in c.execute("select a,b from battle_match where ranked=1 and state='finished' and winner=? and ((a=? and verdict_a='accepted') or (b=? and verdict_b='accepted'))",(owner,owner,owner)):
        award(c,owner,'Battles',b if a==owner else a,100)

def level(total):
    n=1
    while True:
        target=round(100*n**1.5)
        if total<target: return dict(level=n,xp=total,next_xp=target,title=TITLES[min((n-1)//10,9)] if n<=100 else ('Mythical' if n<=150 else 'Infinity'))
        total-=target; n+=1

def profile(c,owner):
    metrics={k:{'xp':0,'completed':0} for k in ('Problems','LLD','Engineering','Contests','Battles')}
    for k,xp,count in c.execute('select kind,sum(xp),count(*) from xp_events where owner=? group by kind',(owner,)):
        metrics[k]={'xp':xp,'completed':count}
    total=sum(x['xp'] for x in metrics.values())
    return dict(total_xp=total,metrics=metrics,**level(total))

def handle(c,h,path):
    if h.command!='GET': return h.reply({'error':'Method not allowed'},405)
    owner=platform_api.user(c,h)
    if not owner:return h.reply({'error':'Sign in required'},401)
    if path==['me']:
        sync(c,owner);return h.reply(profile(c,owner))
    if path==['leaderboard']:
        return h.reply([dict(name=n,total_xp=x,level=level(x)['level']) for n,x in c.execute('select owner,sum(xp) from xp_events group by owner order by sum(xp) desc,owner limit 100')])
    return h.reply({'error':'Unknown endpoint'},404)
