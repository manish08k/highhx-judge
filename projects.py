""" Authenticated engineering workspaces; execution never uses trusted-local mode. """
import json,re,time,uuid
import remote_runner
from platform_api import user

# Each milestone is an executable contract, evaluated in a fresh runner.
PROJECTS={
 'api':('REST API','Implement a WSGI application handling GET /items and POST /items with JSON responses.',{'app.py':'def application(environ, start_response):\n    raise NotImplementedError\n'}, [('GET collection','assert request("GET","/items")[0]==200'),('Create item','assert request("POST","/items",{"name":"test"})[0]==201')]),
 'auth':('Authentication','Implement register(username,password) and login(username,password) in auth.py. Store salted password hashes, not plaintext.',{'auth.py':'users = {}\ndef register(username,password):\n    pass\ndef login(username,password):\n    pass\n'}, [('Registration','import auth; assert auth.register("alice","secret123") is True; assert auth.register("alice","other") is False'),('Login','import auth; auth.register("alice","secret123"); assert auth.login("alice","secret123") is True; assert auth.login("alice","wrong") is False; assert "secret123" not in repr(auth.users)')]),
 'debug':('Debug a repository','Fix inventory reservation: reject negative quantities and insufficient stock without changing inventory.',{'inventory.py':'class Inventory:\n    def __init__(self, stock): self.stock=stock\n    def reserve(self, qty):\n        self.stock -= qty\n        return True\n','service.py':'from inventory import Inventory\n'}, [('Valid reservation','from service import Inventory; x=Inventory(5); assert x.reserve(2) and x.stock==3'),('Invalid reservation','from service import Inventory; x=Inventory(5); assert not x.reserve(-1) and not x.reserve(6) and x.stock==5')]),
 'sql':('Database optimization','Return customer totals with one SQL SELECT using GROUP BY; add an index on orders.customer.',{'queries.py':'def totals(db):\n    return []\ndef optimize(db):\n    pass\n'}, [('Correct totals','import queries; assert sorted(queries.totals(db))==[(1,30),(2,7)]'),('Index','import queries; queries.optimize(db); assert any(any(r[2]=="customer" for r in db.execute("PRAGMA index_info("+repr(i[1])+")")) for i in db.execute("PRAGMA index_list(orders)"))')]),
 'frontend':('Frontend project','Create an accessible task list. Implement addTask and removeTask in app.js; preview index.html.',{'index.html':'<h1>Tasks</h1><ul id="tasks"></ul>','app.js':'function addTask(tasks, title) { }\nfunction removeTask(tasks, index) { }','style.css':'body { font-family: sans-serif; }'}, [('Add task','const a=addTask([], "Read"); if(JSON.stringify(a)!==JSON.stringify(["Read"])) throw Error("addTask");'),('Remove task','if(JSON.stringify(removeTask(["a","b"],0))!==JSON.stringify(["b"])) throw Error("removeTask");')]),
 'fullstack':('Full-stack project','Build a WSGI task API with GET /tasks and POST /tasks; create a matching HTML interface. Preview is frontend-only.',{'app.py':'def application(environ,start_response):\n    raise NotImplementedError\n','index.html':'<h1>Task manager</h1>','app.js':'// Frontend logic','style.css':''}, [('List tasks','assert request("GET","/tasks")[0]==200'),('Create task','assert request("POST","/tasks",{"title":"Read"})[0]==201')]),
 'review':('Code review and refactoring','Refactor the duplicated price calculation into total(price, quantity, discount). Preserve behavior and reject negative quantities.',{'pricing.py':'def total(price, quantity, discount):\n    return price*quantity\n','REVIEW.md':'# Review findings\n'}, [('Preserve behavior','from pricing import total; assert total(10,2,0.1)==18'),('Validation','from pricing import total\ntry: total(10,-1,0)\nexcept ValueError: pass\nelse: raise AssertionError("negative quantity")')])}

def init(c):
    c.execute('CREATE TABLE IF NOT EXISTS engineering_progress(owner TEXT, project TEXT, files TEXT NOT NULL, result TEXT NOT NULL, updated REAL, PRIMARY KEY(owner,project))')

def catalog():
    return [dict(id=k,title=v[0],description=v[1],starter=v[2],milestones=[x[0] for x in v[3]]) for k,v in PROJECTS.items()]

def validate(files):
    if not isinstance(files,dict) or not 1<=len(files)<=20: raise ValueError('Expected 1–20 files')
    if any(not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}',n) or not isinstance(s,str) for n,s in files.items()): raise ValueError('Invalid filename or contents')
    if sum(len(s.encode()) for s in files.values())>40000: raise ValueError('Workspace exceeds 40 KB')

BOOT='''import sys, importlib.abc, importlib.util, io, json
class Loader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
 def find_spec(self, fullname, path=None, target=None):
  if fullname in sources: return importlib.util.spec_from_loader(fullname,self)
 def create_module(self,spec): return None
 def exec_module(self,module): exec(compile(sources[module.__name__],module.__name__+'.py','exec'),module.__dict__)
sys.meta_path.insert(0,Loader())
def request(method,path,body=None):
 from app import application
 from wsgiref.util import setup_testing_defaults
 env={}; setup_testing_defaults(env); data=json.dumps(body).encode() if body else b''
 env.update(REQUEST_METHOD=method,PATH_INFO=path,CONTENT_LENGTH=str(len(data)),CONTENT_TYPE='application/json'); env['wsgi.input']=io.BytesIO(data)
 status=[]
 def start(s,h,exc_info=None): status.append(int(s.split()[0]))
 response=b''.join(application(env,start)); return status[0],response
'''

def evaluate(key,files,execute=remote_runner.execute):
    validate(files); results=[]
    for title,case in PROJECTS[key][3]:
        marker=uuid.uuid4().hex
        if key=='frontend':
            lang='javascript'; code=files.get('app.js','')+'\n'+case+'\nconsole.log('+json.dumps(marker)+');'
        else:
            lang='python'; code='sources='+repr({n[:-3]:s for n,s in files.items() if n.endswith('.py')})+'\n'+BOOT
            if key=='sql': code+='import sqlite3\ndb=sqlite3.connect(":memory:")\ndb.executescript("CREATE TABLE orders(customer INTEGER, amount INTEGER); INSERT INTO orders VALUES(1,10),(1,20),(2,7);")\n'
            code+=case+'\nprint('+repr(marker)+')\n'
        status,out,_=execute(lang,code,''); passed=status=='finished' and out.strip().endswith(marker)
        results.append(dict(title=title,passed=passed,status=status,output=out.replace(marker,'')[:4000]))
    return dict(tests=results,completed=sum(r['passed'] for r in results),total=len(results))

def handle(c,h,path,p):
    action=path[0] if path else ''
    if action=='catalog' and h.command=='GET': return h.reply(catalog())
    me=user(c,h)
    if not me:return h.reply({'error':'Sign in required'},401)
    if action=='progress' and h.command=='GET':
        return h.reply([dict(project=k,files=json.loads(f),result=json.loads(r),updated=t) for k,f,r,t in c.execute('SELECT project,files,result,updated FROM engineering_progress WHERE owner=?',(me,))])
    if h.command=='POST' and action in ('save','test','run'):
        key=p.get('project'); files=p.get('files');
        if key not in PROJECTS:return h.reply({'error':'Unknown project'},404)
        validate(files)
        if action=='run':
            name=p.get('file',''); lang={'py':'python','js':'javascript'}.get(name.rsplit('.',1)[-1]); stdin=p.get('stdin','')
            if not lang or name not in files or not isinstance(stdin,str) or len(stdin)>8000:return h.reply({'error':'Choose a Python or JavaScript file; stdin max 8000 characters'},400)
            status,out,_=remote_runner.execute(lang,files[name],stdin);return h.reply(dict(status=status,output=out[:8000]))
        result=evaluate(key,files) if action=='test' else {}
        c.execute('INSERT INTO engineering_progress VALUES(?,?,?,?,?) ON CONFLICT(owner,project) DO UPDATE SET files=excluded.files,result=CASE WHEN engineering_progress.files=excluded.files AND excluded.result=\'{}\' THEN engineering_progress.result ELSE excluded.result END,updated=excluded.updated',(me,key,json.dumps(files,sort_keys=True),json.dumps(result),time.time()))
        return h.reply(result or {'saved':True})
    return h.reply({'error':'Unknown engineering route'},404)
