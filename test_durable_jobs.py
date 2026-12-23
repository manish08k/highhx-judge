import json, sqlite3, unittest, os, uuid
from contextlib import closing
import durable_jobs as d

class SQLiteClaims(unittest.TestCase):
    def test_retry_limit(self):
        with closing(sqlite3.connect(':memory:')) as c:
            d.init(c)
            c.execute('create table jobs(id text primary key,data text)')
            c.execute('insert into jobs values (?,?)',('a',json.dumps({'status':'queued'})))
            d.enqueue(c,'a','t','python','',[])
            c.commit()
            for _ in range(3):
                self.assertEqual(d.claim(c,None)[0],'a'); c.commit()
            self.assertIsNone(d.claim(c,None))
            self.assertEqual(json.loads(c.execute('select data from jobs').fetchone()[0])['status'],'error')

@unittest.skipUnless(os.getenv('HIGHHX_TEST_POSTGRES_URL'),'Dedicated PostgreSQL test URL required')
class PostgresClaims(unittest.TestCase):
    def test_claim_and_fence(self):
        import psycopg
        from psycopg import sql
        from postgres_repository import Connection
        from contextlib import contextmanager
        url=os.environ['HIGHHX_TEST_POSTGRES_URL']; schema='test_'+uuid.uuid4().hex
        with psycopg.connect(url,autocommit=True) as admin:
            admin.execute(sql.SQL('create schema {}').format(sql.Identifier(schema)))
            @contextmanager
            def db():
                with psycopg.connect(url) as raw:
                    raw.execute(sql.SQL('set search_path to {}').format(sql.Identifier(schema)))
                    yield Connection(raw)
            try:
                with db() as c:
                    d.init(c); c.execute('create table jobs(id text primary key,data text)')
                    c.execute('insert into jobs values (?,?)',('a',json.dumps({'status':'queued'})))
                    d.enqueue(c,'a','t','python','',[])
                with db() as c:
                    self.assertEqual(d.claim(c,'one')[0],'a')
                    with db() as other: self.assertIsNone(d.claim(other,'two'))
                with db() as c: self.assertIsNone(d.claim(c,'two'))
                with db() as c: c.execute('update judge_outbox set lease_until=0')
                with db() as c: self.assertEqual(d.claim(c,'two')[0],'a')
                with self.assertRaises(RuntimeError):
                    with d.fenced(db,'a','one'): pass
                with d.fenced(db,'a','two'): pass
            finally:
                admin.execute(sql.SQL('drop schema {} cascade').format(sql.Identifier(schema)))
