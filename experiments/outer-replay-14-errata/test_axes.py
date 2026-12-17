"""Regression tests use equal length, non-interchangeable axes and known off-diagonal cells."""
import unittest
import numpy as np
from correct import observations,normalize,SOURCE,manifest_checks

class AxesTest(unittest.TestCase):
    def test_asymmetric(self):
        w,a,b,p,k=np.indices((2,2,2,4,3))
        y=10000*w+1000*a+100*b+10*p+k
        dead=((2*a+b+3*k+p)%4==1)
        for source in SOURCE:
            x,d=normalize(source,y,dead)
            for fold in (0,1):
                for enemy in (0,1):
                    ij=(enemy,fold) if source=='RP13A.observed12' else (fold,enemy)
                    np.testing.assert_array_equal(x[:,fold,enemy],y[:,ij[0],ij[1]])
                    np.testing.assert_array_equal(d[:,fold,enemy],dead[:,ij[0],ij[1]])
        fixed,flag=normalize('RP13A.observed12',y,dead)
        self.assertEqual(fixed[0,1,0,0,0],100)
        self.assertTrue(flag[0,1,0,0,0])
        self.assertFalse(dead[0,1,0,0,0])
        self.assertNotEqual(fixed[0,1,0,0,0],y[0,1,0,0,0])
        with self.assertRaises(KeyError):normalize('unknown',y,dead)
        with self.assertRaises(ValueError):normalize('RP13A.observed12',y,dead[0])

    def test_real(self):
        manifest_checks()
        world,y,dead=observations('RP13A.observed12')
        self.assertEqual(world[0],1841400000)
        self.assertEqual(y[0,1,0,0].tolist(),[37,38,40,35,40,47,36,64])
        self.assertEqual(y[0,0,1,0].tolist(),[80,80,80,55,80,80,80,80])
        self.assertFalse(np.array_equal(dead[0,1,0,0],dead[0,0,1,0]))
        for name in ('RP12.panel','RP13B.held','RP13B.transfer'):
            w,z,d=observations(name)
            path,loss,_=SOURCE[name]
            with np.load(path) as src:
                for key,actual in [('world',w),(loss,z),('dead',d)]:
                    np.testing.assert_array_equal(src[key],actual)
if __name__=='__main__':unittest.main()
