import os, sys, unittest
from runtime_pool import Pool

class RuntimePoolTests(unittest.TestCase):
    def test_reuse_and_recycle(self):
        p=Pool()
        cmd=[sys.executable,'-u','-c', 'import sys,json,os\nfor line in sys.stdin: print(json.dumps([["finished",str(os.getpid()),None,0] for _ in json.loads(line)]),flush=True)']
        try:
            a=p.execute(cmd,os.environ,[['x','']],5)
            b=p.execute(cmd,os.environ,[['y','']],5)
            self.assertEqual(a,b)
            p.local.worker.count=256
            c=p.execute(cmd,os.environ,[['z','']],5)
            self.assertNotEqual(a,c)
        finally: p.close()
    def test_failure(self):
        p=Pool()
        try:
            with self.assertRaises(Exception): p.execute([sys.executable,'-c','pass'],os.environ,[['x','']],2)
            self.assertFalse(p.workers)
        finally: p.close()
