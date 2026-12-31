"""Regression tests for performance changes, independent of live services."""
from contextlib import closing
import gzip
import json
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import catalog_cache
import durable_jobs
import platform_api
import runtime_controls
import v18
import v21
import progression
import engagement
import battles
import integrity
import collaboration
import submission_requests
import concurrent.futures


def problem(pid, published=True):
    return json.dumps(dict(id=pid,title=pid,difficulty='Easy',topics=['Arrays'],
        published=published,cases=[{'input':'PRIVATE','output':'SECRET','hidden':True}],
        reference={'python':'secret'},editorial='not in index'))


class CatalogTests(unittest.TestCase):
    def test_cache_write_rollback_and_external_invalidation(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'local.db'
            c=sqlite3.connect(path); self.addCleanup(c.close)
            c.execute('create table problems(id text primary key,data text)')
            catalog_cache.init(c)
            c.execute('insert into problems values (?,?)',('a',problem('a')));c.commit()
            cache=catalog_cache.CatalogCache()
            original=cache.get(c)
            self.assertIs(original,cache.get(c))
            self.assertEqual(json.loads(original.body),[dict(id='a',title='a',difficulty='Easy',topics=['Arrays'],rating=800)])
            with closing(sqlite3.connect(path)) as external, external:
                external.execute('insert into problems values (?,?)',('b',problem('b',False)))
            changed=cache.get(c);self.assertEqual(changed.body,original.body)
            with closing(sqlite3.connect(path)) as external, external:
                external.execute('insert or replace into problems values (?,?)',('a',problem('a',False)))
            self.assertEqual(json.loads(cache.get(c).body),[])
            with closing(sqlite3.connect(path)) as external, external:
                external.execute('update problems set data=? where id=?',(problem('b'),'b'))
            self.assertEqual(json.loads(cache.get(c).body)[0]['id'],'b')
            with closing(sqlite3.connect(path)) as external, external:
                external.execute('delete from problems');external.rollback()
            self.assertEqual(json.loads(cache.get(c).body)[0]['id'],'b')
            with closing(sqlite3.connect(path)) as external, external:external.execute('delete from problems')
            self.assertEqual(json.loads(cache.get(c).body),[])
    def test_bound_and_gzip(self):
        c=sqlite3.connect(':memory:');self.addCleanup(c.close)
        c.execute('create table problems(id text primary key,data text)')
        catalog_cache.init(c)
        for i in range(100):c.execute('insert into problems values (?,?)',(str(i),problem(str(i))))
        value=catalog_cache.CatalogCache(max_bytes=1)
        x=value.get(c); self.assertIsNone(value.value)
        self.assertEqual(gzip.decompress(x.compressed),x.body)
        self.assertEqual(value.get(c).etag,x.etag)


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close)
        c=self.c
        platform_api.init(c);v18.init(c)
        c.execute('create table jobs(id text primary key,token text,data text)')
        for i in range(5):
            owner='mine' if i%2==0 else 'other'
            c.execute('insert into submissions values (?,?,?,?,?,?,?)',(str(i),owner,'q'+str(i%3),'python','secret code'+str(i),i,None))
            c.execute('insert into jobs values (?,?,?)',(str(i),'',json.dumps({'status':'accepted','results':[{'elapsed_ms':5,'output':'secret'}]})))
    def test_compact_owner_scoped(self):
        rows=v18.submission_index(self.c,'mine')
        self.assertEqual([r['id'] for r in rows],['4','2','0'])
        self.assertEqual(rows[0]['results'],[{'elapsed_ms':5}])
        self.assertNotIn('secret',json.dumps(rows))
        full=v21.submissions(self.c,'mine',problem='q1',language='python')
        self.assertEqual([r['id'] for r in full],['4'])
        self.assertIn('secret code',full[0]['code'])
    def test_rankings_ties_and_missing_users(self):
        c=self.c
        for n,r in [('a',1200),('b',1200),('c',1500),('orphan',9999)]:
            if n!='orphan':c.execute('insert into users values (?,?,?)',(n,'',''))
            c.execute('insert into ratings18 values (?,?,?,?)',(n,'old',1000,0))
            c.execute('insert into ratings18 values (?,?,?,?)',(n,'new',r,1))
        rows=v18.rankings(c)
        self.assertEqual([r['name'] for r in rows],['c','a','b'])
        self.assertEqual([r['percentile'] for r in rows],[100,66.67,66.67])
        self.assertEqual(rows[1]['history'][0]['rating'],1000)
        self.assertEqual(rows[0]['country'],'')
    def test_no_per_user_ranking_queries(self):
        c=self.c
        for i in range(20):
            n='u'+str(i);c.execute('insert into users values (?,?,?)',(n,'',''))
            c.execute('insert into ratings18 values (?,?,?,?)',(n,'round',1200,i))
        queries=[];c.set_trace_callback(queries.append);v18.rankings(c);c.set_trace_callback(None)
        self.assertEqual(len(queries),1)


class QueueTests(unittest.TestCase):
    def test_existing_outbox_migration_fifo_and_retries(self):
        c=sqlite3.connect(':memory:');self.addCleanup(c.close)
        c.execute('create table judge_outbox(id text primary key,payload text,attempts integer not null default 0)')
        c.execute('create table jobs(id text primary key,data text)')
        c.execute('insert into judge_outbox values (?,?,?)',('legacy','["legacy","t","python","",[]]',0))
        durable_jobs.init(c);durable_jobs.init(c)
        for id,stamp in [('z',1),('a',2)]:
            with patch('durable_jobs.time.time',return_value=stamp):durable_jobs.enqueue(c,id,'t','python','',[])
        for id in ['legacy','a','z']:c.execute('insert into jobs values (?,?)',(id,'{"status":"queued"}'))
        c.commit()
        for id in ['legacy','z','a','legacy']:
            self.assertEqual(durable_jobs.claim(c,None)[0],id);c.commit()
        self.assertEqual(c.execute('select count(*) from judge_outbox').fetchone()[0],3)


class MaintenanceTests(unittest.TestCase):
    def test_existing_weekly_skips_catalog(self):
        c=sqlite3.connect(':memory:');self.addCleanup(c.close);platform_api.init(c)
        now=200000;week=604800;anchor=3*86400;start=((now-anchor)//week+1)*week+anchor
        c.execute('insert into contests values (?,?,?,?,?)',('weekly-'+str(start),'weekly',start,7200,'[]'));c.commit()
        with patch('engagement.published',side_effect=AssertionError('catalog scan')):engagement.maintain(c,now)
    def test_rate_limit_expired_entries(self):
        limiter=runtime_controls.RateLimiter(window=10,capacity=2)
        with patch('runtime_controls.time.monotonic',return_value=0):self.assertTrue(limiter.allow('a'))
        with patch('runtime_controls.time.monotonic',return_value=2):self.assertTrue(limiter.allow('b'))
        with patch('runtime_controls.time.monotonic',return_value=11):self.assertTrue(limiter.allow('a'))
        with patch('runtime_controls.time.monotonic',return_value=13):self.assertTrue(limiter.allow('c'))
    def test_gzip_negotiation(self):
        self.assertTrue(runtime_controls.accepts_gzip('br, gzip;q=0.5'))
        self.assertFalse(runtime_controls.accepts_gzip('gzip;q=0'))
        self.assertFalse(runtime_controls.accepts_gzip('gzip;q=broken'))

class IdempotencyTests(unittest.TestCase):
    def test_concurrent_reservations_and_payload_conflict(self):
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'test.db'
            with closing(sqlite3.connect(db)) as c, c:
                c.execute('create table jobs(id text primary key,token text,data text)')
                submission_requests.init(c)
            key='01234567-89ab-cdef-0123-456789abcdef'
            digest=submission_requests.fingerprint({'code':'same'})
            def attempt(job):
                with closing(sqlite3.connect(db,timeout=10)) as c, c:
                    previous=submission_requests.reserve(c,'owner',key,digest,job)
                    if previous:return previous
                    c.execute('insert into jobs values (?,?,?)',(job,'token-'+job,'{}'))
                    return {'id':job,'token':'token-'+job}
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                results=list(pool.map(attempt,[str(i) for i in range(8)]))
            self.assertTrue(all(r==results[0] for r in results))
            with closing(sqlite3.connect(db)) as c, c:
                self.assertEqual(c.execute('select count(*) from jobs').fetchone()[0],1)
                self.assertIsNone(submission_requests.find(c,'other',key,digest))
                with self.assertRaises(submission_requests.Conflict):
                    submission_requests.find(c,'owner',key,submission_requests.fingerprint({'code':'different'}))
                c.execute('delete from jobs')
                with self.assertRaises(submission_requests.Conflict):submission_requests.find(c,'owner',key,digest)
    def test_key_normalization(self):
        self.assertIsNone(submission_requests.normalize(None))
        with self.assertRaises(ValueError):submission_requests.normalize('not-a-uuid')
