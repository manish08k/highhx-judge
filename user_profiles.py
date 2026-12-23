"""Private identity metadata; public handles never replace ownership keys."""
import json, re, uuid, time
from urllib.parse import urlencode, urlsplit
import cloud_records
from appwrite_cloud import AppwriteClient

def init(c):
    c.execute('create table if not exists google_identities(subject text primary key, name text unique not null)')
    c.execute('create table if not exists user_profiles(name text primary key, handle text unique not null, display_name text not null, avatar text not null, email text not null, bio text not null)')

def public(c,n,private=False):
    init(c)
    r=c.execute('select handle,display_name,avatar,email,bio from user_profiles where name=?',(n,)).fetchone()
    d=dict(name=n,handle=r[0] if r else n,display_name=r[1] if r else n,avatar=r[2] if r else '',bio=r[4] if r else '')
    if private: d['email']=r[3] if r else ''
    return d

def available(c,h,n):
    return not c.execute('select 1 from users where name=? and name<>? union select 1 from user_profiles where handle=? and name<>?',(h,n,h,n)).fetchone()

def avatar(value):
    if not isinstance(value,str) or len(value)>2048: return ''
    try:
        u=urlsplit(value)
        return value if u.scheme=='https' and u.hostname and (u.hostname=='googleusercontent.com' or u.hostname.endswith('.googleusercontent.com')) and not u.username and not u.password else ''
    except ValueError: return ''

def persist(c,n,subject,record):
    if cloud_records.enabled():
        fid=uuid.uuid4().hex; boundary=uuid.uuid4().hex
        data=json.dumps([time.time_ns(),fid,n,subject,record]).encode()
        body=(f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="profile-{fid}.json"\r\nContent-Type: application/json\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
        AppwriteClient().request('POST',cloud_records.base(),body,content_type='multipart/form-data; boundary='+boundary)
    c.execute('insert into user_profiles values (?,?,?,?,?,?) on conflict(name) do update set handle=excluded.handle,display_name=excluded.display_name,avatar=excluded.avatar,email=excluded.email,bio=excluded.bio',(n,*record))

def google(c,n,subject,info):
    init(c)
    old=c.execute('select handle,display_name,avatar,email,bio from user_profiles where name=?',(n,)).fetchone()
    email=str(info.get('email') or '')[:254]
    if old: record=(*old[:3],email,old[4])
    else:
        base=re.sub('[^a-z0-9_]','_',email.split('@')[0].lower())[:24].strip('_') or 'member'
        if len(base)<3: base='user_'+base
        handle=base
        while not available(c,handle,n): handle=base+'_'+uuid.uuid4().hex[:6]
        record=(handle,str(info.get('name') or handle)[:100],avatar(info.get('picture')),email,'')
    if old!=record: persist(c,n,subject,record)
    return public(c,n)

def restore(c):
    init(c)
    if not cloud_records.enabled(): return
    client=AppwriteClient(); cursor=None; events=[]
    while True:
        qs=[{'method':'limit','values':[100]}]
        if cursor: qs.append({'method':'cursorAfter','values':[cursor]})
        files=client.request('GET',cloud_records.base()+'?'+urlencode([('queries[]',json.dumps(q)) for q in qs]))['files']
        for f in files:
            if f.get('name')=='profile-'+f['$id']+'.json': events.append(json.loads(client.request('GET',cloud_records.base()+'/'+f['$id']+'/download',raw=True)))
        if len(files)<100: break
        cursor=files[-1]['$id']
    latest={}
    for _,_,n,subject,record in sorted(events): latest[n]=(subject,record)
    for n,(subject,record) in latest.items():
        if subject:
            c.execute('insert into users values (?,?,?) on conflict(name) do update set salt=excluded.salt,password=excluded.password',(n,'google',''))
            c.execute('insert or ignore into google_identities values (?,?)',(subject,n))
        c.execute('insert into user_profiles values (?,?,?,?,?,?) on conflict(name) do update set handle=excluded.handle,display_name=excluded.display_name,avatar=excluded.avatar,email=excluded.email,bio=excluded.bio',(n,*record))

def edit(c,h,n,p):
    if not n: return h.reply({'error':'Sign in required'},401)
    init(c)
    old=public(c,n,True); handle=p.get('handle'); display=p.get('display_name'); bio=p.get('bio','')
    if not isinstance(handle,str) or not re.fullmatch('[a-z0-9_]{3,32}',handle) or handle=='local_preview' or not isinstance(display,str) or not 1<=len(display.strip())<=100 or not isinstance(bio,str) or len(bio)>500: return h.reply({'error':'Invalid profile fields'},400)
    if not available(c,handle,n): return h.reply({'error':'Username unavailable'},409)
    row=c.execute('select subject from google_identities where name=?',(n,)).fetchone()
    persist(c,n,row[0] if row else None,(handle,display.strip(),old['avatar'],old['email'],bio))
    return h.reply(public(c,n,True))
