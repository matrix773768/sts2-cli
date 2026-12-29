"""Post-lock target translation only. Keep the original panel unchanged.
Reissue the complete species on both panels. Scope depends on identity only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel12 import *
import re
from functools import lru_cache
def translated(text,enemies):
    if not text.startswith('DrinkPotion')or 'target: None'in text:return text
    match=re.search(r'target: Some\((\d+)\)',text)
    assert match
    index=int(match[1])
    assert 0<index<len(enemies)==5 and enemies[index]['hp']>0
    return text[:match.start(1)]+str(index-1)+text[match.end(1):]
@lru_cache(maxsize=1)
def install_mapping():
    before=w.compare8
    def bind(g,s,u,f):
        b=f['board'];e=b['enemies']
        if g.enemy==128 and len(e)==5:
            assert s[15]>=2 and e[0]['hp']==0
            f=dict(f,detail=[translated(text,e)for text in f['detail']])
        return before(g,s,u,f)
    w.compare8=bind
def unit_test():
    e=[dict(hp=k)for k in [0,20,18,21,22]]
    for i in (0,1):
        def target(j):return f'DrinkPotion {{ potion_slot: {i}, target: Some({j}) }}'
        assert [translated(target(j),e)for j in (1,2,3,4)]==[target(j)for j in range(4)]
        for op in ['PlayCard { hand_idx: 1, target: Some(3) }',f'DrinkPotion {{ potion_slot: {i}, target: None }}','EndTurn']:
            assert translated(op,e)==op
        for j in (0,1,5):
            try:translated(target(j),[e[0],e[0],*e[2:]])
            except AssertionError:continue
            raise AssertionError('invalid lane')
def plan():
    tag,lock=locked()
    unit_test()
    data=get('review.gz')
    assert data['lock']==lock
    roster={(z['group'],z['slot'])for z in data['rows']if z['enc']=='PHROG_PARASITE_ELITE'}
    assert roster
    info('species',len(roster),save('rebind/plan.json',dict(exe=digest(binary(tag)),base=lock,
         parent=digest(OUT/'review.gz'),slots=sorted(roster),at=now(),binder=digest(__file__))))
def jobs():
    roster=get('rebind/plan.json')
    assert roster['binder']==digest(__file__)
    selected=set(map(tuple,roster['slots']))
    return [(g,t)for g,t in ordered() if (g,t['slot'])in selected]
def run(i,n):
    tag,lock=locked()
    assert digest(binary(tag))==get('rebind/plan.json')['exe']
    work=jobs()[i::n]
    bun=api.p.bundle()if any(t['source']=='eb'for _,t in work)else None
    with closing(api.pv.Verify())as v,closing(Live(tag))as lab:
        install_mapping()
        for group,t in work:
            path=f"rebind/physical/{group}/{t['slot']}.gz"
            if (OUT/path).exists():continue
            guard()
            r=source(t,v.probe,bun)
            x=lab.run(api.hdr(r['prefix']))
            if x['status']=='complete':v.independent(r,x['result'])
            x.update(identity=t['entry_sha256'],public=r['public'],lock=lock,
                     amendment=digest(OUT/'rebind/plan.json'))
            save(path,orjson.dumps(x))
    return len(work)
def execute(n):
    assert 1<=n<=6
    if not (OUT/'rebind/plan.json').is_file():plan()
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as p:
        fs=[p.submit(run,i,n)for i in range(n)]
        info('rechecked',sum(f.result()for f in fs))
if __name__=='__main__':execute(int(sys.argv[1]))
