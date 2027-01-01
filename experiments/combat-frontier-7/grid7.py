"""Independent arithmetic on continuation grids. System library only."""
from math import fsum,isfinite
from statistics import fmean
def checkfold(record,mode,stats):
    r=record['recourse'];trials=r['inner'];actions=r['actions'];n=len(trials)
    assert len(actions)==len(r['labels'])==len(set(actions)) and 1<=len(actions)<=4
    assert (n==1 if len(actions)==1 else n in [2,4])
    assert record['outer']+r['work']==record['n']
    effort=0;leaves=0
    by=[]
    for entries in trials:
        row=[]
        for i,x in zip(actions,entries,strict=True):
            assert 0<x['n']<=224 and isfinite(x['score'])
            effort+=x['n']
            if 'tape'in x:assert x['tape'][0]==i
            if x['hp']is None:
                leaves+=1
                assert x['ref']>=0 and 'c_hp'in x
            else:
                assert x['score']==x['hp']>=0
            row.append(x['score'])
        by.append(row)
    assert effort==r['work']
    assert len(r['train'])==len(r['hold'])==len(r['choices'])==n
    assert abs(fsum(y[0]for y in by)/n-r['prior'])<1.e-8
    for k,row in enumerate(by):
        index=0
        if n>1:
            for i,t in enumerate(zip(*by,strict=True)):
                score=fsum(t[:k]+t[k+1:])/(n-1)
                assert abs(score-r['train'][k][i])<1.e-8
                if i==0:bound=score+.5
                elif score>bound:
                    index=i;bound=score
            if mode=='random':index=(r['turn']+k)%len(actions)
            if mode=='fixed':index=0
        value=row[index]if mode!='mean'else fmean(row)
        assert index==r['choices'][k] and abs(r['hold'][k]-value)<1.e-8
        stats['activeRedecisions']+=int(index!=0)
    stats.update(conditionalHands=1,folds=n,triggered=int(n>1),innerSteps=effort,innerPaths=n*len(actions))
    assert abs(fmean(r['hold'])-record['score'])<1.e-8
    return leaves
def replay_blend(cfg,a,values):
    net=values[0];out=[None]*len(net)
    for i,z in enumerate(net):
        if z is None or any(v[i]is None or v[0]is None for v in values):continue
        pushes=[];base=[]
        for block in a['steps'][1:]:
            ix=block['job']['indices']
            pushes.extend(t['score']for t in block['evidence'][ix.index(i)])
            base.extend(t['score']for t in block['evidence'][ix.index(0)])
        def se(y):
            mu=fmean(y);n=len(y)
            return (fsum((t-mu)**2 for t in y)/n/(n-1))**.5
        col=a['steps'][0]['evidence']
        c=se([x['score']-y['score']for x,y in zip(col[i],col[0],strict=True)])
        r=se([x-y for x,y in zip(pushes,base,strict=True)])
        k=cfg['recipe']
        var=min(10.,c**2)
        w=.6 if k in ('usual','paired')else .4 if k=='fixed'else min(.68,max(.2,(6+var)/(10+var+.66*r*r)))
        if 'weights'in a:assert all(abs(u-v)<1.e-8 for u,v in zip(a['weights'][i],[c,r,w],strict=True))
        out[i]=.4*net[0]+.6*fmean(base)+(1-w)*(z-net[0])+w*(fmean(pushes)-fmean(base))
    return out
