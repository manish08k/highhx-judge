"""Compare the original and patched real HTTP /api/problem-index endpoints.

Only disposable local SQLite databases and synthetic rows. Never contacts HIGHH
production, Appwrite or any external service. Linux /proc memory/CPU optional.
Run: python3 benchmarks/http_catalog.py --baseline /path/to/original --candidate .
"""
import argparse
import concurrent.futures
import gzip
import json
import math
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
import socket

def percentile(xs,q):
    return round(sorted(xs)[min(len(xs)-1,math.ceil(q*len(xs))-1)],3)

def samples(xs):
    return dict(p50=percentile(xs,.50),p95=percentile(xs,.95),p99=percentile(xs,.99),samples=len(xs))

def process_metrics(pid):
    try:
        st=pathlib.Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1].split()
        status=pathlib.Path(f'/proc/{pid}/status').read_text()
        peak=int(next(s.split()[1] for s in status.splitlines() if s.startswith('VmHWM:')))
        return (int(st[11])+int(st[12]))/os.sysconf('SC_CLK_TCK'),peak
    except (OSError,IndexError,StopIteration,ValueError,AttributeError):return None,None

def fixture(i):
    topics=['Arrays','Graphs','Trees','Dynamic Programming','Sorting','Strings']
    topic=topics[i%len(topics)]
    # Representative multi-test problem shape, not copies of existing content.
    p=dict(id=f'perf-{i}',title=f'{topic} Challenge {i}',difficulty=['Easy','Medium','Hard'][i%3],
           topics=[topic,'Practice'],category='Algorithms',published=True,
           description='Synthetic benchmark problem. '*12,
           editorial='Synthetic benchmark explanation. '*12,
           cases=[dict(input=str(j),output=str(j+1),hidden=j>=3) for j in range(40)])
    return (p['id'],json.dumps(p))

def run(root,n,count,workers):
    with tempfile.TemporaryDirectory(prefix='highh-bench-') as temp:
        db=pathlib.Path(temp)/'db.sqlite3'
        # Explicit clean environment; all cloud/remote/runtime credentials excluded.
        env={k:v for k,v in os.environ.items() if not k.startswith(('HIGHHX_','APPWRITE_','RENDER','ADMIN_KEY','PORT','API_PORT','GOOGLE_','RAZORPAY_'))}
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env.update(HIGHHX_DB_PATH=str(db),API_PORT=str(port),HIGHHX_ENV='development',HIGHHX_TRUSTED_LOCAL='0')
        base=f'http://127.0.0.1:{port}'
        with open(pathlib.Path(temp)/'server.log','w+') as log:
            proc=subprocess.Popen([sys.executable,'server.py'],cwd=root,env=env,stdout=log,stderr=log)
            def request(path='/api/problem-index',etag=None):
                headers={'Accept-Encoding':'gzip'}
                if etag:headers['If-None-Match']=etag
                start=time.perf_counter()
                try:
                    with urllib.request.urlopen(urllib.request.Request(base+path,headers=headers),timeout=120) as r:
                        body=r.read(); code=r.status; enc=r.headers.get('Content-Encoding'); tag=r.headers.get('ETag')
                except urllib.error.HTTPError as r:
                    code=r.code;body=r.read();enc=None;tag=r.headers.get('ETag')
                return (round((time.perf_counter()-start)*1000,3),code,len(body),tag,body,enc)
            try:
                for _ in range(200):
                    try:
                        if request('/health')[1]==200:break
                    except OSError:
                        if proc.poll() is not None:break
                        time.sleep(.05)
                else:raise RuntimeError('Server not ready')
                if proc.poll() is not None:
                    log.seek(0);raise RuntimeError(log.read()[-2000:])
                with sqlite3.connect(db,timeout=30) as c:
                    c.execute('delete from problems')
                    c.executemany('insert into problems values (?,?)',(fixture(i) for i in range(n)))
                start_cpu,_=process_metrics(proc.pid)
                cold=request()
                payload=json.loads(gzip.decompress(cold[4]) if cold[5]=='gzip' else cold[4])
                assert cold[1]==200 and len(payload)==n and all('cases' not in x and 'editorial' not in x for x in payload)
                del payload
                # Full warm body on every request, same client behavior on both versions.
                start=time.perf_counter()
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                    results=list(pool.map(lambda _:request()[:3],range(count)))
                duration=time.perf_counter()-start
                end_cpu,peak=process_metrics(proc.pid)
                valid=[r[0] for r in results if r[1]==200 and r[2]==cold[2]]
                assert len(valid)==count,(n,results)
                conditional=request(etag=cold[3]) if cold[3] else None
                if conditional:assert conditional[1]==304 and conditional[2]==0
                return dict(n=n,cold_ms=cold[0],warm_ms=samples(valid),requests=count,concurrency=workers,
                    errors=count-len(valid),throughput_rps=round(count/duration,2),gzip_bytes=cold[2],
                    server_cpu_seconds=round(end_cpu-start_cpu,3) if start_cpu is not None else None,
                    server_peak_rss_mib=round(peak/1024,2) if peak is not None else None,
                    conditional_ms=conditional[0] if conditional else None)
            finally:
                proc.terminate()
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--baseline',required=True,type=pathlib.Path)
    parser.add_argument('--candidate',default=pathlib.Path('.'),type=pathlib.Path)
    parser.add_argument('--sizes',nargs='+',type=int,default=[1000,10000,50000,100000])
    parser.add_argument('--requests',type=int,default=16);parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    for n in args.sizes:
        for version,root in [('before',args.baseline),('after',args.candidate)]:
            print(json.dumps(dict(version=version,**run(root.resolve(),n,args.requests,args.workers))),flush=True)
