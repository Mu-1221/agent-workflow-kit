import unittest
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from queue_core import Queue

def check(x):
    return {'pass': x==[1], 'evidence':'expected [1]'}

class Test(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'jobs.db'
        self.q=Queue(self.path)
        self.addCleanup(self.q.db.close)
        self.q.add('a','exact')
    def test_dependency(self):
        q=self.q
        q.add('b','next',['a'])
        q.verify('a',[1],check)
        with self.assertRaises(ValueError):q.verify('b',[1],check)
        q.control('a','accept','checked')
        self.assertEqual(q.verify('b',[1],check)['state'],'review')
    def test_conflict(self):
        self.q.add('a','exact')
        with self.assertRaises(ValueError):self.q.add('a','changed')
        with self.assertRaises(KeyError):self.q.add('x','task',['x'])
    def test_pause(self):
        q=self.q
        q.control('a','pause')
        with self.assertRaises(ValueError):q.verify('a',[1],check)
        q.control('a','resume')
        q.control('a','cancel')
        with self.assertRaises(ValueError):q.verify('a',[1],check)
    def test_return(self):
        q=self.q
        self.assertEqual(q.verify('a',[0],check)['state'],'failed')
        with self.assertRaises(ValueError):q.control('a','accept','bad')
        q.control('a','return','wrong value')
        with self.assertRaises(ValueError):q.verify('a',[1],check)
    def test_error(self):
        self.assertEqual(self.q.verify('a',[],lambda _:1/0)['state'],'error')
    def test_incomplete(self):
        self.assertEqual(self.q.verify('a',[],lambda _:{'pass':True})['state'],'error')
    def test_interrupted(self):
        with self.assertRaises(KeyboardInterrupt):
            self.q.verify('a',[],lambda _:(_ for _ in ()).throw(KeyboardInterrupt()))
        self.q.control('a','interrupt','verified dead')
        self.assertEqual(self.q.verify('a',[],check)['state'],'error')
    def test_limits(self):
        for value in ['x'*65537,float('nan')]:
            with self.assertRaises(ValueError):self.q.verify('a',value,check)
    def test_concurrency(self):
        calls=[]
        def run(_):
            q=Queue(self.path)
            try:q.verify('a',[1],lambda x:calls.append(1) or check(x))
            finally:q.db.close()
        with ThreadPoolExecutor(4) as pool:list(pool.map(run,range(8)))
        self.assertEqual(len(calls),1)
    def test_review(self):
        self.q.verify('a',[1],check)
        with self.assertRaises(ValueError):self.q.control('a','accept')
if __name__=='__main__':unittest.main()
