"""Public-only policy unit checks, including unsupported menus and duplicate coordinates."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'engine'))
from OuterRoute.policy import P2,HP,GOLD,POT,RATE,split,terminal,checked,DATA

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy=P2()
        self.q=dict(step=18,after=False,boss="THE_KIN_BOSS",seen=[],mask=0,
            public=dict(hp=62,max=80,act=1,floor=15,region="Overgrowth",pos=[2,15],belt=2,
                        potions=[],gold=150,monster_visits=0,elite_visits=0),
            nodes=[[[2,15],"RestSite",[]],[[2,15],"RestSite",[2]],[[3,16],"Boss",[]]],
            legal=['masked','Rest','Smith','DiscardPotion'],
            decision=dict(kind='rest',base=2,candidates=[dict(id=1,action='Rest',projection=dict(hp=80)),
                                                       dict(id=2,action='Smith',projection=dict(hp=62))]))
    def test_digest(self):
        with self.assertRaises(ValueError):checked(DATA/'tags.json','0'*64)
    def test_fallback(self):
        q=self.q
        q['public']['hp']=80
        self.assertEqual(self.policy.decide(q)[0],2)
        q['public']['hp']=62
        q['decision']['candidates'][1]['projection']=None
        self.assertEqual(self.policy.decide(q)[1]['reason'],'unsupported')
        q['mask']=1
        with self.assertRaises(ValueError):self.policy.decide(q)
    def test_binding(self):
        q=self.q
        base=self.policy.decide(q)
        self.assertEqual(base[1]['reason'],'planned')
        self.assertIn(base[0],[1,2])
        q['nodes'][0][0]=[1,15]
        self.policy.begin()
        self.assertEqual(self.policy.decide(dict(q,seed=123,hidden_deck=['foo'])),base)
        self.policy._scores=lambda q,c:[.5,.5]
        self.assertEqual(self.policy.decide(q)[0],2)
        q['decision']['kind']='smith'
        with self.assertRaises(ValueError):self.policy.decide(q)
    def test_marginals(self):
        state=[.41,1.3,131.,1.065]
        i,m=split(*state)
        self.assertAlmostEqual(sum(m),1.)
        for x,g in zip(state,[HP,POT,GOLD,RATE]):
            self.assertAlmostEqual(x,g[i]@m)
        self.assertTrue(np.all(terminal(2,80)==1.))
    def test_pools(self):
        draws=self.policy.pools.sequence('Hive','Elite',('ENTOMANCER_ELITE','DECIMILLIPEDE_ELITE'))
        self.assertEqual(draws[0],(('INFESTED_PRISMS_ELITE',1.),))
        self.assertEqual(len(draws[1]),2)
if __name__=='__main__':unittest.main()
