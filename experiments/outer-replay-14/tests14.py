"""Pure NumPy checks against the task reference and the two historical tensors."""
from pathlib import Path
import numpy as np
from metrics14 import summarize,interval,greedy
from reference import rp14_metrics as ref
def test(p,y):
    val,s,a=summarize(p,y)
    other=ref.stats(p[...,-y.shape[-2]:],y)
    for key,x in other.items():np.testing.assert_allclose(x,val[key],rtol=0,atol=1e-9)
    d=(val['mse'][:,0]-val['mse'][:,1]).mean(-1)
    np.testing.assert_allclose(interval(d),ref.interval(d),atol=1e-12)
    assert np.allclose(val['x'],s['x'].mean(2))
    if p.shape[-1]>4:
        for u,v in zip(p.reshape(-1,84),greedy(p).ravel()):
            path=0
            for offset in [0,4,20]:
                q=u[offset+path*4:offset+path*4+4]
                path=4*path+min(range(4),key=lambda j:q[j])
            assert path==v
    return val
def main():
    rng=np.random.default_rng(14)
    for k in [4,64]:
        p=rng.normal(size=(7,3,3,2,k if k==4 else 84))
        y=rng.normal(size=(7,2,2,k,4))*20
        a=test(p,y)
        b=test(p+np.array([-4,2,2])[None,None,:,None,None],y)
        for key in ('ensemble_mse','local','spread_local','x','rank'):
            np.testing.assert_allclose(a[key],b[key],atol=1e-10)
        zero=test(p*0,y*0)
        assert (zero['rank']==.5).all() and (zero['x']==0).all() and not zero['spread'].any()
        invalid=y.copy();invalid.flat[0]=np.nan
        try:summarize(p,invalid)
        except AssertionError:pass
        else:raise AssertionError('nonfinite input accepted')
    old=Path(__file__).resolve().parent.with_name('outer-replay-13b')/'results'
    for k in ['held','transfer']:
        with np.load(old/(k+'.npz')) as z:values=test(z['pred'],z['loss'])
        print(k,values['mse'].mean((0,2))[2:4],values['spread'].mean((0,2))[2:4])
    print('independent arithmetic, constant shifts, zero cases, missing rejection and both legacy panels OK')
if __name__=='__main__':main()
