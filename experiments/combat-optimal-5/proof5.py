"""Offline certificates; none of these files are read by a deployed policy."""
from profile5 import *
def audit(m,g,s,t,opening,cap,policy='-'):
    r,b,c=g.units(t)
    pre=stamp(m);q=m.call(g,'inspect',s,t,r,b,c,cap,cap,opening,policy);end=stamp(m)
    if q[0]=='stop':return dict(stop=q[1])
    num,den,n,e,ns=q
    assert int(den,16)==(b*c**r)**t*b**opening
    return dict(value=str(Fraction(int(num,16),int(den,16))),states=int(n),edges=int(e),ns=int(ns),
        cpu=end[1]-pre[1],peak=end[2])
def certify(ver,tag,k,f,t,opening=0,limit=20000000,cap=600000,rcap=2000000):
    p=J/f'cert/{tag}/{k}-{opening}-{t}';safe()
    if (p/'checked.json').exists():return read(p/'checked.json')
    p.mkdir(exist_ok=True,parents=True)
    g=Game(f);s=g.start if opening else g.init
    upper='upper.txt'
    if not (p/'answer.json').exists():
        m=Machine(ver,p);meta=m.meta['src']
        start=stamp(m);x=m.solve(g,s,t,0,limit,cap,opening,upper);end=stamp(m)
        m.close()
        main=dict(code=g.code,public=sha(raw(f)),state=list(map(str,s)),rules=meta,ver=ver,tag=tag,rank=k,at=now(),depth=t,
            opening=opening,limit=limit,cap=cap,rcap=rcap,primary=x,peak=end[2],cpu=end[1]-start[1],wall=end[0]-start[0])
        store(p/'answer.json',main)
    main=read(p/'answer.json');x=main['primary'];final=dict(main,status='limit')
    if 'stop'not in x:
        m=Machine(ver,p);assert main['rules']==m.meta['src']and main['public']==sha(raw(f))
        u=None
        if x['up']!='inf':
            u=audit(m,g,s,t,opening,rcap,upper)
            final.update(high=u,witness=hashfile(p/upper))
            if 'stop'not in u:assert u['value']==x['up']and u['states']==x['proof'];final.update(status='feasible')
        m.close()
        m=Machine(ver,p);l=audit(m,g,s,t,opening,rcap)
        final.update(low=l)
        if 'stop'not in l:
            assert l['value']==x['lo']
            final.update(status='lower')
            if u and 'stop'not in u:final.update(status='equal'if l['value']==u['value']else 'interval')
        m.close()
    store(p/'checked.json',final)
    return final
def first():
    assert (J/'extension/e1r/dev-checked.json').exists()
    for k in BATCH1:
        rows=[read(p)for p in sorted((J/f'profile/d1/{k}').glob('*.json'))]
        t=next(row['depth']for row in reversed(rows)if 'stop'not in row['r'])
        v=certify('cert1','c1',k,real(k),t)
        print(k,t,v['status'],v['primary'].get('lo'),v.get('low',{}).get('states'),v['primary'].get('proof'),now(),flush=True)
if __name__=='__main__':first()
