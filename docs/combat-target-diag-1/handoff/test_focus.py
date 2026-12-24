import unittest
from focus_reference import classify
def hit(a,legal="ABC"):
    return dict(kind="ordinary",target=a,legal=list(legal))
def ev(k):return dict(kind=k)
A,B,C=map(hit,"ABC")
class TestFocus(unittest.TestCase):
    def test_hold(self):self.assertTrue(classify([A,A])['F'])
    def test_switch(self):
        q=classify([A,B])
        self.assertEqual((q['F'],q['F1']),(False,True))
    def test_return(self):
        q=classify([A,B,A])
        self.assertEqual((q['returns'],q['F1']),(1,False))
    def test_death(self):self.assertTrue(classify([A,hit("B","BC")])['F'])
    def test_forced_does_not_reset(self):
        self.assertFalse(classify([A,B,hit("C","AC"),hit("A","AC")])['F1'])
    def test_observation(self):
        for k in ("turn","reveal"): self.assertTrue(classify([A,ev(k),B])['F'])
    def test_rebuild(self):
        for k in ("known_draw","replan"):self.assertFalse(classify([A,B,ev(k),C])['F1'])
    def test_exception(self):
        for k in ("area","special"): self.assertTrue(classify([A,ev(k),A])['F'])
    def test_unknown(self):
        self.assertIsNone(classify([A,ev("unknown"),B])['F1'])
        self.assertIsNone(classify([])['F'])
    def test_illegal(self):
        with self.assertRaises(ValueError):classify([hit("A","BC")])
    def test_distinct_instances(self):
        ids=["enemy#1","enemy#2"]
        self.assertFalse(classify([hit(i,ids) for i in ids])['F'])
if __name__=="__main__":unittest.main()
