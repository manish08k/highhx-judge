"""Run the same deterministic SQLite workload against either source revision.

Usage: PYTHONPATH=/path/to/baseline python3 benchmarks/database.py
       PYTHONPATH=. python3 benchmarks/database.py
No external services or user data; queue measurement never executes jobs.
"""
import hashlib
import json
import math
import sqlite3
import time
import statistics
import platform_api
import v18
import durable_jobs
import battles
import social
import lld
import integrity

C=sqlite3.connect(':memory:')
C.execute('create table jobs(id text primary key,token text,data text)')
C.execute('create table posts(id text primary key,problem text,data text)')
for module in (platform_api,v18,durable_jobs,battles,social,lld,integrity):module.init(C)
try:
    import performance_indexes
except ImportError:performance_indexes=None
if performance_indexes:performance_indexes.init(C)

USERS=2000;SUBMISSIONS=50000
for i in range(USERS):
    n=f'u{i:04d}'
    C.execute('insert into users values (?,?,?)',(n,'',''))
    for j in range(3):
        C.execute('insert into ratings18 values (?,?,?,?)',(n,f'r{j}',1000+(i*17+j*30)%1800,j))
C.execute('insert into sessions values (?,?,?)',(hashlib.sha256(b'bench').hexdigest(),'u0000',int(time.time())+3600))
for i in range(SUBMISSIONS):
    n=f'u{i%USERS:04d}';pid=f'q{i%1099}'
    C.execute('insert into submissions values (?,?,?,?,?,?,?)',(str(i),n,pid,'python','synthetic source '*80,i,None))
    C.execute('insert into jobs values (?,?,?)',(str(i),'',json.dumps(dict(status='accepted' if i%3 else 'wrong_answer',
        results=[dict(elapsed_ms=3,status='accepted',hidden=False,output='synthetic output') for _ in range(12)]))))
C.commit()

class Handler:
    headers={'Authorization':'Bearer bench'}
    command='GET'
    def reply(self,data,status=200):return data

def measure(fn,n=5):
    times=[];queries=[];value=None
    for _ in range(n):
        q=[];C.set_trace_callback(q.append);start=time.perf_counter();value=fn();times.append((time.perf_counter()-start)*1000)
        C.set_trace_callback(None);queries.append(len(q))
    ordered=sorted(times)
    return dict(p50_ms=round(statistics.median(times),3),p95_ms=round(ordered[math.ceil(.95*n)-1],3),p99_ms=round(ordered[-1],3),
        samples=n,queries=queries[0],rows=len(value),payload_bytes=len(json.dumps(value).encode()))

out=dict(version='after' if performance_indexes else 'before',users=USERS,submissions=SUBMISSIONS)
out['rankings']=measure(lambda:v18.handle(C,Handler(),['rankings'],{}))
out['owner_history']=measure(lambda:platform_api.handle(C,Handler(),['submissions'],{}))
out['catalog_poll']=measure(lambda:v18.handle(C,Handler(),['submission-index' if performance_indexes else 'submissions'],{}))
out['owner_query_plan']=[r[-1] for r in C.execute("explain query plan select s.id,j.data from submissions s join jobs j on s.id=j.id where s.name=? order by s.created desc",('u0000',))]
# Random-looking IDs in deterministic enqueue order.
for i in range(5000):
    id='j'+hashlib.sha256(str(i).encode()).hexdigest()[:16]
    durable_jobs.enqueue(C,id,'t','python','',[])
    C.execute('insert into jobs values (?,?,?)',(id,'','{"status":"queued"}'))
C.commit()
times=[];ids=[]
for _ in range(300):
    start=time.perf_counter();id,_=durable_jobs.claim(C,None);C.execute('delete from judge_outbox where id=?',(id,));C.commit()
    times.append((time.perf_counter()-start)*1000);ids.append(id)
expected=['j'+hashlib.sha256(str(i).encode()).hexdigest()[:16] for i in range(300)]
out['queue_claim']={'p50_ms':round(statistics.median(times),3),'p95_ms':round(sorted(times)[284],3),'p99_ms':round(sorted(times)[296],3),'claims':len(times),'fifo_positions_correct':sum(a==b for a,b in zip(ids,expected))}
print(json.dumps(out,indent=2))
