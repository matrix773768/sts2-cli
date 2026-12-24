"""Deterministic arithmetic checks on tiny invented panels, never written into research data."""
import unittest
import deepstat as ds
from recalc import compute
def row(i,hp,base,layer='P',K=1):
 def obs(x):return [x,int(x>0),0,1,1,20,str(x),str(i)]
 lines=[]
 for j in range(K):
  if hp is not None:lines.append([j,['Carry'],obs(hp)])
  if base is not None:lines.append([j,['Width'],obs(base)])
 a=dict(i=i,ancestor=i,stratum=layer,data=lines)
 a['_']=ds.as_grid(a)
 return a
def sample(panel,k=1):
 r=ds.pair(panel,'fight','Carry','Width',k,241224313,True)
 compute({'fight':panel},r)
 return r
class TestClusters(unittest.TestCase):
 def test_repeated_samples(self):
  cases=[row(0,14,6),row(2,0,2)]
  a=sample(cases);b=sample([cases[0]]*8+cases[1:]);c=sample([row(0,14,6,K=8),row(2,0,2,K=8)],8)
  for t in (a,b,c):
   self.assertEqual((t['n'],t['hp'],t['win']),(2,3,-0.5))
   self.assertEqual((t['lo975'],t['hi975']),(-2,8))
   self.assertAlmostEqual(t['lossB']-t['lossA'],t['hp'])
  self.assertEqual((a['pairs'],b['pairs'],c['pairs']),(2,9,16))
 def test_design_weights(self):
  v=sample([row(0,5,1),row(0,7,1),row(2,1,0),row(1,0,1,'L')])
  self.assertEqual(v['n'],3);self.assertEqual(v['hp'],1)
  self.assertEqual((v['gain'],v['drop'],v['same']),(1,1,2))
 def test_unresolved(self):
  v=sample([row(0,None,2),row(0,2,2),row(2,1,1)])
  self.assertEqual((v['pairs'],v['unknown'],v['hp']),(2,1,0))
  self.assertEqual((v['winMin'],v['winMax']),(-.25,.25))
 def test_duplicate_condition(self):
  v=row(7,5,8);v['data']+=v['data']
  with self.assertRaises(AssertionError):ds.as_grid(v)
if __name__=='__main__':unittest.main()
