"""Optional, owner-scoped idempotency keys for submission retries.

Reservation, job, submission and durable outbox are committed together by the
caller. Never deduplicate distinct intent solely because source code is equal.
"""
import hashlib
import json
import uuid


def init(c):
    c.execute('create table if not exists submission_requests(owner text, request_key text, fingerprint text not null, job text not null, primary key(owner,request_key))')


def normalize(key):
    if not key:
        return None
    try:
        if len(key)!=36:raise ValueError
        normalized=str(uuid.UUID(key))
        if normalized!=key.lower():raise ValueError
        return normalized
    except (ValueError,AttributeError):
        raise ValueError('Idempotency-Key must be a UUID') from None


def fingerprint(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()


class Conflict(ValueError):
    pass


def find(c,owner,key,digest):
    row=c.execute('select r.fingerprint,r.job,j.token from submission_requests r left join jobs j on j.id=r.job where r.owner=? and r.request_key=?',(owner,key)).fetchone()
    if not row:return None
    if row[0]!=digest:raise Conflict('Idempotency key already used with different submission data')
    if row[2] is None:raise Conflict('Previous submission record unavailable')
    return {'id':row[1],'token':row[2]}


def reserve(c,owner,key,digest,job):
    inserted=c.execute('insert into submission_requests values (?,?,?,?) on conflict(owner,request_key) do nothing',(owner,key,digest,job)).rowcount
    if inserted:return None
    return find(c,owner,key,digest)
