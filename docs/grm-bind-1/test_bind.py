"""Small read-only regression checks in the project venv."""
from local import *
from judge import earned,bundle,routing
from arithmetic import four
from trace_twin import structure
import check,scalar,unittest
class Integrity(unittest.TestCase):
 def test_dropped(self):
  with self.assertRaises(ValueError):check.paired({1:[True]*4},{})
  with self.assertRaises(ValueError):check.paired({1:[True]*4},{1:[1]*4})
  x=check.paired({0:[True]*4},{0:[True]*3+[None]})
  self.assertEqual((x['technical'],x['delta_lower'],x['delta_upper']),(1,-1,0))
 def test_order(self):
  records=earned('primary');self.assertEqual(four(records),2048)
  records[0],records[1]=records[1],records[0]
  with self.assertRaises(AssertionError):four(records)
 def test_meter(self):
  q,w,y=earned('primary')[0]
  columns=scalar.columns(w);c=[0,1,17,2,4,17,16,10,46]
  self.assertEqual(scalar.replay(q,columns,7,c[:5])[0],1)
  self.assertEqual(scalar.replay(q,columns,8,c)[:2],(0,43))
  self.assertEqual(scalar.replay(q,columns,8,c[:-2]+[46])[0],4)
  self.assertEqual(scalar.replay(q,columns,8,[])[0],9)
  self.assertEqual(scalar.replay(q,columns,8,[10])[0],3)
  self.assertEqual(scalar.replay(q,columns,8,[5])[0],1)
  self.assertEqual(scalar.replay(q,columns,0,[41]*17)[0],10)
  self.assertEqual(scalar.replay(q,columns,0,[38]*8)[0],7)
 def test_certificate(self):
  self.assertTrue(structure((0,1,17,2,4,17,16,10,46),8,1)[0])
  self.assertTrue(structure((1,0,17,4,2,17,16,10,46),8,1)[0])
  self.assertFalse(structure((0,1,17,2,4,17,16,11,46),8,1)[0])
  self.assertFalse(structure((2,4,17,26,10,46),6,1)[0])
  self.assertFalse(structure((2,4,17,1,17,39,34,22,3,27,22,11,46),18,2)[0])
 def test_replacement(self):
  sheet=routing('symbol')
  for tag in ['clean','twin']:
   b=dict((m,(h,z))for m,h,z in bundle('symbol',('primary',5,16384,64,tag),sheet,True))
   h,z=b['BS']
   self.assertEqual(int(h.sum()),57344 if tag=='clean'else 28672)
   self.assertEqual(list(z[0]['answer'][:4]),[43,47,54,54]if tag=='clean'else[47,43,54,54])
   self.assertFalse(b['T'][0].reshape(7,2048,4).all(2).any())
 def test_key(self):
  for name in ['../sealed','sealed/private.gz','train/DV/L6/u00000.pt','challenge','sealed/L6.gz']:
   with self.assertRaises(AssertionError):parent(name)
 def test_cases(self):
  for i,z in js(X/'examples.json').items():
   self.assertEqual(z['rows'],earned('primary')[int(i)*4:int(i)*4+4])
   for row in z['observed']:
    for x,raw_ops,answer,status,paid in zip(z['rows'],row['operations'],row['answer'],row['status'],row['paid'],strict=True):
     q,w,y=x
     ops=[B.OPS.index(t)for t in raw_ops.split()]
     b,r,c,_=scalar.replay(q,scalar.columns(w),64,ops,answer)
     self.assertEqual((b,r,c[0]),(status,answer,paid))
 def test_source(self):
  for l in range(6):
   dev=dataset(f'dev{l}');retro=dataset(f'retro{l}')
   self.assertEqual((len(dev),len(retro)),(8192,256))
   self.assertEqual(earned(f'retro{l}'),retro[:128])
   self.assertEqual(earned(f'dev{l}'),dev)
   self.assertFalse(set(raw(sorted(w))for q,w,y in dev).intersection(raw(sorted(w))for q,w,y in retro))
 def test_dates(self):
  a=[js(X/(k+'.json'))['at']for k in ['plan','freeze','alignment','analysis-lock','reveal','recount','twin-lock']]
  self.assertEqual(a,sorted(a))
if __name__=='__main__':unittest.main()
