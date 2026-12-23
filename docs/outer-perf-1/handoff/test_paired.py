import unittest
from paired import summarize,capacity

def samples():
    return [dict(pair=str(i),order=o,arm=a,panel=str(i)*64,config=a.lower()*64,
                 semantics=str(4+i)*64,issued='128',qualified='127',unresolved='1',
                 seconds=str(t),audit='PASS')
            for i,o,times in [(1,'BC',(100,80)),(2,'CB',(200,160))]
            for a,t in zip('BC',times)]

class Check(unittest.TestCase):
    def test_speed(self):
        x=summarize(samples())
        self.assertEqual(x['overall']['speedup_pct'],25)
        self.assertAlmostEqual(x['overall']['B_rate'],254/300)
    def test_capacity(self):
        self.assertEqual(capacity('1.63')['total'],85580)
        self.assertEqual(capacity('2')['total'],97568)
        self.assertEqual(capacity('1.63',10)['total'],91448)
    def test_corruption(self):
        for k,v in [('panel','a'*64),('config','f'*64),('semantics','0'*64),
                    ('order','CB'),('seconds','0'),('seconds','NaN'),('audit','FAIL'),
                    ('issued','129'),('arm','B')]:
            with self.subTest(k=k):
                rows=samples()
                rows[1][k]=v
                with self.assertRaises(ValueError):
                    summarize(rows)
    def test_partial(self):
        for rows in [samples()[:-1],samples()[:2],samples()*2]:
            with self.assertRaises(ValueError):
                summarize(rows)
    def test_duplicate(self):
        rows=samples()
        for r in rows:r['panel']='5'*64
        with self.assertRaises(ValueError):
            summarize(rows)
    def test_nonfinite(self):
        for r in ['NaN','Inf','0','-5']:
            with self.assertRaises(ValueError):
                capacity(r)

if __name__=='__main__':
    unittest.main()
