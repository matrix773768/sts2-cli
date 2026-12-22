import unittest,hashlib
from pathlib import Path
from dispatch import run,rotate,hard
from paired import paired,read_rows
P=Path(__file__).resolve().parents[1]
Q=((0,3,6),(1,4),(2,5,8))
class Test(unittest.TestCase):
    def test_rotate(self):
        z=run(Q,[9],lambda x:[x],rotate,8)
        self.assertEqual([u[1] for u in z.probes],[2,1,0,5,4,3,8,6])
    def test_first(self):
        a=run(Q,[1],lambda x:[x%2],hard)
        self.assertEqual((a.at(1),a.at(2),a.at(32)),(None,5,5))
    def test_mask(self):
        paths=[]
        def ask(s):
            paths.append(s.history);return rotate(s)
        run(Q,[30],lambda x:[x],ask,4,False)
        self.assertTrue(all(v[1:]==(None,None,None) for v in paths[-1]))
    def test_feedback(self):
        z=run(Q,[2,8],lambda i:[i,i],rotate,2)
        self.assertEqual(z.probes[0][2],(.5,3/11,0))
    def test_reject(self):
        with self.assertRaises(ValueError):run(((1,),(1,),()),[9],lambda i:[0],hard)
        with self.assertRaises(ValueError):run(((),(),(1,)),[9],lambda i:[0],lambda s:1)
    def test_cost(self):
        z=run(Q,[9],lambda i:[i],rotate,3)
        with self.assertRaises(ValueError):z.at(4)
        self.assertEqual(len(z.probes),3)
    def test_missing(self):
        t=[('w',k,'i',m,'1') for k in range(3) for m in ('A','B')]
        for bad in (t[:-1],t+t,t[:-2]):
            with self.assertRaises(ValueError):paired(bad,'A','B',1,1)
    def test_unresolved(self):
        t=[('w',k,'i',m,'U' if m=='B' else '1') for k in range(3) for m in ('A','B')]
        d=paired(t,'A','B',1,1)
        self.assertEqual(d['delta_bounds_pp'],[-100,0]);self.assertNotIn('ci95_pp',d)
    def test_pilot(self):
        p=P/'reference'/'GRM-REUSE-PILOT'/'second'/'runs.csv'
        d=paired(read_rows(p,32),'net','rotate_net',16,32,B=200)
        self.assertEqual((d['A_correct'],d['B_correct'],d['positive']),(669,802,15))
        self.assertEqual((d['cells']['01'],d['cells']['10']),(203,70))
    def test_manifest(self):
        checked=set()
        for line in (P/'SHA256SUMS').read_text().splitlines():
            h,name=line.split('  ',1);p=(P/name).resolve()
            self.assertTrue(p.is_relative_to(P) and name not in checked)
            self.assertEqual(h,hashlib.sha256(p.read_bytes()).hexdigest());checked.add(name)
        self.assertIn('kit/dispatch.py',checked)
if __name__=='__main__':unittest.main()
