import unittest,math
from compare import compare,metrics
class Check(unittest.TestCase):
    r=dict(root='a',model='one',act=1,skip=1,L=1,y=[1,0,1,0],p=[.1,.1,.1,.1])
    def test_tie(self):
        o=metrics([self.r])
        self.assertEqual(o['rank_card'],.5)
        self.assertEqual(o['rank_skip'],.5)
        self.assertEqual(o['saved'],1)
        self.assertEqual(o['fixed_L_gate'],0)
        self.assertEqual(o['rmse0'],o['rmse'])
        self.assertEqual(o['discordant_pairs'],4)
    def test_order(self):
        o=metrics([dict(self.r,p=[1,0,1,0])])
        self.assertEqual(o['rmse'],0)
        self.assertEqual(o['rank_all'],1)
    def test_split(self):
        u=dict(self.r,root='b',L=0,act=2,p=[0,1,0,0])
        o=compare([self.r,u])['one']
        self.assertEqual(o['both']['net'],0)
        self.assertEqual(o['act2']['lost'],1)
        self.assertEqual(o['both']['fixed_L_gate'],0)
    def test_invariants(self):
        for batch in [[self.r,self.r],[self.r,dict(self.r,model='two',L=0)],
                      [self.r,dict(self.r,p=[1,math.nan,1,1])],[self.r,dict(self.r,root='b',model='two')]]:
            with self.assertRaises(AssertionError):compare(batch)
    def test_equal_outcomes(self):
        o=metrics([dict(self.r,y=[0]*4)])
        self.assertIsNone(o['rank_all'])
        self.assertEqual(o['n_all'],0)
