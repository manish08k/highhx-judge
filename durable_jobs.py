"""Persistent single-dispatcher outbox; retries interrupted jobs on restart."""
import json
import logging
import time


def init(c):
    c.execute('create table if not exists judge_outbox(id text primary key, payload text, attempts integer not null default 0)')


def enqueue(c, id, token, lang, code, cases):
    c.execute('insert into judge_outbox(id,payload) values (?,?)', (id, json.dumps([id,token,lang,code,cases])))


def drain(db, job, pool, slots):
    active = {}
    while True:
        try:
            for id, future in list(active.items()):
                if not future.done(): continue
                try:
                    future.result()
                    with db() as c: c.execute('delete from judge_outbox where id=?',(id,))
                except Exception:
                    logging.exception('Judge job failed; will retry')
                finally:
                    del active[id]
                    slots.release()
            with db() as c:
                rows = c.execute('select id,payload,attempts from judge_outbox order by attempts,id limit 128').fetchall()
            for id, payload, attempts in rows:
                if id in active: continue
                if not slots.acquire(blocking=False): break
                try:
                    with db() as c:
                        row=c.execute('select data from jobs where id=?',(id,)).fetchone()
                        if not row or json.loads(row[0]).get('status') not in ('queued','running'):
                            c.execute('delete from judge_outbox where id=?',(id,)); slots.release(); continue
                        if attempts >= 3:
                            c.execute('update jobs set data=? where id=?',(json.dumps({'status':'error','error':'Judge retry limit reached'}),id))
                            c.execute('delete from judge_outbox where id=?',(id,)); slots.release(); continue
                        c.execute('update judge_outbox set attempts=attempts+1 where id=?',(id,))
                    active[id]=pool.submit(job,*json.loads(payload))
                except Exception:
                    slots.release(); raise
        except Exception:
            logging.exception('Judge dispatcher failed')
        time.sleep(0.5)
