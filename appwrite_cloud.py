"""Server-only Appwrite REST adapter; credentials never reach the browser."""
import json, os, re, urllib.request, urllib.error, uuid, sqlite3, pathlib, tempfile
from urllib.parse import urlsplit
from contextlib import closing

class CloudError(Exception):
    pass

class AppwriteClient:
    def __init__(self):
        self.endpoint=os.environ['APPWRITE_ENDPOINT'].rstrip('/')
        self.project=os.environ['APPWRITE_PROJECT_ID']
        self.key=os.environ['APPWRITE_API_KEY']
        u=urlsplit(self.endpoint)
        if u.scheme!='https' or not u.hostname or not u.hostname.endswith('.cloud.appwrite.io') or u.path!='/v1' or u.username or u.query or u.fragment:
            raise ValueError('Invalid Appwrite Cloud endpoint')
    def request(self, method, path, payload=None, session=None, raw=False, content_type='application/json', guest=False):
        headers={'X-Appwrite-Project':self.project,'X-Appwrite-Response-Format':'1.6.0'}
        if not guest: headers['X-Appwrite-Session' if session else 'X-Appwrite-Key']=session or self.key
        if payload is not None: headers['Content-Type']=content_type
        data=payload if isinstance(payload,bytes) else json.dumps(payload).encode() if payload is not None else None
        try:
            with urllib.request.urlopen(urllib.request.Request(self.endpoint+path,data=data,headers=headers,method=method),timeout=15) as r:
                body=r.read(); return body if raw else json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            import logging
            logging.error(
                "Appwrite HTTP %s: %s",
                e.code,
                e.read().decode("utf-8", errors="replace")[:1000]
            )
            raise CloudError('Appwrite request failed (HTTP %s)'%e.code) from None
        except (OSError,ValueError): raise CloudError('Appwrite unavailable') from None
    def register(self, name, email, password):
        return self.request('POST','/users',{'userId':name,'email':email,'password':password,'name':name})
    def authenticate(self,email,password):
        s=self.request('POST','/account/sessions/email',{'email':email,'password':password})
        secret=s.get('secret')
        if not secret: raise CloudError('Appwrite session secret unavailable')
        try: return self.request('GET','/account',session=secret)
        finally: self.request('DELETE','/account/sessions/current',session=secret)
    def backup(self,path,bucket):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,35}',bucket): raise ValueError('Invalid bucket ID')
        with tempfile.TemporaryDirectory() as d:
            target=pathlib.Path(d)/'judge.sqlite3'
            with closing(sqlite3.connect(path)) as src, closing(sqlite3.connect(target)) as dst: src.backup(dst)
            data=target.read_bytes()
        if len(data)>5*1024*1024: raise ValueError('Backup exceeds single upload limit; use chunked backup tooling')
        boundary=uuid.uuid4().hex; fid=uuid.uuid4().hex
        body=(f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="judge.sqlite3"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
        return self.request('POST',f'/storage/buckets/{bucket}/files',body,content_type='multipart/form-data; boundary='+boundary)

def enabled(): return os.getenv('APPWRITE_AUTH_ENABLED')=='1'
