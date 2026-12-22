"""Immutable contest events, stored in the existing private Appwrite bucket."""
import json, uuid
import cloud_records
from appwrite_cloud import AppwriteClient
from urllib.parse import urlencode

def save(kind, rows):
    if not cloud_records.enabled(): return
    fid=uuid.uuid4().hex; boundary=uuid.uuid4().hex
    data=json.dumps({'kind':kind,'rows':rows}).encode()
    if len(data)>5*1024*1024: raise ValueError('Contest event too large')
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="fileId"\r\n\r\n{fid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="contest-{fid}.json"\r\nContent-Type: application/json\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
    client=AppwriteClient()
    try: client.request('POST',cloud_records.base(),body,content_type='multipart/form-data; boundary='+boundary)
    except Exception:
        if client.request('GET',cloud_records.base()+'/'+fid+'/download',raw=True)!=data: raise

def restore(c):
    if not cloud_records.enabled(): return
    client=AppwriteClient(); cursor=None; events=[]
    while True:
        queries=[{'method':'limit','values':[100]}]
        if cursor: queries.append({'method':'cursorAfter','values':[cursor]})
        files=client.request('GET',cloud_records.base()+'?'+urlencode([('queries[]',json.dumps(q)) for q in queries]))['files']
        for f in files:
            if f.get('name')=='contest-'+f['$id']+'.json': events.append(json.loads(client.request('GET',cloud_records.base()+'/'+f['$id']+'/download',raw=True)))
        if len(files)<100: break
        cursor=files[-1]['$id']
    for e in events:
        if e['kind']=='create':
            for contest,opt,problems in e['rows']:
                c.execute('insert or ignore into contests values(?,?,?,?,?)',contest)
                c.execute('insert or ignore into contest_options values(?,?,?,?,?,?)',opt)
                c.execute('insert or ignore into contest18 values(?,?)',(contest[0],opt[1]))
                for row in problems: c.execute('insert or ignore into contest_problem_snapshot values(?,?,?)',row)
    for e in events:
        if e['kind']=='join':
            for row in e['rows']: c.execute('insert or ignore into registrations values(?,?,?,?)',row)
