import unittest
from demo import run
from cards import Card,Recall,review
from project import project

class Handoff(unittest.TestCase):
    def test_demo(self):
        x=run()
        self.assertEqual(x['原流程'],x['快照'])
    def test_candidate(self):
        card=Card('a','v1','hint','detail','proof')
        self.assertFalse(Recall('按需').step(card,'v1','启动'))
        self.assertFalse(Recall('按需').step(review(card,False,'proof'),'v1','启动'))
    def test_wrong_ticket(self):
        with self.assertRaisesRegex(ValueError,'工单'):
            project([dict(rev=i,source='sample',set=dict(ticket=str(i))) for i in (1,2)])
    def test_no_source(self):
        with self.assertRaisesRegex(ValueError,'出处'):
            project([dict(rev=1,set={})])
