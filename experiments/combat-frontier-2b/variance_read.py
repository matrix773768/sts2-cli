"""Pairwise variation and choice error. No frozen held-out battle is read."""
from variance_run import *
from deep_read import patched,learn,np
LABEL=['hp','own','pooled','flat','fixed']
def item(j,g):
    v=data(f'variance/{j}.gz')
    assert v['r']==g['r'] and v['cfg']['rule']==rule()
    y=v['result'];assert y['tape']==old('anchor/T',v['r'])['tape']
    b=point(y,g['at']);assert strip(b)==g['prior']
    p=b.get('resource',{})
    meta=dict(j=j,i=g['r']['i'],status=p.get('status','absent'),n=len(g['paths']),conditions=0,gaps=0,cols=0,
        same=0,matches=0,wall=y['whole']/1.e9,seconds=(y['cpu']+v['worker_cpu'])/1.e9,steps=p.get('steps',0))
    if 'alloc'not in p:return meta,None
    assert p['committed']==g['paths'][0]and p['actual']==p['original'] and p['test']is None
    assert p['indices']==[u[0]for u in p['alloc']]
    n=len(g['paths']);mat=np.zeros((96,n,5));initial=mat.copy();original=np.zeros((96,n))
    reverse=[p['indices'].index(a)for a in g['ix']]
    value=np.array(p['rolls']).T[:,reverse].astype(float)
    v8=point(data(f'r8all/plain-{j}.gz')['result'],g['at'])['resource']
    for k,pos in enumerate(reverse):
        action,x,r=p['alloc'][pos]
        assert len(x)==len(r)==96
        if v8.get('indices'):
            same=v8['rolls'][v8['indices'].index(action)]
            meta['same']+=int(np.array_equal(same,x[:len(same)]));meta['matches']+=1
        original[:,k]=x;meta['cols']+=len(r)
        for t,row in enumerate(r):
            for h,(offset,lst,miss)in enumerate(row):
                assert 0<=offset<8
                z=np.asarray(lst)
                assert z.shape==(4,5)and np.isfinite(z).all()and np.min(z)>=0
                assert (z[:,1:]<=z[:,:1]).all()
                d=z[0]-z.mean(axis=0)
                mat[t,k]+=d
                if not h:initial[t,k]=d
                meta['conditions']+=1;meta['gaps']+=int(miss)
    val={'ordinary':original,'raw':value}
    for h,m in enumerate(LABEL):
        val[m]=value-mat[:,:,h]
        val['first_'+m]=value-initial[:,:,h]
    return meta,val
def variance(arr):
    return float(np.var(learn.hp(arr),axis=0,ddof=1).sum())
def totals(nsites):
    a=data('recheck/early.gz');b=data('recheck/deep.gz')
    assert a['cases']==b['cases']
    safe()
    stats=[];rx=[];pairs=[];costs=[]
    for j,g in enumerate(a['cases'][:nsites]):
        info,values=item(j,g);stats.append(info)
        if values is None:continue
        h=learn.block('early',a,j)
        y=patched()('deep',b,j)
        ref=np.vstack([h,y])
        # Only the sensitivity uses the isolated cut after insertion.
        # Also report fully frozen first and last 24, and bound the missing input.
        assert g['j']==j
        rx.append((g,values,ref))
        for n in (16,24,48,96):
            source=learn.hp(values['raw'][:n])
            for m,raw in values.items():
                z=learn.hp(raw[:n])
                controls=source-z
                variability=variance(z);base=variance(source)
                var_c=variance(controls)
                paired=(base+var_c-variability)/2
                gap=(z-learn.hp(ref)).mean(axis=0)if n==96 else z.mean(axis=0)-learn.hp(ref).mean(axis=0)
                pairs.append(dict(j=j,donor=g['r']['i'],n=n,m=m,k=len(gap)-1,variance=variability,
                    original=base,control=var_c,covariance=paired,shift=controls.mean(axis=0).sum(),
                    absolute=np.abs(gap[1:]).sum(),loss=np.sum(gap**2),neg=int(np.sum(raw[:n]<0))))
        if j%10==0:print('measured',j,now(),flush=True)
    if nsites!=47:return
    save(DOC/'VARIANCE-STATUS.csv',stats);save(DOC/'VARIANCE-PAIRS.csv',pairs)
    record=[];result=[];fit={}
    for (n,m)in dict.fromkeys((u['n'],u['m'])for u in pairs):
        u=[v for v in pairs if (v['n'],v['m'])==(n,m)]
        def total(key):return sum(q[key]for q in u)
        count=total('k')
        beta=total('covariance')/max(1e-10,total('control'))
        fit[n,m]=beta
        costs.append(dict(n=n,m=m,k=count,var=total('variance')/count,ratio=total('variance')/total('original'),
            shift=total('shift')/count,beta=beta,mae=total('absolute')/count,rmse=(total('loss')/count)**.5,negative=total('neg')))
        if n==24:print(m,*[round(costs[-1][k],4)for k in ('ratio','beta','mae')])
    for n in (16,24,48,96,-48):
        for m in rx[0][1]:
            if n<0 and (m=='ordinary'or m.startswith('first')):continue
            v=[];pre=[];end=[];cal=[];alt=[]
            for g,values,ref in rx:
                if n<0:
                    alpha=fit[48,m]
                    raw=values['raw'][48:]
                    z=raw-alpha*(raw-values[m][48:])
                else:z=values[m][:n]
                delta=learn.hp(z).mean(axis=0)
                top=int(np.argmax(delta))
                if delta[top]<1e-9:top=0
                q=learn.record(g,top,ref)
                v.append(q);pre.append(learn.record(g,top,ref[:24]));end.append(learn.record(g,top,ref[-24:]))
                cal.append(delta[top]);alt.append(int(g['j']==16 and top==7))
                record.append(dict(m=m,n=n,**q,pilot=delta[top],first=pre[-1]['delta'],last=end[-1]['delta'],missing=alt[-1]))
            r=learn.summary(v,dict(n=n,m=m))
            r.update(first=learn.summary(pre,{})['hp'],last=learn.summary(end,{})['hp'],pilot=sum(cal)/47,
                missing=sum(alt),lower=r['hp']-11*sum(alt)/96/47,upper=r['hp']+69*sum(alt)/96/47)
            result.append(r)
            if n==24 and m in ['raw','own','ordinary']:print('gains',m,r['changed'],r['first'],r['hp'],r['last'])
    save(DOC/'VARIANCE-COST.csv',costs);save(DOC/'VARIANCE-GAINS.csv',result);save(DOC/'VARIANCE-SITES.csv',record)
if __name__=='__main__':totals(int(sys.argv[1]))
