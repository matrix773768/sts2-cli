"""Resume the sealed SEA assignment. D streams are read-only, all other outputs are new."""
from resume import *
import fresh,types
if not (__name__=='__main__' and sys.argv[1]=='T'):
    import sea_live as sl, sea
CUT='2026-12-31T09:00:00'
def path(mode,z,a):
    root=A/'seapunk/play' if mode=='D' else SEA
    return root/f'{mode}-{z:02}-{a:02}.gz'
def validate():
    safe()
    lock=read(OLD/'LOCK-SEA.json')['sha256']
    for f in [A/'seapunk/plan.json',A/'duo2.exe',A/'grid3.exe']:
        assert digest(f)==lock[f.relative_to(R.parent).as_posix()]
    plan=read(A/'seapunk/plan.json')
    if 'sl' in globals():
        assert plan['new']==sea.extra and plan['order']==[list(x)for x in sl.schedule()]
        assert plan['seeds']==sl.ticketlist()
    assert len(set(plan['seeds']))==360 and len(plan['order'])==168
    return plan
def give(mode,lane,total):
    assert mode in ('P','T')and total==(4 if mode=='T'else 1)
    data=validate()
    for j,(z,a)in enumerate(data['order']):
        if j%total!=lane:continue
        f=path(mode,z,a)
        if f.with_suffix('.ok').exists():
            assert read(f.with_suffix('.ok'))['sha']==digest(f)
            continue
        if now()>CUT:break
        safe()
        print(mode,lane,z,a,now(),flush=True)
        yield f,8,a,[(s,s*2048+32*a+19)for s in data['seeds'][z*60:(z+1)*60]]
def use(q,**params):
    return types.FunctionType(q.__code__,dict(q.__globals__,**params),q.__name__,q.__defaults__,q.__closure__)
def run(who,idx=0):
    safe()
    if who!='T':sl.validate=validate;sl.path=path;sl.ready=safe
    if who=='T':
        use(fresh.run_t,assign=give,ready=safe)(idx,4)
    elif who=='P':
        import newplays
        runner=use(newplays.run,assign=give,ready=safe,boot=use(newplays.boot,E=X,ready=safe))
        runner('P',0,1)
    elif who=='check':
        while True:
            sl.verify(False)
            n=sum(path('pass',z,a).with_suffix('.ok').exists()for z,a in sl.schedule())
            print('complete',n,now(),flush=True)
            if n==168 or now()>=CUT:return
            time.sleep(100);safe(False)
    elif who=='report':
        import worlds
        worlds.D=DOC;worlds.ready=safe
        assert idx==6 or now()>CUT
        sl.results(idx)
    else:raise ValueError(who)
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
