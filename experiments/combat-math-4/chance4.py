"""Strict chance pruning. Separate two-turn paid damage problem. No G leaf or samples."""
from ctx4 import *
from fractions import Fraction as Rat
from functools import lru_cache
def supports(st,path):
    t,g,h,b,e,d=st
    c,opts,den,n=rules4.boundary(4,g,h,b,e,d,path);assert n==len(path)
    mass=Counter()
    for tick,y,r,k,ee,dd,w in opts:
        if tick and t==1:continue
        if tick:
            hands,unit=rules4.draws(4,y[-1],r)
            for hand,left,m in hands:mass[(t-1,y,hand,left,ee,dd)]+=Rat(m*w,den*unit)
        else:mass[(t,y,k,r,ee,dd)]+=Rat(w,den)
    assert not mass or sum(mass.values())==1 and min(mass.values())>0
    return c,list(mass.items())
def unavoidable(st):
    t,g,h,b,e,d=st
    # Optimistically let all energy attack or all energy block. A single
    # Shrug can add +3 guard over a Defend. This deck has no energy gain.
    hits=0
    for j in range(2):
        hp=g[1+j]
        if not hp:continue
        if hp+g[8+j] > (9 if g[3+j]else 6)*e:
            n,w=rules4.attack(g,j);hits+=n*w
    return max(0,hits-d-5*e-3*int(h[7]>0 and e>0))
def run(start,style):
    # Bounds from a strict child cutoff are never used as exact memo entries.
    cache={};lbs={};cuts=[];stats=Counter()
    def lower(x):
        if style!=2:return 0
        if x not in lbs:lbs[x]=unavoidable(x);stats['lb_eval']+=1
        return lbs[x]
    def visit(st,beta=None):
        stats['calls']+=1
        if st in cache:
            stats['hits']+=1;return cache[st]
        t,g,h,b,e,d=st;stats['expand']+=1
        best=None;act=None;least=None
        for path in rules4.segments(4,g,h,e):
            stats['actions']+=1
            c,rows=supports(st,path)
            lim=None if style==0 else min((u for u in (best,beta)if u is not None),default=None)
            lbs0=[lower(y)for y,w in rows]
            v=Rat(c)+sum(w*m for (_,w),m in zip(rows,lbs0))
            skip=False;stats['full_mass_nodes']+=len(rows)
            for j,(y,w)in enumerate(rows):
                if lim is not None and v>lim:
                    stats['cut']+=1;stats['skipped']+=len(rows)-j
                    if len(rows)>1:stats['chance_cut']+=1;stats['chance_skipped']+=len(rows)-j
                    cuts.append((st,path,j,str(v),str(lim),len(rows)))
                    skip=True;break
                other=v-w*lbs0[j]
                threshold=(lim-other)/w if lim is not None else None
                if threshold is not None:stats['threshold']+=1
                stats['visited']+=1
                value,word=visit(y,threshold)
                assert word is not None or threshold is not None and value>threshold
                v=other+w*value
                if word is None:
                    assert v>lim
                    stats['passed_cut']+=1
                    if j==len(rows)-1:
                        cuts.append((st,path,j+1,str(v),str(lim),len(rows)))
                        skip=True
            least=min(least,v)if least is not None else v
            if skip:continue
            if best is None or v<best:best=v;act=path
        if beta is not None and least>beta:
            return least,None
        assert best is not None and best==least
        cache[st]=(best,act);return cache[st]
    t=time.perf_counter_ns();cpu=time.process_time_ns()
    v,act=visit(start)
    row=dict(mode=style,value=str(v),path=act,stats=stats,wall=time.perf_counter_ns()-t,cpu=time.process_time_ns()-cpu,
        cuts=cuts,cache=[[s,str(v),a]for s,(v,a)in cache.items()],lower=list(lbs.items()))
    return row,cache
def test(r):
    start=(2,*roots3.state(r['st']));data=[]
    for i in (0,1,2):
        rules4.draws.cache_clear()
        row,known=run(start,i)
        if not i:ref=known
        assert all(ref[k]==v for k,v in known.items())
        for st,l in row['lower']:assert Rat(l)<=ref[st][0]
        for st,path,j,v,lim,n in row['cuts']:
            c,rows=supports(st,path);truth=c+sum(w*ref[y][0]for y,w in rows)
            assert truth>=Rat(v)>Rat(lim) and n==len(rows)
        data.append(row)
        print(r['name'],i,row['value'],row['path'],round(row['wall']/1e6,3),row['stats'])
    put4(f"chance/{r['name']}.gz",data)
if __name__=='__main__':
    for r in read(Z4/'roots.gz'):
        if r['name']in ('955071','967891','P03') and not (Z4/f"chance/{r['name']}.gz").exists():test(r)
