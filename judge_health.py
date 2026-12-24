"""Judge workers announce themselves in Redis; the API only offers what is alive."""
import json
import os
import threading
import time

PREFIX = 'highh:judge:worker:'
_lock = threading.Lock()
_cache = {}


def ttl():
    return max(6, int(os.getenv('HIGHHX_HEARTBEAT_TTL', '30')))


def client():
    import redis
    return redis.Redis.from_url(os.environ['HIGHHX_REDIS_URL'], socket_timeout=3, socket_connect_timeout=3,
                                max_connections=4)


def shared():
    url = os.environ['HIGHHX_REDIS_URL']
    with _lock:
        if _cache.get('url') != url:
            _cache.clear()
            _cache.update(url=url, client=client(), expires=0)
        return _cache['client']


def beat(name, languages):
    shared().set(PREFIX + name, json.dumps(languages), ex=ttl())


def remove(name):
    shared().delete(PREFIX + name)


def status():
    """Live workers and the languages every one of them can run."""
    try:
        store = shared()
        if _cache['expires'] > time.monotonic():
            return _cache['status']
        sets = []
        for key in store.scan_iter(PREFIX + '*'):
            value = store.get(key)
            if value:
                sets.append(json.loads(value))
        common = [name for name in sets[0] if all(name in other for other in sets)] if sets else []
        result = {'workers': len(sets), 'languages': common}
    except Exception:
        result = {'workers': 0, 'languages': []}
    _cache.update(status=result, expires=time.monotonic() + 3)
    return result
