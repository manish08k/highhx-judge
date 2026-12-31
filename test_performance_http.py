"""Real loopback server checks: no external credentials, no code execution."""
from contextlib import closing
import concurrent.futures
import gzip
import hashlib
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import urllib.error

ROOT=pathlib.Path(__file__).resolve().parent

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.db=pathlib.Path(cls.tmp.name)/'test.sqlite3'
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        cls.base=f'http://127.0.0.1:{port}'
        env={k:os.environ[k] for k in ('PATH','HOME','LANG','SYSTEMROOT') if k in os.environ}
        env.update(HIGHHX_DB_PATH=str(cls.db),API_PORT=str(port),HIGHHX_ENV='development',HIGHHX_TRUSTED_LOCAL='0',ADMIN_KEY='test-admin-local-only')
        cls.proc=subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def stop():
            cls.proc.terminate()
            try:cls.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:cls.proc.kill();cls.proc.wait()
        cls.addClassCleanup(stop)
        for _ in range(150):
            try:
                if cls.call('/health')[0]==200:break
            except OSError:time.sleep(.05)
        else:raise RuntimeError('Local server failed to start')
        with closing(sqlite3.connect(cls.db,timeout=10)) as c, c:
            for name in ('alice','bob'):
                c.execute('insert into users values (?,?,?)',(name,'',''))
                c.execute('insert into sessions values (?,?,?)',(hashlib.sha256(name.encode()).hexdigest(),name,int(time.time())+600))
                c.execute('insert into submissions values (?,?,?,?,?,?,?)',(name,name,'two-sum','python','private-code-'+name,0,None))
                c.execute('insert into jobs values (?,?,?)',(name,'job-'+name,json.dumps(dict(status='accepted',total=1,passed=1,results=[dict(hidden=True,elapsed_ms=1,status='accepted')]))))
    @classmethod
    def call(cls,path,body=None,headers=None,method=None):
        req=urllib.request.Request(cls.base+path,data=json.dumps(body).encode() if body is not None else None,
            method=method,headers={'Content-Type':'application/json',**(headers or {})})
        try:r=urllib.request.urlopen(req,timeout=10)
        except urllib.error.HTTPError as exc:r=exc
        with r:
            data=r.read()
            if r.headers.get('Content-Encoding')=='gzip':data=gzip.decompress(data)
            return r.code, json.loads(data) if data else None,dict(r.headers.items())
    def test_workspace_deep_links(self):
        for path, marker in (
            ('/problems/two-sum/description/', 'id="workspace"'),
            ('/problems/two-sum/editorial', 'id="workspace"'),
            ('/problems/two-sum/solutions/', 'id="workspace"'),
            ('/problems/two-sum/discussion/', 'id="workspace"'),
            ('/problems/two-sum/submissions/', 'id="workspace"'),
            ('/system-design/url-shortener/', 'id="diagram"'),
            ('/low-level-design/parking/', 'id="source"'),
            ('/hld.html', 'id="diagram"'),
            ('/lld.html', 'id="source"'),
        ):
            with urllib.request.urlopen(self.base + path, timeout=10) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(marker, response.read().decode())
                if path.startswith('/problems/'):
                    self.assertEqual(response.headers.get('X-Robots-Tag'), 'noindex, follow')
        with urllib.request.urlopen(self.base+'/problems/two-sum/',timeout=10) as response:
            self.assertIn('/problems/two-sum/description/', response.read().decode())
        for path in ('/problems/nonexistent/', '/problems/two-sum/unrecognized/', '/system-design/a/b/'):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(self.base + path, timeout=10)
            with caught.exception as response:
                self.assertEqual(response.code, 404)
    def test_conditional_cache_and_admin_mutation(self):
        code,rows,headers=self.call('/api/problem-index',headers={'Accept-Encoding':'gzip'})
        self.assertEqual(code,200);self.assertEqual(headers['Content-Encoding'],'gzip')
        self.assertTrue(all(not set(r)&{'cases','reference','description','editorial','solutions'} for r in rows))
        etag=headers['ETag']
        code,current,headers=self.call('/api/problem-index',headers={'Accept-Encoding':'gzip;q=0'})
        self.assertEqual(rows,current);self.assertNotIn('Content-Encoding',headers)
        self.assertEqual(self.call('/api/problem-index',headers={'If-None-Match':etag})[:2],(304,None))
        item={'id':'test-perf','title':'Performance','published':True,'difficulty':'Easy','cases':[{'hidden':True,'input':'private-test','output':'private-output'}]}
        self.assertEqual(self.call('/api/admin/problems',item,{'x-admin-key':'test-admin-local-only'})[0],200)
        code,rows,headers=self.call('/api/problem-index',headers={'If-None-Match':etag})
        self.assertEqual(code,200);self.assertIn('test-perf',{r['id'] for r in rows})
        self.assertEqual(self.call('/api/problem-detail/test-perf')[1]['cases'],[])
        item['published']=False
        self.assertEqual(self.call('/api/admin/problems',item,{'x-admin-key':'test-admin-local-only'})[0],200)
        self.assertNotIn('test-perf',{r['id'] for r in self.call('/api/problem-index')[1]})
        self.assertEqual(self.call('/api/problem-detail/test-perf')[0],404)
        self.assertEqual(self.call('/api/admin/problems')[0],403)
    def test_owner_privacy_and_legacy_full_history(self):
        self.assertEqual(self.call('/api/v18/submission-index')[0],401)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            names=['alice','bob']*5
            results=list(pool.map(lambda n:self.call('/api/v18/submission-index',headers={'Authorization':'Bearer '+n}),names))
        for n,(code,rows,_) in zip(names,results):
            self.assertEqual(code,200);self.assertEqual([r['id'] for r in rows],[n])
            self.assertNotIn('private-code',json.dumps(rows))
        full=self.call('/api/v18/submissions',headers={'Authorization':'Bearer alice'})[1]
        self.assertEqual(full[0]['code'],'private-code-alice')
        self.assertEqual(self.call('/api/check/alice/wrong-token')[0],404)
        self.assertEqual(self.call('/api/check/alice/job-alice')[0],200)
    def test_public_handle_batch(self):
        with closing(sqlite3.connect(self.db,timeout=10)) as c, c:
            c.execute('insert into user_profiles values (?,?,?,?,?,?)',('alice','alice_public','Alice','','private@example.invalid','private bio'))
        code,rows,_=self.call('/api/social/handles?names=alice,bob,alice,missing')
        self.assertEqual(code,200);self.assertEqual(rows,{'alice':'alice_public','bob':'bob'})
        self.assertNotIn('private',json.dumps(rows))
        self.assertEqual(self.call('/api/social/handles?names='+','.join(['alice']*101))[0],400)
    def test_battle_pairing_and_hidden_tests(self):
        def join(n):return self.call('/api/battles/queue',{'ranked':True},{'Authorization':'Bearer '+n})[0]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(join,['alice','bob'])),[200,200])
        a=self.call('/api/battles/status',headers={'Authorization':'Bearer alice'})[1]['match']
        b=self.call('/api/battles/status',headers={'Authorization':'Bearer bob'})[1]['match']
        self.assertEqual(a['id'],b['id']);self.assertEqual(a['opponent'],'bob');self.assertNotIn('tests',a)
    def test_collaboration_revision(self):
        headers={'Authorization':'Bearer alice'}
        rid=self.call('/api/collaboration/create',{},headers)[1]['id']
        payload={'rev':0,'code':'print(1)','language':'python'}
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            codes=list(pool.map(lambda _:self.call('/api/collaboration/save/'+rid,payload,headers)[0],range(2)))
        self.assertEqual(sorted(codes),[200,409])
        self.assertEqual(self.call('/api/collaboration/state/'+rid,{},headers)[1]['room']['rev'],1)
    def test_idempotent_replay_of_owned_job(self):
        import submission_requests
        key='01234567-89ab-cdef-0123-456789abcdef'
        payload={'problem_id':'two-sum','language':'python','code':'print(1)'}
        with closing(sqlite3.connect(self.db,timeout=10)) as c, c:
            c.execute('insert into submission_requests values (?,?,?,?)',('alice',key,submission_requests.fingerprint(payload),'alice'))
        headers={'Authorization':'Bearer alice','Idempotency-Key':key}
        self.assertEqual(self.call('/api/submit',payload,headers)[:2],(200,{'id':'alice','token':'job-alice'}))
        self.assertEqual(self.call('/api/submit',{**payload,'code':'print(2)'},headers)[0],409)
        other=self.call('/api/submit',payload,{'Authorization':'Bearer bob','Idempotency-Key':key})
        self.assertNotEqual(other[1],{'id':'alice','token':'job-alice'})
    def test_unavailable_runtime_fails_closed(self):
        if 'python' in self.call('/api/languages')[1]:self.skipTest('Sandbox actually installed; do not execute on this test')
        self.assertEqual(self.call('/api/submit',{'problem_id':'two-sum','language':'python','code':'print(1)'},{'Authorization':'Bearer alice'})[0],503)
