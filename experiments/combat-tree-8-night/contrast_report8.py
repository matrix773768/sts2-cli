"""Cost and dispersion must be measured separately. Paired signed prices, never V* error."""
from night8 import *
def mean_or_none(x):return mean(x)if x else None
def dataset(label):
    lock=get(f'contrast/{label}/design.json')
    data=[]
    for j,row in enumerate(lock['positions']):
        p=OUT/f'contrast/{label}/d{j:03}.gz'
        if not p.is_file():continue
        x=read(p)
        if x['status']!='ok':continue
        assert x['pos']==row[2:]and x['cell']==row[0]
        data.append(x)
    return lock,data
def clocks(rows):
    metrics=defaultdict(list)
    for x in rows:
        for method,pure,elapsed,cpu,split,bank,count in x['clocks']:
            menu,index,setup,gen,cloned,action,mu,child,child_index,lookup,build=split
            metrics[method].append([pure/1e6,elapsed/1e6,cpu/1e6,setup/1e6,menu/1e6,lookup/1e6,build/1e6,
                index/1e6,child_index/1e6,count[14],count[15],count[0]+count[8]+count[10]+count[14],*bank])
    out=[]
    for i,obs in sorted(metrics.items()):
        n=len(obs)
        assert n==3*len(rows)
        out.append(dict(mode=i,roots=len(rows),n=n,**dict(zip('strategy_ms wall_ms cpu_ms setup_ms menu_ms cache_ms table_ms sort_ms inner_sort_ms prefix_edges prefix_avoided all_edges lookup hit rival computed avoided'.split(),
            map(mean,zip(*obs)),strict=True))))
    return out
def variance(rows):
    half=len(rows[0]['heldout'][0][0])//2
    q=[v['samples']for v in rows]
    paired=mean(v[0]['v']for v in q)
    indep=mean(v[0]['separate']for v in q)
    actual=mean(v[1]['v']for v in q)
    better=sum(v[0]['v']<v[0]['separate']-1e-10 for v in q)
    worse=sum(v[0]['v']>v[0]['separate']+1e-10 for v in q)
    test=[v[0]['v']/v[0]['separate']for v in q if v[0]['separate']>1e-7]
    return dict(roots=len(rows),origins=len(set(x['pos'][0]for x in rows)),per_side=half*2,var_paired=paired,var_indep=indep,var_measured=actual,
        positive=better,negative=worse,flat=len(rows)-better-worse,sample_ratio=paired/max(1e-12,indep),median_ratio=median(test)if test else None)
def empirical(rows):
    # The two independent groups of re-prices provide a common held-out reference for each small estimator.
    result=[]
    for x in rows:
        u=[]
        for a,b in x['heldout']:
            g=[p[0]-q[0]for p,q in zip(a,b,strict=True)]
            u.append(g)
        mid=len(u[0])//2
        target=mean(u[0][mid:]+u[1][mid:])
        for m in (2,4,5,8,10,16,20,40,80):
            if m>mid:continue
            for paired,z in enumerate(u):
                for j in range(0,mid-m+1,m):
                    e=mean(z[j:j+m])
                    result.append((m,paired,(e-target)**2,abs(e-target),float(e*target<0)))
    return [dict(n=m,mode=('paired','independent')[q],rmse=math.sqrt(mean(s[2]for s in result if s[:2]==(m,q))),
                mae=mean(s[3]for s in result if s[:2]==(m,q)),opposite=mean(s[4]for s in result if s[:2]==(m,q))) for m,q in sorted(set(i[:2]for i in result))]
def report(label,out=False):
    lock,rows=dataset(label)
    vals=[];err=[];cost=[]
    for name,subset in [('all',rows),('ordinary',[r for r in rows if r['cell']in ('1Normal','1Weak')]),('hard',[r for r in rows if r['cell']not in ('1Normal','1Weak')])]:
        if not subset:continue
        v=variance(subset)
        print(name,[(k,round(x,3))for k,x in v.items()if x is not None])
        vals.append(dict(group=name,**v))
        for z in clocks(subset):
            if name=='all':print('ms',z['mode'],[round(z[k],3)for k in 'strategy_ms wall_ms cpu_ms cache_ms table_ms prefix_edges all_edges hit rival lookup'.split()])
            cost.append(dict(group=name,**z))
        err.extend(dict(group=name,**v)for v in empirical(subset))
    if out:
        assert len(rows)==len(lock['positions'])
        publish('SHARING.csv',cost);publish('VARIANCE.csv',vals);publish('PRECISION.csv',err)
    return vals,cost,err
if __name__=='__main__':report(sys.argv[1],len(sys.argv)>2)
