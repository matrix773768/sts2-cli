"""Rank, suffix, calibration and sensitivity diagnostics. No new selection rule."""
from metrics10 import *
import hashlib

def midranks(x):
    z=np.argsort(x,kind='stable')
    r=np.empty(len(x),dtype=float)
    i=0
    while i<len(x):
        j=i+1
        while j<len(x) and x[z[i]]==x[z[j]]:j+=1
        r[z[i:j]]=(i+j-1)/2
        i=j
    return r-r.mean()
def rank(px,ty):
    x=np.asarray(px);y=np.asarray(ty)
    i,j=np.triu_indices(len(x),1)
    signs=np.sign((x[i]-x[j])*(y[i]-y[j]))
    u,v=midranks(x),midranks(y)
    divisor=np.linalg.norm(u)*np.linalg.norm(v)
    return dict(direction=float((signs.mean()+1)*.5),tie=float(np.mean(x[i]==x[j])),
        target_tie=float(np.mean(y[i]==y[j])),rho=float(u@v/divisor) if divisor else None,
        flat=int(np.all(y==y[0])))
def graded(candidates,p,y):
    x=min(candidates,key=p.get)
    raw=[p[i] for i in candidates];truth=[y[i] for i in candidates]
    scores=sorted(raw)
    return dict(top=list(x),gap=scores[1]-scores[0],spread=scores[-1]-scores[0],
        margin=sorted(truth)[1]-min(truth),measured_range=max(truth)-min(truth),value=p[x],actual=y[x],
        hit=int(y[x]==min(truth)),gain=fmean(truth)-y[x],near=int(scores[1]-scores[0]<=EPS),**rank(raw,truth))
def rankings(ctx,names,decisions,dose,unit):
    rows=[];suffix=[];cal=[]
    lookup={(q['id'],q['enemy'],q['discovery']):q for q in decisions if q['k']==dose}
    for meta,_,models,a,b in ctx:
        for test,disc,train,hold in zip(names,names[::-1],(b,a),(a,b),strict=True):
            y=values(hold)
            scores=[(m['arm'],m['run'],*registered(m)) for m in models]
            d=lookup[meta['id'],meta['enemy'],disc]
            scores.append(('measured',0,values(train),d['paths']))
            for arm,run,p,chosen in scores:
                common=dict(**meta,arm=arm,run=run,test=test)
                for depth in (1,2,3):
                    rows.append(dict(**common,depth=depth,**graded(seq(depth),p,y)))
                q=[min((m for m in LEAVES if m[0]==i),key=p.get) for i in range(4)]
                if arm=='measured':assert [list(m) for m in q]==d['suffix']
                lead=tuple(chosen['G' if arm=='measured' else 'D1']['path'])
                full=tuple(chosen['X' if arm=='measured' else 'D3']['path'])
                assert q[full[0]]==full
                mid=q[lead[0]]
                suffix.append(dict(**common,paths=[list(m) for m in q],pred=[p[m] for m in q],truth=[y[m] for m in q],
                    greedy=list(lead),same_first=int(lead[0]==full[0]),gain_after_first=y[lead]-y[mid],
                    gain_first=y[mid]-y[full],total=y[lead]-y[full],**graded(q,p,y)))
                if arm!='measured' and (arm=='V7')!=(unit=='N'):continue
                for setname,paths in [('all',LEAVES),('greedy',[lead]),('exhaustive',[full])]:
                    residual=[p[m]-y[m] for m in paths]
                    cal.append(dict(**common,subset=setname,pred=fmean(p[m] for m in paths),
                        actual=fmean(y[m] for m in paths),bias=fmean(residual),
                        under=fmean(-d for d in residual),mae=fmean(abs(d) for d in residual),
                        mse=fmean(d*d for d in residual)))
    return dict(ranks=rows,suffix=suffix,calibration=cal)

def diagnostic_summary(rows,group,fields):
    for k,q in groups(rows,['arm']+group).items():
        for fold,part in foldsets(q):
            for s,v in scope(part):
                yield dict(**dict(zip(['arm']+group,k)),test=fold,scope=s,queries=len(set(map(question,v))),
                    **{f:wa(v,f) for f in fields})
def diag_tables(ctx,names,directions,dose,unit):
    d=rankings(ctx,names,directions,dose,unit)
    cols=['gap','spread','margin','measured_range','value','actual','hit','gain','near','direction','tie','target_tie','rho','flat']
    d['rank_summary']=list(diagnostic_summary(d['ranks'],['depth'],cols))
    d['suffix_summary']=list(diagnostic_summary(d['suffix'],[],cols+['same_first','gain_after_first','gain_first','total']))
    d['calibration_summary']=list(diagnostic_summary(d['calibration'],['subset'],['pred','actual','bias','under','mae','mse']))
    return d

def vectorized(v):
    n=len(v)
    i=np.arange(n);p=v[:,:4].argmin(1)
    q=v[:,4:20].reshape(n,4,4)[i,p].argmin(1)
    leaves=v[:,20:].reshape(n,16,4)
    g=(4*p+q)*4+leaves[i,4*p+q].argmin(1)
    x=v[:,20:].argmin(1)
    return g,x
def perturb(ctx,data,scales,random_seed):
    builds=data['lock']['prediction']['trees']
    for meta,_,models,a,b in ctx:
        labels=np.asarray([[fmean(t[0] for t in w[p]) for p in LEAVES] for w in (a,b)])
        for m in models:
            f='N' if m['arm']=='V7' else 'H'
            keys=[d[f] for d in builds[m['id']][:84]]
            codes={k:i for i,k in enumerate(dict.fromkeys(keys))}
            ix=[codes[k] for k in keys]
            original=np.array(m['values'][:84],dtype=float)
            assert all(original[j]==original[keys.index(k)] for j,k in enumerate(keys))
            args='|'.join(map(str,[random_seed,m['id'],m['enemy'],m['arm'],m['run']]))
            seed=int(hashlib.sha256(args.encode()).hexdigest()[:16],16)
            noise=np.random.default_rng(seed).normal(size=(DRAWS,len(codes)))[:,ix]
            p=m['picks']['3']
            actual_g,actual_x=[LEAVES.index(tuple(p[t]['path'])) for t in ('D1','D3')]
            for rate in (0.,*NOISE):
                sigma=rate*scales[m['enemy']][f]
                v=original+sigma*noise
                g,x=vectorized(v)
                if not rate:assert np.all(g==actual_g) and np.all(x==actual_x)
                for d in [1,3]:
                    p0=next(iter(route(dict(zip(TREE,v[0])),d)[0]))
                    assert p0==LEAVES[int((g if d==1 else x)[0])]
                for test,y in zip(('A','B'),labels):
                    yield dict(**meta,arm=m['arm'],run=m['run'],test=test,rng=str(seed),
                        rate=rate,sigma=sigma,draws=DRAWS,delta=float(np.mean(y[g]-y[x])),
                        greedy_extra=float(np.mean(y[g]-y[actual_g])),deep_extra=float(np.mean(y[x]-y[actual_x])),
                        G_change=float(np.mean(g!=actual_g)),X_change=float(np.mean(x!=actual_x)),
                        match=float(np.mean(x==g)))
def noise_summary(rows):
    for (arm,rate),r in groups(rows,['arm','rate']).items():
        for test,v in foldsets(r):
            for s,w in scope(v):
                yield dict(arm=arm,rate=rate,scope=s,test=test,**summarize(w,'delta'),
                    **{f:wa(w,f) for f in ('greedy_extra','deep_extra','G_change','X_change','match')})
def noise_tables(ctx,data,scales,random_seed):
    rows=list(perturb(ctx,data,scales,random_seed))
    return dict(noise=rows,noise_summary=list(noise_summary(rows)))

def extended(data,oa,ob,h):
    a=table(oa);b=table(ob)
    pred=data['lock']['prediction']
    items={question(t):t for t in pred['allocation']}
    rows=[]
    for v in pred['results']:
        t=items[question(v)];key=(*question(v),h)
        if str(h) not in v['picks'] or key not in a or key not in b:continue
        for name,tbl in ((oa['g'],a),(ob['g'],b)):
            y=values(tbl[key]);dead=values(tbl[key],target=1)
            methods=v['picks'][str(h)]
            choices=[tuple(methods['D'+str(i)]['path']) for i in range(1,h+1)]
            for i,p in enumerate(choices,1):
                rows.append(dict(id=v['id'],enemy=v['enemy'],seed=t['seed'],act=t['act'],tier=t['tier'],run=v['run'],
                    arm=v['arm'],test=name,horizon=h,depth=i,path=list(p),hp=y[p],death=dead[p],
                    delta=y[choices[0]]-y[p],death_diff=dead[p]-dead[choices[0]],candidates=4**h,
                    selected_endpoints=len(y)))
    stats=[]
    for (arm,d),r in groups(rows,['arm','depth']).items():
        for test,v in foldsets(r):
            stats.append(dict(arm=arm,horizon=h,depth=d,test=test,**summarize(v,'delta'),hp=wa(v,'hp'),
                              death_diff=wa(v,'death_diff')))
    return dict(extended=rows,extended_summary=stats)
