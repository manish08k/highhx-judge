"""Shared loading, storage and journal code for the HIGHH bulk question tools."""
import gzip, hashlib, json, os, re, sqlite3, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BANK = ROOT / 'question_bank'
JOURNALS = ROOT / 'import_journal'
LEVELS = ('Easy', 'Medium', 'Hard')
STORED = ('id', 'slug', 'title', 'difficulty', 'rating', 'topics', 'description', 'input_format',
          'output_format', 'constraints', 'examples', 'time_limit_ms', 'memory_limit_mb', 'mode',
          'checker', 'published', 'starter', 'hints', 'editorial', 'complexity')

def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()

def digest(record):
    """Content hash that ignores the published flag."""
    data = {k: v for k, v in record.items() if k != 'published'}
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def norm(text):
    return re.sub(r'[^a-z0-9]+', '', str(text).lower())

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def load_bank():
    """Return (manifest, [(meta, question, private)]) after checking every file hash."""
    manifest = read_json(BANK / 'manifest.json')
    out = []
    for meta in manifest['questions']:
        for key in ('file', 'tests_file', 'reference_file'):
            path = ROOT / meta[key]
            if file_sha(path) != meta[key + '_sha256']:
                raise SystemExit(f'Integrity check failed (file was changed): {meta[key]}')
        out.append((meta, read_json(ROOT / meta['file']), read_json(ROOT / meta['tests_file'])))
    return manifest, out

def to_record(question, private, draft=False):
    """The JSON row stored in the HIGHH problems table. Reference code is never included."""
    record = {k: question[k] for k in STORED}
    record['published'] = not draft
    record['cases'] = ([{'input': c['input'], 'output': c['output'], 'hidden': False} for c in question['public_testcases']]
                       + [{'input': c['input'], 'output': c['output'], 'hidden': True} for c in private['testcases']])
    return record

class SqliteStore:
    kind = 'sqlite'
    def __init__(self, path):
        self.path = Path(path).resolve()
        if not self.path.is_file():
            raise SystemExit(f'Database not found: {self.path}\nStart HIGHH once so it creates its database, or pass --db.')
        self.db = sqlite3.connect(self.path, timeout=60, isolation_level=None)
        if not self.db.execute("select 1 from sqlite_master where type='table' and name='problems'").fetchone():
            raise SystemExit('This database has no problems table. It is not a HIGHH database.')
    def describe(self): return {'kind': self.kind, 'path': str(self.path)}
    def existing(self):
        return {i: json.loads(d) for i, d in self.db.execute('select id, data from problems')}
    def backup(self):
        target = Path(f'{self.path}.bak-{time.strftime("%Y%m%d-%H%M%S")}')
        copy = sqlite3.connect(target)
        with copy: self.db.backup(copy)
        copy.close()
        return target
    def insert(self, records):
        """All or nothing for one batch. Never overwrites an existing id."""
        self.db.execute('begin immediate')
        try:
            done = []
            for r in records:
                cur = self.db.execute('insert into problems(id, data) values (?, ?) on conflict(id) do nothing', (r['id'], json.dumps(r)))
                if cur.rowcount != 1: raise RuntimeError(f'{r["id"]} appeared during import')
                done.append(r['id'])
            self.db.execute('commit')
            return done
        except BaseException:
            self.db.execute('rollback'); raise
    def update(self, record):
        self.db.execute('update problems set data=? where id=?', (json.dumps(record), record['id']))
    def delete(self, pid):
        self.db.execute('delete from problems where id=?', (pid,))
    def references(self, ids):
        """ids mentioned by any other table (submissions, contests, lists, posts ...)."""
        found = set()
        tables = [t for (t,) in self.db.execute("select name from sqlite_master where type='table'") if t != 'problems']
        for table in tables:
            for row in self.db.execute(f'select * from "{table}"'):
                text = '\x00'.join(v for v in row if isinstance(v, str))
                found.update(i for i in ids if i in text)
        return found
    def size_estimate(self, extra):
        return len(gzip.compress(self.path.read_bytes())) + len(gzip.compress(extra))

class PostgresStore:
    kind = 'postgres'
    def __init__(self, url):
        try:
            import psycopg
        except ImportError:
            raise SystemExit('PostgreSQL needs psycopg: pip install "psycopg[binary]"')
        self.db = psycopg.connect(url, autocommit=True, client_encoding='utf8')  # SQL_ASCII servers otherwise return bytes
        if not self.db.execute("select to_regclass('problems')").fetchone()[0]:
            raise SystemExit('No problems table. Start HIGHH against this database once first.')
    def describe(self): return {'kind': self.kind}
    def existing(self):
        return {i: json.loads(d) for i, d in self.db.execute('select id, data from problems')}
    def backup(self): return None
    def insert(self, records):
        with self.db.transaction():
            done = []
            for r in records:
                cur = self.db.execute('insert into problems(id, data) values (%s, %s) on conflict (id) do nothing', (r['id'], json.dumps(r)))
                if cur.rowcount != 1: raise RuntimeError(f'{r["id"]} appeared during import')
                done.append(r['id'])
        return done
    def update(self, record):
        self.db.execute('update problems set data=%s where id=%s', (json.dumps(record), record['id']))
    def delete(self, pid):
        self.db.execute('delete from problems where id=%s', (pid,))
    def references(self, ids):
        found = set()
        columns = {}
        for t, c in self.db.execute("select table_name, column_name from information_schema.columns where table_schema=current_schema() and data_type in ('text','character varying','json','jsonb')"):
            if t != 'problems': columns.setdefault(t, []).append(c)
        for t, cols in columns.items():
            select = ', '.join(f'"{c}"::text' for c in cols)
            for row in self.db.execute(f'select {select} from "{t}"'):
                text = '\x00'.join(v for v in row if v)
                found.update(i for i in ids if i in text)
        return found

class ApiStore:
    """Uses the site's own admin API. For hosts where the database cannot be reached directly."""
    kind = 'api'
    def __init__(self, url, key, allow_http=False):
        self.url = url.rstrip('/')
        host = urllib.parse.urlparse(self.url).hostname
        if not self.url.startswith('https://') and host not in ('localhost', '127.0.0.1', '::1') and not allow_http:
            raise SystemExit('Refusing to send the admin key over plain HTTP. Use https:// (or --allow-http).')
        if not key: raise SystemExit('Set the ADMIN_KEY environment variable for --api.')
        self.key = key
    def describe(self): return {'kind': self.kind, 'url': self.url}
    def call(self, method, path, body=None):
        for attempt in range(8):
            req = urllib.request.Request(self.url + path, method=method,
                  data=None if body is None else json.dumps(body).encode(),
                  headers={'x-admin-key': self.key, 'Content-Type': 'application/json', 'User-Agent': 'highh-bulk-import'})
            try:
                with urllib.request.urlopen(req, timeout=180) as res:
                    raw = res.read()
                    if res.headers.get('Content-Encoding') == 'gzip': raw = gzip.decompress(raw)
                    return json.loads(raw)
            except urllib.error.HTTPError as e:
                if e.code in (429, 502, 503) and attempt < 7:
                    print(f'  server answered {e.code}; waiting 30 s', flush=True); time.sleep(30); continue
                raise SystemExit(f'{method} {path} failed: HTTP {e.code} {e.read()[:200]!r}')
            except urllib.error.URLError as e:
                raise SystemExit(f'Cannot reach {self.url}: {e.reason}')
    def existing(self):
        return {r['id']: r for r in self.call('GET', '/api/admin/problems')}
    def backup(self): return None
    def insert(self, records):
        present = self.existing()
        done = []
        for r in records:
            if r['id'] in present: raise RuntimeError(f'{r["id"]} appeared during import')
            self.call('POST', '/api/admin/problems', r); done.append(r['id'])
        return done
    def update(self, record): self.call('POST', '/api/admin/problems', record)
    def delete(self, pid): self.call('DELETE', '/api/admin/problems/' + urllib.parse.quote(pid))
    def references(self, ids): return None

def add_target_arguments(parser):
    parser.add_argument('--project', default='.', help='HIGHH project folder (default: current directory)')
    parser.add_argument('--db', help='SQLite file (default: $HIGHHX_DB_PATH or <project>/judge.sqlite3)')
    parser.add_argument('--database-url', help='PostgreSQL URL (default: $HIGHHX_DATABASE_URL)')
    parser.add_argument('--api', help='Site URL; uses the admin API with $ADMIN_KEY')
    parser.add_argument('--allow-http', action='store_true')

def open_store(args):
    if args.api:
        return ApiStore(args.api, os.getenv('ADMIN_KEY', ''), args.allow_http)
    url = args.database_url or (None if args.db else os.getenv('HIGHHX_DATABASE_URL'))
    if url: return PostgresStore(url)
    return SqliteStore(args.db or os.getenv('HIGHHX_DB_PATH') or Path(args.project) / 'judge.sqlite3')

def write_json(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(data, indent=1), encoding='utf-8'); os.replace(tmp, path)
