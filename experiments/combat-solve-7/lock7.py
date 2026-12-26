from scope7 import *
def data7():
    pins()
    ref=read(Z/'build/r2/meta.json');pol=read(Z/'pilot.json')
    assert libs()==ref['source']and hashfile(H/'driver/src/main.rs')==ref['driver']
    assert hashfile(Z/'build/r2/service.exe')==ref['binary'] and pol['design']==hashfile(H/'select7.py')
    assert pol['selection']==hashfile(Z/'panel.gz')and all(hashfile(Z/k)==v for k,v in pol['inputs'].items())
    files='guard7 ctx7 build7 pilot7 lead7 survey7 select7 wire7 chain7 test7 trigger7 risk7 isolate7 play7 cold7 scope7 lock7'.split()
    code={k+'.py':hashfile(H/(k+'.py'))for k in files}
    code.update({f.relative_to(H).as_posix():hashfile(f)for f in (H/'driver').rglob('*')if f.is_file()})
    inputs={n:hashfile(Z/n)for n in ['pilot.json','panel.gz','chain/r2.json']+[t+'/r2.gz'for t in ('test','trigger','risk','isolate')]}
    return dict(head=BASE,tier='L+',tag='b1',library=libs(),code=code,binary=ref['binary'],inputs=inputs,search=CONFIG,
        wire=179,schema='combat-math/2/v0.113.0',q=0,seeds=pol['seeds'],domain='Ironclad A10 G3 0.113.0 act 1 DEV_ONLY single generated live ticket. No fallback.')
def locked():
    v=read(Z/'lock.json')
    assert v==read(D/'LOCK.json') and v==dict(data7(),at=v['at'])
    assert hashfile(Z/'build/b1/service.exe')==v['binary']==read(Z/'build/b1/meta.json')['binary']
    return v
if __name__=='__main__':
    gate()
    assert git('rev-parse','HEAD')==BASE and not (Z/'final').exists()
    for k,n in [('test',90),('trigger',36),('risk',18)]:
        z=read(Z/k/'r2.gz');assert not z['errors']and len(z['ok'])==n
    assert len(read(Z/'isolate/r2.gz')['aligned'])==18
    for r in chosen7():
        k=r['case']
        if r['role']=='transfer':
            assert not list(Z.rglob(k+'.gz'));continue
        v=read(Z/'cold/r2'/(k+'.gz'))
        assert 'failed'not in v and v['source']==hashfile(Z/'proof/r2'/(k+'.gz'))
    x=dict(data7(),at=now())
    for k in ['service.exe','meta.json']:save('build/b1/'+k,(Z/'build/r2'/k).read_bytes())
    save('lock.json',x);save(D/'LOCK.json',x)
    print(locked()['binary'],x['at'])
