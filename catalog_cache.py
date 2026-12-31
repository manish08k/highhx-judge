"""Public catalog projection with transactionally invalidated SQLite cache.

Only the public allowlist is cached. The revision changes on INSERT/UPDATE/
DELETE, including writes by external SQLite import tools. No TTL stale window.
PostgreSQL uses the original live query; no process-local invalidation there.
"""
import gzip
import hashlib
import json
import threading
from dataclasses import dataclass

FIELDS = ('id', 'title', 'difficulty', 'topics', 'category', 'rating', 'slug')
MAX_BYTES = 32 * 1024 * 1024


def init(c):
    if hasattr(c, 'raw'):
        return
    c.execute('create table if not exists highh_catalog_revision (id integer primary key, revision integer not null)')
    c.execute('insert or ignore into highh_catalog_revision values (1,0)')
    for action in ('insert', 'update', 'delete'):
        c.execute(f'''create trigger if not exists highh_catalog_{action}
            after {action} on problems begin
            update highh_catalog_revision set revision=revision+1 where id=1;
            end''')


def project(c):
    rows = []
    for (raw,) in c.execute('select data from problems'):
        item = json.loads(raw)
        if not item.get('published'):
            continue
        summary = {k: item[k] for k in FIELDS if k in item}
        summary.setdefault('rating', {'Easy': 800, 'Medium': 1400, 'Hard': 2200}.get(item.get('difficulty'), 1200))
        rows.append(summary)
    return rows


@dataclass(frozen=True)
class Representation:
    body: bytes
    compressed: bytes | None
    etag: str


def representation(c, precompress=True):
    body = json.dumps(project(c)).encode()
    compressed = gzip.compress(body, compresslevel=3, mtime=0) if precompress and len(body) >= 1024 else None
    if compressed is not None and len(compressed) >= len(body):
        compressed = None
    return Representation(body, compressed, 'W/"' + hashlib.sha256(body).hexdigest() + '"')


class CatalogCache:
    def __init__(self, max_bytes=MAX_BYTES):
        self.max_bytes = max_bytes
        self.lock = threading.Lock()
        self.revision = None
        self.value = None

    def get(self, c):
        if hasattr(c, 'raw'):
            return representation(c)
        with self.lock:
            revision, = c.execute('select revision from highh_catalog_revision where id=1').fetchone()
            if self.value is not None and revision == self.revision:
                return self.value
            value = representation(c)
            # Cache one immutable response, with a bounded retained byte budget.
            if len(value.body) + len(value.compressed or b'') <= self.max_bytes:
                self.value, self.revision = value, revision
            else:
                self.value, self.revision = None, None
            return value
