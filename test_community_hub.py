"""Real loopback regression checks; no production accounts, deployment or network writes."""
import json
import sqlite3
import time
import unittest
import urllib.error
import urllib.request
import uuid
from contextlib import closing

import test_performance_http as loopback

def uid(): return uuid.uuid4().hex

class CommunityHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loopback.HTTPTests.setUpClass.__func__(cls)
        with closing(sqlite3.connect(cls.db)) as c, c:
            c.execute('insert into user_profiles values (?,?,?,?,?,?)',('alice','alice_public','Alice Example','','private-address@example.invalid','bio'))
    call=classmethod(loopback.HTTPTests.call.__func__)

    def request(self,path,p=None,who=None,status=200):
        headers={'Authorization':'Bearer '+who} if who else {}
        code,data,_=self.call('/api/community/'+path,p,headers)
        self.assertEqual(code,status,(path,data))
        return data

    def make(self,kind='question',who='alice',**kwargs):
        data=dict(id=uid(),kind=kind,category='Algorithms',title='A test question',body='A public <script>example</script>',github='')
        data.update(kwargs)
        return self.request('post',data,who,201),data

    def test_01_public_routes_and_legacy(self):
        pid=uid()
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('insert into community values (?,?,?,?,?,?)',(pid,'alice','Existing post','Existing content','Algorithms',100))
        row=self.request('post/'+pid)
        self.assertEqual(row['kind'],'discussion')
        self.assertEqual(row['author']['handle'],'alice_public')
        self.assertNotIn('owner',row)
        self.assertNotIn('private-address',json.dumps(row))
        for path in ('/community/','/community','/community.html'):
            with urllib.request.urlopen(self.base+path) as r:
                self.assertEqual(r.status,200)
                self.assertIn('HIGHH Community',r.read().decode())
        with urllib.request.urlopen(self.base+'/community/post/'+pid+'/') as r:
            self.assertEqual(r.status,200)
            self.assertEqual(r.headers['X-Robots-Tag'],'noindex, follow')
        with urllib.request.urlopen(self.base+'/sitemap.xml') as r:
            body=r.read().decode()
            self.assertIn('/community/</loc>',body)
            self.assertNotIn('/community/post/',body)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(self.base+'/community/post/'+uid()+'/')
        self.assertEqual(error.exception.code,404)

    def test_02_issue_workflow_and_security(self):
        p=dict(id=uid(),kind='issue',category='Projects',title='GitHub issue',body='Question',github='https://github.com/example/repo/issues/12')
        self.request('post',p,status=401)
        post=self.request('post',p,'alice',201); pid=post['id']
        self.assertEqual(self.request('post',p,'alice')['id'],pid)
        self.request('post',{**p,'body':'different'},'alice',409)
        self.request('post',{**p,'github':'https://github.com.evil.invalid/u/r/issues/1','id':uid()},'alice',400)
        self.request('post',{**p,'github':'https://github.com/u/r?redirect=x','id':uid()},'alice',400)
        self.request('post',{**p,'github':'javascript:alert(1)','id':uid()},'alice',400)
        self.request('post',{**p,'github':'https://github.com/u/r','id':uid()},'alice',400)
        self.request('comment',{'post':pid,'id':uid(),'body':'guest','parent':None},status=401)
        answer=uid(); payload={'post':pid,'id':answer,'body':'Possible solution','parent':None}
        self.request('comment',payload,'bob')
        self.request('comment',payload,'bob')
        self.request('comment',{**payload,'body':'different'},'bob',409)
        reply=uid()
        self.request('comment',{'post':pid,'id':reply,'body':'Thanks','parent':answer},'alice')
        self.request('comment',{'post':pid,'id':uid(),'body':'bad','parent':uid()},'alice',404)
        rows=self.request('comments/'+pid)['items']
        self.assertEqual(len(rows),2)
        self.assertEqual(next(x for x in rows if x['id']==reply)['parent'],answer)
        self.request('status',{'post':pid,'state':'resolved','accepted':answer},'bob',403)
        self.request('status',{'post':pid,'state':'resolved','accepted':uid()},'alice',400)
        self.request('status',{'post':pid,'state':'resolved','accepted':answer},'alice')
        self.assertEqual(self.request('post/'+pid)['accepted'],answer)
        self.assertEqual(self.request('post/'+pid)['state'],'resolved')
        self.assertIn(pid,[x['id'] for x in self.request('feed?kind=issue&state=resolved')['items']])
        self.request('status',{'post':pid,'state':'open'},'alice')
        self.assertIsNone(self.request('post/'+pid)['accepted'])
        self.assertEqual(self.request('vote',{'post':pid,'value':1},'bob')['score'],1)
        self.assertEqual(self.request('vote',{'post':pid,'value':1},'bob')['score'],1)
        self.assertEqual(self.request('vote',{'post':pid,'value':-1},'bob')['score'],-1)
        self.assertEqual(self.request('vote',{'post':pid,'value':0},'bob')['score'],0)
        self.request('save',{'post':pid,'saved':True},'bob')
        self.assertIn(pid,[x['id'] for x in self.request('feed?saved=1',who='bob')['items']])
        self.request('feed?saved=1',status=401)
        self.request('hide',{'post':pid},'bob',403)
        self.request('report',{'post':pid,'reason':'spam'},'bob')
        self.assertEqual(self.call('/api/admin/community/reports')[0],403)
        code,reports,_=self.call('/api/admin/community/reports',headers={'x-admin-key':'test-admin-local-only'})
        self.assertEqual(code,200)
        self.assertTrue(any(r['post']==pid for r in reports))
        self.assertEqual(self.call('/api/admin/community/hide',{'post':pid},headers={'x-admin-key':'test-admin-local-only'})[0],200)
        self.request('post/'+pid,status=404)
        self.request('comments/'+pid,status=404)
        self.assertEqual(self.call('/api/upgrade/comments/'+pid)[0],404)
        self.assertNotIn(pid,[x['id'] for x in self.call('/api/upgrade/community')[1]])
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('select count(*) from community where id=?',(pid,)).fetchone()[0],1)
            self.assertEqual(c.execute('select count(*) from comments where post=?',(pid,)).fetchone()[0],2)

    def test_03_pagination_filters_and_comment_limit(self):
        ids=[uid() for _ in range(47)]; pid=ids[0]
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany('insert into community values (?,?,?,?,?,?)',[(x,'bob','Unique marker '+str(i),'text','Career',1000) for i,x in enumerate(ids)])
            c.executemany('insert into comments values (?,?,?,?,?,?)',[(uid(),pid,None,'alice','reply',1000) for _ in range(85)])
        got=[]; cursor=''
        while True:
            page=self.request('feed?category=Career&q=Unique%20marker'+('&cursor='+cursor if cursor else ''))
            self.assertLessEqual(len(page['items']),20)
            got.extend(x['id'] for x in page['items'])
            cursor=page['next']
            if not cursor: break
        self.assertEqual(len(got),47);self.assertEqual(set(got),set(ids))
        self.assertEqual(self.request('feed?category=Career&q=%25')['items'],[])
        self.request('feed?cursor=invalid',status=400)
        first=self.request('comments/'+pid); self.assertEqual(len(first['items']),40)
        second=self.request('comments/'+pid+'?cursor='+first['next'])
        third=self.request('comments/'+pid+'?cursor='+second['next'])
        self.assertEqual(len(set(x['id'] for page in (first,second,third) for x in page['items'])),85)

    def test_03b_comment_reporting_and_removal(self):
        post,_=self.make()
        pid=post['id']; mid=uid(); reply=uid()
        self.request('comment',{'post':pid,'id':mid,'body':'answer','parent':None},'bob')
        self.request('comment',{'post':pid,'id':reply,'body':'follow-up','parent':mid},'alice')
        self.request('status',{'post':pid,'state':'resolved','accepted':mid},'alice')
        self.request('hide-comment',{'post':pid,'comment':mid},'alice',403)
        self.request('report-comment',{'post':pid,'comment':mid,'reason':'abuse'},'alice')
        admin={'x-admin-key':'test-admin-local-only'}
        self.assertEqual(self.call('/api/admin/community/comment-reports')[0],403)
        code,rows,_=self.call('/api/admin/community/comment-reports',headers=admin)
        self.assertEqual(code,200)
        self.assertTrue(any(row['comment']==mid for row in rows))
        self.assertEqual(self.call('/api/admin/community/hide-comment',{'post':pid,'comment':mid},admin)[0],200)
        self.assertEqual([x['id'] for x in self.request('comments/'+pid)['items']],[reply])
        self.assertEqual(self.request('post/'+pid)['state'],'open')
        self.assertIsNone(self.request('post/'+pid)['accepted'])
        self.assertEqual(self.request('post/'+pid)['comments'],1)
        self.request('comment',{'post':pid,'id':uid(),'body':'hidden target','parent':mid},'alice',404)
        self.assertEqual([x['id'] for x in self.call('/api/upgrade/comments/'+pid)[1]],[reply])

    def test_04_post_quota_and_profile_share(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany('insert into community values (?,?,?,?,?,?)',[(uid(),'bob','rate test','x','Algorithms',int(time.time())) for _ in range(12)])
        self.request('post',dict(id=uid(),kind='discussion',category='Algorithms',title='rate',body='x',github=''),'bob',429)
        p,_=self.make(kind='profile',github='https://github.com/example')
        self.assertEqual(p['author']['handle'],'alice_public')
        self.assertEqual(self.request('post/'+p['id'])['kind'],'profile')
        self.request('hide',{'post':p['id']},'alice')
        self.request('post/'+p['id'],status=404)

if __name__=='__main__':
    unittest.main()
