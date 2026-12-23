import unittest, sqlite3, json
import v21, v20, platform_api
class Analytics(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');platform_api.init(self.c);v20.init(self.c)
  self.addCleanup(self.c.close)
  self.c.executescript('CREATE TABLE jobs(id text,data text);CREATE TABLE problems(id text,data text);')
  self.c.execute('INSERT INTO problems VALUES (?,?)',('p',json.dumps(dict(title='Example',published=True,difficulty='Easy'))))
  for i,owner,lang,status in [('1','alice','python','accepted'),('2','alice','cpp','wrong_answer'),('3','bob','python','accepted')]:
   self.c.execute('INSERT INTO submissions VALUES (?,?,?,?,?,?,?)',(i,owner,'p',lang,'code',1,None));self.c.execute('INSERT INTO jobs VALUES (?,?)',(i,json.dumps(dict(status=status,results=[dict(elapsed_ms=12,memory_bytes=100)]))))
 def test_owner(self):self.assertEqual(len(v21.submissions(self.c,'alice')),2)
 def test_language(self):self.assertEqual(len(v21.submissions(self.c,'alice',language='cpp')),1)
 def test_status(self):self.assertEqual(len(v21.submissions(self.c,'alice',status='accepted')),1)
 def test_problem(self):self.assertEqual(v21.submissions(self.c,'alice',problem='other'),[])
 def test_code(self):self.assertEqual(v21.submissions(self.c,'alice')[0]['code'],'code')
 def test_elapsed(self):self.assertEqual(v21.distribution(v21.submissions(self.c,'alice'))['elapsed_ms']['median'],12)
 def test_memory(self):self.assertEqual(v21.distribution(v21.submissions(self.c,'alice'))['memory_bytes']['median'],100)
 def test_empty(self):self.assertIsNone(v21.distribution([])['memory_bytes']['median'])
 def test_random(self):self.assertEqual(v21.random_problem(self.c,'alice')['id'],'p')
 def test_random_empty(self):self.assertIsNone(v21.random_problem(self.c,'alice',difficulty='Hard'))
