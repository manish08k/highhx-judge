"""Bounded process-local traffic controls; no external services."""
import threading, time, gzip
from collections import OrderedDict, Counter

class RateLimiter:
    def __init__(self, limit=120, window=60, capacity=4096):
        self.limit, self.window, self.capacity = limit, window, capacity
        self.entries = OrderedDict()
        self.lock = threading.Lock()

    def allow(self, key, limit=None):
        now = time.monotonic()
        with self.lock:
            start, count = self.entries.get(key, (now, 0))
            if now-start >= self.window:
                start, count = now, 0
                # Keep expiration order, not last-access order. Expired keys
                # behind a renewed key must not block new clients at capacity.
                if key in self.entries:self.entries.move_to_end(key)
            if key not in self.entries and len(self.entries) >= self.capacity:
                oldest, (stamp, _) = next(iter(self.entries.items()))
                if now-stamp < self.window: return False
                self.entries.pop(oldest)
            self.entries[key] = (start, count+1)
            return count < (limit or self.limit)

LIMITER = RateLimiter()
METRICS = Counter()
LOCK = threading.Lock()

def record(status):
    with LOCK: METRICS[int(status)] += 1

def metrics():
    with LOCK:
        return {'http_responses': dict(METRICS)}

def accepts_gzip(accepted):
    for item in accepted.lower().split(','):
        parts = item.strip().split(';')
        if parts[0] != 'gzip': continue
        try:
            q = next((float(p.strip().split('=',1)[1]) for p in parts[1:] if p.strip().startswith('q=')), 1)
        except ValueError: return False
        if q > 0: return True
    return False

def compress(body, accepted):
    if len(body) >= 1024 and accepts_gzip(accepted):
        packed = gzip.compress(body, compresslevel=3)
        if len(packed) < len(body): return packed, True
    return body, False
