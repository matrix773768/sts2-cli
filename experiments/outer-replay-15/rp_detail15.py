"""Exploratory decomposition after the locked analysis. No refits or new decisions."""
from lab15 import *
import numpy as np,csv
from itertools import combinations
def center(x):return x-x.mean(-1,keepdims=True)
def details(g):
    with np.load(RES/(g+'.npz'),allow_pickle=False) as f:a={k:f[k] for k in f}
    out=[];summary=read(RES/'summary.json')['panels'][g]
    assert len(a['world'])==summary['worlds']
    for code,labels in read(RULE)['spec']['pairs'][g].items():
        if not code.startswith('P0-') and code not in ('first','second'):continue
        values=[]
        for label in labels:
            m,t=label.split('.')
            index=a['path'][:,list(a['models']).index(m),:,:,list(a['methods']).index(t)]
            values.append(index)
        for act in (0,1,2):
            world=(a['act']==act) if act else np.ones(len(a['world']),bool)
            sums=[];gross=[];relevant=[]
            for i in np.where(world)[0]:
                scores=[];changed=[]
                for j,e in np.ndindex(3,2):
                    u,v=(int(p[i,j,e]) for p in values)
                    obs=a['loss'][i,e]
                    assert -32768 not in obs[:,[u,v]]
                    delta=float(obs[:,u].mean()-obs[:,v].mean())
                    scores.append(delta)
                    if u!=v:changed.append(delta)
                sums.append(np.mean(scores))
                if changed:relevant.append(np.mean(changed))
                gross.extend(changed)
            z=np.array(sums)
            if act==0:np.testing.assert_allclose(z.mean(),summary['effects'][code]['mean'])
            out.append(dict(contrast=code,act=act,worlds=len(sums),decisions=6*len(sums),world_delta=z.mean(),
                     changed_worlds=len(relevant),changed_decisions=len(gross),changed_nonzero=np.count_nonzero(gross),
                     changed_win=sum(t>0 for t in gross),changed_loss=sum(t<0 for t in gross),
                     changed_sum=sum(gross),changed_mean=np.mean(gross) if gross else None,
                     changed_world_equal=np.mean(relevant) if relevant else None,
                     positive=sum(max(t,0) for t in gross),negative=sum(min(t,0) for t in gross)))
    return out,a
def moments(a):
    # Estimate within-root signal using independence of folds. Four paths are a SRS without replacement.
    comparison=list(csv.DictReader((RES/'calibration.csv').open(encoding='utf-8')))
    results=[]
    for sample in ('survey','matrix'):
        for m,model in enumerate(a['models']):
            for group in ('all','act1','act2','elite','boss'):
                obs=[]
                for i,e in np.ndindex(a['enemy'].shape):
                    if group.startswith('act') and int(group[-1])!=a['act'][i]:continue
                    if group in ['elite','boss'] and e!=int(group=='boss'):continue
                    if sample=='matrix' and not a['matrix'][i]:continue
                    p=list(range(64)) if sample=='matrix' else a['uniform'][i].tolist()
                    y=a['loss'][i,e][:,p,:]
                    assert not (y==-32768).any()
                    A,B=center(y.mean(-1));x=center(a['pred'][i,m,:,e,-64:].astype(float)[:,p])
                    mult=1 if sample=='matrix' else 63*4/(64*3)
                    obs.append([mult*np.mean(A*B),mult*np.mean(x*x),mult*np.mean(x*(A+B)/2)])
                actual,pred,cov=np.mean(obs,0)
                err=actual+pred-2*cov
                item,=[r for r in comparison if (r['sample'],r['model'],r['bucket'])==(sample,model,group)]
                np.testing.assert_allclose(err,float(item['local']),atol=1e-11)
                results.append(dict(sample=sample,model=model,bucket=group,n=int(item['n']),questions=len(obs),
                    actual=actual,pred=pred,cov=cov,local=err,skill=1-err/actual if actual>0 else None))
    return results
if __name__=='__main__':
    gate(0,False)
    assert read(RES/'recalculation.json')['summary']==sha(RES/'summary.json')
    f,_=details('F');t,a=details('T')
    table('changes.csv',f+t)
    table('variation.csv',moments(a))
    print('verified world and within-root identities')
