"""Versioned, verified SQLite snapshots in private Appwrite storage."""
import gzip, hashlib, json, logging, os, pathlib, signal, sqlite3, sys, tempfile, threading, uuid
from contextlib import closing
from urllib.parse import urlencode
import cloud_records
from appwrite_cloud import AppwriteClient

LOCK = threading.RLock()
CHUNK = 4 * 1024 * 1024
_last = None

def digest(data): return hashlib.sha256(data).hexdigest()

def _list(client):
    cursor, found = None, []
    while True:
        queries = [{'method':'limit','values':[100]}]
        if cursor: queries.append({'method':'cursorAfter','values':[cursor]})
        files = client.request('GET',cloud_records.base()+'?'+urlencode([('queries[]',json.dumps(q)) for q in queries]))['files']
        found.extend(f for f in files if f.get('name') in ('snapshot-'+f['$id']+'.db.gz','snapshot-'+f['$id']+'.manifest'))
        if len(files)<100: return sorted(found,key=lambda f:f['$createdAt'])
        cursor=files[-1]['$id']

def _download(client,fid):
    return client.request('GET',cloud_records.base()+'/'+fid+'/download',raw=True)

def _upload(client,fid,name,data):
    boundary=uuid.uuid4().hex
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
    client.request('POST',cloud_records.base(),body,content_type='multipart/form-data; boundary='+boundary)
    if _download(client,fid)!=data: raise RuntimeError('Snapshot upload verification failed')

def _read(client,f):
    data=_download(client,f['$id'])
    if f['name'].endswith('.manifest'):
        m=json.loads(data)
        if m['version']!=1: raise ValueError('Unknown snapshot version')
        parts=[]
        for part in m['parts']:
            chunk=_download(client,part['id'])
            if len(chunk)!=part['size'] or digest(chunk)!=part['sha256']: raise ValueError('Corrupt snapshot chunk')
            parts.append(chunk)
        data=b''.join(parts)
        if digest(data)!=m['sha256']: raise ValueError('Corrupt snapshot')
    return gzip.decompress(data)

def restore(path):
    if not cloud_records.enabled() or path.exists(): return
    client=AppwriteClient(); found=_list(client)
    if not found:
        if os.getenv('HIGHHX_REQUIRE_SNAPSHOT')=='1': raise RuntimeError('Required snapshot missing; refusing empty startup')
        return
    # Never silently fall back to an older database on corruption.
    raw=_read(client,found[-1]); path.parent.mkdir(parents=True,exist_ok=True)
    partial=path.with_suffix('.restoring')
    try:
        partial.write_bytes(raw)
        with closing(sqlite3.connect(partial)) as c:
            if c.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('Invalid SQLite snapshot')
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    print('Database restored from snapshot',found[-1]['$createdAt'],flush=True)

def save(path):
    global _last
    if not cloud_records.enabled(): return
    with LOCK:
        with tempfile.TemporaryDirectory() as directory:
            target=pathlib.Path(directory)/'copy.db'
            with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(target)) as copy:
                source.backup(copy)
                if copy.execute('PRAGMA quick_check').fetchall()!=[('ok',)]: raise ValueError('Invalid SQLite backup')
            raw=target.read_bytes()
        checksum=digest(raw)
        if checksum==_last: return
        data=gzip.compress(raw,mtime=0); client=AppwriteClient(); parts=[]
        for offset in range(0,len(data),CHUNK):
            chunk=data[offset:offset+CHUNK]; fid=uuid.uuid4().hex
            _upload(client,fid,'chunk-'+fid+'.bin',chunk)
            parts.append({'id':fid,'size':len(chunk),'sha256':digest(chunk)})
        fid=uuid.uuid4().hex
        manifest=json.dumps({'version':1,'parts':parts,'sha256':digest(data)}).encode()
        _upload(client,fid,'snapshot-'+fid+'.manifest',manifest)
        _last=checksum
        # Intentionally retain all backups. No destructive cleanup in this patch.
        return fid

def _safe_save(path):
    try: save(path)
    except Exception: logging.exception('Database snapshot failed')

def start(path,seconds=60):
    if not cloud_records.enabled(): return
    def loop():
        while True:
            stop.wait(seconds); _safe_save(path)
    stop=threading.Event()
    threading.Thread(target=loop,daemon=True).start()
    def shutdown(*_):
        worker=threading.Thread(target=_safe_save,args=(path,),daemon=True); worker.start(); worker.join(20); sys.exit(0)
    signal.signal(signal.SIGTERM,shutdown)
