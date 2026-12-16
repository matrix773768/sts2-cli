"""Read out the already opened RP8 matrices. Nothing here is a new held world."""
from joint9 import *
from rp_lock9 import PR,fast,means,packed,H_ARMS,predict,configure
from risk9 import load_bundle

def regression8():
    old=fast(PR/'observations.json.gz')
    db=fast(PR/'problems.json.gz')
    obs=dict(primary=old['confirm'],replica=old['repeat'],direct=old['cal']+old['cal_ext'])
    sample=list(combined_rows(matrices(obs),db,dict(predictions=[])))
    return list(summary(sample))

def historical_tasks(obs):
    return [b['t'] for g in ['pair_train','pair_held'] for b in obs[g]]

def previous_models(weights,scale,atlas):
    db=fast(PR/'problems.json.gz')
    obs=fast(PR/'observations.json.gz')
    tasks=historical_tasks(obs)
    # RP8 4x4 tables: N8 in train and former held; N24 more in the latter.
    predictions={}
    for run,path in weights.items():
        nets=load_bundle(path,MODELS)
        rows=predict(MODELS,nets,db,tasks,atlas,scale)
        predictions[run]={key(q):q for q in rows}
    return predictions
def matrix8(db,b,other=None):
    t=b['t'];u=db[t['id']]
    assert t['moves']==[list(v) for v in product(range(4),repeat=2)]
    blocks=[b]
    if other:
        assert key(t)==key(other['t']) and t['moves']==other['t']['moves']
        blocks.append(other)
    panels=[]
    for half in (0,1):
        x=[]
        for i in range(16):
            points=[v for block in blocks for v in block['rows'] if v['a']==i and v['k']//(block['t']['n']//2)==half]
            if i==0:order=[r['key'] for r in points]
            assert [r['key'] for r in points]==order
            x.append(fmean(r['net'] for r in points))
        panels.append(x)
    return u,panels

def interactions9(weights,atlas,s0):
    preds=previous_models(weights,s0,atlas)
    db=fast(PR/'problems.json.gz')
    obs=fast(PR/'observations.json.gz')
    extra={key(b['t']):b for b in obs['pair_more']}
    rows=[];picks_by=[]
    for g in ['pair_train','pair_held']:
        for b in obs[g]:
            k=key(b['t'])
            for n in ([8,24,32] if g=='pair_held' else [8]):
                u,(a1,a2)=matrix8(db,extra[k] if n==24 else b,extra[k] if n==32 else None)
                y=merge(a1,a2)
                hist=u['menus'][0]['history']*4+u['menus'][1]['history']
                for seed,forecasts in preds.items():
                    item=forecasts[k]
                    meta=dict(panel=g,n=n,run=seed,**label(db,k))
                    assert item['moves']==b['t']['moves']
                    for arm in MODELS:
                        pred=item['p'][arm]
                        j=decide(pred)
                        picks_by.append(dict(**meta,arm=arm,choice=j,moves=item['moves'][j],history=hist,
                            actual=y,pred=pred,N_hp=y[j],vs_double_skip=y[15]-y[j],vs_history=y[hist]-y[j],
                            vs_V7=y[item['choice']['V7']]-y[j],vs_avg=fmean(y)-y[j]))
                    for i,j in product(range(3),repeat=2):
                        a,c,d,z=4*i+j,4*i+3,12+j,15
                        def four(v):return [v[a],v[c],v[d],v[z]]
                        def f(v):return v[a]-v[c]-v[d]+v[z]
                        first,last=f(a1),f(a2)
                        v=dict(**meta,i=i,j=j,first_card=u['menus'][0]['offers'][i],
                            next_card=u['menus'][1]['offers'][j],first=four(a1),last=four(a2),
                            x=first,y=last,full=f(y),same=same(first,last))
                        for arm in MODELS:
                            pred=f(item['p'][arm])
                            v[arm]=pred
                            v[arm+'_sign']=same(pred,f(y))
                        rows.append(v)
    stats=[]
    for (g,n),x in groups(rows,['panel','n']).items():
        for run,z in [('mean',x)]+[(str(k[0]),v) for k,v in groups(x,['run']).items()]:
            stable=[r for r in z if r['same']==1]
            for a in MODELS:
                decisions=[r for r in picks_by if r['panel']==g and r['n']==n and r['arm']==a and
                           (run=='mean' or str(r['run'])==run)]
                stats.append(dict(panel=g,n=n,run=run,arm=a,worlds=len({r['seed'] for r in z}),
                    stable=len({(r['seed'],r['i'],r['j']) for r in stable}),sign=avg(z,a+'_sign'),
                    stable_sign=avg(stable,a+'_sign'),mean_abs=mean(abs(r[a]) for r in z),
                    vs_history=avg(decisions,'vs_history'),vs_V7=avg(decisions,'vs_V7'),vs_avg=avg(decisions,'vs_avg')))
    return dict(interactions=rows,combos=picks_by,combo_summary=stats,prior_direct=regression8())
