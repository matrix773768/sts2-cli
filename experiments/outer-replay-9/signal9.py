"""Post-hoc label reliability. No model, checkpoint decision, or new game.
A four-way contrast vector has zero mean. Its product across independent
condition folds estimates the squared size of the reproducible differences.
"""
from metrics9 import fmean,groups,key,label,worlds,splits,np
from metrics7 import draws
from rp_plan9 import PR,fast

def vectors(rows):
    out=[]
    for (k,),points in sorted(groups(rows,['k']).items()):
        ordered=sorted(points,key=lambda x:x['a'])
        assert [p['a'] for p in ordered]==[0,1,2,3]
        assert len({(p['key'],p['actor']) for p in ordered})==1
        v=[p['net'] for p in ordered]
        out.append([x-fmean(v) for x in v])
    return out

def moment(x,y):
    assert len(x)==len(y) and len(x)>0
    def dot(a,b):return fmean(u*v for u,v in zip(a,b,strict=True))
    def center(t):return [fmean(z) for z in zip(*t,strict=True)]
    a,b=center(x),center(y)
    raw=fmean(dot(z,z) for z in x+y)
    fold=(dot(a,a)+dot(b,b))/2
    cross=dot(a,b)
    assert cross<=fold+1.e-8 and fold<=raw+1.e-8
    diff=[u-v for u,v in zip(a,b)]
    assert abs(fold-cross-dot(diff,diff)/2)<1.e-8
    return dict(single=raw,fold=fold,cross=cross)

def rows9(obs,db):
    prior=fast(PR/'problems.json.gz')
    for item in fast(PR/'corpus.json.gz')['data']['train']:
        t=item['t']
        if t['n']!=2 or prior[t['id']]['kind']!='one':continue
        for protocol in ['N','H']:
            v=vectors(item[protocol])
            assert len(v)==2
            yield dict(source='old_train',protocol=protocol,dose=1,**label(prior,key(t)),**moment(v[:1],v[1:]))
    for protocol,g,h in [('N','primary','replica'),('H','direct','hcheck')]:
        a,b=[{key(t['t']):t['rows'] for t in obs[p]} for p in (g,h)]
        for k in sorted(set(a)&set(b)):
            x,y=vectors(a[k]),vectors(b[k])
            assert len(x)==len(y)==8
            yield dict(source='new',protocol=protocol,dose=8,**label(db,k),**moment(x,y))

def summary(rows,scales):
    for (src,p,dose),v in groups(rows,['source','protocol','dose']).items():
        for scope,part in splits(v,False):
            for unit in (['HP','enemy'] if p=='H' else ['HP']):
                data=[]
                for r in part:
                    factor=1 if unit=='HP' else scales[r['enemy']]**2
                    data.append({**r,**{k:r[k]/factor for k in ('single','fold','cross')}})
                vectors_by_world=[sorted(worlds(data,k),key=lambda q:q['seed']) for k in ('single','fold','cross')]
                assert all([t['seed'] for t in w]==[t['seed'] for t in vectors_by_world[0]] for w in vectors_by_world)
                raw,fold,cross=np.array([[t['v'] for t in w] for w in vectors_by_world])
                idx=draws(len(raw))
                def ratio(v):
                    matched=cross[idx].sum(1)
                    scale=v[idx].sum(1)
                    if scale.max()==0:return [None]*3
                    ok=scale>0
                    lo,hi=np.quantile(matched[ok]/scale[ok],[.025,.975])
                    return [float(cross.mean()/v.mean()),float(lo),float(hi)]
                r1,l1,h1=ratio(raw)
                rk,lk,hk=ratio(fold)
                yield dict(source=src,protocol=p,scope=scope,unit=unit,dose=dose,queries=len(part),worlds=len(raw),
                    single=float(raw.mean()),fold=float(fold.mean()),cross=float(cross.mean()),
                    frac_one=r1,one_lo=l1,one_hi=h1,frac_fold=rk,fold_lo=lk,fold_hi=hk)

def signal_tables(obs,db,g):
    toy=[[1.,-1.,0.,0.]]
    assert moment(toy,toy)==dict(single=.5,fold=.5,cross=.5)
    assert moment(toy,[[-1.,1.,0.,0.]])['cross']==-.5
    rows=list(rows9(obs,db))
    scales={x['enemy']:x['rms'] for x in g['scales']}
    return dict(signal_rows=rows,signal_summary=list(summary(rows,scales)))
