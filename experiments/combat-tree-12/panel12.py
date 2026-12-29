"""A preregistered historical regression. No historical scores during action selection."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from live12 import *
from resume10 import source
from join12 import joined,host,revised
import cross12
api=inputs()
FILES='env12.py job12.py compact12.py dev12.py build12.py engine12.py join12.py live12.py panel12.py risk12.rs bridge12.rs por12.rs wide12.rs prints12.inc'
def ordered():return [(g,it)for g,lst in ten.get('assignment.json').items()for it in lst]
def binding(tag,check=False):
    pin=read(BUILD/tag/'pin.json')
    f=BUILD/tag/'inputs.json'
    assert digest(f)==pin['input']
    if check:
        inputs_=read(f)
        for k,d in [('src','source'),('rules','rules')]:
            for name,v in inputs_[k].items():assert digest(BUILD/d/name)==v,name
        assert (BUILD/'source/src/bin/math12.rs').read_text()==joined()
        assert (BUILD/'source/src/bin/tree9.rs').read_text()==host()
        assert all(digest(RULEDIR/k)==sha(v.encode()) for k,v in revised().items() if k.startswith('engine/'))
    assert '68 passed; 0 failed' in (RULEDIR/'tests.txt').read_text()
    assert oldmath.inputs()==get('start.json')['assets']
    assert api.pv.ac.OUT==api.pv.h.OUT==OUT
    return dict(code={n:digest(HOME/n)for n in FILES.split()},base=HEAD,parent=PARENT,plan=PLAN,
        exe=digest(binary(tag)),build=digest(BUILD/tag/'pin.json'),compiler=pin['input'],model=pin['model'],
        pack=digest(RULEDIR/'pin.json'),weights=digest(ft.G1),setup=ft.limb(58).vec(),
        config=digest(ROOT/'configs/rep-outer-official.json'))
def freeze(tag,pilot):
    verify()
    assert len(ordered())==4352 and not git('diff','--cached','--name-only')
    assert get(f'dev/{pilot}.json')['tag']==tag
    records=sorted((OUT/'dev'/pilot).glob('*.gz'))
    assert len(records)==4*get(f'dev/{pilot}.json')['scope']
    tally=Counter(read(p)['status']for p in records)
    before=get(f'tests/{tag}.json')
    assert before['code']==digest(binary(tag)) and all(before['reject'].values())
    info('lock',save('freeze.json',dict(at=now(),binds=binding(tag,True),tag=tag,pilot=pilot,tally=tally,
        pilot_hash=sha(raw([(p.name,digest(p))for p in records])),controls=digest(OUT/f'tests/{tag}.json'),
        scope='Both historical panels and original cohorts unchanged. Same E58 recursion. One root per observation. No policy switching. Technical gaps count zero for wins and HP in full denominator. Report independent and shared-rule fights separately.')),
        guard())
def locked():
    verify()
    z=get('freeze.json')
    assert z['binds']==binding(z['tag'])
    return z['tag'],digest(OUT/'freeze.json')
def lane(i,n):
    tag,lock=locked()
    tasks=ordered()[i::n]
    bun=api.p.bundle()if any(it['source']=='eb'for _,it in tasks)else None
    with ExitStack()as stack:
        v=stack.enter_context(closing(api.pv.Verify()))
        lab=stack.enter_context(closing(Live(tag)))
        for j,(group,it) in enumerate(tasks):
            key=f"physical/{group}/{it['slot']}.gz"
            if (OUT/key).is_file():
                assert get(key)['lock']==lock
                continue
            guard()
            r=source(it,v.probe,bun)
            assert r['public']==api.pv.g.sha(api.pv.g.raw(r['frame']))
            a=lab.run(api.hdr(r['prefix']))
            if a['status']=='complete':
                u=a['result']
                try:
                    v.independent(r,u)
                    assert u['proof'] and u['projection'][0]==r['public']
                except AssertionError:
                    a.update(status='gap',failed='physical-proof',trace=traceback.format_exc()[-1600:],
                             unverified=a.pop('result'))
            a.update(public=r['public'],identity=it['entry_sha256'],lock=lock)
            save(key,orjson.dumps(a))
            if a['status']=='gap':
                info(group,it['slot'],a['failed'])
                lab.close()
                lab=stack.enter_context(closing(Live(tag)))
            if (j+1)%100==0:info(i,j+1,len(tasks))
    return len(tasks)
def run(n):
    assert 1<=n<=6
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as p:
        fs=[p.submit(lane,i,n)for i in range(n)]
        info('done',sum(f.result()for f in fs))
if __name__=='__main__':
    if sys.argv[1]=='freeze':freeze(*sys.argv[2:])
    elif sys.argv[1]=='run':run(int(sys.argv[2]))
    else:raise ValueError(sys.argv[1])
