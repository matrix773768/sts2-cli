"""Read-only chain from STORAGE-2 through every frozen reader to the deployable actor."""
from od_run import *
def pin(root,ref):
    path=root/ref['path']
    assert digest(path)==ref['sha256']
    return path
def verify():
    tx=R.parent/'storage-2'
    start=load(Y/'start.json')
    assert start['storage']==digest(D.with_name('storage-2')/'results/receipt.json')
    assert start['queue']==digest(tx/'queue.json.gz') and start['boss']==digest(D/'OUTER-DEPLOY-1-BOSS.md')
    assert digest(D/'OUTER-DEPLOY-1.md')=='d48d43d975ee34425063ca122461c8d4c3d09f33c13422477a372483800e0cae'
    assert digest(D/'deploy_check.py')=='881804c0be22e95ebe496a344d32967a6084b41fd6c01a9a5044f732f54f095a'
    pins=load(tx/'queue.json.gz')
    held=load(tx/'deployment-weights.gz')
    assert pins['combat']=='ALL96-26121911'
    assert len(held['nets'])==12
    deps=dict(pins['active_files'])
    for k,h in held['files'].items():assert deps.setdefault(k,h)==h
    for k,h in deps.items():
        p=R.parent/k
        assert p.resolve().is_relative_to(R.parent) and digest(p)==h,k
    for p,h in load(tx/'queue-boss.json')['preserve'].items():
        assert digest(D.with_name('outer-search-1')/'results/comparisons'/p)==h
    source=load(CO/'build.json')
    latest=load(CO/'final.json')
    assert latest['first']==26121911 and latest['arms']['ALL96-26121911']==['ALL',96,26121911]
    assert pin(A,latest['training'])==CO/'train/frozen.json' and pin(A,latest['recipe'])==CO/'lock.json'
    pin(A,latest['binary'])
    c=load(CO/'train/frozen.json')['models'][0]
    m=load(pin(A,c))
    assert m['hash']=='eaec51b2691e075ef0520025e7a5db9123aa90fff3b7f6d712147e6619f1f78f'
    assert m['seed']==latest['first'] and m['W']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
    build=load(Y/'build.json')
    assert build['parent']==digest(CO/'build.json')
    pin(A,build['binary'])
    assert inventory(CO/'build'/source['source'])==source['code']
    assert inventory(Y/'build'/build['source'])==build['code']
    assert set(source['code'])==set(build['code'])
    delta=sorted(k for k in source['code'] if source['code'][k]!=build['code'][k])
    assert delta==['src/bin/collect.rs','src/environment.rs','src/setup.rs']
    lock=load(Y/'lock.json')
    for k,h in lock['source'].items():assert digest(D/k)==h,k
    assert lock['dose']==digest(Y/'dose.json') and lock['cold']==digest(Y/'cold.json')
    assert lock['build']==digest(Y/'build.json') and lock['n']==512
    assert not load(Y/'stop-after-deploy.json')['auto_learn']
    assert load(Y/'stop-after-deploy.json')['next'] is None
    sys.path.insert(0,str(D.with_name('combat-order-1')))
    from rp_ids_co import canon
    from co import WEIGHT
    ckpt=pin(A,WEIGHT['ckpt'])
    assert WEIGHT['hash']==m['W']
    old=load(CO/'reserve.json.gz')
    prior=set(load(CO/'reserved.json.gz'))
    plan=load(Y/'reservation.json')
    assert plan['base']==digest(CO/'reserve.json.gz') and plan['history']==digest(CO/'reserved.json.gz')
    seen=set()
    for x in plan['reserved']:
        assert x==canon(x['seed'])
        keys={x['seed'],x['low32']}
        assert len(keys)==2 and not keys.intersection(prior) and not keys.intersection(seen)
        seen.update(keys)
    assert [k for k in plan['roles']['confirm'][:512]]==lock['seeds']
    assert set(q['seed'] for q in plan['reserved'])==set(sum(plan['roles'].values(),[]))
    for field in old['keys']:assert len({q[field] for q in plan['reserved']})==2088
    for k in ('main','end'):
        prior2=load(D.with_name('outer-search-1')/f'results/comparisons/{k}-pairs.json.gz')
        for seed in prior2['seeds']:assert not seen.intersection((seed,canon(seed)['low32']))
    return dict(storage=start['storage'],reference=latest['binary'],binary=build['binary'],
        actor=c,co=m['hash'],value=WEIGHT['ckpt'],policy=digest(R/'configs/rep-battle-official.json'),reference_changes=delta,
        inputs=len(deps),verified=digest(tx/'deployment-weights.gz'),frozen=held['nets'],registry=plan['history'],
        prior=len(prior),reserved=len(plan['reserved']),rejected=plan['blocked'])
if __name__=='__main__':
    identity=verify()
    print(identity['inputs'],identity['value'],identity['prior'],identity['reserved'])
    if '--record' in sys.argv:
        check()
        put(Y/'identity.json',identity)
