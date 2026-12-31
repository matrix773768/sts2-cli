"""DEV continuation mismatch. Explicitly couple simulated public roots only. Never use the live future."""
from native import *
import sentinel,retry,scope
import budgetreader as br
TAG2='same'
ARM_MAP={'own':('own',24),'plain':('plain',24),'big':('own',96),'pool':('pool',24)}
def common(label,g,k):
    if label!=TAG2:return scope.ticket(label,g,k)
    return br.scramble(g['prior']['salt']^(0x466e320000000000|(33<<32)|k))
def freeze():
    check()
    early=data('recheck/early.gz');deep=data('recheck/deep.gz')
    assert early['cases']==deep['cases']
    cases=early['cases']
    assert len(cases)==47 and sum(len(g['paths'])for g in cases)==401
    keys=[[common(TAG2,g,j)for j in range(192)]for g in cases]
    assert all(row==keys[0]for row in keys)and len(set(keys[0]))==192
    forbidden=set()
    for g in cases:
        salt=g['prior']['salt']
        for j in range(96):
            forbidden.add(br.scramble(salt^(0x466e320000000000|(31<<32)|j)))
        for name,n in [('early',24),('deep',72)]:
            for k in range(n):forbidden.add(scope.ticket(name,g,k))
    assert not forbidden.intersection(keys[0])
    obj=dict(early,utc=now(),label=TAG2,n=32,tickets=hashlib.sha256(orjson.dumps(keys[0][:32])).hexdigest())
    put('recheck/same.gz',obj)
    stamp('LOCK-BRIDGE',dict(stage='BRIDGE.md',count=32,roll=192,arms=ARM_MAP,draws=keys[0],test='early24 & deep71, 96 bounds'),
        [OUT/'recheck/same.gz',OUT/'recheck/early.gz',OUT/'recheck/deep.gz',DOC/'BRIDGE.md',OUT/'build/g8/pin.json',
         OUT/'build/gshort/pin.json',SRC/'build/reval/pin.json',P/'recheck.py'])
def confirm_plan():
    lock=read(DOC/'LOCK-BRIDGE.json')['plan']
    assert lock['roll']==192 and lock['count']==32
    return lock
def calc(arm,lane=0,total=1,n=47):
    confirm_plan();start()
    mode,count=ARM_MAP[arm]
    cfg=dict(rule8('r8all',mode),pilot=192,survey=count)
    prev=data('recheck/early.gz')
    with closing(port.Host('g8',math=False))as h,closing(Quick())as link:
        for j,g in enumerate(prev['cases'][:n]):
            if now()>=HAND:return
            if j%total!=lane:continue
            path=f'bridge/{arm}-{j}.gz'
            if (OUT/path).exists():continue
            r=g['r'];guard()
            root=port.base(r,h.probe)
            o=play_one(h,link,r,root,cfg)
            y=o['result'];oldt=old('anchor/T',r)
            assert not validate(y,oldt)and y['tape']==oldt['tape']
            entry=point(y,g['at']);assert strip(entry)==g['prior']
            p=entry['resource'];put(path,o)
            print(arm,j,p['status'],len(p.get('rolls',[[]])[0]),round(y['whole']/1.e9,3),now(),flush=True)
def play(lane,total):
    confirm_plan()
    bind(retry.worker,ticket=common)(TAG2,lane,total)
def replay(lane,total):
    confirm_plan()
    bind(sentinel.run_audit,ticket=common)(TAG2,lane,total)
def aggregate():
    bind(sentinel.total,ticket=common)(TAG2)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='lock':freeze()
    if cmd=='calc':calc(sys.argv[2],*map(int,sys.argv[3:]))
    if cmd=='play':play(*map(int,sys.argv[2:]))
    if cmd=='replay':replay(*map(int,sys.argv[2:]))
    if cmd=='aggregate':aggregate()
