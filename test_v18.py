import unittest,sqlite3,json,time
import v18,platform_api
class Tests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');platform_api.init(self.c);v18.init(self.c);self.c.execute('create table jobs(id text,token text,data text)')
  self.addCleanup(self.c.close)
 def test_tiers(self):
  self.assertEqual([v18.tier(x) for x in [0,1200,1400,1600,1900,2100,2400,3000]],['Newbie','Pupil','Specialist','Expert','Candidate Master','Master','Grandmaster','Legend'])
 def test_stats(self):
  for i,status in enumerate(['accepted','wrong_answer','queued']):
   self.c.execute('insert into jobs values (?,?,?)',(str(i),'',json.dumps({'status':status})));self.c.execute('insert into submissions values (?,?,?,?,?,?,?)',(str(i),'a','q','python','',0,None))
  self.assertEqual(v18.stats(self.c)['q'],{'accepted':1,'total':2,'rate':50.0})
 def test_ast(self):self.assertEqual(v18.ast_signature('x=1'),v18.ast_signature('y=2'))
 def test_rating(self):
  self.c.execute('insert into contests values (?,?,?,?,?)',('c','round',0,60,'["q"]'));self.c.execute('insert into contest18 values (?,?)',('c',1))
  for n,status in [('a','accepted'),('b','wrong_answer')]:
   self.c.execute('insert into registrations values (?,?,?,?)',('c',n,0,0));self.c.execute('insert into jobs values (?,?,?)',(n,'',json.dumps({'status':status})));self.c.execute('insert into submissions values (?,?,?,?,?,?,?)',(n,n,'q','python','',10,'c'))
  self.assertEqual(v18.finalize(self.c,'c'),2);self.assertEqual(dict(self.c.execute('select name,rating from ratings18')),{'a':1216,'b':1184});self.assertRaises(ValueError,v18.finalize,self.c,'c')
