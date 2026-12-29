"""Python low-level design challenges, evaluated by the existing judge."""
import ast
import json
import re
import time
import uuid
from platform_api import user

# Each contract has independent behavioral cases, not sample-output comparisons alone.
CHALLENGES = {
 'parking': ('Parking Lot','ParkingLot','capacity','park','leave', 'Park unique vehicles until capacity; leaving frees a slot.', [
  'x=ParkingLot(1); assert x.park("a") is True; assert x.park("b") is False',
  'x=ParkingLot(2); assert x.park("a") is True; assert x.park("a") is False; assert x.leave("a") is True; assert x.leave("a") is False']),
 'elevator': ('Elevator System','Elevator','floors','move','current', 'Start at floor zero. move(floor) returns whether the destination is valid; current() returns the floor.',[
  'x=Elevator(5); assert x.current()==0; assert x.move(4) is True; assert x.current()==4',
  'x=Elevator(3); assert x.move(-1) is False; assert x.move(3) is False; assert x.current()==0']),
 'atm': ('ATM','ATM','balance','withdraw','deposit','withdraw(amount) returns success without overdraft; deposit(amount) returns the updated balance. Reject nonpositive amounts.',[
  'x=ATM(100); assert x.withdraw(70) is True; assert x.withdraw(31) is False; assert x.deposit(20)==50',
  'x=ATM(10); assert x.withdraw(-5) is False; assert x.withdraw(10) is True; assert x.deposit(5)==5']),
 'splitwise': ('Splitwise','Splitwise','members','expense','balance','expense(payer, amount) splits equally among members; balance(member) is net credit (positive) or debt.',[
  'x=Splitwise(["a","b"]); x.expense("a",100); assert x.balance("a")==50; assert x.balance("b")==-50',
  'x=Splitwise(["a","b","c"]); x.expense("a",90); x.expense("b",30); assert x.balance("a")==50; assert x.balance("b")==-10; assert x.balance("c")==-40']),
 'booking': ('BookMyShow','Booking','seats','book','cancel','book(seat) and cancel(seat) return success; reject unknown seats and double bookings.',[
  'x=Booking(["A1","A2"]); assert x.book("A1") is True; assert x.book("A1") is False; assert x.book("B1") is False',
  'x=Booking(["A1"]); assert x.cancel("A1") is False; assert x.book("A1") is True; assert x.cancel("A1") is True; assert x.book("A1") is True'])}

CHALLENGES.update({'lru': ('LRU Cache', 'LRUCache', 'capacity', 'get', 'put', 'get(key) returns -1 when absent and marks hits recently used. put(key,value) inserts or updates and evicts the least recently used key when full.', ['x=LRUCache(2); x.put(1,10); x.put(2,20); assert x.get(1)==10; x.put(3,30); assert x.get(2)==-1 and x.get(3)==30', 'x=LRUCache(1); x.put(1,2); x.put(1,3); assert x.get(1)==3; x.put(2,4); assert x.get(1)==-1']), 'library': ('Library lending', 'Library', 'books', 'borrow', 'return_book', 'books is a list of unique book IDs. borrow(book,member) succeeds only for available books; return_book(book,member) succeeds only for the current borrower. Both return bool.', ['x=Library(["a"]); assert x.borrow("a","u") is True; assert x.borrow("a","v") is False; assert x.return_book("a","v") is False; assert x.return_book("a","u") is True', 'x=Library(["a"]); assert x.borrow("b","u") is False; assert x.return_book("a","u") is False']), 'wallet': ('Digital wallet', 'Wallet', 'balance', 'credit', 'debit', 'credit(amount) and debit(amount) return the updated balance. Nonpositive amounts and overdrafts raise ValueError without changing balance.', ['x=Wallet(10); assert x.credit(5)==15; assert x.debit(15)==0', 'x=Wallet(10)\ntry: x.debit(11)\nexcept ValueError: pass\nelse: raise AssertionError()\nassert x.credit(1)==11'])})

def init(c):
    c.execute('create table if not exists lld_submissions(id text primary key, owner text, challenge text, files text, result text, created real, published integer default 0)')

def catalog():
    return [dict(id=k,title=v[0],className=v[1],description=v[5],starter={'solution.py':f'class {v[1]}:\n    def __init__(self, {v[2]}):\n        pass\n','helpers.py':'# Add supporting classes here\n'}, methods=list(v[3:5])) for k,v in CHALLENGES.items()]

def analyze(files):
    classes=[]; warnings=[]
    for name,code in files.items():
        tree=ast.parse(code,filename=name)
        for n in ast.walk(tree):
            if isinstance(n,ast.ClassDef):
                methods=[m.name for m in n.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef))]
                classes.append(dict(name=n.name,methods=methods,bases=[ast.unparse(b) for b in n.bases]))
                if len(methods)>10: warnings.append(f'{n.name}: consider splitting responsibilities')
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.end_lineno-n.lineno>40: warnings.append(f'{name}:{n.lineno}: long method {n.name}')
    return dict(classes=classes,warnings=warnings,lines=sum(len(s.splitlines()) for s in files.values()),note='Static heuristics, not proof of SOLID compliance.')

def validate(files):
    if not isinstance(files,dict) or 'solution.py' not in files or not 1<=len(files)<=12: raise ValueError('Provide solution.py and up to 11 modules')
    for name,code in files.items():
        if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]*\.py',name) or not isinstance(code,str): raise ValueError('Invalid Python module')
    if sum(len(s.encode()) for s in files.values())>100000: raise ValueError('Workspace too large')

def evaluate(key,files,execute):
    validate(files); info=analyze(files); spec=CHALLENGES[key]
    # Modules are loaded in the isolated interpreter; no host-side execution.
    bootstrap='import sys, importlib.abc, importlib.util\n_sources='+repr({k[:-3]:v for k,v in files.items()})+'\nclass _Loader(importlib.abc.MetaPathFinder, importlib.abc.Loader):\n def find_spec(self, fullname, path=None, target=None):\n  if fullname in _sources: return importlib.util.spec_from_loader(fullname,self)\n def create_module(self,spec): return None\n def exec_module(self,module): exec(compile(_sources[module.__name__],module.__name__+".py","exec"),module.__dict__)\nsys.meta_path.insert(0,_Loader())\nfrom solution import '+spec[1]+'\n'
    results=[]
    for i,case in enumerate(spec[6]):
        marker=uuid.uuid4().hex
        status,out,_=execute('python',bootstrap+case+'\nprint('+repr(marker)+')\n','')
        results.append(dict(case=i+1,passed=status=='finished' and out.strip().endswith(marker),status=status))
    required=next((x for x in info['classes'] if x['name']==spec[1]),None)
    contract=bool(required and set(spec[3:5])<=set(required['methods']))
    return dict(tests=results,architecture=info,contract=contract,accepted=contract and all(r['passed'] for r in results))

def handle(c,h,path,p,execute):
    action=path[0] if path else ''; me=user(c,h)
    if action=='catalog' and h.command=='GET': return h.reply(catalog())
    if action=='community' and h.command=='GET' and len(path)==2:
        return h.reply([dict(id=i,owner=o,files=json.loads(f),result=json.loads(r)) for i,o,f,r in c.execute('select id,owner,files,result from lld_submissions where challenge=? and published=1 order by created desc limit 30',(path[1],))])
    if not me:return h.reply({'error':'Sign in required'},401)
    if action=='history' and h.command=='GET':
        return h.reply([dict(id=i,challenge=k,files=json.loads(f),result=json.loads(r),published=bool(b)) for i,k,f,r,b in c.execute('select id,challenge,files,result,published from lld_submissions where owner=? order by created desc limit 50',(me,))])
    if h.command=='POST' and action in ('run','submit'):
        key=p['challenge']; files=p['files']; result=evaluate(key,files,execute)
        if action=='submit':
            i=uuid.uuid4().hex; c.execute('insert into lld_submissions values(?,?,?,?,?,?,0)',(i,me,key,json.dumps(files),json.dumps(result),time.time())); result['id']=i
            if result.get('accepted') is True:
                import progression
                progression.award(c,me,'LLD',key,150)
        return h.reply(result)
    if h.command=='POST' and action=='publish':
        row=c.execute('select result from lld_submissions where id=? and owner=?',(p['id'],me)).fetchone()
        if not row or not json.loads(row[0])['accepted']:return h.reply({'error':'Accepted owned submission required'},403)
        c.execute('update lld_submissions set published=? where id=?',(int(bool(p.get('published',True))),p['id']));return h.reply({'ok':True})
    return h.reply({'error':'Unknown LLD route'},404)
