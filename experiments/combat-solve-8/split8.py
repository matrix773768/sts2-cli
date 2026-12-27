"""One residual lower-bound audit. Exhaust root legal menus with a fresh
verified nonnegative continuation potential after each first turn. No policy
changes, no new play. The original upper is the frozen conditional policy."""
from inter8 import *
from floor8 import below as root_floor
from policyread8 import unpack,terminal
from policy8 import compact
from fractions import Fraction as Q
from collections import Counter
UNIT=10**9
J=244
def encode(s):return [str(s[0]),str(s[1]),str(s[2]),[[j,t]for j,t in enumerate(s[3:])if t]]
def root():
    preflight()
    panel=read(Z/'stops/primary.gz');v=panel['rows'][J-1]
    proof=read(Z/f'proof/primary2/{J}.gz')
    assert v['j']==J and v['rank']=='29530'and v['key']==proof['key']
    assert proof['receipt']==hashfile(Z/f'policytrial/primary2/{J}.gz')
    price=Q(proof['price'])
    assert price==Q(8927,2592)
    need=price-2
    return panel['tag'],v,price,-(-(need.numerator*UNIT)//need.denominator)
def path(name):return Z/f'proof/split42-{name}.gz'
def build(name,turns,cap,limit):
    cfg=(int(turns),int(cap),1600);tag,v,price,goal=root();g,start=subject(v)
    stats=Counter();direct={};tail={};active=set();audit=[];frontier=[];t0=NS()
    def room():
        return len(direct)+len(tail)<65000 and NS()-t0<int(limit)*10**9
    def future(y,u):
        if terminal(y):return 0
        k=compact(y)
        if k in tail:
            stats['reviewed_cache']+=1;return tail[k]
        if not room():
            stats['tail_cut']+=1;return 0
        first=root_floor(u,g,y,cfg)
        assert first['unit']==UNIT
        h=first['low']
        stats['continuations']+=1;stats['keys']+=first['states'];stats['floor_time']+=first['elapsed']
        stats['positive']+=int(h>0)
        tail[k]=h
        if h:audit.append([1,encode(y),h])
        if len(tail)%5000==0:print('leaf',len(tail),len(direct),len(audit),round((NS()-t0)*1e-9,2),flush=True)
        return h
    def first(s,u,want):
        if terminal(s):return 0
        k=compact(s)
        if k in direct:return direct[k]
        if not room()or k in active or len(active)>36:
            stats['path_cut']+=1;return 0
        active.add(k)
        a0=u.menu(g,s);assert a0
        # Target saturation never increases the lower bound. If the other
        # branches are still unknown their contribution remains exactly zero.
        best=want
        for a in a0:
            c,draw,end,d,ys=u.step(g,s,a);fee=c*UNIT
            stats['actions']+=1
            assert d==sum(w for w,y in ys)>0 and all(w>0 for w,y in ys)
            stats['outcomes']+=len(ys)
            acc=fee*d;tested=0;used=0
            for w,y in sorted(ys,key=lambda t:-t[0]):
                if acc>=best*d:break
                gap=best*d-acc
                val=future(y,u) if end else first(y,u,min(64*UNIT,(gap+w-1)//w))
                tested+=1;used+=w;acc+=val*w
            if tested<len(ys):
                stats['skipped']+=len(ys)-tested;stats['early']+=1
            best=min(best,acc//d)
            if len(active)==1:
                frontier.append([a,c,d,len(ys),tested,used,acc//d,best])
                print('action',a,c,acc//d,best,len(tail),round((NS()-t0)/1e9,1),timestamp(),flush=True)
            if not best:break
        active.remove(k);direct[k]=best
        if best:audit.append([0,encode(s),best])
        return best
    with worker8(tag)as u:lower=first(start,u,goal)
    assert Q(lower,UNIT)<=price
    summary=dict(key=v['key'],rank=v['rank'],tag=tag,cfg=cfg,upper=str(price),target=goal,lower=lower,stats=stats,
                 positive=len(audit),elapsed=NS()-t0,frontier=frontier)
    save(path(name),dict(summary,rows=audit))
    print('built',lower,goal,stats,len(audit),round(summary['elapsed']/1e9,2),timestamp(),flush=True)
def review(name):
    tag,v,price,goal=root();g,start=subject(v);doc=read(path(name));t0=NS()
    assert doc['tag']==tag and doc['key']==v['key'] and Q(doc['upper'])==price and doc['target']==goal
    values={};stats=Counter()
    for last,a,h in doc['rows']:
        s=unpack(*a)
        assert not terminal(s) and (last,s)not in values and h>0
        values[last,s]=h
    assert values.get((0,start),0)==doc['lower']
    with worker8(tag)as u:
        for last,a,h in reversed(doc['rows']):
            s=unpack(*a)
            if last:
                z=root_floor(u,g,s,doc['cfg'])
                assert z['unit']==UNIT and z['low']==h
                stats['fresh']+=1;continue
            menu=u.menu(g,s);assert menu
            for move in reversed(menu):
                c,draw,end,d,ys=u.step(g,s,move)
                assert d==sum(w for w,y in ys)>0
                total=Q(c);used=0
                for w,t in reversed(ys):
                    assert w>0
                    bound=values.get((int(bool(end)),t),0)
                    total+=Q(w*bound,d*UNIT)
                    if not bound:stats['zero']+=1
                    else:used+=w
                assert Q(h,UNIT)<=total
                stats['checked']+=1;stats['outcomes']+=len(ys)
    lower=Q(doc['lower'],UNIT);assert lower<=price
    result=dict(key=v['key'],rank=v['rank'],checked=hashfile(path(name)),upper=str(price),lower=str(lower),
                gap=str(price-lower),within=price-lower<=2,elapsed=NS()-t0,stats=stats)
    print('checked',float(lower),float(price-lower),result['within'],stats,round(result['elapsed']/1e9,2),timestamp())
    save(f'proof/review42-{name}.gz',result)
if __name__=='__main__':
    if sys.argv[1]=='build':build(*sys.argv[2:])
    else:review(*sys.argv[2:])
