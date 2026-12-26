"""Three-turn cost in a short stream before any shuffle is possible.
Actions are resolved in sequence. Ties break only after computing exact
expected loss. No action selection from a stored result at runtime.
"""
from ratplan5 import *
from fractions import Fraction as F
def terminal(t):
    @lru_cache(530000)
    def best(foes,hand,energy,fast,frail):
        # The endpoint is before the next deal. Only attacking enemies
        # can affect it. There are no defeat listeners in this encounter.
        danger=sum((9,7)[m]*(3 if w else 4)//4 for life,m,v,w in foes)
        ans=danger
        if not danger:return 0
        for ix,k in enumerate(hand):
            if ix>0 and hand[ix-1]==k or t.costs[k]>energy:continue
            h=hand[:ix]+hand[ix+1:];e=energy-t.costs[k]
            guard=(t.defend[k]+int(k==1)*fast)*(3 if frail else 4)//4
            if k in [1,7]:
                ans=min(ans,max(0,best(foes,h,e,fast+int(k==7)*(4+2*t.level[k]),frail)-guard))
            else:
                assert k in TARGET
                for j,(life,m,v,w)in enumerate(foes):
                    if j and foes[j-1]==foes[j]:continue
                    lost=t.attack[k]*(3 if v else 2)//2*(2 if k==9 else 1)
                    now=foes[:j]+foes[j+1:]
                    if lost<life:
                        now=tuple(sorted((*now,(life-lost,m,int(v or k in (2,5,10)),int(w or k==5)))))
                    ans=min(ans,max(0,best(now,h,e,fast,frail)-guard))
            if not ans:break
        return ans
    return best
def dealers():
    @lru_cache(4096)
    def hands(b):
        assert len(b)>=5
        c=Counter(tuple(k for k in h if k not in (3,6,11))for h in itertools.combinations(b,5))
        return list(c.items()),sum(c.values())
    @lru_cache(65536)
    def strikes(pack):
        z=Counter()
        for opts,mass in enemy(pack):
            effects=tuple(sorted((r.life,r.move,int(r.vuln>0),int(r.weak>0))for r in opts if r.life and r.move<=1))
            z[effects]+=mass
        return list(z.items())
    return hands,strikes
def study(tag):
    root,t=start(real(21234));seen=Counter();clock=time.process_time();at=now()
    bit=terminal(t);handset,alarm=dealers()
    @lru_cache(360000)
    def value(foes,b,energy,fast,frail):
        if not foes:return F()
        opts,den=handset(b)
        return F(sum(bit(foes,h,energy,fast,frail)*n for h,n in opts),den)
    @lru_cache(130000)
    def combine(pack,b,e,fast,frail):
        seen['third_groups']+=len(alarm(pack))
        return sum(n*value(f,b,e,fast,frail)for f,n in alarm(pack))
    def second(y):
        acts=turns(y,t);best=F(1000);pick=None;seen['turn2']+=len(acts)
        for s in sorted(acts,key=lambda s:(finish_cost(s),acts[s])):
            q=cost(s)
            if q>=best:break
            seen['price']+=1
            p=advance(s,t)
            ev=q+combine(s.pack,p.bag,p.energy,p.fast,bool(p.frail))if swarm(s)else F(0)
            if ev<best:best=ev;pick=acts[s]
        return best,pick
    out=J/f'rat/{tag}';choices=turns(root,t);best=F(1000);rows=[]
    for j,s in enumerate(sorted(choices,key=lambda x:(finish_cost(x),choices[x]))):
        q=cost(s)
        if q>=best:rows.append(dict(line=choices[s],floor=q));continue
        total=F(q);p=advance(s,t);tree=[]
        for arr,w in enemy(s.pack):
            for h,b,r,mass in draws(p.bag,p.bin):
                y=p._replace(pack=arr,hand=h,bag=b,bin=r)
                e,cmd=second(y);total+=w*mass*e
                tree.append(dict(foes=[v.move for v in arr],hand=h,mass=str(w*mass),cost=str(e),line=cmd))
        file=out/f'price-{j}.gz';store(file,tree)
        a=dict(line=choices[s],floor=q,value=str(total),branches=len(tree),child=hashfile(file))
        if total<best:best=total
        rows.append(a)
        print(j,a,seen,bit.cache_info(),time.process_time()-clock,now(),flush=True)
        if left()<4900:return
    assert len(choices)==40
    store(out/'three.json',dict(tag=tag,start=at,at=now(),cpu=time.process_time()-clock,all=rows,best=str(best),
        unique_final=bit.cache_info().misses,stats=seen,source=hashfile(HOME/'ratthree5.py')))
    print('min',best,float(best),now())
if __name__=='__main__':study(sys.argv[1])
