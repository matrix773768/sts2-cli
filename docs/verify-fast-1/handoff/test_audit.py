from audit_sample import draw,miss
import unittest,math

class TestAudit(unittest.TestCase):
    def test_sizes(self):
        for n in [1,31,32,33,64,1024]:
            r=draw(list(map(str,range(n))),'b','a')
            self.assertEqual(len(set(r['random_only'])),(n+31)//32)
    def test_order(self):
        a=['a','b','c','α']
        self.assertEqual(draw(a,'b','s'),draw(a[::-1],'b','s'))
    def test_fail(self):
        for x in [[],['a','a'],[1],[' '],None]:
            with self.assertRaises(ValueError):
                draw(x,'b','s')
        with self.assertRaises(ValueError):
            draw(['a'],'b','s',0)
    def test_probability(self):
        for n in range(1,18):
            for k in range(n+1):
                for m in range(n+1):
                    self.assertAlmostEqual(miss(n,k,m),math.comb(n-m,k)/math.comb(n,k))
    def test_single_fault(self):
        self.assertAlmostEqual(miss(256,8,1),31/32)
    def test_all(self):
        self.assertEqual(draw(['a','b'],'b','s',1)['p_miss_random_only'],0)
if __name__ == '__main__':
    unittest.main()
