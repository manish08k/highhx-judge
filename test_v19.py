import unittest, subprocess, sys, os, tempfile, pathlib, json, urllib.request, time, socket, shutil
from judge import compare
class Integration(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(); root=pathlib.Path(cls.tmp.name)/'app'; shutil.copytree(pathlib.Path(__file__).parent,root,ignore=shutil.ignore_patterns('*.sqlite3','__pycache__','node_modules'))
  cls.sandbox=sys.platform=='linux' and os.geteuid()==0 and bool(shutil.which('gcc') and shutil.which('prlimit'))
  extra={}
  if cls.sandbox:
   os.chmod(cls.tmp.name,0o755)
   jail=str(pathlib.Path(cls.tmp.name)/'jail');subprocess.run(['gcc','-O2',str(root/'sandbox'/'jail.c'),'-o',jail],check=True)
   extra={'HIGHHX_SANDBOX':'container','HIGHHX_JAIL':jail,'HIGHHX_RUNNER':str(root/'sandbox'/'runner.py')}
  with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  cls.url=f'http://127.0.0.1:{port}';cls.proc=subprocess.Popen([sys.executable,'server.py'],cwd=root,env={**os.environ,**extra,'API_PORT':str(port),'HIGHHX_TRUSTED_LOCAL':'1'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  for _ in range(100):
   try:cls.req('problems');break
   except OSError:time.sleep(.05)
  cls.token=cls.req('platform/register',{'name':'testuser','password':'testpassword'})['token']
 @classmethod
 def tearDownClass(cls):cls.proc.terminate();cls.proc.wait();cls.tmp.cleanup()
 @classmethod
 def req(cls,path,data=None,token=None):
  req=urllib.request.Request(cls.url+'/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+(token or '')});return json.load(urllib.request.urlopen(req,timeout=15))
 def runjob(self,code,action='submit',**extra):
  if not self.sandbox:self.skipTest('code execution needs the Linux sandbox')
  j=self.req(action,dict(problem_id='two-sum',language='python',code=code,**extra),self.token)
  for _ in range(1000):
   r=self.req('check/'+j['id']+'/'+j['token']);
   if r['status'] not in ('queued','running'):return r
   time.sleep(.05)
  self.fail('Job timed out')
 def test_catalog(self):
  p=self.req('problems');self.assertGreater(len(p),10);self.assertTrue(all(not c['hidden'] for q in p for c in q['cases']))
 def test_submission(self):
  code='class Solution:\n def twoSum(self,nums,target):\n  for i,x in enumerate(nums):\n   for j in range(i+1,len(nums)):\n    if x+nums[j]==target:return [i,j]'
  r=self.runjob(code);self.assertEqual(r['status'],'accepted');self.assertEqual(r["passed"],r["total"]);self.assertTrue(all('input' not in x for x in r['results'] if x['hidden']));self.assertTrue(any(x['code']==code for x in self.req('v18/submissions',token=self.token)))
 def test_wrong(self):self.assertEqual(self.runjob('class Solution:\n def twoSum(self,*a):return []','run')['status'],'wrong_answer')
 def test_runtime(self):self.assertEqual(self.runjob('class Solution:\n def twoSum(self,*a):raise ValueError("bad")','run')['status'],'runtime_error')
 def test_custom(self):self.assertEqual(self.runjob('class Solution:\n def twoSum(self,*a):return [0,1]','run',custom_cases=[{'input':'[[1,2],3]','output':'[0,1]'}]*2)['passed'],2)
 def test_float(self):self.assertTrue(compare('1.0000001','1','float'));self.assertFalse(compare('1 2','1','float'))
 def test_home(self):self.assertEqual(urllib.request.urlopen(self.url+'/').status,200)
