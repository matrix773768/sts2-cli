"""Freeze the identity graph and recheck actual dependencies, with no protected play."""
from tnenv import *
import acquire
LOCKS={'transfer.json':'0fc77e9efdc48757331cc6c8351e320c3a8fd6a9c7b0e3250df128569a90a460',
'north/plan.json':'68a650bf5485624f571135af9fb440ef830abeb660d072dcca8011134953362d',
'south/plan.json':'b6a90caf3bf01482e9827b64ae6fb616445ff737ed6c649b0889e221245491b0'}
def check():
    for k,h in LOCKS.items():assert digest(OUT/k)==h
    assert get('start.json')['base']==BASE
    assert get('tree1.json')==dict(counts=precheck(),manifest=C1,base=BASE)
    for line in (OUT/'kit/SHA256SUMS').read_text('ascii').splitlines():
        h,n=line.split()
        assert '/'not in n and '\\'not in n and digest(OUT/'kit'/n)==h
    book=old('closed.json')
    refs=dict(book['inputs'])
    def include(f,h=None):
        f=f.resolve();k=f.relative_to(ROOT.parent).as_posix()
        assert f.is_file() and OUT not in f.parents
        h=h or digest(f)
        assert refs.setdefault(k,h)==h,(f,'dependency differs')
    include(Z/'closed.json',C1)
    for key,path in [('private',Z),('docs',TZ),('code',T)]:
        for name,(n,h)in book[key].items():include(path/name,h)
    assert get('registry.json')==acquire.identity_gate()
    t=base()
    req=t.access.RECEIPT;include(req);receipt=get(req)
    for k,h in receipt['logs_sha256'].items():include(LOG/k,h)
    for k,h in receipt['repo_sha256'].items():include(ROOT/k,h)
    for p in (acquire.J/'initial.json',acquire.J/'exclude.gz',t.Z/'contracts.json',t.Z/'verified-base.json',
            LOG/'combat-optimal-4/run01/lock.json',LOG/'combat-optimal-4/run01/open.json',
            HOME.parent/'storage-5/guard5.py'):
        include(p)
    for q in [ROOT/'experiments/outer-route-p2/results/exclude.csv']:
        if q.exists():include(q)
    c,bb,cfg,binary=t.b.packages()
    status=get(t.Z/'contracts.json')
    assert cfg==status['configs'] and status['bin']==binary
    include(c.U/'build.json',status['build'])
    for k,v in status['host'].items():include(ROOT/k,v)
    for p in (LOG/'combat-kernel-2/run01/build/h2/meta.json',acquire.J/'build/g3/meta.json'):
        include(p);z=get(p)['binary']
        include(ASSET/z['path'],z['sha256'])
    assert t.b.check_sources()==get(t.Z/'verified-base.json')
    for k,h in get(t.Z/'verified-base.json')['weights'].items():include(ASSET/k,h)
    for stem in ('combat-kernel-1','combat-optimal-4','combat-optimal-5','combat-solve-8','combat-solve-9',
        'combat-solve-10','combat-nnue-1','combat-nnue-2','combat-nnue-3','combat-nnue-4'):
        for p in (HOME.parent/stem).glob('*.py'):include(p)
    for f in (HOME.parent/'combat-solve-8/driver/src').glob('*.rs'):include(f)
    for f in (ROOT/'engine/combat-math-engine/src').glob('*.rs'):include(f)
    assert refs[G1.relative_to(ROOT.parent).as_posix()]==G1HASH
    checked=0
    for k,h in sorted(refs.items()):
        p=ROOT.parent/k
        assert digest(p)==h,p
        checked+=p.stat().st_size
    keys=set();prints=set();owners=[]
    for a,b,c0 in [('north',32,48),('south',48,64)]:
        z=get(a+'/plan.json');v=get(a+'/lock.json')
        assert z['donors']==list(range(b,c0)) and z['registry']==digest(OUT/'registry.json')
        assert v['spec']==LOCKS[a+'/plan.json'] and len(v['paths'])==16
        for k,h in v['paths'].items():assert digest(OUT/f'acquired/{k}.gz')==h
        assert v['quarantine']==(['44_6']if b==32 else [])
        by={r[1]for r in v['frame']};assert len(by)==16 and not any(g&by for g in owners)
        owners.append(by)
        assert not keys.intersection(v['keys']) and not prints.intersection(v['tapes'].values())
        keys.update(v['keys']);prints.update(v['tapes'].values())
        for n,h in z['scripts'].items():assert digest(HOME/(n+'.py'))==h,n
    for name in get('south/plan.json')['binaries']:
        assert [digest(OUT/name/k)for k in ('full.exe','service.exe')]==get('south/plan.json')['binaries'][name]
    m=get('transfer.json')
    t0=get('panel.gz')
    assert m['panel']==digest(OUT/'panel.gz') and m['model']==G1HASH
    assert len({r['donor']for r in t0['items']})==178
    assert not set(t0['taken']).intersection(r['donor']for r in t0['items'])
    for n,h in m['program'].items():assert digest(HOME/(n+'.py'))==h,n
    for n,h in m['binary'].items():assert digest(OUT/n/'full.exe')==h,n
    print('parents',len(refs),checked,'DEV',len(keys),len(prints),flush=True)
    return refs
def main():
    refs=check()
    if (OUT/'parents.json').exists():assert refs==get('parents.json')
    else:save('parents.json',refs)
if __name__=='__main__':main()
