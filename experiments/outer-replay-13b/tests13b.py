"""Positive and negative deterministic arithmetic tests, no jobs or estimator fitting."""
from stats13b import *
from reference.replay13b_check import measure,paired_gain
def exercise():
    rng=np.random.default_rng(2572)
    arms=['11996','23992','47984','95968','V7','Natural-Card','Mix-Card']
    for n in (4,64):
        y=rng.integers(-3,81,size=(7,2,2,n,4),dtype='int16')
        pred=rng.normal(25,11,size=(7,len(arms),3,2,n if n==4 else 84))
        world=np.array([1,2,4,5,7,8,10])
        inputs=[dict(seed=int(s),act=1+i%2,window=(i//2)%2,enemies=['A_ELITE','B_BOSS'],history=1,cap=80,size=12,
            floor=1,exposure={label:dict(known=[1,1,0,0],pair=[0]*4,type=[0]*4) for label in arms[:4]},
            fprints=[k//2 for k in range(n)]) for i,s in enumerate(world)]
        z=measure(pred[...,-n:],y,world)
        r=dict(pred=pred,loss=y,dead=y>=80,world=world,models=arms)
        t=defaultdict(list)
        out=report('held' if n==4 else 'transfer',r,inputs,arms[:4],t)
        ref=paired_gain(z['mse'] if n==4 else -z['X_saving'],2,3)
        np.testing.assert_allclose(ref,out['estimate'],atol=1e-8)
        for v in t['absolute' if n==4 else 'tree']:
            if v['scope']=='all' and v['target']=='both':
                i=arms.index(v['model'])
                np.testing.assert_allclose([v[k] for k in ['mse','common','local','x_save']],
                    [z[k][:,i].mean() for k in ['mse','common','local','X_saving']])
        q=pred.copy();q[0,0,0,0,-1]=np.nan
        try:measure(q[...,-n:],y,world)
        except ValueError:pass
        else:assert False
    assert greedy(np.ones(84))==0 and concord(0,1)==concord(1,0)==.5
    assert rmse(-2) is None and paired([3])==(3.,None,None)
    v=np.indices((4,4,4)).sum(0).reshape(64)
    a,b=additive(v)
    assert a==0 and b>0
    print('reference, primary / X, repeated terminals, NaN rejection, ties and additive fixture passed')
if __name__=='__main__':exercise()
