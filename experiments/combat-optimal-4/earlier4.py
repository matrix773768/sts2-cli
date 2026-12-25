"""Independently read selected early certificates in addition to the final pass."""
from verify4 import *
def inspect1(i,a):
    f=K/f'early/{cell(i,a)}.json'
    if f.exists():return
    y=next(r for r in loadpath(i,a)if gap(r)<=F(1,10));t=y['t']
    assert gap(y)>0
    while avail()<2.6e9:time.sleep(10)
    z=Both(a,t);st=tick(z.p);v0={}
    for g in roots(i):
        v,opts,stats=z.go(g,deck(a))
        assert v==y['v'][rid(g)][:2]
        v0[rid(g)]=v
    c0=elapsed(st,z.p);z.close()
    p=K/f'policy/early-{cell(i,a)}-{time.time_ns()}.bin'
    lab=Lab()
    if i in (7,19):
        tag='w'+ctag(a,t)[1:];z=Writer(tag,p)
        q=layer(z,i,a,t)
        assert q['v']==y['v']
        for g in roots(i):z.emit(a,t,g,deck(a))
    else:
        z=DP('k'+str(width(a,t)));q=layer(z,i,a,t);assert q['v']==y['v']
        doc=trace(i,a,t,z,y['v'],lab);put(p,bytes(convert(doc['graph'])))
    z.close()
    info=validate(p,i,a,t,{k:u for k,(l,u,m)in y['v'].items()},lab)
    put(f,dict(i=i,a=a,t=t,regenerated=q,v=v0,cold=c0,stats0=stats,parent=sha(raw(y)),**info))
    print('early',i,a,t,info['count'],now(),flush=True);lab.close()
if __name__=='__main__':
    if not(K/'check/first-action.json').exists():
        check_modes();put(K/'check/first-action.json',dict(sets=24,at=now()))
    for i in [0,4,7,19]:
        for a in [1,4]:inspect1(i,a)
