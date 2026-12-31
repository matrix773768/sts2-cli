"""Explicitly bind receipt tag to the launched process. Check full traces, excluding time fields."""
import runpy
from pathlib import Path
globals().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('bridge.py'))).items()if not k.startswith('_')})
def setup_runs():
    root=OUT/'bridge2';prof=OUT/'b_prof';root.mkdir(exist_ok=True);prof.mkdir(exist_ok=True)
    stamp('LOCK-MATCHED',dict(arms=ARM_MAP,records='MATCHED.md',stages=['bridge2','b_prof'],tickets='LOCK-BRIDGE.json'),
            [DOC/'MATCHED.md',DOC/'LOCK-BRIDGE.json',OUT/'build/g8/pin.json',OUT/'build/g8_meter/pin.json',OUT/'build/g8_meter/look10.rs'])
def checked(name,arm,lane=0,total=1):
    confirm_plan()
    assert name in read(DOC/'LOCK-MATCHED.json')['plan']['stages']
    instrumented=name=='b_prof'
    tag='g8_meter'if instrumented else'g8'
    start()
    mode,columns=ARM_MAP[arm]
    rule=dict(rule8('r8all',mode),survey=columns,pilot=192)
    cases=data('recheck/same.gz')['cases']
    with closing(port.Host(tag,math=False))as host,closing(Quick())as link:
        for j,g in enumerate(cases):
            if j%total!=lane:continue
            if now()>=HAND:return
            path=f'{name}/{arm}-{j}.gz'
            if (OUT/path).exists():continue
            guard();r=g['r']
            assert j==g['j']
            root=port.base(r,host.probe)
            obj=bind(play_one,TAG=tag)(host,link,r,root,rule)
            y=obj['result'];assert obj['bin']==binary(tag)and not validate(y,old('anchor/T',r))
            x=data(f'bridge/{arm}-{j}.gz')
            assert x['bin']==binary('g7b')and obj['cfg']==x['cfg']
            v=point(y,g['at'])['resource']
            ticks=v.pop('meter',None)
            try:
                assert all(y.get(k)==x['result'].get(k)for k in ('tape','log','won','settled','paid','fees','drink','steps'))
                assert len(v['rolls'])==len(g['paths'])and all(len(q)==192 for q in v['rolls'])
            finally:
                if ticks is not None:v['meter']=ticks
            assert bool(ticks)==instrumented
            if instrumented:
                assert [f[0]for f in ticks[0]]==v['indices']
                assert [(p[1],p[2])for p in ticks[1]if p[0]==33]==[(i,t)for i in v['indices']for t in range(192)]
            put(path,obj)
            print(name,arm,j,round(y['whole']/1e9,2),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='lock':setup_runs()
    else:checked(*sys.argv[1:3],*map(int,sys.argv[3:]))
