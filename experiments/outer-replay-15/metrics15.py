"""Estimands operate on independent worlds. Scores and diagnostics never enter the planner."""
from spec15 import *
from collections import defaultdict
from itertools import combinations

def avg(x):return float(np.mean(x)) if len(x) else None
def ratio(a,b):return float(a)/float(b) if b else None
def weights(x):return np.asarray(x,dtype=np.float64)
def counts(x):
    return dict(improved=int((x>0).sum()),tied=int((x==0).sum()),worse=int((x<0).sum()))
def thickness(n):return 'thin' if n<=16 else ('medium' if n<=22 else 'thick')
def strata(a,i):
    return ['all','act'+str(a['act'][i]),thickness(a['size'][i])]
def selections(a):
    # Each record retains W x I x E. Lookup only after the path was independently frozen.
    world=np.arange(len(a['world']))[:,None,None]
    enemy=np.arange(2)[None,None,:]
    modes={};width=a['loss'].shape[3]
    for i,m in enumerate(a['models']):
        for j,p in enumerate(a['methods']):
            index=a['path'][:,i,:,:,j]
            k=(world,enemy,index)
            real=a['loss'].swapaxes(2,3)[k]
            dead=a['dead'].swapaxes(2,3)[k]
            pred=a['pred'][:,i,:,:,-width:]
            z=np.take_along_axis(pred,index[...,None],axis=-1)[...,0]
            ok=(dead>=0).all((3,4))
            fold=np.where(ok[...,None],real.mean(-1),np.nan)
            modes[m+'.'+p]=dict(path=index,first=index//(width//4),ok=ok,all_dead=(dead==1).all((3,4)),
             fold=fold,loss=fold.mean(-1),pred=weights(z),dead=np.where(ok,dead.mean((3,4)),np.nan),
             taken=np.stack([(index//(4**h))%4!=3 for h in range(3 if width==64 else 5)],-1).sum(-1),
             novel=a['novel'][world,index],duplicate=a['duplicate'][world,index])
    return modes
def contrast(x,y):
    ok=(x['ok']&y['ok']).all((1,2))
    return dict(ok=ok,delta=x['fold']-y['fold'],models=x['pred']-y['pred'],
        first=x['first']!=y['first'],change=x['path']!=y['path'],dead=x['all_dead']&y['all_dead'])
def ci(tag,deltas):
    """One shared set of PCG64 indices per panel / common complete subset."""
    n=len(deltas)
    if n<2:return [[None]*4 for _ in range(deltas.shape[1])]
    spec=SPEC['bootstrap']
    rng=np.random.Generator(np.random.PCG64(spec[tag]))
    draws=rng.integers(n,size=(spec['reps'],n))
    means=np.column_stack([col[draws].mean(1) for col in deltas.T])
    return np.quantile(means,spec['quantiles'],axis=0).T.tolist()
def summarize(tag,a,pairs,finished,wrows,details):
    ids=a['world']
    assert (np.diff(ids)>0).all()
    groups=defaultdict(list)
    for k,p in pairs.items():groups[tuple(np.flatnonzero(p['ok']))].append(k)
    common=np.logical_and.reduce([v['ok'] for k,v in pairs.items() if k.startswith('P0')])
    out={}
    for subset,names in groups.items():
        idx=list(subset);n=len(idx)
        v=np.column_stack([pairs[k]['delta'][idx].mean((1,2,3)) for k in names])
        for k,x,interval in zip(names,v.T,ci(tag,v),strict=True):
            t=pairs[k];z=t['delta'][idx];primary=k.startswith('P0')
            if not n:
                out[k]=dict(n=0,status='insufficient')
                continue
            order=np.argsort(-x,kind='stable')
            m=avg(x);total=x.sum()
            drop=(total-x)/(n-1) if n>1 else np.array([np.nan])
            fold=z.mean((0,1,2));init=z.mean((0,2,3))
            status=verdict(finished,n,np.count_nonzero(x),interval[2],fold) if primary else 'descriptive'
            p=out[k]=dict(name=k,n=n,mean=m,ci95=interval[:2],adjusted=interval[2:] if primary else None,
                status=status,folds=fold,seeds=init,**counts(x),common_n=int(common.sum()),
                common_mean=avg(t['delta'][common&t['ok']]),common_effect_n=int((common&t['ok']).sum()),
                first_change=avg(t['first'][idx]),path_change=avg(t['change'][idx]),all_dead=int(t['dead'][idx].all((1,2)).sum()),
                predicted=avg(t['models'][idx]),top2=ids[idx][order[:2]],top2_sum=float(x[order[:2]].sum()),
                top2_share=ratio(x[order[:2]].sum(),total),remove2=avg(x[order[2:]]),
                loo=[float(drop.min()),float(drop.max())] if n>1 else None)
            for g,sel in [('act1',a['act'][idx]==1),('act2',a['act'][idx]==2)]:
                u=x[sel]
                p[g]=dict(n=len(u),mean=avg(u),**counts(u),folds=z[sel].mean((0,1,2)) if len(u) else [],
                          dead=int(t['dead'][idx][sel].all((1,2)).sum()))
            for j,i in enumerate(idx):
                wrows.append(dict(panel=tag,contrast=k,world=ids[i],act=a['act'][i],size=a['size'][i],delta=x[j],
                    omit=drop[j] if n>1 else None,first=avg(t['first'][i]),changed=avg(t['change'][i]),pred=avg(t['models'][i]),
                    all_dead=int(t['dead'][i].all()),foldA=avg(z[j,:,:,0]),foldB=avg(z[j,:,:,1]),
                    elite=avg(z[j,:,0]),boss=avg(z[j,:,1]),**{'s'+str(s):avg(z[j,l]) for l,s in enumerate(SEEDS)}))
            for typ,flags in [('all',np.ones(n,bool))]+[(q,np.array([thickness(s)==q for s in a['size'][idx]]))
                        for q in ['thin','medium','thick']]+[('act'+str(j),a['act'][idx]==j) for j in (1,2)]:
                for sub,col in [('both',[0,1]),('elite',[0]),('boss',[1])]:
                    w=z[flags][:,:,col,:].mean((1,2,3))
                    details.append(dict(panel=tag,contrast=k,group=typ,tier=sub,n=len(w),delta=avg(w),**counts(w),
                        all_dead=int(t['dead'][idx][flags][:,:,col].all((1,2)).sum())))
    return out
def strategy_rows(tag,a,modes):
    out=[]
    for label,v in modes.items():
        for act in (0,1,2):
            sel=v['ok'].all((1,2))
            if act:sel&=a['act']==act
            for tier,q in [('both',[0,1]),('elite',[0]),('boss',[1])]:
                def get(k):return v[k][sel][:,:,q]
                n=int(sel.sum())
                out.append(dict(panel=tag,choice=label,act=act,tier=tier,worlds=n,decisions=n*len(q)*3,
                  net=avg(get('loss')),pred=avg(get('pred')),death=avg(get('dead')),all_dead_worlds=int(get('all_dead').all((1,2)).sum()),
                  all_dead_decisions=int(get('all_dead').sum()),taken=avg(get('taken')),
                  skipped=(3 if tag=='T' else 5)-avg(get('taken')) if n else None,
                  skip_first=avg(get('first')==3),novel=avg(get('novel')),duplicate=avg(get('duplicate'))))
    return out
def optimism(a,modes,pairs):
    r,h,x=(modes['D.'+i] for i in ['R3','H53','X5'])
    assert np.array_equal(x['first'],h['first'])
    assert ((x['first']!=r['first'])|(r['path']==h['path'])).all()
    p=pairs['P0-5'];f=pairs['first'];s=pairs['second']
    np.testing.assert_allclose(p['delta'],f['delta']+s['delta'],rtol=0,atol=0,equal_nan=True)
    assert (p['models']>=0).all()
    rows=[];bins=[]
    for i,j,k in np.ndindex(p['models'].shape):
        row=dict(world=int(a['world'][i]),act=int(a['act'][i]),seed=SEEDS[j],enemy=str(a['enemy'][i,k]),
                 size=a['size'][i],changed=int(p['change'][i,j,k]),first_change=int(p['first'][i,j,k]))
        for label,v in modes.items():
            name=label.split('.')[1]
            row[name]=int(v['path'][i,j,k])
            row[name+'_loss']=float(v['loss'][i,j,k]) if v['ok'][i,j,k] else None
        b=float(p['models'][i,j,k])
        row.update(gap=b,bin='0-1' if b<1 else ('1-3' if b<3 else '3+'),repeat_x=int(x['duplicate'][i,j,k]),
            repeat_r=int(r['duplicate'][i,j,k]),new_x=int(x['novel'][i,j,k]),new_r=int(r['novel'][i,j,k]),
            r_pred=r['pred'][i,j,k],x_pred=x['pred'][i,j,k])
        for name,key in [('delta',p),('first',f),('second',s)]:
            row[name]=float(key['delta'][i,j,k].mean()) if key['ok'][i] else None
        rows.append(row)
    for key,items in [('bin',['0-1','1-3','3+']),('repeat_x',[0,1]),('new_x',[0,1]),
                      ('first_change',[0,1]),('changed',[0,1]),('act',[1,2]),('all',[None])]:
        for item in items:
            group=[v for v in rows if v['delta'] is not None and (key=='all' or v[key]==item)]
            worlds=defaultdict(list)
            for v in group:worlds[v['world']].append(v)
            def summary(k):return avg([avg([s[k] for s in w]) for w in worlds.values()])
            predicted,observed=summary('gap'),summary('delta')
            bins.append(dict(field=key,value=item,worlds=len(worlds),decisions=len(group),predicted=predicted,
                  measured=observed,optimism=predicted-observed if group else None,
                  first=summary('first'),second=summary('second'),change=summary('changed'),
                  first_change=summary('first_change'),new_r=summary('new_r'),new_x=summary('new_x'),
                  repeat_r=summary('repeat_r'),repeat_x=summary('repeat_x'),**counts(np.array([v['delta'] for v in group]))))
    return rows,bins
