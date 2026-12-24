"""Direct authenticated judge transport; never falls back to local native execution."""
import os, json, time, threading, urllib.request, urllib.parse

_lock = threading.Lock()
_cache = (0, [])
_slots = threading.BoundedSemaphore(2)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def enabled():
    return bool(os.getenv('HIGHHX_JUDGE_URL'))

def request(path, payload=None, timeout=5):
    base = os.environ['HIGHHX_JUDGE_URL'].rstrip('/')
    parsed = urllib.parse.urlsplit(base)
    key = os.environ.get('HIGHHX_JUDGE_API_KEY', '')
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or len(key) < 32:
        raise ValueError('Judge requires HTTPS and a strong API key')
    req = urllib.request.Request(base + path, data=None if payload is None else json.dumps(payload).encode(), headers={'Authorization': 'Bearer '+key, 'Content-Type':'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as response:
        raw = response.read(12*1024*1024+1)
        if len(raw)>12*1024*1024: raise ValueError('Judge response too large')
        return json.loads(raw)

def languages():
    global _cache
    with _lock:
        if time.monotonic() < _cache[0]: return list(_cache[1])
        try:
            found = request('/languages')['languages']
            found = [x for x in found if x in ('python','c','cpp','java','go','rust','javascript','typescript','sql')]
        except Exception: found = []
        _cache = (time.monotonic()+10, found)
        return list(found)

def execute_batch(lang, items, progress=None):
    if not items: return []
    failure = ('error','Judge busy or unavailable; retry',None,0)
    if not _slots.acquire(False): return [failure]*len(items)
    try:
        sources = list(dict.fromkeys(code for code,_ in items))
        indexes = {s:i for i,s in enumerate(sources)}
        rows = request('/execute', {'language':lang,'sources':sources,'cases':[[indexes[c],s] for c,s in items]}, timeout=max(5,min(600,int(os.getenv('HIGHHX_JUDGE_TIMEOUT','210')))))['rows']
        if len(rows)!=len(items) or any(not isinstance(r,list) or len(r)!=4 or r[0] not in ('finished','error','runtime_error','compilation_error','time_limit_exceeded') or not isinstance(r[1],str) or (r[2] is not None and (type(r[2]) is not int or r[2]<0)) or type(r[3]) is not int or r[3]<0 for r in rows): raise ValueError('Invalid judge response')
        rows = [tuple(r) for r in rows]
        if progress: progress(rows)
        return rows
    except Exception: return [failure]*len(items)
    finally: _slots.release()
