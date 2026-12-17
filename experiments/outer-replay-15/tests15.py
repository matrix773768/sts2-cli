"""Non-production checks for sparse denominators, loss signs, visibility and axis layout."""
import numpy as np
from metrics15 import selections,contrast,summarize,optimism
from diagnostics15 import measurements,mortality,collapse_death
from spec15 import PAIRS,SEEDS,MODELS,DEPTHS,select,test,verdict
from verify15 import sentinel,choose,recompute
from reference.depth15 import bootstrap

def fixture(d):
    rng=np.random.default_rng(151+d)
    n=11
    width=4**d
    scores=rng.integers(0,15,(n,len(MODELS[d]),3,2,(4*width-4)//3)).astype('<f4')
    scores[0]=0
    actions=select(d,scores)
    shape=(n,2,2,width,4)
    damage=rng.integers(-9,82,size=shape,dtype='i2')
    damage[0]=80
    a=dict(world=np.arange(111,111+n),pred=scores,path=actions,act=np.arange(n)%2+1,methods=list(DEPTHS[d]),
        models=np.array(MODELS[d]),seeds=SEEDS,loss=damage,dead=(damage==80).astype('i1'),
        novel=rng.random((n,width))>.7,duplicate=rng.random((n,width))>.45,size=np.arange(13,13+n),
        enemy=np.array([['Q','R']]*n),matrix=np.arange(n)<3 if d==3 else np.zeros(n,bool),
        uniform=np.array([rng.choice(64,size=4,replace=False) for i in range(n)]) if d==3 else np.empty((n,0)))
    return a
def examine(d):
    tag='T' if d==3 else 'F';a=fixture(d)
    assert choose(a)==d and not a['path'][0].any()
    if d==3:
        # One single missing key in a supplementary model must not remove the D-vs-Ae pair.
        x=a['path']
        for i in range(3,len(a['world'])):
            p=x[i,0,0,1,1]
            if p not in x[i,[1,4],:,1,:].flatten():break
        assert p not in x[i,[1,4],:,1,:].flatten()
        a['loss'][i,1,1,p,2]=-32768;a['dead'][i,1,1,p,2]=-1
    modes=selections(a)
    pairs={k:contrast(modes[x],modes[y]) for k,(x,y) in PAIRS[tag].items()}
    wrows=[]
    stats=summarize(tag,a,pairs,False,wrows,[])
    for k,(x,y) in PAIRS[tag].items():
        r=stats[k];values,parts=recompute(a,x,y)
        assert r['n']==len(values)
        q=bootstrap(list(values),np.array(list(values.values()))[:,None],150003 if d==3 else 150005)
        np.testing.assert_allclose([r['mean']]+r['ci95'],q[0,:3])
        if k.startswith('P0'):np.testing.assert_allclose(r['adjusted'],q[0,3:])
    if d==3:
        assert stats['P0-3']['n']==stats['P0-V']['n']==11 and stats['A-D']['n']==10
        r=measurements(a)[0]
        for v in r:
            assert abs(v['local']+v['common']-v['MSE'])<1e-9
            if v['world']==111 and v['sample']=='matrix':assert v['rank']==v['fold_rank']==.5
        assert any(v['sample']=='matrix' and v['dead_worlds']==1 for v in collapse_death(mortality(a)))
    else:
        rows,gap=optimism(a,modes,pairs)
        for v in rows:
            assert v['first_change'] or v['first']==0
            assert v['gap']>=0 and v['first']+v['second']==v['delta']
def main():
    sentinel();test()
    for d in [3,5]:examine(d)
    assert verdict(True,40,10,.01,[1,1])=='confirmed'
    assert verdict(True,40,9,.01,[1,1])=='insufficient'
    assert verdict(True,39,11,.01,[1,1])=='insufficient'
    assert verdict(True,48,15,0,[1,1])=='unconfirmed'
    assert verdict(True,48,15,1,[1,-1])=='unconfirmed'
    assert verdict(False,48,15,1,[1,1])=='insufficient'
    print('OK axis faults, ties, all-dead, missing supplemental, H53, resampling and decisions')
if __name__=='__main__':main()
