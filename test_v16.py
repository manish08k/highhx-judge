import unittest,sqlite3,json,arena,platform_api
class Tests(unittest.TestCase):
 def test_rename(self):self.assertEqual(arena.fingerprint('def f(a): return a+1'),arena.fingerprint('def g(b): return b+1'))
 def test_standings(self):
  c=sqlite3.connect(':memory:');platform_api.init(c);c.execute('create table jobs(id text, data text)');c.execute('insert into registrations values (?,?,?,?)',('c','u',100,0));
  self.addCleanup(c.close)
  for i,status in enumerate(['wrong_answer','accepted','accepted']):
   c.execute('insert into submissions values (?,?,?,?,?,?,?)',(str(i),'u','p','python','',160+i*60,'c'));c.execute('insert into jobs values (?,?)',(str(i),json.dumps({'status':status})))
  self.assertEqual(arena.standings(c,'c'),[{'name':'u','solved':1,'penalty':22}])
if __name__=='__main__':unittest.main()
