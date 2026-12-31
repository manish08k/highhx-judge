"""A public-only, bounded search discovery index.

SQLite revisions are already maintained by catalog_cache.init(). The index never
caches private problem records or keeps unpublished descriptions after a
committed catalog change. PostgreSQL keeps the compatible live projection.
"""
import hashlib
import heapq
import json
import re
import sqlite3
import threading

FIELDS = ('id', 'title', 'description', 'difficulty', 'topics', 'category')
MAX_ROWS = 20_000
MAX_BYTES = 16 * 1024 * 1024
DIFFICULTIES = ('Easy', 'Medium', 'Hard')


def topic_id(topic):
    return re.sub(r'[^a-z0-9]+', '-', topic.lower()).strip('-') + '-' + hashlib.sha256(topic.encode()).hexdigest()[:8]


def project(c):
    # JSON extraction returns only public fields over the SQLite connection.
    if not hasattr(c, 'raw'):
        fields = ','.join(f"'{key}',json_extract(data,'$.{key}')" for key in FIELDS)
        try:
            records = c.execute(f"""select json_object({fields}) from problems
                where json_valid(data) and json_extract(data,'$.published') = 1""")
        except sqlite3.OperationalError as exc:
            if 'no such function' not in str(exc):
                raise
            records = c.execute('select data from problems')
            projected = False
        else:
            projected = True
    else:
        records = c.execute('select data from problems')
        projected = False

    rows = []
    for (raw,) in records:
        try:
            item = json.loads(raw)
        except (TypeError, ValueError):
            continue
        if not isinstance(item, dict) or (not projected and not item.get('published')):
            continue
        if not isinstance(item.get('id'), str) or not re.fullmatch(r'[A-Za-z0-9_-]+', item['id']):
            continue
        if not isinstance(item.get('title'), str) or not item['title'].strip():
            continue
        row = {key: item.get(key) for key in FIELDS}
        row['description'] = row['description'] if isinstance(row['description'], str) else ''
        row['difficulty'] = row['difficulty'] if isinstance(row['difficulty'], str) else ''
        row['category'] = row['category'] if isinstance(row['category'], str) else ''
        topics = row['topics'] if isinstance(row['topics'], list) else []
        row['topics'] = list(dict.fromkeys(t for t in topics if isinstance(t, str) and t.strip()))
        rows.append(row)
    return rows


class PublicIndex:
    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda row: row['id'])
        self.by_id = {}
        self.topics = {}
        self.by_topic = {}
        self.by_difficulty = {level.lower(): [] for level in DIFFICULTIES}
        self.approx_bytes = 0
        for row in self.rows:
            self.by_id[row['id']] = row
            self.approx_bytes += 768 + sum(len(str(row.get(k, '')).encode('utf-8')) for k in FIELDS)
            for topic in row.get('topics') or []:
                slug = topic_id(topic)
                self.topics[slug] = topic
                self.by_topic.setdefault(slug, []).append(row)
                self.approx_bytes += 128
            level = str(row.get('difficulty', '')).lower()
            if level in self.by_difficulty:
                self.by_difficulty[level].append(row)

    def related(self, row, limit=8):
        sources = [self.by_topic.get(topic_id(t), ()) for t in row.get('topics') or []]
        seen = {row['id']}
        result = []
        for candidate in heapq.merge(*sources, key=lambda p: p['id']):
            if candidate['id'] in seen:
                continue
            seen.add(candidate['id'])
            result.append(candidate)
            if len(result) >= limit:
                break
        return result


class PublicIndexCache:
    def __init__(self, max_rows=MAX_ROWS, max_bytes=MAX_BYTES):
        self.max_rows = max_rows
        self.max_bytes = max_bytes
        self.lock = threading.Lock()
        self.db = None
        self.revision = None
        self.index = None

    def get(self, db):
        with db() as c:
            # No cache on PostgreSQL or inside a caller-owned transaction:
            # an uncommitted revision could otherwise survive rollback.
            if hasattr(c, 'raw') or getattr(c, 'in_transaction', False):
                return PublicIndex(project(c))
            c.execute('BEGIN')
            try:
                try:
                    revision = c.execute(
                        'select revision from highh_catalog_revision where id=1').fetchone()
                except sqlite3.OperationalError as exc:
                    if 'no such table' not in str(exc):
                        raise
                    revision = None
                if revision is None:
                    return PublicIndex(project(c))
                with self.lock:
                    if self.db is db and self.revision == revision[0] and self.index is not None:
                        return self.index
                    index = PublicIndex(project(c))
                    if len(index.rows) <= self.max_rows and index.approx_bytes <= self.max_bytes:
                        self.db, self.revision, self.index = db, revision[0], index
                    else:
                        self.db, self.revision, self.index = None, None, None
                    return index
            finally:
                c.rollback()


CACHE = PublicIndexCache()
