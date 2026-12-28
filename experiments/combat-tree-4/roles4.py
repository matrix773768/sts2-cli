"""Separate historical FIT, DEV migration, and genuine physical resimulations."""
from env4 import *
def assigned(rows):
    return set(x['master']for x in rows)
def pick(seq,room,n,used):
    out=[]
    for x in sorted(seq,key=lambda x:number('tree4-roster',x['entry'])):
        if x['room']!=room or x['master']in used:continue
        assert x['state'][121]==0
        out.append(x);used.add(x['master'])
        if len(out)==n:break
    assert len(out)==n,(room,n,len(out))
    return out
def roles():
    pins()
    import origin5
    source=origin5.history()
    assert raw(source)==raw(get(B/'origin.json'))
    archive=get(B/'closed.json')['private']
    def read(n):
        assert digest(B/n)==archive[n][1]
        return get(B/n)
    x=get(PREV/'real/source.gz')['rows']
    reg=read('native-registry.gz')['rows']
    blocked=get(H/'roster.gz')['data']
    assert digest(H/'roster.gz')==get(H/'lock.json')['roster']
    taken=set()
    for block in blocked.values():taken.update(assigned(block))
    import acquire,gates8
    t=acquire.base()
    permit=get(LOG/t.access.NIGHT/'roles.gz')
    assert len(permit['do_not_open'])==4864
    ban={str(k)for q in permit.values()for v in q for k in v[2:]}
    ids=set()
    for i in reg:
        w={str(i[k])for k in ['master','seed','low32','canon']}
        assert len(w)==4 and not w&(ids|ban)
        ids.update(w)
    for s,m,j in source['worlds']:
        d=gates8.identity(s)
        assert not {str(d[k])for k in ['master','seed','low32','canon']}&ids
    used=taken.copy()
    fit=[r for r in x if r['split']==0 and r['room']=='Normal']
    pilot=pick(fit,'Normal',24,used)
    fit=sorted([r for r in fit if r['master']not in used],key=lambda r:number('order.tree4',r['entry']))
    assert len(fit)>=4096
    used.update(assigned(fit))
    old={x[i]['master']for u in read('val5/plan.gz')['parts']for i in u}
    pool=[r for r in x if r['split']==1 and r['master']not in old]
    dev=pick(pool,'Normal',24,used)
    diag=pick(pool,'Normal',12,used)
    test=pick(pool,'Normal',128,used)
    weak=pick(pool,'Weak',24,used)
    fresh=[];prior=set()
    for name in ['transfer','review']:
        select=read(f'{name}/selection.gz')
        prior.update(r['index']for r in select['normal']+select['weak'])
        prior.update(r['i']for r in select['real'])
        for r in read(f'admission/{name}.gz')['rows']:
            j=r['index'];v=reg[j]
            assert v['role']==name and v['master']==r['master']and v['seed']==r['seed']
            if r['master']not in taken:fresh.append(dict(r,source=name,used5=int(j in prior)))
    native=pick(fresh,'Normal',32,used)
    assert not assigned(native)&taken
    groups=dict(pilot=pilot,fit=fit,dev=dev,diag=diag,test=test,weak=weak,native=native)
    assert sum(len(assigned(v))for v in groups.values())+len(taken)==len(used)
    meta=dict(sizes={k:[len(v),len(assigned(v))]for k,v in groups.items()},roles=source['roles'],
       excluded3=len(taken),registry=digest(B/'native-registry.gz'),old5=len(old),prior_native=sum(v['used5']for v in native),
       origin=source['data'],prior_aliases=len(ids),limits='NNUE2 split 0 fit only, split 1 historical DEV migration, no split 2. NNUE5 approved transfer/review only physical, excluding TREE3. No original panel entries.')
    print(meta)
    save('roles.json',meta)
    for k,v in groups.items():save(f'groups/{k}.gz',v)
if __name__=='__main__':roles()
