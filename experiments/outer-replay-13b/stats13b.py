"""World first. No model calls, file access, sampling decisions or filtering on merit."""
from collections import defaultdict,Counter
from itertools import combinations
from functools import lru_cache
import numpy as np
RUNS=[91061,92317,93871]
@lru_cache(25)
def draws(n):return np.random.Generator(np.random.PCG64(130013)).choice(n,(10000,n),replace=True)
def paired(x):
    x=np.asarray(x,dtype=float)
    if not len(x):return (None,)*3
    if len(x)==1:return float(x[0]),None,None
    low,high=np.quantile(x[draws(len(x))].mean(1),[.025,.975])
    return float(x.mean()),float(low),float(high)
def greedy(q):
    a=q[:4].argmin();b=q[4+4*a:8+4*a].argmin()
    i=16*a+4*b
    return int(i+q[20+i:24+i].argmin())
def concord(x,y):return .5+.5*np.sign(x)*np.sign(y)
def rmse(z):return float(np.sqrt(z)) if z>=0 else None
def additive(p):
    f=p.reshape(*p.shape[:-1],4,4,4)
    z=f.mean((-3,-2,-1),keepdims=True)
    approx=sum(f.mean(ax,keepdims=True) for ax in [(-1,-2),(-2,-3),(-1,-3)])-2*z
    return ((f-approx)**2).sum((-3,-2,-1)),((f-z)**2).sum((-3,-2,-1))
def question(q,y,dead,row,same_enemy):
    # Score for one enemy and root. q holds models x init x (4 or 4+16+64).
    a,b=y.mean(-1)
    n=len(a);p=q[...,-n:]
    mid=(a+b)/2
    r=p-a;s=p-b
    shape=p.shape[:2]
    v=dict(mse=(r*s).mean(-1),common=r.mean(-1)*s.mean(-1),
        local=((r-r.mean(-1,keepdims=True))*(s-s.mean(-1,keepdims=True))).mean(-1),
        bias=(p-mid).mean(-1),A=(r*r).mean(-1),B=(s*s).mean(-1),pred=p.mean(-1),span=np.ptp(p,axis=-1),
        loss=mid.mean(),obs_A=a.mean(),obs_B=b.mean(),obs_sd=mid.std(),obs_min=mid.min(),obs_max=mid.max(),
        observed_range=np.ptp(mid),death=dead.mean(),all_dead=float(dead.all()),dead_paths=dead.all(axis=(0,2)).mean(),
        uniform=mid.mean(),history=mid[row['history']],hist_mse=(r*s)[...,row['history']],noise=(((a-b)/2)**2).mean(),
        x4=(a[b.argmin()]+b[a.argmin()])/2,x4_same=float(a.argmin()==b.argmin()))
    assert np.allclose(v['local']+v['common'],v['mse'])
    left,right=np.triu_indices(n,1)
    f=a[left]-a[right];g=b[left]-b[right];delta=p[...,left]-p[...,right]
    xy=(f+g)/2
    v.update(rank=concord(delta,xy).mean(-1),repeat=concord(f,g).mean(),tie=(xy==0).mean(),
             gap_mse=((delta-f)*(delta-g)).mean(-1),signal=(f*g).mean(),
             pair_hp=(np.sign(delta)*xy/2).mean(-1))
    np.testing.assert_allclose(v['gap_mse'],v['local']*(2*n/(n-1)),atol=1e-9)
    x=p.argmin(-1)
    v.update(x=mid[x],x_save=mid.mean()-mid[x],x_A=a[x],x_B=b[x],x_history=mid[row['history']]-mid[x],
             x_dead=dead.mean((0,2))[x],x4_save=mid.mean()-v['x4'],x4_adv=mid[x]-v['x4'],
             choice=x,selected_error=p.min(-1)-mid[x],x_is_history=x==row['history'],
             selected_margin=np.diff(np.sort(p,axis=-1)[...,:2],axis=-1)[...,0])
    if n==64:
        gr=np.apply_along_axis(greedy,-1,q)
        num,den=additive(p)
        v.update(g=mid[gr],g_save=mid.mean()-mid[gr],x_over_g=mid[gr]-mid[x],gx_same=x==gr,g_choice=gr,
                 nonadd=num,centered=den)
        # Split by one fold and evaluate using the other. Keep both directions separate within the question.
        larger=[];effect=[];cross=[]
        for take,test in [(f,g),(g,f)]:
            ok=np.abs(take)>15.
            if ok.any():
                larger.append(concord(delta[...,ok],test[ok]).mean(-1))
                effect.append((np.sign(delta[...,ok])*test[ok]/2).mean(-1))
                cross.append(concord(take[ok],test[ok]).mean())
        v.update(big_rank=np.mean(larger,0) if larger else np.nan,big_hp=np.mean(effect,0) if effect else np.nan,
             big_repeat=np.mean(cross) if cross else np.nan,big_support=len(larger))
        # Best-set hit rate is descriptive. Pairwise ties above always receive half credit.
        best=(mid==mid.min())
        v.update(best_hit=best[x],best_ties=best.sum(),x4_best=(float(a[b.argmin()]==a.min())+float(b[a.argmin()]==b.min()))/2,
                 top4_loss=mid[np.argsort(p,axis=-1,kind='stable')[...,:4]].mean(-1))
        # Group at the full public query boundary, weight each class once.
        fp=row['fprints']
        clusters=list(dict.fromkeys(fp))
        mat=np.array([[v==k for v in fp] for k in clusters],float)
        mat/=mat.sum(1,keepdims=True)
        aa=mat@a;bb=mat@b;classmid=(aa+bb)/2
        pp=p@mat.T
        cx=pp.argmin(-1)
        i,j=np.triu_indices(len(clusters),1)
        rr=pp-aa;ss=pp-bb
        v.update(classes=len(clusters),class_mse=(rr*ss).mean(-1),
            class_local=(rr*ss).mean(-1)-rr.mean(-1)*ss.mean(-1),
            class_rank=concord(pp[...,i]-pp[...,j],classmid[i]-classmid[j]).mean(-1),
            class_x=classmid[cx],class_saving=classmid.mean()-classmid[cx])
    else:
        chosen=((p+same_enemy)/2).argmin(-1)
        v.update(shared=mid[chosen],shared_idx=chosen,shared_vs_history=mid[row['history']]-mid[chosen])
    return {k:np.broadcast_to(z,shape) for k,z in v.items()}
def metric_mean(x):
    valid=np.isfinite(x)
    if not valid.any():return None
    return float(x[valid].mean())
def subsets(rows):
    n=len(rows)
    act=np.array([x['act'] for x in rows])
    stage=np.array([x.get('window') if x.get('window')!=None else -1 for x in rows])
    base={'all':np.ones(n,bool)}
    for k in [1,2,3]:
        if not (act==k).any():continue
        base['A'+str(k)]=act==k
        for j,window in enumerate(['early','late']):
            ok=(act==k)&(stage==j)
            if ok.any():base[f'A{k}'+window]=ok
    for label,ok in base.items():
        r=np.flatnonzero(ok)
        for target,j in [('both',[0,1]),('elite',[0]),('boss',[1])]:
            yield label,target,r,j
    for e in sorted({x for u in rows for x in u['enemies']}):
        target=[int(e.endswith('_BOSS'))]
        subset=[i for i,t in enumerate(rows) if e in t['enemies']]
        yield 'enemy',e,np.array(subset),target
def report(kind,data,rows,sizes,tables):
    p=data['pred'];y=data['loss'];dead=data['dead'];arms=list(map(str,data['models']))
    worlds=data['world'];ix=len(sizes)-1
    assert sorted(set(worlds))==list(worlds) and list(worlds)==[v['seed'] for v in rows]
    tree=kind=='transfer'
    group='tree' if tree else 'absolute'
    metrics=defaultdict(list)
    for i,row in enumerate(rows):
        cases=[]
        for j in range(2):
            q=question(p[i,:,:,j],y[i,:,j],dead[i,:,j],row,p[i,:,:,1-j])
            cases.append(q)
            for a,m in enumerate(arms):
                vals={k:metric_mean(x[a]) for k,x in q.items() if k not in ('choice','shared_idx','g_choice')}
                for k in ('choice','shared_idx','g_choice'):
                    if k in q:vals[k]=q[k][a].tolist()
                if tree:vals['additive']=1-vals['nonadd']/vals['centered'] if vals['centered']>0 else None
                tables[group+'_cases'].append(dict(seed=row['seed'],act=row['act'],floor=row['floor'],enemy=row['enemies'][j],
                    cap=row['cap'],size=row['size'],model=m,history_idx=row['history'],**vals))
        for k in q:metrics[k].append(np.stack([z[k] for z in cases]))
    full={k:np.stack(v) for k,v in metrics.items()} # world,enemy,model,init
    full['changed']=full['choice']!=full['choice'][:,:,ix-1:ix,:]
    full['changed_v7']=full['choice']!=full['choice'][:,:,len(sizes):len(sizes)+1,:]
    full['x_vs_V7']=full['x'][:,:,len(sizes):len(sizes)+1,:]-full['x']
    if not tree:
        full['shared_change']=full['shared_idx']!=full['shared_idx'][:,:,ix-1:ix,:]
        full['shared_vs_V7']=full['shared'][:,:,len(sizes):len(sizes)+1,:]-full['shared']
    def collapse(x,axis):
        n=np.isfinite(x).sum(axis)
        return np.divide(np.nansum(x,axis),n,out=np.full(n.shape,np.nan),where=n>0)
    stat='x' if tree else 'mse'
    for label,target,i,j in subsets(rows):
        sub={k:collapse(x[i][:,j],1) for k,x in full.items() if k not in ('choice','shared_idx','g_choice')}
        base=dict(scope=label,target=target,worlds=len(i))
        values={k:x.mean(-1) for k,x in sub.items()}
        for a,m in enumerate(arms):
            point={k:metric_mean(x[:,a]) for k,x in values.items()}
            point.update(rmse=rmse(point['mse']),hist_rmse=rmse(point['hist_mse']))
            if tree:
                point['additive']=1-point['nonadd']/point['centered'] if point['centered']>0 else None
                point['big_worlds']=int(np.isfinite(values['big_rank'][:,a]).sum())
            if label=='enemy':
                truth=y[i,:,j[0]].mean((1,3))
                point.update(zip(['p10','p50','p90'],np.quantile(truth,[.10,.50,.90])))
                point.update(battles=truth.size*8)
            for key in (['mse','x_save','x_over_g','x_vs_V7','rank','local'] if tree else ['mse','hist_mse','shared_vs_V7']):
                if len(i)>1:
                    _,point[key+'_lo'],point[key+'_hi']=paired(values[key][:,a])
            tables[group].append(dict(base,model=m,**point))
        for k in range(1,len(sizes)):
            sm,lg=k-1,k
            for init in [-1,0,1,2]:
                r=dict(base,panel=kind,small=sizes[sm],large=sizes[lg],init='mean' if init==-1 else RUNS[init])
                for key in ['mse','A','B','common','local','hist_mse','x','x_A','x_B','rank','x_dead']+(['class_x','class_local','g','top4_loss'] if tree else ['shared']):
                    val=values[key] if init<0 else sub[key][...,init]
                    delta=val[:,sm]-val[:,lg]
                    if key=='rank':delta=-delta
                    r[key],r[key+'_lo'],r[key+'_hi']=paired(delta)
                    if key==stat:r.update(better=int((delta>0).sum()),worse=int((delta<0).sum()))
                pick=full['choice'][i][:,j]
                change=pick[:,:,lg]!=pick[:,:,sm]
                r['changed']=float((change if init<0 else change[...,init]).mean())
                tables['adjacent'].append(r)
        if label=='all':
            for seed,idx in enumerate(RUNS):
                for a,m in enumerate(arms):
                    tables['initializations'].append(dict(base,panel=kind,model=m,init=idx,
                        **{k:metric_mean(z[:,a,seed]) for k,z in sub.items()}))
        if label=='all' and target=='both':
            delta=values[stat][:,ix-1]-values[stat][:,ix]
            estimate=paired(delta)
            folds=[float((values[k][:,ix-1]-values[k][:,ix]).mean()) for k in (['x_A','x_B'] if tree else ['A','B'])]
            for s,d in enumerate(delta):
                tables['paired_worlds'].append(dict(panel=kind,seed=int(worlds[s]),act=rows[s]['act'],first=values[stat][s,ix-1],
                    last=values[stat][s,ix],delta=d,loo=(delta.sum()-d)/(len(delta)-1) if len(delta)>1 else None))
    if not tree:exposure(p,y,rows,arms,sizes,tables)
    return dict(estimate=estimate,folds=folds,worlds=len(rows),act1=sum(r['act']==1 for r in rows),
        act2=sum(r['act']==2 for r in rows),act3=sum(r['act']==3 for r in rows))

def exposure(p,y,rows,arms,sizes,tables):
    a,b=y.mean(-1).transpose(1,0,2,3)
    err=((p-a[:,None,None])*(p-b[:,None,None])).mean((2,3)) # world, method, path
    for size in sizes:
        for field in ('known','pair','type'):
            mask=np.array([r['exposure'][size][field] for r in rows],bool)
            for on in (True,False):
                ok=mask==on
                ids=np.flatnonzero(ok.any(1))
                z=np.stack([err[i][:,ok[i]].mean(1) for i in ids]) if len(ids) else None
                for j,name in enumerate(arms):
                    point=dict(pool=size,field=field,flag=int(on),paths=int(ok.sum()),worlds=len(ids),model=name)
                    if len(ids):
                        q=z[:,j].mean()
                        gain,lo,hi=paired(z[:,len(sizes)-2]-z[:,j])
                        point.update(mse=q,rmse=rmse(q),gain_vs_adjacent=gain,lo=lo,hi=hi)
                    tables['exposure'].append(point)
