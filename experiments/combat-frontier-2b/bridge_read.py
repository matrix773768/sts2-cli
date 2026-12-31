"""DEV diagnostic with matched starts. Earlier complete columns remain the independent comparison."""
import runpy
from pathlib import Path
globals().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('bridge.py'))).items()if not k.startswith('_')})
from learn import record,summary,hp,pick
import numpy as np
def sample(ref,j,n,with_missing=False):
    g=ref['cases'][j];label=ref['label'];table=[]
    for k in range(n):
        if label=='deep'and k==1 and not with_missing:continue
        tag=f"{label}/{g['name']}-{k}.gz"
        partial=label=='deep'and j==16 and k==1
        if partial:
            z=data('partial/'+tag)
            assert z['missing']==[7]and z['max_hp']==80
            x=[u['settled']if u else np.nan for u in z['runs']]
            assert np.isnan(x[7])
        else:
            z=data('recheck/'+tag)
            assert z['j']==j and z['col']==k
            x=[u['settled']for u in z['runs']]
            check=data('verified/'+tag)
            assert check['source']=='frozen'and check['ticket']==z['ticket']and check['settled']==x
            assert check['sha']==digest(OUT/('recheck/'+tag))
        assert z['ticket']==common(label,g,k) and len(x)==len(g['paths'])
        table.append(x)
    return np.array(table,dtype=float)
def matrix(g,name):
    k=g['j'];path=f'bridge2/{name}-{k}.gz'
    obj=data(path);y=obj['result']
    mode,count=ARM_MAP[name]
    rule=dict(rule8('r8all',mode),pilot=192,survey=count)
    assert obj['r']==g['r']and obj['bin']==binary('g8')and obj['cfg']['rule']==rule
    t=old('anchor/T',g['r'])
    assert t['tape']==y['tape']and t['settled']==y['settled']
    entry=point(y,g['at']);p=entry['resource']
    assert strip(entry)==g['prior']and p['committed']==g['paths'][0]
    assert p['original']==g['ix'][0]and sorted(p['indices'])==sorted(g['ix'])
    old8=data(f'r8all/{mode}-{k}.gz')
    z=point(old8['result'],g['at'])['resource']
    assert p['indices']==z['indices']
    def prepare(artifact):
        guard=artifact['guard7']
        return {a[0]:a[-1]for a in guard['evidence']}
    def raw(data):
        return np.array(data['rolls'],float)[[data['indices'].index(j)for j in g['ix']]].T
    effective=prepare(p);prev=prepare(z)
    assert prev.keys()==effective.keys()and all(prev[v][:len(x)]==x for v,x in effective.items())
    assert all(a[-2]==count+192 for a in p['guard7']['evidence'])
    a,b=raw(p),raw(z)
    assert a.shape==(192,len(g['paths']))and b.shape==(32,len(g['paths']))
    if mode==name and effective==prev:assert np.array_equal(a[:32],b)
    weight=np.array([v[3]+v[4]for v in p['alloc']]).sum(axis=0)
    u=dict(j=k,mode=name,n=len(g['ix']),changed=len([v for v in effective if prev[v]!=effective[v]]),
        diff32=np.count_nonzero(a[:32]!=b),wall=y['whole']/1e9,steps=p['steps'],same=p['actual']==p['original'],
        **dict(zip(['lookups','raised','reduced','target','mapped','hits','adjusted'],weight,strict=True)))
    return a,u,effective
def clean_square(x):
    # E over every ordered pair of distinct columns. The terms may be negative.
    n=len(x)
    return (x.sum(axis=0)**2-(x*x).sum(axis=0))/(n*(n-1))
def compute(methods,n):
    confirm_plan();early=data('recheck/early.gz');deep=data('recheck/deep.gz')
    same=data('recheck/same.gz')
    assert same['cases']==deep['cases']==early['cases']
    sizes=(8,18,32,64,128,192)
    probes=[];scores=[];terms=[];oc=[];changes=[];queues=collections.defaultdict(list)
    for j,g in enumerate(same['cases']):
        guard()
        external=np.vstack((sample(early,j,24),sample(deep,j,72,True)))
        truth=np.delete(external,25,axis=0)
        assert truth.shape==(95,len(g['paths']))and np.isfinite(truth).all()
        assert np.isnan(external).sum()==int(j==16)
        values={};suffix=[]
        for m in methods:
            v,r,guarded=matrix(g,m)
            probes.append(r);values[m]=v;suffix.append(guarded)
        assert all(v==suffix[0]for v in suffix[:2])
        if n:
            values['T']=sample(same,j,n)
        y=hp(truth)[:,1:]
        for m,v in values.items():
            d=hp(v);x=d[:,1:]
            # This is the RMS error of estimated differences for a single menu,
            # using two independent groups of tickets to estimate the mean error.
            a=x.mean(axis=0);b=y.mean(axis=0)
            err=a-b;gap=err**2
            b2=clean_square(x)+clean_square(y)-2*a*b
            np.testing.assert_allclose(b2,gap-x.var(axis=0,ddof=1)/len(x)-y.var(axis=0,ddof=1)/len(y),atol=1e-10)
            compare=x[:n]-hp(values['T'])[:,1:]if n else np.zeros_like(x[:16])
            for i in range(len(g['ix'])-1):
                terms.append(dict(j=j,donor=g['r']['i'],cell=g['r']['cell'],m=m,i=i+1,x=a[i],t=b[i],err=err[i],
                    mse=gap[i],b2=b2[i],variance=x[:,i].var(ddof=1),tv=y[:,i].var(ddof=1),
                    paired=compare[:,i].var(ddof=1),paired_bias=clean_square(compare)[i],
                    diff32=(x[:min(len(x),32),i].mean()-b[i])**2,pp=(x[:n,i].mean()-b[i])**2 if n else 0,
                    same32=np.mean(x[:32,i]==0),opp=int(a[i]*b[i]<0),important=int(abs(b[i])>=2),
                    signed=np.sign(b[i])*a[i]))
            for size in sorted(set([u for u in sizes if u<=len(v)]+[len(v)])):
                r0=d[:size];util=r0+20*hp(v[:size]>0)
                matrix0={'value':pick(r0),'guard':pick(r0,.45,.48),'win':pick(util,.45,.48)}
                if size>=32:
                    h=pick(r0[:18],.45,.48)
                    test=r0[18:,h]
                    matrix0['confirm']=h if test.mean()>.45+.48*test.std(ddof=1)/len(test)**.5 else 0
                for role,k in matrix0.items():
                    u=record(g,k,truth)
                    u.update(mode=m,size=size,rule=role,forecast=float(r0[:,k].mean()),lead=int(k>0),q95=truth[:,k].mean(),
                             gap=float(np.max(y.mean(0),initial=0)-u['delta']))
                    if j==16:
                        assert k==7 or np.isfinite(external[:,k]).all()
                    column=external[:,k]-external[:,0]
                    u.update(low96=np.nan_to_num(column,nan=-external[25,0]).mean(),
                        high96=np.nan_to_num(column,nan=80-external[25,0]).mean())
                    scores.append(u);queues[m,size,role].append(u)
            if m!='plain':
                raw=values['plain'][:len(v)]
                changes.append(dict(j=j,m=m,plays=v.size,settled=int((v!=raw).sum()),win=int(((v>0)!=(raw>0)).sum()),
                    pair=int((hp(v)[:,1:]!=hp(raw)[:,1:]).sum()),pairs=(v.shape[1]-1)*len(v),
                    shift=np.mean(abs((hp(v)-hp(raw)).mean(0)[1:])),
                    cover=int(np.any(hp(v)[:,1:]!=hp(raw)[:,1:]))))
        if not j%10:print(j,now(),flush=True)
    out=[]
    for (m,size,rule),u in queues.items():
        assert len(u)==47
        z=summary(u,dict(mode=m,size=size,rule=rule))
        z.update(low96=mean(p['low96']for p in u),high96=mean(p['high96']for p in u),forecast=mean(p['forecast']for p in u),
            gap=mean(p['gap']for p in u),drop=mean(sorted(p['delta']for p in u)[:-1]))
        out.append(z)
    noise=[]
    for subset in ['all','important','1Boss','2Boss','1Elite','2Elite','2Normal']:
        for m in values:
            v=[r for r in terms if r['m']==m and(subset=='all'or subset==r['cell']or(subset=='important'and r['important']))]
            if not v:continue
            stat=lambda f:mean(r[f]for r in v)
            noise.append(dict(subset=subset,m=m,n=len(v),**{k:stat(k)for k in
              ['err','mse','b2','variance','tv','paired','paired_bias','diff32','pp','same32','opp','signed']},
              mae=mean(abs(r['err'])for r in v),avgT=mean(abs(r['t'])for r in v)))
    base=f'BRIDGE-{n}-'
    for tag,d in [('FLOW',probes),('PICKS',scores),('ACTIONS',terms),('COST',out),('NOISE',noise),('SHIFT',changes)]:
        if tag in ('ACTIONS','PICKS'):
            # Full diagnostics stay outside the light delivery.
            from fresh import pack
            small=[{k:(v.item()if isinstance(v,np.generic)else v)for k,v in row.items()}for row in d]
            pack(W/(base+tag+'.gz'),small,time.perf_counter())
        else:save(DOC/(base+tag+'.csv'),d)
    print([(k['m'],round(k['b2'],2),round(k['variance'],2))for k in noise if k['subset']=='all'])
    print([(k['mode'],k['size'],round(k['hp'],3))for k in out if k['size']in (32,192)and k['rule']=='value'])
if __name__=='__main__':compute(sys.argv[2:],int(sys.argv[1]))
