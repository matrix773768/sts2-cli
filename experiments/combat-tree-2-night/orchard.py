"""Tree host, argument records and caller-side accounting. All timing in ns."""
from tnenv import *
from baseline import *
from dataclasses import dataclass,replace,asdict
@dataclass(frozen=True)
class Setup:
    mode:int=1
    por:int=3
    depth:int=5
    groups:int=0
    fuel:int=80000
    extra:int=0
    safety:int=60000
    def vec(self,flags=0):return [*asdict(self).values(),flags]
I2='first fuel prep groupNs nstates hits joins forced fixed attempts guesses restored far leaves dfsStates dfsEdges pMenus pItems pEdges subsets legal lethal invalid multiple d4 d5 d6 d7 d8'.split()
M2=['idx']+[f'{n}{d}'for n in ['reach','term','fixed','group','pending','alt']for d in range(9)]+['turns','events','forced','policy','attack','heavy','shuffle','phase','future','paid']
def decode(v):
    r=dict(zip(NF,v['D'][0],strict=True))
    assert r['length']>0 and r['sampled']==0
    stats=dict(zip(I2,v['I'][0],strict=True))
    return r|{'extra_'+k:q for k,q in stats.items()}
def dist2(v,idx=None):
    if idx is None:idx=v['D'][0][2]
    q=dict(zip(M2,v['M'][idx],strict=True))
    assert q['idx']==idx
    m={k:j/10**12 for k,j in q.items() if k!='idx'}
    total=0.
    for d in range(9):
        if d>0:
            assert abs(m['reach'+str(d)]-1+total)<1e-8,(d,m)
        total+=sum(m[f'{n}{d}']for n in ('term','fixed','group','pending'))
    assert abs(total-1)<1e-8
    return m
def quote2(p,r,cfg,flags=0,s=None,shift=0,n=0):
    t=now()
    v=send(p,'vine',r,*cfg.vec(flags),shift,n,*(s if s is not None else r['state']))
    v.update(wall=now()-t)
    d=decode(v)
    assert len(v['M'])==d['m']
    dist2(v)
    return v
def expense(p,r,cfg,shift,flags=0):
    st=stamp();cpu0=cpu(p)
    v=send(p,'grove',r,*cfg.vec(flags),shift,0)
    used=cpu(p)-cpu0;z=duration(st,stamp())
    (paid,won,last),=v['B']
    assert paid==sum(d[5]for d in v['D'])and not any(d[22]for d in v['D'])
    return dict(paid=paid,won=won,last=last,steps=v['D'],info=v['I'],wall=z['wall'],cpu=used,ns=v['ns'],salt=shift)
def handle(name):
    return {'D0':Setup(0,0,0,0,0),'D1':Setup(0,0,1,0,0),'D2':Setup(0,0,2,0,0,0,20000),
            'MU':Setup(3,0,1,0,0),'P1':Setup(0,1,1,0,0),'P2':Setup(0,2,1,0,0),
            'P3':Setup(0,3,1,0,0),'P5':Setup(0,5,1,0,0),'P32':Setup(0,3,2,0,0,0,60000),
            'P51':Setup(0,5,1,1,0),'C':Setup(),'G':Setup(groups=1),'R':Setup(mode=2)}[name]
def demo(tag,ids):
    rows=oldrows()
    with service(tag)as h:
        for x in ids:
            row=rows[x]
            for a in 'D0 D1 D2 MU P1 P3 P5 P32 P51 C G R'.split():
                v=quote2(h,row,handle(a),flags=2)
                d=decode(v);m=dist2(v)
                print(x,a,d['j'],round(d['quote']/1e9,5),int(d['total']/1e6),d['work'],d['failed'],d['extra_fuel']//1000,' '.join(f'{m["reach"+str(i)]:.3f}'for i in range(1,5)),flush=True)
                if a in ('D1','D2'):
                    ref=get('base/'+x+'-'+a+'.gz')['run']
                    assert v['F']==ref['F']
if __name__=='__main__':demo(sys.argv[1],sys.argv[2:])
