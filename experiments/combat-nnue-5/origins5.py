"""Existing OD1 training only. Derive task-local groups from identities, never outcomes."""
from env5 import *
OD=LOG/'outer-data-1/run01'
def register():
    import acquire
    t=acquire.base()
    import gates8 as g
    roles=get(LOG/t.access.NIGHT/'roles.gz')
    assert len(roles['do_not_open'])==4864 and digest(LOG/t.access.NIGHT/'roles.gz')==get('origin.json')['roles']
    ban={str(v)for block in roles.values()for r in block for v in r[2:]}
    ban.update(['5786','24978','24986'])
    def ids(z):return {str(z[k])for k in ('master','low32','seed','canon')}
    for r in get(Z/'registry.json')['plan']:ban.update(ids(r))
    for i in range(4294920000,4294920000+16000):ban.update(ids(g.identity(i)))
    for f in [ROOT/'experiments/outer-route-p2/results/exclude.csv']:
        if f.is_file():
            for x in csv.DictReader(f.read_text('utf-8-sig').splitlines()):
                ban.update(str(y) for y in x.values() if str(y).isdigit())
    sys.path.insert(1,str(HOME.parent/'outer-data-1'))
    import reader
    ds=reader.Dataset('fresh')
    assert ds.data['roles']==['training'] and len(ds)==27736
    assert ds.hash==get(ROOT/'docs/outer-data-1/receipts.json')['snapshots']['fresh']['hash']=='d8957c29f95f11b23b82b82cc03922944244cbfe3f541cf7492f719193a12805'
    pool=[];seen=Counter()
    for i in range(len(ds)):
        r=ds.record(i);s=r['seed'];ref=r['ref']
        assert r['source']=='training'and ref[:3]==[s,'L',f'training/{s}-L.gz']
        z=g.identity(s);seen.update(ids(z))
        pool.append((number('od1.nnue5',z['master']),z,i,ref[2:5]))
    clean=[dict(index=i,**z,ref=f)for _,z,i,f in sorted(pool)if len(ids(z))==4 and not ids(z)&ban and all(seen[k]==1 for k in ids(z))]
    print(len(clean),len(ban),flush=True)
    assert not clean
    save("retired.json",dict(od=ds.hash,rows=len(ds),passCount=len(clean),ban=sha(raw(sorted(ban)))))
    prior=LOG/'combat-optimal-5/run01'
    assert digest(prior/'exclude.gz')==get(prior/'initial.json')['initial']['seed_domain_registry']['excluded']
    for i in get(prior/'exclude.gz'):
        ban.add(str(i))
        if 0<=i<2**32:ban.update(ids(g.identity(i)))
    guard()
    plan=[];seen=set()
    for j in range(12000):
        n=3720000000+number('NNUE5/FRESH',j)%10000000
        z=g.identity(n);a=ids(z)
        if len(a)!=4 or a&ban or a&seen:continue
        seen.update(a);k=len(plan)
        # Pilot uses first 20 tune worlds. Disjoint reserves assigned before any scene.
        role='tune' if k<48 else 'fit' if k<1008 else 'transfer' if k<1168 else 'review'
        plan.append(dict(id=k,role=role,**z))
        if len(plan)==1328:break
    assert len(plan)==1328
    print(save('native-registry.gz',dict(rows=plan,ban=sha(raw(sorted(ban))),banned=len(ban))))
def collect(start,end,step):
    import acquire
    acquire.OUT=OUT
    rows=get('native-registry.gz')['rows']
    with acquire.human() as (c,cfg,d):
        for r in rows[start:end:step]:
            guard()
            i=r['id'];name=f'prefix/{i}.gz'
            if (OUT/name).exists():continue
            assert r['role'] in ('tune','fit') or (OUT/'lock.json').exists()
            a0=elapsed()
            try:a=c.lab.full(r['seed'],cfg)
            except Exception as ex:
                save(name,dict(index=i,error=str(ex)[:400],host=d.name))
                if not c.lab.detach(str(ex)):raise
                continue
            assert a['verified'] and a['verification']=='FULL'
            w=a['world'];assert w['world']==r['seed']
            if i==0:print(list(w)[:35],str(w['settled'][-1])[:300],str(w['tape'][:6]))
            assert all(type(k)is int for k in w['tape'])
            save(name,dict(index=i,seed=r['seed'],host=d.name,cfg=cfg,proof=sha(c.lab.encode(a['proof'])),
               actions=w['tape'],seconds=elapsed()-a0))
            print(i,len(w['tape']),len(w['settled']),w['settled'][-1]['enc'] if w['settled'] else None,round(elapsed()-a0,3),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:collect(*map(int,sys.argv[1:]))
