"""Frozen paired estimand. Arrays have no source, lineage, or development score columns."""
import numpy as np
from collections import defaultdict
BOOT=120012
DRAWS=10000
MINIMUM=48
def interval(x):
    # Input already in numerical world order.
    x=np.asarray(x,dtype=np.float64)
    assert np.isfinite(x).all() and len(x)
    r=np.random.Generator(np.random.PCG64(BOOT))
    samples=[]
    for _ in range(DRAWS//200):
        samples.append(x[r.integers(0,len(x),size=(200,len(x)))].mean(1))
    return np.quantile(np.concatenate(samples),[.025,.975],axis=0)
def select(scores):
    # [model initialization, enemy, action]. Arithmetic in HP.
    p=np.asarray(scores,np.float64)
    assert p.shape==(3,2,4) and np.isfinite(p).all()
    return dict(common=p.mean(1).argmin(1).tolist(),separate=p.argmin(2).tolist(),
                ensemble=int(p.mean(0).mean(0).argmin()))
def readout(net,dead,methods,history):
    # fold x enemy x action x key
    assert net.shape==dead.shape==(2,2,4,8)
    assert np.isfinite(net).all()
    obs=np.stack([net,dead*100.],axis=-1).mean(3)
    def payoff(choice):
        # A single joint choice or one per enemy, then average equal enemy mass.
        assert len(choice)==2
        return obs[:,[0,1],choice].mean(1)
    def same(i):return payoff([i,i])
    cross=np.argmin(obs[...,0].mean(1),1)
    output={'history':same(history),'skip':same(3),'random':obs.mean((1,2)),
            'direct':np.stack([same(cross[1-f])[f] for f in range(2)])}
    for name,x in methods.items():
        a=np.stack([same(i) for i in x['common']])
        output[name]=a.mean(0)
        for k,v in enumerate(a):output[name+'#'+str(k)]=v
        output[name+'-ensemble']=same(x['ensemble'])
        output[name+'-separate']=np.stack([payoff(q) for q in x['separate']]).mean(0)
    return output
def summarize(records,candidate='Mix-Card',control='V7',executed=False):
    # records is a list of (world, item utilities) with technical exclusions already applied.
    groups=defaultdict(list)
    for seed,v in records:groups[int(seed)].append(v)
    roster=sorted(groups)
    worlds=[]
    for s in roster:
        u=groups[s]
        worlds.append({m:np.mean([r[m] for r in u],0) for m in u[0]})
    a=np.stack([w[control] for w in worlds])
    b=np.stack([w[candidate] for w in worlds])
    assert a.shape==b.shape==(len(roster),2,2)
    delta=(a-b)*np.array([1,-1])
    mean=delta.mean(1)
    ci=interval(mean)
    folds=delta.mean(0)
    primary=executed and candidate=='Mix-Card' and control=='V7'
    good=primary and len(roster)>=MINIMUM and ci[0,0]>0 and min(folds[:,0])>0
    return dict(n=len(roster),observations=len(records),candidate=candidate,control=control,
        control_mean=a.mean((0,1)).tolist(),candidate_mean=b.mean((0,1)).tolist(),
        effect=mean.mean(0).tolist(),ci=ci.tolist(),fold=folds.tolist(),passed=bool(good),
        wins=int(sum(mean[:,0]>0)),ties=int(sum(mean[:,0]==0)),losses=int(sum(mean[:,0]<0)),
        min_loo=float((mean[:,0].sum()-mean[:,0].max())/(len(roster)-1)) if len(roster)>1 else None,
        max_loo=float((mean[:,0].sum()-mean[:,0].min())/(len(roster)-1)) if len(roster)>1 else None,per_world=dict(zip(roster,delta.tolist())))
def order_score(p,y,skip=False):
    pairs=[(i,3) for i in range(3)] if skip else [(0,1),(0,2),(1,2)]
    return float(.5+.5*np.mean([np.sign((p[i]-p[j])*(y[i]-y[j])) for i,j in pairs]))
def triple(p):
    # Prediction at each depth for the same encounter. Never condition on another chosen path.
    d1,d2,d3=(np.array(x,np.float64) for x in p)
    a=int(d1.argmin())
    b=int(d2.reshape(4,4)[a].argmin())
    y=d3.reshape(4,4,4)
    c=int(y[a,b].argmin())
    return dict(G=a*16+b*4+c,**joint(y))
def joint(y):
    y=y.reshape(4,4,4)
    key=[int(y.mean(axis=axes).argmin()) for axes in ((1,2),(0,2),(0,1))]
    return dict(M=key[0]*16+key[1]*4+key[2],X=int(y.argmin()))
def tests():
    net=np.broadcast_to(np.arange(4)[None,None,:,None],(2,2,4,8))
    acts=select([[[0,0,1,1],[0,0,1,1]]]*3)
    assert acts['common']==[0]*3
    a=readout(net,net==2,{'V7':select([-net[0,:,:,0]]*3),'Mix-Card':acts},0)
    assert np.array_equal(a['direct'],a['history'])
    q=summarize([(s,a) for s in reversed(range(48))]+[(0,a)],executed=True)
    assert q['effect']==[3.,0.] and q['passed'] and q['n']==48
    assert order_score([1]*4,list(range(4)))==.5
    assert triple([[1]*k for k in (4,16,64)])=={'G':0,'M':0,'X':0}
if __name__=='__main__':tests()
