"""Lock one search engine. Run historical panels without consulting their outcomes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tree11 import *
from resume10 import source
from multiprocessing import get_context
from concurrent.futures import ProcessPoolExecutor
import rules11
inputs()  # earlier panel loaders install their own capacity guard on import
def pin():
    verify()
    meta=get(VERSION+'/pin.json')
    assert meta['source']=={k:sha(s.encode())for k,s in rules11.revise().items()}
    assert all(digest(OUT/VERSION/k)==v for k,v in (meta['source']|meta['files']).items())
    assert 'test result: ok.' in (OUT/VERSION/'tests.txt').read_text()
    assert oldmath.inputs()==get('start.json')['assets']
    files='env11.py job11.py domain11.py tree11.py panel11.py rules11.py build11.py colony.rs thorn.rs ringing.rs'
    return dict(code={n:digest(HOME/n) for n in files.split()},build=digest(OUT/VERSION/'pin.json'),
          parent=PARENT,plan=PLAN,weights=digest(ft.G1),setup=ft.limb(58).vec(),config=digest(ROOT/'configs/rep-outer-official.json'))
def freeze():
    verify()
    dev=api.cohort('dev',192)
    progress=Counter()
    for cell in CELLS[:4]:
        for j in range(len(dev[cell])):
            r=get(f'dev/expanded/{cell}-{j}.gz')
            assert not r.get('failed')
            progress[cell]+=int('math'in r)
    info('lock',progress,save('freeze.json',dict(at=now(),binds=pin(),dev=progress,
      scope='TREE-9 and TREE-10 retrospective regression, every slot in original order. One G1 and E58 budget. No substitute action. Require full native proof for completion, losses included.')),
      guard())
def locked():
    assert get('freeze.json')['binds']==pin()
    return digest(OUT/'freeze.json')
def row(lab,ver,r):
    if api.pv.h.protected(r):
        return dict(status='unsupported',bars=['incompatible-interaction'],foe=rules.math5.ids(r['frame']['board']),tags=[])
    if rules.math5.ids(r['frame']['board']) not in rules.math5.FOES:
        return dict(status='unsupported',bars=['roster'],foe=rules.math5.ids(r['frame']['board']),tags=[])
    z=lab.play(api.hdr(r['prefix']))
    if z['bars']:return dict(z,status='unsupported')
    if z.get('failed'):return dict(z,status='gap')
    a=z.pop('math')
    assert a['quotes'] and not a['off']
    x=dict(arm='M',backend='g1-expanded',math=a,tape=a['tape'],won=not a['death'],settled=a['settled'])
    ver.independent(r,x)
    assert x['proof'] and x['projection'][0]==r['public']
    return dict(z,status='complete',result=x)
def smoke():
    verify()
    dev=api.cohort('dev',192)
    with closing(Tree())as lab,closing(api.pv.Verify())as v:
        for c,j in [('1Weak',0),('1Elite',44),('1Elite',252),('1Boss',82),('1Boss',103),('2Boss',0)]:
            r=api.p.development(v,dev[c][j])
            z=row(lab,v,r)
            assert z['status']==('unsupported' if j==103 or c=='2Boss' else 'complete')
            if z['status']=='complete':
                import coldread8
                x=orjson.loads(orjson.dumps(z['result']))
                assert coldread8.settlement(x)==len(r['prefix']['prefix'])
                assert coldread8.physical_replay(v.probe,api.hdr(r['prefix']),x)==r['frame']
            info(c,j,z['status'])
    info('checks',pin()['build'])
def ordered():return [(g,it)for g,lst in ten.get('assignment.json').items()for it in lst]
def execute(i,n):
    lock=locked()
    tasks=ordered()[i::n]
    bun=api.p.bundle() if any(it['source']=='eb' for _,it in tasks) else None
    with closing(Tree())as lab,closing(api.pv.Verify())as v:
        for j,(g,it)in enumerate(tasks):
            key=f"physical/{g}/{it['slot']}.gz"
            if (OUT/key).exists():
                assert get(key)['lock']==lock
                continue
            guard()
            r=source(it,v.probe,bun)
            a=row(lab,v,r)
            assert r['public']==api.pv.g.sha(api.pv.g.raw(r['frame']))
            a.update(public=r['public'],identity=it['entry_sha256'],lock=lock)
            save(key,orjson.dumps(a))
            if a['status']=='gap':info('unresolved',g,it['slot'],a['failed'])
            if (j+1)%200==0:info(i,j+1,len(tasks))
    return len(tasks)
def measure(n):
    assert 1<=n<=6
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn')) as pool:
        jobs=[pool.submit(execute,i,n) for i in range(n)]
        info('done',sum(t.result() for t in jobs))
if __name__=='__main__':
    if sys.argv[1]=='smoke':smoke()
    elif sys.argv[1]=='freeze':freeze()
    elif sys.argv[1]=='measure':measure(int(sys.argv[2]))
    else:raise ValueError(sys.argv[1])
