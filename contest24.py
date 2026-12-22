import time, json
import arena, v18, contest23
DIVISIONS={'Open':(0,100000),'Div. 1':(1900,100000),'Div. 2':(0,1899),'Div. 3':(0,1599),'Div. 4':(0,1399)}
def rating(c,name):
 r=c.execute('select rating from ratings18 where name=? order by created desc,rowid desc limit 1',(name,)).fetchone();return r[0] if r else 1200
def eligible(c,name,division):
 lo,hi=DIVISIONS[division or 'Open'];return lo<=rating(c,name)<=hi
def board(c,id,admin=False):
 contest23.init(c)
 r=c.execute('select c.start,c.duration,coalesce(o.freeze,0) from contests c left join contest_options o on c.id=o.id where c.id=?',(id,)).fetchone()
 if not r:raise ValueError('Contest not found')
 start,duration,freeze=r; now=time.time(); cutoff=start+duration-freeze if freeze and start+duration-freeze<=now<start+duration and not admin else None
 return {'frozen':cutoff is not None,'standings':arena.standings(c,id,cutoff)}
