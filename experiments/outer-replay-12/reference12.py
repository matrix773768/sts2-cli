"""Public, independent implementation of the primary statistic from the paired panel.
Requires only NumPy. Never imports training, dispatch, or report code.
"""
from pathlib import Path
import json
import numpy as np

def primary(d):
    # scores: menu, arm, run, local enemy, action. Outcomes: menu, fold, enemy, action, draw.
    names=list(d['models'])
    scores=d['predicted']
    y=d['net']
    killed=d['dead']
    n=len(y)
    assert scores.shape==(n,len(names),3,2,4)
    assert y.shape==killed.shape==(n,2,2,4,8)
    assert np.isfinite(scores).all()
    assignments=list(map(int,d['assigned']))
    assert len(set(assignments))==len(assignments)
    assert set(map(int,d['world']))<=set(assignments)
    valid=np.isfinite(y).all(axis=(1,2,3,4))
    assert np.array_equal(valid,np.isfinite(killed).all(axis=(1,2,3,4)))
    assert set(np.unique(killed[valid]))<={0.,1.}
    # Averaging first over two opponents, then acting once per training run.
    choices=np.argmin(scores.sum(axis=3),axis=-1)
    assert np.array_equal(choices,d['selection'])
    v=names.index('V7');c=names.index('Mix-Card')
    objective=[]
    losses=[]
    included=[]
    incomplete=[]
    absent=[]
    for seed in sorted(assignments):
        positions=np.flatnonzero(d['world']==seed)
        if len(positions)==0:
            absent.append(seed)
            continue
        assert 1<=len(positions)<=2
        assert len(set(d['slot'][positions]))==len(positions)
        assert all(d['act'][positions]==1+assignments.index(seed)%2)
        if not valid[positions].all():
            incomplete.append(seed)
            continue
        diff=np.zeros(2);mortality=np.zeros(2)
        for p in positions:
            for init in range(3):
                i,j=choices[p,v,init],choices[p,c,init]
                for boss in range(2):
                    for fold in range(2):
                        z=y[p,fold,boss]
                        k=killed[p,fold,boss]
                        diff[fold]+=z[i].sum()-z[j].sum()
                        mortality[fold]+=k[j].sum()-k[i].sum()
        denominator=3*2*8*len(positions)
        included.append(seed)
        objective.append(diff/denominator)
        losses.append(100.*mortality/denominator)
    x=np.asarray(objective)
    m=np.asarray(losses)
    assert len(included)>0
    random=np.random.Generator(np.random.PCG64(120012))
    draws=random.integers(low=0,high=len(x),size=(10000,len(x)))
    hp_bounds=np.percentile(x.mean(axis=1)[draws].mean(axis=1),[2.5,97.5])
    dead_bounds=np.percentile(m.mean(axis=1)[draws].mean(axis=1),[2.5,97.5])
    return dict(assigned=len(assignments),locked=n,eligible=len(x),unlocked=absent,partial=incomplete,
        hp=float(x.mean()),interval=hp_bounds.tolist(),fold=x.mean(axis=0).tolist(),
        mortality_pp=float(m.mean()),death_interval=dead_bounds.tolist(),
        passes=bool(d['executed'].item() and len(x)>=48 and np.all(x.mean(axis=0)>0) and hp_bounds[0]>0.),
        worlds={str(s):list(map(float,diff)) for s,diff in zip(included,x)})
def verify(path):
    with np.load(path,allow_pickle=False) as d:
        return primary(d)
def self_test():
    count=50
    y=np.zeros((count,2,2,4,8))
    y[:,:,:,1]=2
    scores=np.zeros((count,2,3,2,4))
    scores[:,0,:,0,1]=-4
    scores[:,0,:,1,2]=-3
    choice=np.zeros((count,2,3),dtype=int)
    choice[:,0,:]=1
    d=dict(net=y,dead=y/2,predicted=scores,models=['V7','Mix-Card'],selection=choice,
           world=np.arange(count),slot=np.zeros(count),act=1+np.arange(count)%2,
           assigned=np.arange(count),executed=np.array(True))
    x=primary(d)
    assert x['hp']==2 and x['interval']==[2,2] and x['mortality_pp']==-100 and x['passes']
    d['net'][0,0,0,3,0]=d['dead'][0,0,0,3,0]=np.nan
    d['world'][2]=0
    d['slot'][2]=1
    x=primary(d)
    assert x['partial']==[0] and x['unlocked']==[2] and x['eligible']==48
    d['executed']=np.array(False)
    assert not primary(d)['passes']
if __name__=='__main__':
    self_test()
    folder=Path(__file__).resolve().parent/'results'
    summary=verify(folder/'panel.npz')
    expected=json.loads((folder/'primary.json').read_text('utf8'))
    for field in ('hp','interval','fold','mortality_pp','death_interval'):
        np.testing.assert_allclose(summary[field],expected[field],atol=1e-11,rtol=0)
    for field in ('assigned','eligible','locked','unlocked','partial','passes'):
        assert summary[field]==expected[field]
    assert set(summary['worlds'])==set(expected['worlds'])
    for s,v in summary['worlds'].items():
        np.testing.assert_allclose(v,expected['worlds'][s],rtol=0,atol=1e-11)
    print('independent panel and all paired worlds OK',summary['eligible'],summary['hp'],summary['interval'])
