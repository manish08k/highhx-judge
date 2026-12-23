import unittest,sqlite3,json,datetime
import v20,platform_api
class Practice(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');platform_api.init(self.c);v20.init(self.c)
  self.addCleanup(self.c.close)
  self.c.executescript('CREATE TABLE problems(id text,data text);CREATE TABLE jobs(id text,data text);')
  for i,d in enumerate(('Easy','Medium','Hard')):
   self.c.execute('INSERT INTO problems VALUES (?,?)',(str(i),json.dumps(dict(title='Problem '+str(i),published=True,difficulty=d,tags=['array' if i==0 else 'graph'],companies=['Example'] if i==0 else []))))
  for i,state in enumerate(('accepted','wrong_answer')):
   self.c.execute('INSERT INTO jobs VALUES (?,?)',(str(i),json.dumps(dict(status=state))))
   self.c.execute('INSERT INTO submissions VALUES (?,?,?,?,?,?,?)',(str(i),'alice',str(i),'python','',int(datetime.datetime.now().timestamp()),None))
 def test_search_id(self):self.assertEqual(len(v20.catalog(self.c,query='0')),1)
 def test_search_name(self):self.assertEqual(len(v20.catalog(self.c,query='PROBLEM')),3)
 def test_difficulty(self):self.assertEqual(len(v20.catalog(self.c,difficulty='Hard')),1)
 def test_topic(self):self.assertEqual(len(v20.catalog(self.c,topic='graph')),2)
 def test_solved(self):self.assertEqual(v20.catalog(self.c,'alice',status='solved')[0]['id'],'0')
 def test_attempted(self):self.assertEqual(v20.catalog(self.c,'alice',status='attempted')[0]['id'],'1')
 def test_unsolved(self):self.assertEqual(v20.catalog(self.c,'alice',status='unsolved')[0]['id'],'2')
 def test_company(self):self.assertEqual(len(v20.catalog(self.c,company='example')),1)
 def test_acceptance(self):self.assertEqual([x['acceptance'] for x in v20.catalog(self.c)],[100,0,None])
 def test_rating(self):self.assertEqual([x['rating'] for x in v20.catalog(self.c)],[800,1400,2200])
 def test_solved_total(self):self.assertEqual(v20.dashboard(self.c,'alice')['solved'],1)
 def test_difficulty_stats(self):self.assertEqual(v20.dashboard(self.c,'alice')['difficulty'],{'Easy':1,'Medium':0,'Hard':0})
 def test_heatmap(self):self.assertEqual(sum(v20.dashboard(self.c,'alice')['heatmap'].values()),2)
 def test_streak(self):self.assertEqual(v20.dashboard(self.c,'alice')['streak'],1)
 def test_recent(self):self.assertEqual(len(v20.dashboard(self.c,'alice')['recent']),2)
 def test_topics(self):self.assertEqual(v20.dashboard(self.c,'alice')['topics']['array'],{'total':1,'solved':1})
 def test_needs_practice(self):self.assertEqual(v20.dashboard(self.c,'alice')['needs_practice'],['1'])
 def test_bookmark(self):
  self.c.execute("INSERT INTO practice20 VALUES ('alice','0',1,'note')");self.assertEqual(v20.dashboard(self.c,'alice')['bookmarks'],['0'])
 def test_privacy(self):self.assertEqual(v20.dashboard(self.c,'bob')['solved'],0)
