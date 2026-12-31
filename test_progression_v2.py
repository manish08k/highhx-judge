from contextlib import closing
import json, sqlite3, unittest
from types import SimpleNamespace
from unittest.mock import patch
import progression, platform_api, user_profiles, lld, projects, battles, v18, v9

class ProgressionTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:')
        for mod in (platform_api,user_profiles,lld,projects,battles,v18,v9,progression): mod.init(self.c)
        self.c.executescript('create table problems(id text primary key,data text);create table jobs(id text primary key,token text,data text);')
        self.c.execute("insert into users values ('alice','local','')")
    def tearDown(self):self.c.close()
    def submit(self,pid,sid,verdict='accepted',passed=40,created=100):
        self.c.execute('insert or ignore into problems values (?,?)',(pid,json.dumps({'difficulty':'Hard'})))
        result=dict(status=verdict,total=40,passed=passed)
        self.c.execute('insert into jobs values (?,?,?)',(sid,'t',json.dumps(result)))
        self.c.execute('insert into submissions values (?,?,?,?,?,?,?)',(sid,'alice',pid,'python','',created,None))
        return result
    def test_first_solve_and_replay(self):
        for i in range(3):progression.problem_reward(self.c,'alice','P',self.submit('P',str(i)))
        progression.sync(self.c,'alice');progression.sync(self.c,'alice')
        self.assertEqual(progression.profile(self.c,'alice')['total_xp'],100)
        self.assertEqual(progression.profile(self.c,'alice')['level'],2)
    def test_failed_not_rewarded(self):
        progression.problem_reward(self.c,'alice','P',self.submit('P','1','wrong_answer',39))
        progression.sync(self.c,'alice')
        self.assertEqual(progression.profile(self.c,'alice')['total_xp'],0)
    def test_all_existing_sources(self):
        self.submit('P','1')
        self.c.execute("insert into lld_submissions values ('l','alice','one','{}',?,0,0)",(json.dumps({'accepted':True}),))
        self.c.execute("insert into engineering_progress values ('alice','api','{}',?,0)",(json.dumps({'total':2,'completed':2}),))
        self.c.execute("insert into ratings18 values ('alice','c',1200,1)")
        self.c.execute("insert into learning values ('alice',(select id from lessons limit 1))")
        self.c.execute("insert into battle_match values ('b','alice','bob',1,'invite','P',0,10,0,0,'alice','finished',1,1,'accepted','wrong_answer')")
        progression.sync(self.c,'alice');progression.sync(self.c,'alice')
        self.assertEqual(progression.profile(self.c,'alice')['total_xp'],690)
    def test_streak_first_solve_only(self):
        for i in range(7):self.submit('P'+str(i),'s'+str(i),created=86400*i)
        progression.sync(self.c,'alice')
        self.assertEqual(progression.profile(self.c,'alice')['metrics']['Consistency']['xp'],100)
    def test_level_boundaries(self):
        for xp,l in [(0,1),(99,1),(100,2),(382,2),(383,3)]:self.assertEqual(progression.level(xp)['level'],l)
    def test_public_identity(self):
        self.c.execute("insert into user_profiles values ('alice','dev_alice','Alice','','private@example.com','')")
        progression.award(self.c,'alice','Problems','P',100)
        h=SimpleNamespace(command='GET',reply=lambda data,status=200:(data,status))
        with patch('platform_api.user',return_value=None):rows,status=progression.handle(self.c,h,['leaderboard'])
        self.assertEqual(status,200);self.assertEqual(rows[0]['display_name'],'Alice');self.assertEqual(rows[0]['handle'],'dev_alice')
        self.assertNotIn('email',rows[0]);self.assertNotIn('name',rows[0])
    def test_public_profile_and_legacy_identity(self):
        self.c.execute("insert into user_profiles values ('alice','dev_alice','Alice','','private@example.com','')")
        self.c.execute("insert into users values ('google_123','google','')")
        progression.award(self.c,'alice','Problems','P',100)
        h=SimpleNamespace(command='GET',reply=lambda data,status=200:(data,status))
        with patch('platform_api.user',return_value=None):
            data,status=progression.handle(self.c,h,['profile','dev_alice'])
            self.assertEqual(status,200)
            self.assertEqual(data['total_xp'],100)
            self.assertEqual(progression.handle(self.c,h,['profile','missing'])[1],404)
            self.assertEqual(progression.handle(self.c,h,['profile','google_123'])[0]['display_name'],'HIGHH member')
            self.assertEqual(progression.handle(self.c,h,['me'])[1],401)
    def test_client_cannot_grant_xp(self):
        h=SimpleNamespace(command='POST',reply=lambda data,status=200:(data,status))
        self.assertEqual(progression.handle(self.c,h,['me'])[1],405)
    def test_ledger_survives_database_backup(self):
        progression.award(self.c,'alice','Engineering','api',200)
        self.c.commit()
        with closing(sqlite3.connect(':memory:')) as clone, clone:
            self.c.backup(clone)
            self.assertEqual(progression.profile(clone,'alice')['total_xp'],200)
if __name__=='__main__':unittest.main()
