"""Frozen forward returns. Input is a disjoint union of *audited* complete chains."""
import numpy as np
def returns(h,y,next_id,w,lam):
    h,y,w=[np.asarray(v,dtype=np.float64) for v in (h,y,w)]
    assert len(next_id)==len(h)==len(y)==len(w) and 0<=lam<=1
    assert np.isfinite([h,y,w]).all() and np.all(h>0) and np.all(y>=0)
    g=y.copy();loss=h-y
    for i in reversed(range(len(h))):
        j=next_id[i]
        if j==-1:continue
        assert j==i+1 and j<len(h) and y[i]==y[j]
        g[i]=(1-lam)*w[j]+lam*g[j]
        loss[i]=h[i]-h[j]+(1-lam)*(h[j]-w[j])+lam*loss[j]
    assert np.allclose(h-g,loss,rtol=0,atol=1e-10)
    return h-g
def tests():
    h=[80,70,60,1,7,3,1];y=[35]*3+[0,11,4,4];n=[1,2,-1,-1,-1,6,-1];w=[38,55,50,23,0,-2,12]
    assert np.allclose(returns(h,y,n,w,.70),[35.85,30.5,25,1,-4,3-(.3*12+.7*4),-3])
    assert np.array_equal(returns(h,y,n,w,1),np.subtract(h,y))
    assert np.array_equal(returns(h,y,n,w,0),[25,20,25,1,-4,-9,-3])
    for bad in [[1,2,3,*n[3:]],[1,2,-2,*n[3:]],[1,2,-1,-1,-1,6,7]]:
        try:returns(h,y,bad,w,.7)
        except AssertionError:continue
        raise AssertionError('bad chain accepted')
