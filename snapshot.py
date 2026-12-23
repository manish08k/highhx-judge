"""Whole-database snapshots in the private Appwrite bucket, for hosts without a disk."""
import gzip, hashlib, json, logging, os, pathlib, signal, sqlite3, sys, tempfile, threading, uuid
from urllib.parse import urlencode
import cloud_records
from appwrite_cloud import AppwriteClient

KEEP = 3
LOCK = threading.RLock()
_last = None

def _list(client):
    cursor, found = None, []
    while True:
        queries = [{'method': 'limit', 'values': [100]}]
        if cursor: queries.append({'method': 'cursorAfter', 'values': [cursor]})
        files = client.request('GET', cloud_records.base() + '?' + urlencode([('queries[]', json.dumps(q)) for q in queries]))['files']
        found += [f for f in files if f.get('name') == 'snapshot-' + f['$id'] + '.db.gz']
        if len(files) < 100: return sorted(found, key=lambda f: f['$createdAt'])
        cursor = files[-1]['$id']

def restore(path):
    """Run before the database is opened. Errors propagate, so an outage never
    starts an empty database that would later replace a good snapshot."""
    if not cloud_records.enabled() or path.exists(): return
    client = AppwriteClient()
    found = _list(client)
    if not found: return
    data = client.request('GET', cloud_records.base() + '/' + found[-1]['$id'] + '/download', raw=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix('.restoring')
    partial.write_bytes(gzip.decompress(data))
    partial.replace(path)
    print('Database restored from snapshot', found[-1]['$createdAt'], flush=True)

def save(path):
    global _last
    if not cloud_records.enabled(): return
    with LOCK:
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / 'copy.db'
            source, copy = sqlite3.connect(path), sqlite3.connect(target)
            try: source.backup(copy)
            finally: source.close(); copy.close()
            raw = target.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest == _last: return
        data = gzip.compress(raw)
        if len(data) > 5 * 1024 * 1024: raise ValueError('Snapshot exceeds 5 MB; move to a persistent database')
        fid, boundary = uuid.uuid4().hex, uuid.uuid4().hex
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="snapshot-{fid}.db.gz"\r\nContent-Type: application/gzip\r\n\r\n').encode() + data + f'\r\n--{boundary}--\r\n'.encode()
        client = AppwriteClient()
        client.request('POST', cloud_records.base(), body, content_type='multipart/form-data; boundary=' + boundary)
        _last = digest
        for old in _list(client)[:-KEEP]:
            client.request('DELETE', cloud_records.base() + '/' + old['$id'])

def _safe_save(path):
    try: save(path)
    except Exception: logging.exception('Database snapshot failed')

def start(path, seconds=60):
    if not cloud_records.enabled(): return
    def loop():
        while True:
            stop.wait(seconds)
            _safe_save(path)
    stop = threading.Event()
    threading.Thread(target=loop, daemon=True).start()
    def shutdown(*_):
        worker = threading.Thread(target=_safe_save, args=(path,)); worker.start(); worker.join(20)
        sys.exit(0)
    signal.signal(signal.SIGTERM, shutdown)
