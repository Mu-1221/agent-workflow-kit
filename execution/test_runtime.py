from runtime import Runtime,parallel
import json,unittest,tempfile
from pathlib import Path

class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'db'
        self.r=Runtime(self.path)
        self.addCleanup(self.r.db.close)
        self.answers=[['doc'],[1]]
        self.calls=[]
    def model(self,prompt,cap):
        self.calls.append(prompt)
        return dict(Answer=json.dumps(self.answers.pop(0)),InputTokens=3,OutputTokens=4)
    def plan(self):
        return dict(key='x',goal='solve',materials={'doc':('public','excerpt'),'other':('skip','unselected')},
            model=self.model,cap=10,validate=lambda a:None if a==[1] else 'wrong',
            checker=lambda a:{'pass':a==[1],'evidence':'equal'})
    def go(self):
        self.r.budget(3,30)
        return self.r.run(**self.plan())
    def test_selected(self):
        self.assertEqual(self.go()['state'],'review')
        self.assertNotIn('unselected',self.calls[1])
        self.assertIn('excerpt',self.calls[1])
    def test_repair(self):
        self.answers.insert(1,[0])
        self.assertEqual(self.go()['state'],'review')
        self.assertIn('Fix: wrong',self.calls[2])
        self.assertEqual(self.r.handoff()['research'],['x'])
    def test_exhaust(self):
        self.answers=[['doc'],[0],[0]]
        self.assertEqual(self.go()['state'],'failed')
        self.assertEqual(len(self.calls),3)
    def test_unauthorized(self):
        self.answers=[['unknown']]
        self.assertEqual(self.go()['state'],'error')
        self.assertEqual(len(self.calls),1)
    def test_budget(self):
        self.r.budget(2,11)
        with self.assertRaisesRegex(ValueError,'budget'):self.r.run(**self.plan())
        self.assertEqual(len(self.calls),1)
    def test_unknown(self):
        self.answers=[]
        with self.assertRaises(IndexError):self.go()
        self.assertEqual(self.go()['state'],'error')
        self.assertEqual(self.r.handoff()['usage']['reserved_or_used'],10)
    def test_restart(self):
        self.go()
        reopened=Runtime(self.path)
        self.addCleanup(reopened.db.close)
        self.assertEqual(reopened.handoff()['jobs'][0]['next'],'owner review')
        reopened.run(**self.plan())
        self.assertEqual(len(self.calls),2)
    def test_deps(self):
        self.r.add('parent','upstream')
        self.r.budget(2,30)
        with self.assertRaisesRegex(ValueError,'dependency'):self.r.run(**self.plan(),deps=['parent'])
        self.assertFalse(self.calls)
    def test_parallel(self):
        self.r.budget(4,40)
        def worker(q,cap):
            return dict(Answer='["doc"]' if 'Select 1-3' in q else '[1]',InputTokens=3,OutputTokens=5)
        jobs=parallel(self.path,[dict(self.plan(),key=k,model=worker) for k in 'ab'])
        self.assertTrue(all(j['state']=='review' for j in jobs))
        self.assertEqual(self.r.handoff()['usage']['calls'],4)
    def test_interrupt(self):
        self.r.add('x','demo')
        self.r.budget(3,30)
        self.r.reserve('x',1,10)
        self.assertIn('never resend',self.r.handoff()['jobs'][0]['next'])
if __name__=='__main__':unittest.main()
