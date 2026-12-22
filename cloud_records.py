"""Immutable server-owned submission journal in Appwrite Storage."""
import os, json, uuid
from urllib.parse import urlencode
from appwrite_cloud import AppwriteClient, CloudError

def enabled():
    return os.getenv('HIGHHX_CLOUD_RECORDS') == '1'

def base():
    return '/storage/buckets/judge-backups/files'

def save(record):
    if not enabled(): return
    boundary=uuid.uuid4().hex
    data=json.dumps(record,ensure_ascii=True).encode()
    if len(data)>5*1024*1024: raise ValueError('Submission record too large')
    fid=record['submission'][0]
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{fid}.json"\r\nContent-Type: application/json\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
    client=AppwriteClient()
    try: client.request('POST',base(),body,content_type='multipart/form-data; boundary='+boundary)
    except CloudError:
        # A lost response may follow a successful write; verify exact content.
        if client.request('GET',base()+'/'+fid+'/download',raw=True)!=data: raise

def restore(c):
    if not enabled(): return
    client=AppwriteClient(); cursor=None
    while True:
        queries=[json.dumps({'method':'limit','values':[100]})]
        if cursor: queries.append(json.dumps({'method':'cursorAfter','values':[cursor]}))
        files=client.request('GET',base()+'?'+urlencode([('queries[]',q) for q in queries]))['files']
        for f in files:
            if f.get('name') != f['$id'] + '.json': continue
            record=json.loads(client.request('GET',base()+'/'+f['$id']+'/download',raw=True))
            row=record['submission']; assert row[0]==f['$id']
            c.execute('insert or ignore into users values (?,?,?)',(row[1],'appwrite',''))
            c.execute('insert or replace into jobs values (?,?,?)',(row[0],uuid.uuid4().hex,json.dumps(record['result'])))
            c.execute('insert or replace into submissions values (?,?,?,?,?,?,?)',row)
        if len(files)<100: break
        cursor=files[-1]['$id']
