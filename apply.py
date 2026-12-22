from pathlib import Path
import ast

def replace(s,a,b):
    if s.count(a)!=1: raise RuntimeError('Source mismatch: '+a[:100])
    return s.replace(a,b,1)

p=Path('server.py'); s=p.read_text(); s=replace(s,'import remote_runner','import remote_runner\nimport cloud_records')
a="    with db() as c:c.execute('update jobs set data=? where id=?',(json.dumps(dict(status=overall,results=results,passed=sum(r['status']=='accepted' for r in results),total=len(results))),id))"
b="""    result=dict(status=overall,results=results,passed=sum(r['status']=='accepted' for r in results),total=len(results))
    with db() as c:
        row=c.execute('select * from submissions where id=?',(id,)).fetchone()
        if row:
            try: cloud_records.save({'submission':list(row),'result':result})
            except Exception:
                result={'status':'error','error':'Permanent submission storage unavailable; please retry','results':[],'passed':0,'total':len(results)}
        c.execute('update jobs set data=? where id=?',(json.dumps(result),id))"""
s=replace(s,a,b); s=replace(s,'class Handler(BaseHTTPRequestHandler):','with db() as c: cloud_records.restore(c)\n\nclass Handler(BaseHTTPRequestHandler):'); ast.parse(s)
f=Path('frontend/main.js'); j=f.read_text(); j=replace(j,"history=read('history',[])","history=[]")
j=replace(j,"`${history.length} executions`","`${history.length} submissions`")
j=replace(j,"problems=await api('problems');","problems=await api('problems');if(!location.pathname.endsWith('developer.html'))await syncHistory();")
needle='async function refresh()'; j=replace(j,needle,"async function syncHistory(){const rows=await api('v18/submissions');history=rows.map(r=>({...r,submit:true,title:problems.find(p=>p.id===r.problem)?.title||r.problem,date:new Date(r.created*1000).toLocaleString()}));}\n"+needle)
a="history.unshift({problem:p.id,title:p.title,language,code,status:r.status,submit,date:new Date().toLocaleString()});store('history',history.slice(0,500));return"
j=replace(j,a,"if(submit){await syncHistory();render();window.dispatchEvent(new Event('submission-updated'));}if(r.error)showNotice(r.error);return")
j=replace(j,"side.append(button('Practice analytics',report));","side.append(button('Practice analytics',report));window.addEventListener('submission-updated',report);")
p.write_text(s); f.write_text(j); print('Applied submission journal and authoritative frontend history')
