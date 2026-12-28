"""Eligibility before any scene is read. Keep historical training roles immutable."""
from env5 import *
def history():
    check_v2()
    import acquire
    t=acquire.base()
    import gates8
    reg=acquire.identity_gate()
    assert reg==get(Z/'registry.json')
    roles=get(LOG/t.access.NIGHT/'roles.gz')
    ban={str(v)for block in roles.values()for r in block for v in r[2:]}
    deny={str(r[k])for r in reg['plan']for k in ['seed','master','low32']}
    assert len(roles['do_not_open'])==4864 and not ban&deny
    ban|=deny
    assert digest(PREV/'real/source.gz')==get(PREV/'closed.json')['private']['real/source.gz'][1]
    rows=get(PREV/'real/source.gz')['rows']
    worlds={};taken=set()
    for r in rows:
        s=r['seed'];m=r['master']
        assert r['entry']==sha(raw(['train12j',s,r['offset']]))
        assert len(r['state'])==387 and r['state'][124]==0
        assert not ('ExpectAFight'in r['cards'] and ('PowerPotion'in r['pots']or'HellraiserCard'in r['cards']))
        v=number('world-split',m)%20
        typ=0 if v>=4 else 1 if v>=2 else 2
        assert r['split']==typ
        if s not in worlds:
            z=gates8.identity(s)
            assert z['master']==m
            ids={str(z[k])for k in ('master','low32','seed','canon')}
            assert len(ids)==4 and not ids&(ban|taken)
            taken.update(ids)
        assert worlds.setdefault(s,(typ,m))==(typ,m)
    c=Counter(t for t,m in worlds.values())
    assert [c[k]for k in range(3)]==[3121,382,372]
    meta=dict(data=digest(PREV/'real/source.gz'),worlds=sorted((s,m,t)for s,(t,m)in worlds.items()),
        roles=digest(LOG/t.access.NIGHT/'roles.gz'),ban=sha(raw(sorted(ban))),n=len(rows))
    print('existing',len(rows),c,len(ban),flush=True)
    return meta
def audit():
    check_v2();prior=get(Z/'closed.json')
    ref=dict(prior['inputs'])
    for base,group in [(Z,'private'),(T,'code'),(ROOT/'docs/combat-tree-2-night','docs')]:
        for key,(size,h)in prior[group].items():
            f=base/key
            if group=='private'and not(key.startswith(('v35p/','v30/','v50/','v32/','mat-pass/','ml8/')) or key in ['registry.json','panel.gz','transfer.json','curtain.json','south/48_7-Press.gz','south/59_7-Press.gz']):continue
            name=f.relative_to(ROOT.parent).as_posix()
            assert f.stat().st_size==size and ref.setdefault(name,h)==h
    for f in [Z/'closed.json',PREV/'closed.json',PREV/'real/source.gz',ROOT/'docs/combat-tree-2-night/RECEIPT.json']:
        ref[f.relative_to(ROOT.parent).as_posix()]=digest(f)
    for f,h in ref.items():assert digest(ROOT.parent/f)==h,f
    print('verified upstream',len(ref),flush=True)
    return ref
if __name__=='__main__':
    save('origin.json',history())
    save('upstream.json',audit())
