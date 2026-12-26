"""Pilot grows a public root one turn at a time; fresh process per series."""
from compare5 import *
BATCH1=[113,20313,25289,10073,20297,11345,23281,27457,18650,25281]
def stamp(m):return [time.perf_counter_ns(),*meter(m.p)]
def series(ver,tag,root,specification,steps,limit,cap,op=0):
    dest=J/f'profile/{tag}/{root}'
    m=Machine(ver);g=Game(specification)
    for t in steps:
        safe()
        p=dest/f'{t:02}.json'
        if p.exists():v=read(p)
        else:
            s=g.start if op else g.init
            a=stamp(m);z=m.solve(g,s,t,0,limit,cap,op);b=stamp(m)
            v=dict(at=now(),tag=tag,ver=ver,root=root,depth=t,opening=op,code=g.code,limit=limit,cap=cap,r=z,
                wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],rules=m.meta['src'],frame=sha(raw(specification)),units=list(map(str,g.units(t))))
            store(p,v)
        z=v['r']
        print(root,t,z.get('nodes',z.get('stop')),round(z.get('v',-1),4),z.get('ub'),int(v['wall']/1e6),v['peak']//1000000,flush=True)
        if 'stop'in z or z['lo']==z['up']:break
    m.close()
if __name__=='__main__':
    for i in BATCH1:series('m2','d1',i,real(i),range(2,15),9000000,250000)
