import unittest,itertools,random
from policy import decide,audit,choose
class Parts(unittest.TestCase):
    def test_policy(self):
        for i,b,p,n,e in itertools.product([0,1199,1200,1201,99999],[False,True],[False,True],[0,1,2,3],[None,0,14399,14400,14401]):
            rules=[(p,'paused'),(b,'busy'),(i<1200,'active'),(n>1,'quota'),(e!=None and e<14400,'cooldown'),(True,'run')]
            self.assertEqual(decide(i,b,p,n,e),next(v for ok,v in rules if ok))
        for j in range(5):
            for x in ([0,1,None,'',[]] if j in (1,2) else [-1,True,False,1.0,'1',[]]):
                args=[1200,True,True,3,None]
                args[j]=x
                self.assertEqual(decide(*args),'invalid')
    def test_audit(self):
        self.assertEqual(audit(iter([('a',10**15,'done')])),{'a':['gap']})
        rng=random.Random(27)
        for _ in range(2000):
            rows=[(rng.choice('ABC'),rng.randrange(1,7),rng.choice(['pending','done'])) for i in range(rng.randrange(32))]
            expected={}
            for k in set(r[0] for r in rows):
                ns=[n for a,n,s in rows if a==k]
                c=[]
                if len(set(ns))!=len(ns):c.append('duplicate')
                if sorted(set(ns))!=list(range(1,max(ns)+1)):c.append('gap')
                if any(a==k and s=='pending' for a,n,s in rows):c.append('unknown')
                if c:expected[k]=c
            self.assertEqual(audit(iter(rows)),expected)

    def test_choice(self):
        def stream():
            yield 'A','放下','x'
            yield 'A','起意','old'
            yield 'B','续想','v'*500
            yield 'C','起意',' now '
            raise AssertionError('overread')
        self.assertEqual(choose(stream()), [('B','v'*360),('C','now')])
