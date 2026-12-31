"""Server-authoritative two-player battles, backed by SQLite."""
import time, secrets, json, math
from platform_api import user
from judge import compare, wrap
import remote_runner

DURATION=900
GRACE=90

def init(c):
    c.executescript('''CREATE TABLE IF NOT EXISTS battle_rating(name TEXT PRIMARY KEY,rating INTEGER NOT NULL DEFAULT 1200);
    CREATE TABLE IF NOT EXISTS battle_queue(name TEXT PRIMARY KEY,ranked INTEGER,joined REAL,seen REAL);
    CREATE TABLE IF NOT EXISTS battle_match(id TEXT PRIMARY KEY,a TEXT,b TEXT,ranked INTEGER,invite TEXT UNIQUE,problem TEXT,start REAL,deadline REAL,seen_a REAL,seen_b REAL,winner TEXT,state TEXT,attempt_a INTEGER DEFAULT 0,attempt_b INTEGER DEFAULT 0,verdict_a TEXT,verdict_b TEXT);
    ''')

def rating(c,n):
    c.execute('INSERT OR IGNORE INTO battle_rating(name) VALUES(?)',(n,))
    return c.execute('SELECT rating FROM battle_rating WHERE name=?',(n,)).fetchone()[0]

def finish(c,m,winner):
    if not c.execute("UPDATE battle_match SET state='finished',winner=? WHERE id=? AND state='active'",(winner,m['id'])).rowcount:return
    if m['ranked']:
        a,b=rating(c,m['a']),rating(c,m['b']); expected=1/(1+10**((b-a)/400)); score=.5 if winner is None else int(winner==m['a']); delta=round(32*(score-expected))
        c.execute('UPDATE battle_rating SET rating=rating+? WHERE name=?',(delta,m['a']));c.execute('UPDATE battle_rating SET rating=rating-? WHERE name=?',(delta,m['b']))

def rows(c,sql,args=()):
    cur=c.execute(sql,args);return [dict(zip([d[0] for d in cur.description],r)) for r in cur]

def active(c,n):
    r=rows(c,"SELECT * FROM battle_match WHERE state IN ('waiting','active') AND (a=? OR b=?)",(n,n));return r[0] if r else None

def sweep(c,now):
    c.execute('DELETE FROM battle_queue WHERE seen<?',(now-30,))
    c.execute("UPDATE battle_match SET state='cancelled' WHERE state='waiting' AND seen_a<?",(now-300,))
    for m in rows(c,"SELECT * FROM battle_match WHERE state='active' AND (deadline<=? OR seen_a<? OR seen_b<?)",(now,now-GRACE,now-GRACE)):
        a=now-m['seen_a']>GRACE;b=now-m['seen_b']>GRACE
        if now>=m['deadline'] or (a and b):finish(c,m,None)
        elif a or b:finish(c,m,m['b'] if a else m['a'])

def create(c,a,b,ranked,now):
    # Dedicated original problem, frozen with hidden tests for both players.
    problem={'title':'Battle: Maximum segment sum','description':'Read a line of space-separated integers. Print the maximum sum of a nonempty contiguous segment. At least one integer is supplied.','sample':'-2 3 -1 4 -5','expected':'6','tests':[('-2 3 -1 4 -5','6'),('-9 -2 -7','-2'),('1 2 3','6'),('0','0'),('5 -100 6 7','13'),(' '.join(['1']*1000),'1000')]}
    # Randomize hidden cases, retaining identical snapshot for both players.
    for _ in range(12):
        nums=[secrets.randbelow(201)-100 for _ in range(30)];best=cur=nums[0]
        for x in nums[1:]:cur=max(x,cur+x);best=max(best,cur)
        problem['tests'].append((' '.join(map(str,nums)),str(best)))
    mid=secrets.token_hex(12); start=now+5 if b else None
    c.execute('INSERT INTO battle_match(id,a,b,ranked,invite,problem,start,deadline,seen_a,seen_b,state) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(mid,a,b,ranked,secrets.token_hex(5),json.dumps(problem),start,start+DURATION if b else None,now,now,'active' if b else 'waiting'))
    return mid

def view(m,n,now):
    if not m:return None
    side='a' if m['a']==n else 'b';other='b' if side=='a' else 'a';p=json.loads(m['problem']);p.pop('tests')
    return dict(id=m['id'],state=m['state'],ranked=bool(m['ranked']),invite=m['invite'] if m['state']=='waiting' else None,opponent=m[other],start=m['start'],deadline=m['deadline'],winner=m['winner'],problem=p if m['start'] and now>=m['start'] else None,attempts=m['attempt_'+side],verdict=m['verdict_'+side],opponent_attempts=m['attempt_'+other],opponent_verdict=m['verdict_'+other],opponent_connected=now-m['seen_'+other]<=GRACE)

def handle(c,h,path,p):
    n=user(c,h)
    if not n:return h.reply({'error':'Sign in required'},401)
    action=path[0] if path else '';now=time.time();c.execute('BEGIN IMMEDIATE');sweep(c,now)
    m=active(c,n)
    if action=='status' and h.command=='GET':
        if m:
            side='a' if m['a']==n else 'b';c.execute('UPDATE battle_match SET seen_'+side+'=? WHERE id=?',(now,m['id']))
        c.execute('UPDATE battle_queue SET seen=? WHERE name=?',(now,n))
        return h.reply(dict(server_time=now,match=view(m,n,now),queued=bool(c.execute('SELECT 1 FROM battle_queue WHERE name=?',(n,)).fetchone()),rating=rating(c,n),history=[view(x,n,now) for x in rows(c,"SELECT * FROM battle_match WHERE state='finished' AND (a=? OR b=?) ORDER BY deadline DESC LIMIT 30",(n,n))],rankings=rows(c,'SELECT name,rating FROM battle_rating ORDER BY rating DESC,name LIMIT 100')))
    if h.command!='POST':return h.reply({'error':'Unknown route'},404)
    if action in ('queue','private','join'):
        if m:return h.reply({'error':'Already in a battle'},409)
        ranked=int(bool(p.get('ranked')));r=rating(c,n)
        if action=='queue':
            # SQL narrows ranked candidates by the maximum possible rating window;
            # stream the ordered cursor to retain the existing waiting-time rule.
            query='SELECT q.name,q.joined,COALESCE(r.rating,1200) FROM battle_queue q LEFT JOIN battle_rating r ON q.name=r.name WHERE q.name<>? AND q.ranked=?'
            args=(n,ranked)
            if ranked:query+=' AND COALESCE(r.rating,1200) BETWEEN ? AND ?';args+=(r-600,r+600)
            opponent=next((name for name,joined,score in c.execute(query+' ORDER BY q.joined',args) if not ranked or abs(score-r)<=min(600,150+int(now-joined)*5)),None)
            if opponent:
                create(c,opponent,n,ranked,now);c.execute('DELETE FROM battle_queue WHERE name IN (?,?)',(n,opponent))
            else:c.execute('INSERT INTO battle_queue VALUES(?,?,?,?) ON CONFLICT(name) DO UPDATE SET ranked=excluded.ranked,seen=excluded.seen',(n,ranked,now,now))
        elif action=='private':
            create(c,n,None,0,now);c.execute('DELETE FROM battle_queue WHERE name=?',(n,))
        else:
            found=rows(c,"SELECT * FROM battle_match WHERE invite=? AND state='waiting' AND a<>?",(str(p.get('invite','')).strip(),n))
            if not found:return h.reply({'error':'Room unavailable'},404)
            c.execute("UPDATE battle_match SET b=?,start=?,deadline=?,seen_a=?,seen_b=?,state='active' WHERE id=?",(n,now+5,now+5+DURATION,now,now,found[0]['id']));c.execute('DELETE FROM battle_queue WHERE name=?',(n,))
        return h.reply({'ok':True})
    if action=='leave':
        c.execute('DELETE FROM battle_queue WHERE name=?',(n,))
        if m and m['state']=='waiting':c.execute("UPDATE battle_match SET state='cancelled' WHERE id=?",(m['id'],))
        elif m:finish(c,m,m['b'] if m['a']==n else m['a'])
        return h.reply({'ok':True})
    if action=='submit':
        if not m or m['state']!='active' or m['id']!=p.get('id') or not m['start']<=now<m['deadline']:return h.reply({'error':'Battle not active'},409)
        lang=p.get('language');code=p.get('code');side='a' if m['a']==n else 'b'
        if lang not in ('python','javascript','cpp','c','java','go','rust') or not isinstance(code,str) or not 0<len(code)<=40000:return h.reply({'error':'Invalid submission'},400)
        if m['verdict_'+side]=='judging':return h.reply({'error':'Submission pending'},409)
        c.execute('UPDATE battle_match SET attempt_'+side+'=attempt_'+side+'+1,verdict_'+side+"='judging' WHERE id=?",(m['id'],));c.commit()
        verdict='accepted'
        try:
            for inp,out in json.loads(m['problem'])['tests']:
                status,actual,_=remote_runner.execute(lang,code,inp+'\n')
                if status!='finished':verdict=status;break
                if not compare(actual,out,None):verdict='wrong_answer';break
        except Exception:verdict='error'
        c.execute('BEGIN IMMEDIATE');now=time.time();sweep(c,now)
        c.execute('UPDATE battle_match SET verdict_'+side+'=? WHERE id=?',(verdict,m['id']))
        if verdict=='accepted' and now<m['deadline']:
            finish(c,m,n)
            if m['ranked'] and c.execute("select 1 from battle_match where id=? and state='finished' and winner=?",(m['id'],n)).fetchone():
                import progression
                progression.award(c,n,'Battles',m['b'] if n==m['a'] else m['a'],100)
        return h.reply({'verdict':verdict})
    return h.reply({'error':'Unknown route'},404)
