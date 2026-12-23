import urllib.error
"""Google authorization-code exchange. No email-based account linking."""
import os, json, urllib.request, urllib.parse, secrets, hashlib, time, re

def config():
    return tuple(os.getenv(k, '') for k in ('GOOGLE_CLIENT_ID','GOOGLE_CLIENT_SECRET','GOOGLE_REDIRECT_URI'))

def request_json(url, data=None, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers or {}), timeout=15) as response:
        return json.load(response)

def handle(c,h,action,p):
    client,secret,redirect=config()
    if action=='google-config' and h.command=='GET':
        return h.reply({'enabled':bool(client and secret and redirect),'client_id':client,'redirect_uri':redirect})
    if action!='google-login' or h.command!='POST':return h.reply({'error':'Unknown endpoint'},404)
    if not all((client,secret,redirect)):return h.reply({'error':'Google sign-in is not configured'},503)
    code,verifier=p.get('code',''),p.get('verifier','')
    if not isinstance(code,str) or not 1<=len(code)<=4096 or not isinstance(verifier,str) or not re.fullmatch(r'[A-Za-z0-9._~-]{43,128}',verifier):return h.reply({'error':'Invalid authorization request'},400)
    try:
        token=request_json('https://oauth2.googleapis.com/token',urllib.parse.urlencode(dict(code=code,client_id=client,client_secret=secret,redirect_uri=redirect,grant_type='authorization_code',code_verifier=verifier)).encode())
        info=request_json('https://openidconnect.googleapis.com/v1/userinfo',headers={'Authorization':'Bearer '+token['access_token']})
        sub=info['sub']
        if not isinstance(sub,str) or not sub or info.get('email_verified') is not True:raise ValueError()
    except Exception as exc:
        print("Google OAuth failure:", type(exc).__name__, flush=True)
        if isinstance(exc, urllib.error.HTTPError):
            print("Google OAuth HTTP status:", exc.code, flush=True)
            try:
                details = json.loads(exc.read())
                error = details.get("error")
                allowed = {"invalid_client", "invalid_grant", "redirect_uri_mismatch", "unauthorized_client", "invalid_request", "invalid_token"}
                print("Google OAuth error:", error if isinstance(error, str) and error in allowed else "other", flush=True)
            except Exception:
                pass
        return h.reply({'error':'Google authorization failed. Please try again.'},401)
    c.execute('begin immediate')
    c.execute('create table if not exists google_identities(subject text primary key, name text unique not null)')
    row=c.execute('select name from google_identities where subject=?',(sub,)).fetchone()
    if row:name=row[0]
    else:
        name='google_'+secrets.token_hex(10)
        c.execute('insert into users values (?,?,?)',(name,'google',''))
        c.execute('insert into google_identities values (?,?)',(sub,name))
    import user_profiles
    profile=user_profiles.google(c,name,sub,info)
    session=secrets.token_urlsafe(32)
    c.execute('insert into sessions values (?,?,?)',(hashlib.sha256(session.encode()).hexdigest(),name,int(time.time())+604800))
    c.commit()
    return h.reply({'token':session,**profile})
