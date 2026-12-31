"""Durable dispatcher with transactional claims and fenced completion."""
import json
import logging
import time
import uuid
from contextlib import contextmanager

LEASE = 120


def init(c):
    c.execute('create table if not exists judge_outbox(id text primary key, payload text, attempts integer not null default 0)')
    if hasattr(c, 'raw'):
        c.execute('alter table judge_outbox add column if not exists enqueued_at double precision not null default 0')
        c.execute('alter table judge_outbox add column if not exists owner text')
        c.execute('alter table judge_outbox add column if not exists lease_until double precision')
        c.execute('create index if not exists judge_outbox_lease on judge_outbox(lease_until, attempts, id)')
    elif 'enqueued_at' not in {r[1] for r in c.execute('pragma table_info(judge_outbox)')}:
        c.execute('alter table judge_outbox add column enqueued_at real not null default 0')
    c.execute('create index if not exists highh_outbox_fifo on judge_outbox(attempts, enqueued_at, id)')


def enqueue(c, id, token, lang, code, cases):
    c.execute('insert into judge_outbox(id,payload,enqueued_at) values (?,?,?)', (id, json.dumps([id,token,lang,code,cases]),time.time()))


def claim(c, owner, skip=()):
    pg = hasattr(c, 'raw')
    if not pg:
        c.execute('begin immediate')
    query = 'select id,payload,attempts from judge_outbox'
    if pg:
        query += ' where lease_until is null or lease_until < extract(epoch from clock_timestamp())'
    elif skip:
        query += ' where id not in (' + ','.join('?' * len(skip)) + ')'
    query += ' order by attempts,enqueued_at,id limit 1'
    if pg: query += ' for update skip locked'
    row = c.execute(query, () if pg else tuple(skip)).fetchone()
    if not row: return None
    id, payload, attempts = row
    state = c.execute('select data from jobs where id=?',(id,)).fetchone()
    if not state or json.loads(state[0]).get('status') not in ('queued','running') or attempts >= 3:
        if state and json.loads(state[0]).get('status') in ('queued','running'):
            c.execute('update jobs set data=? where id=?',(json.dumps({'status':'error','error':'Judge retry limit reached'}),id))
        c.execute('delete from judge_outbox where id=?',(id,))
        return None
    if pg:
        c.execute('update judge_outbox set attempts=attempts+1,owner=?,lease_until=extract(epoch from clock_timestamp())+? where id=?',(owner,LEASE,id))
    else:
        c.execute('update judge_outbox set attempts=attempts+1 where id=?',(id,))
    return id, json.loads(payload)


@contextmanager
def fenced(db, id, owner):
    with db() as c:
        if owner is not None:
            row = c.execute('select owner from judge_outbox where id=? and lease_until >= extract(epoch from clock_timestamp()) for update',(id,)).fetchone()
            if not row or row[0] != owner:
                raise RuntimeError('Judge lease lost')
        yield c


def drain(db, job, pool, slots, ready=lambda: True, stop=None):
    active = {}
    with db() as c: pg = hasattr(c, 'raw')
    while not (stop and stop.is_set()):
        try:
            for id, (future, owner) in list(active.items()):
                if not future.done():
                    if pg:
                        with db() as c:
                            c.execute('update judge_outbox set lease_until=extract(epoch from clock_timestamp())+? where id=? and owner=? and lease_until >= extract(epoch from clock_timestamp())',(LEASE,id,owner))
                    continue
                try:
                    future.result()
                    with db() as c:
                        if pg: c.execute('delete from judge_outbox where id=? and owner=?',(id,owner))
                        else: c.execute('delete from judge_outbox where id=?',(id,))
                except Exception:
                    logging.exception('Judge job failed; will retry')
                    if pg:
                        with db() as c: c.execute('update judge_outbox set lease_until=null,owner=null where id=? and owner=?',(id,owner))
                finally:
                    del active[id]
                    slots.release()
            # Do not claim more work than can actually run. SQLite remains single-dispatcher.
            # Without a healthy worker jobs stay queued and keep their retry attempts.
            while len(active) < pool._max_workers and ready():
                if not slots.acquire(blocking=False): break
                try:
                    owner = uuid.uuid4().hex if pg else None
                    with db() as c: claimed = claim(c,owner,tuple(active))
                    if not claimed:
                        slots.release(); break
                    id, payload = claimed
                    active[id] = (pool.submit(job,*payload,owner=owner),owner)
                except Exception:
                    slots.release(); raise
        except Exception:
            logging.exception('Judge dispatcher failed')
        time.sleep(0.5)
