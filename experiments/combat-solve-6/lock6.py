from wire6 import *
def data6():
    parent6()
    m=read(Z/'build/r2/meta.json')
    assert libs()==m['source'] and hashfile(H/'driver/src/main.rs')==m['driver']
    p=read(Z/'pilot.json')
    assert p['selection']==hashfile(Z/'cases.gz')and p['plan']==hashfile(H/'select6.py')
    assert p['lead']==hashfile(Z/'lead.gz')and p['tier']=='L+'
    files='guard6 ctx6 build6 pilot6 lead6 select6 wire6 tests6 mix6 stress6 integrate6 play6 cold6 lock6'.split()
    code={k+'.py':hashfile(H/(k+'.py'))for k in files}
    code.update({f.relative_to(H).as_posix():hashfile(f)for f in (H/'driver').rglob('*')if f.is_file()})
    inputs={name:hashfile(Z/name)for name in ('pre.json','pilot.json','cases.gz','lead.gz','test/r2.gz','mix/r2.gz','stress/r2.gz','integration/r2.gz')}
    assert hashfile(Z/'build/r2/service.exe')==m['binary']
    return dict(head=BASE,tier='L+',tag='b1',library=libs(),code=code,binary=m['binary'],search=CONFIG,inputs=inputs,
                domain='V0_113_0 Ironclad A10 DEV_ONLY single generator union AttackPotion InfernalBlade, full-pool uniform ticket model')
def locked():
    v=read(Z/'lock.json')
    assert v==read(D/'LOCK.json') and v==dict(data6(),at=v['at'])
    assert hashfile(Z/'build/b1/service.exe')==v['binary']==read(Z/'build/b1/meta.json')['binary']
    return v
if __name__=='__main__':
    gate()
    assert git('rev-parse','HEAD')==BASE and not (Z/'final').exists()
    for k,n in [('test',132),('mix',132),('stress',168)]:
        z=read(Z/k/'r2.gz');assert not z['errors']and len(z['ok'])==n
    for r in cases():
        k=r['case']
        if r['role']=='transfer':
            assert not list(Z.rglob(k+'.gz'));continue
        v=read(Z/'cold/r2'/(k+'.gz'))
        assert 'failed'not in v and v['source']==hashfile(Z/'proof/r2'/(k+'.gz'))
    x=dict(data6(),at=now())
    for k in ['service.exe','meta.json']:save('build/b1/'+k,(Z/'build/r2'/k).read_bytes())
    save('lock.json',x);save(D/'LOCK.json',x)
    print(locked()['binary'],x['at'])
