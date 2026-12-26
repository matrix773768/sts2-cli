"""Independent enumerator of enemy removal on small publicly reached D2 boundaries."""
from trial4 import *
from oracle4 import prod
from functools import lru_cache
def exact_event(g,b,mask):
    # Enumerate physical combinations; handle Blood as a single 0-cost action.
    import itertools,math
    stock=(5,4,1,0,0,0,0,1,int(mask==12),0)
    def leftover(held):return tuple(0 if j==3 else k-held[j]for j,k in enumerate(stock))
    prefix=b if sum(b)<5 else dp.Z
    pool=leftover(b)if sum(b)<5 else b
    ids=[j for j,k in enumerate(pool)for _ in range(k)]
    m=5-sum(prefix);freq=Counter()
    for positions in itertools.combinations(range(len(ids)),m):
        c=Counter(ids[k]for k in positions)
        hh=tuple(prefix[j]+c[j]for j in range(10));r=tuple(pool[j]-c[j]for j in range(10))
        freq[hh,r]+=1
    assert sum(freq.values())==math.comb(len(ids),m)
    @lru_cache(None)
    def solve(j,y,h,b,e):
        if y[j+1]==0:return F(1)
        best=F(0)
        for card in (0,1,2,7,8):
            if not h[card]:continue
            fee=(1,1,2,0,0,0,0,1,0)[card]
            if fee>e:continue
            if card==8:
                score=solve(j,y,dp.change(h,8,-1),b,e+2)
            else:
                k={0:'S'+str(j),1:'D',2:'B'+str(j),7:'R'}[card]
                z,hand,left,_,_=rules4.step(4,y,h,e,0,k)
                if card==7:
                    draw=b if sum(b)else dp.change(leftover(hand),7,-1)
                    assert min(draw)>=0
                    score=sum(F(w,sum(draw))*solve(j,z,dp.change(hand,i,1),dp.change(draw,i,-1),left)for i,w in enumerate(draw)if w)
                else:score=solve(j,z,hand,b,left)
            best=max(score,best)
            if best==1:break
        return best
    prob=[];shots=[]
    for j in range(2):
        hit=prod(rules4.attack(g,j))if g[j+1]else 0
        shots.append(hit)
        prob.append(sum(F(n,sum(freq.values()))*solve(j,g,h,r,3)for (h,r),n in freq.items())if hit else F(0))
    solve.cache_clear()
    return shots,prob,max(x*y for x,y in zip(shots,prob)),len(freq)
def main():
    roots=read(Z4/'roots.gz');u=Engine4('fast');rows=[]
    try:
        for r in roots:
            n=r['name'];known=read(Z4/f'runs/fast/{n}-C1.gz')['pilot']
            if not known['trigger']:continue
            t=parse(u.ask(query(r['st'],r['hp'],r['mask'],2,10,reset=2)))
            assert known['path']==t['path']and t['v']==known['v']
            events=t.get('events',[])
            if not events:continue
            # Target a positive and an interior probability for a support audit.
            candidates=[v for v in events if v[2]>0]
            chosen=min(candidates or events,key=lambda v:abs(v[2]-6.5))
            g,b,value=chosen
            shots,prob,credit,count=exact_event(tuple(g),tuple(b),r['mask'])
            assert abs(value-float(credit))<1e-8,(n,chosen,shots,prob)
            active=sum(x[2]>0 for x in events)
            rows.append(dict(id=n,leaves=len(events),nonzero=active,core=' '.join(map(str,g)),pool=' '.join(map(str,b)),
                hands=count,shot0=shots[0],shot1=shots[1],p0=str(prob[0]),p1=str(prob[1]),credited=str(credit),measured=value))
            print(n,len(events),active,shots,str(prob[0]),str(prob[1]))
    finally:u.close()
    table(D4/'LOCAL.csv',rows)
if __name__=='__main__':main()
