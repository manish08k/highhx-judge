"""Authenticated collaboration rooms with revision-checked single-driver editing."""
import json, secrets, time
from platform_api import user
import remote_runner

LANGS={'python','javascript','cpp','c','java','go','rust'}
def init(c):
    c.executescript('''CREATE TABLE IF NOT EXISTS collab_room(id TEXT PRIMARY KEY, owner TEXT, mode TEXT, driver TEXT, code TEXT, language TEXT, rev INTEGER, output TEXT, created REAL);
    CREATE TABLE IF NOT EXISTS collab_member(room TEXT, name TEXT, role TEXT, seen REAL, cursor TEXT, PRIMARY KEY(room,name));
    CREATE TABLE IF NOT EXISTS collab_invite(token TEXT PRIMARY KEY, room TEXT, role TEXT);
    CREATE TABLE IF NOT EXISTS collab_snapshot(room TEXT, rev INTEGER, code TEXT, language TEXT, author TEXT, created REAL, PRIMARY KEY(room,rev));
    CREATE TABLE IF NOT EXISTS collab_event(id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT, author TEXT, kind TEXT, data TEXT, created REAL);''')
def rows(c,q,a=()):
    cur=c.execute(q,a);return [dict(zip([x[0] for x in cur.description],r)) for r in cur]
def one(c,q,a=()):
    r=rows(c,q,a);return r[0] if r else None
def handle(c,h,path,p):
    n=user(c,h)
    if not n:return h.reply({'error':'Sign in required'},401)
    a=path[0] if path else ''; now=time.time(); post=h.command=='POST'
    def err(s,status=400):return h.reply({'error':s},status)
    if a=='list' and not post:return h.reply({'rooms':rows(c,'SELECT r.id,r.mode,r.owner,m.role FROM collab_room r JOIN collab_member m ON r.id=m.room WHERE m.name=? ORDER BY r.created DESC',(n,))})
    c.execute('BEGIN IMMEDIATE')
    if a=='create' and post:
        mode=p.get('mode','pair')
        if mode not in ('pair','interview'):return err('Invalid mode')
        rid=secrets.token_hex(16); role='interviewer' if mode=='interview' else 'driver'
        c.execute('INSERT INTO collab_room VALUES(?,?,?,?,?,?,?,?,?)',(rid,n,mode,None if mode=='interview' else n,'','python',0,'',now));c.execute('INSERT INTO collab_member VALUES(?,?,?,?,?)',(rid,n,role,now,'{}'))
        return h.reply({'id':rid})
    if a=='join' and post:
        invite=one(c,'SELECT * FROM collab_invite WHERE token=?',(str(p.get('token','')),))
        if not invite:return err('Invalid invitation',404)
        rid=invite['room'];c.execute('INSERT OR IGNORE INTO collab_member VALUES(?,?,?,?,?)',(rid,n,invite['role'],now,'{}'))
        if invite['role']=='candidate':c.execute('UPDATE collab_room SET driver=? WHERE id=? AND driver IS NULL',(n,rid))
        return h.reply({'id':rid})
    rid=path[1] if len(path)>1 else '';r=one(c,'SELECT * FROM collab_room WHERE id=?',(rid,));m=one(c,'SELECT * FROM collab_member WHERE room=? AND name=?',(rid,n))
    if not r or not m:return err('Room unavailable',404)
    owner=r['owner']==n; edit=r['driver']==n and m['role']!='spectator'
    if a=='state' and post:
        cursor=p.get('cursor',{});cursor={k:max(1,min(100000,int(cursor.get(k,1)))) for k in ('lineNumber','column')} if isinstance(cursor,dict) else {}
        c.execute('UPDATE collab_member SET seen=?,cursor=? WHERE room=? AND name=?',(now,json.dumps(cursor),rid,n))
        return h.reply({'room':r,'me':n,'editable':edit,'members':rows(c,'SELECT name,role,seen,cursor FROM collab_member WHERE room=?',(rid,)),'time':now,'snapshots':rows(c,'SELECT rev,author,created FROM collab_snapshot WHERE room=? ORDER BY rev DESC LIMIT 100',(rid,)),'events':rows(c,'SELECT * FROM collab_event WHERE room=? ORDER BY id DESC LIMIT 30',(rid,))})
    if not post:return err('Unknown route',404)
    if a=='invite' and owner:
        role=p.get('role'); allowed={'spectator','candidate'} if r['mode']=='interview' else {'spectator','navigator'}
        if role not in allowed:return err('Invalid role')
        token=secrets.token_urlsafe(24);c.execute('INSERT INTO collab_invite VALUES(?,?,?)',(token,rid,role));return h.reply({'token':token})
    if a=='driver' and owner:
        target=one(c,'SELECT * FROM collab_member WHERE room=? AND name=?',(rid,p.get('name')))
        if not target or target['role']=='spectator':return err('Invalid driver')
        c.execute('UPDATE collab_room SET driver=? WHERE id=?',(target['name'],rid));return h.reply({'ok':True})
    if a in ('save','restore') and edit:
        if p.get('rev')!=r['rev']:return err('Revision conflict',409)
        if a=='restore':
            s=one(c,'SELECT * FROM collab_snapshot WHERE room=? AND rev=?',(rid,p.get('snapshot')))
            if not s:return err('Snapshot unavailable',404)
            code,lang=s['code'],s['language']
        else:code,lang=p.get('code'),p.get('language')
        if not isinstance(code,str) or len(code)>100000 or lang not in LANGS:return err('Invalid source')
        rev=r['rev']+1
        if not c.execute('UPDATE collab_room SET code=?,language=?,rev=? WHERE id=? AND rev=?',(code,lang,rev,rid,r['rev'])).rowcount:return err('Revision conflict',409)
        c.execute('INSERT INTO collab_snapshot VALUES(?,?,?,?,?,?)',(rid,rev,code,lang,n,now));return h.reply({'rev':rev})
    if a=='run' and edit:
        stdin=p.get('stdin','');expected=p.get('expected','')
        if not isinstance(stdin,str) or not isinstance(expected,str) or max(len(stdin),len(expected))>20000:return err('Invalid test')
        c.commit()
        try:status,out,_=remote_runner.execute(r['language'],r['code'],stdin)
        except Exception:status,out='error','Runner unavailable'
        result=json.dumps({'revision':r['rev'],'status':status,'output':str(out)[:30000],'passed':status=='finished' and str(out).strip()==expected.strip() if expected else None});c.execute('UPDATE collab_room SET output=? WHERE id=?',(result,rid));c.execute('INSERT INTO collab_event(room,author,kind,data,created) VALUES(?,?,?,?,?)',(rid,n,'run',result,now));return h.reply({'ok':True})
    return err('Forbidden or unknown action',403)
