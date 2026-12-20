"""Negative and positive unit checks, without any new battles."""
from base import *
import copy,unittest
import statistics_diag as stats
import sample
import numpy as np
sys.path.insert(0,str(H))
import check
class DiagnosticTests(unittest.TestCase):
    def case(self,a,b):
        rows=[]
        for m in range(len(a)):
            for k in range(len(a[m])):
                cells={p:dict(net=v[m][k],end=80-v[m][k],win=True) for p,v in [('A',a),('B',b)]}
                rows.append(dict(m=m,k=k,cells=cells))
        return dict(rows=rows,suffix=[dict(h=2)]*len(a),t=0,first=[0,3,2],edit=[1]*len(a),supply=list(range(len(a))))
    def test_pair(self):
        for a,b in [([[1,3],[5,7]],[[0,2],[4,6]]),([[0,2],[0,2]],[[0,1],[1,0]]),
                    ([[1,9],[8,8],[7,6],[0,2]],[[9,1],[8,9],[1,5],[2,0]])]:
            z=stats.metrics(self.case(a,b))
            other=check.root(np.stack([a,b],axis=-1))
            for k,v in other.items():self.assertAlmostEqual(z[k],v)
        self.assertEqual(stats.metrics(self.case([[0,2],[0,2]],[[0,2],[0,2]]))['A_menu'],-1)
        self.assertAlmostEqual(z['noise_flip'],.5)
    def test_incomplete(self):
        q=self.case([[1,2],[3,4]],[[0,3],[9,5]])
        q['rows'][-1]['k']=0
        with self.assertRaises(AssertionError):stats.metrics(q)
        q['rows'].pop()
        with self.assertRaises(AssertionError):stats.metrics(q)
    def test_stratified(self):
        z=stats.intervals([dict(y=1),dict(y=3),dict(y=8)],['u','u','v'],dict(u=1,v=2))
        np.testing.assert_allclose(z['y'],[6,17/3,19/3])
        self.assertEqual(sample.apportion(dict(a=310,b=330,c=305),512),dict(a=168,b=179,c=165))
    def test_exclusions(self):
        self.assertTrue(sample.conflict({'native_counters':[['PetrifiedToad',0,False]]}))
        self.assertFalse(sample.conflict({'native_counters':[]}))
        self.assertEqual([sample.stage(a,t) for a,t in [(1,0),(1,1/3),(1,2/3),(2,.32),(2,1/3),(2,1)]],
            ['A1E','A1M','late','A2E','A2ML','A2ML'])
    def test_menu(self):
        import prepare
        x={'cards':[['A',False]]*3,'enchant':[[]]*3,'historical':[{'kind':'A'}]*3}
        z=[dict(adjacent=True,display=dict(kind='A',level=0,enchantments=[]),stored={'kind':'A'},historical_add=[{'kind':'A'}]) for i in range(3)]
        z.append(dict(adjacent=True,display=None,stored=None))
        self.assertEqual(prepare.check_menu(x,z),x['historical'])
        for field,value in [('adjacent',False),('historical_add',[]),('display',dict(kind='B',level=0))]:
            bad=copy.deepcopy(z)
            bad[0][field]=value
            with self.assertRaises(AssertionError):prepare.check_menu(x,bad)
if __name__=='__main__':unittest.main()
