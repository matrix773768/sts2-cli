"""Unseen constructed distribution contracts. No reference function in the actor."""
from f9 import *
from functools import lru_cache
# cost, hit, guard. All stable ordinary cards, one target, no draw interrupt.
cards=((1,6,0),(1,0,5),(1,5,5),(2,14,0),(2,0,12),(1,9,0),(0,3,0),(2,10,5),(1,0,8),(2,6,9))
def panel():
    suites=[('plain','00000111112225',14,(),()),('compete','00112233445678',14,(),()),
       ('top','0011122233455789',15,(2,),(3,)),('wash','00011223456789',7,(),(1,))]
    tasks=[]
    for group,seq,cut,known,bottom in suites:
        for i in range(32):
            # Cyclic shift, unique card attributes do not depend on the allocation.
            a=i%len(seq);b=tuple(map(int,seq[a:]+seq[:a]))
            rest=list(b);ends=[]
            for k in known+bottom:rest.remove(k)
            bag=known+tuple(rest[:cut-len(known)-len(bottom)])+bottom
            for l in (0,1):
                # Candidate 1 spends its last energy on attack today, candidate 0 on block.
                t=i+1;hp=17+(t*13)%34
                ends.append(dict(active=b,bag=bag,top=known,bot=bottom,hp=hp-6*l,fee=l*(2+i%5),due=[(i*7)%25,6+(i*13)%23]))
            tasks.append(dict(id=len(tasks),group=group,ends=ends))
    return tasks
@lru_cache(None)
def deal(allcards,stock,top=(),bot=()):
    bag=list(stock)
    for k in top+bot:bag.remove(k)
    if len(stock)<5:
        rest=list(allcards)
        for k in stock:rest.remove(k)
        fixed=stock;pool=rest
    else:
        fixed=top;pool=bag
        if len(pool)+len(top)<5:fixed=top+tuple(pool)+bot[:5-len(top)-len(pool)];pool=[]
    counts=Counter(tuple(sorted(fixed+q))for q in itertools.combinations(pool,5-len(fixed)))
    ans=[];den=sum(counts.values())
    for hand,c in counts.items():
        rest=list(allcards if len(stock)<5 else stock)
        for x in hand:rest.remove(x)
        ans.append((hand,tuple(sorted(rest)),F(c,den)))
    assert sum(r[2] for r in ans)==1
    return ans
@lru_cache(None)
def menu(h):
    v={(0,0,0)}
    for k in h:
        c,a,b=cards[k]
        v|={(e+c,x+a,y+b)for e,x,y in v if e+c<=3}
    return {(a,b)for _,a,b in v}
def oracle(end):
    a,b,t,d=[tuple(end[k])for k in ['active','bag','top','bot']]
    x,y=end['due'];hp=end['hp']
    @lru_cache(None)
    def final(left,stock):
        if left<=0:return 0
        # One known bottom card remains last if first hand doesn't cross.
        future=deal(a,stock,(),d if len(b)>5 else ())
        return sum(p*min(0 if u>=left else max(0,y-v)for u,v in menu(h))for h,r,p in future)
    return end['fee']+sum(p*min(0 if u>=hp else max(0,x-v)+final(hp-u,r)for u,v in menu(h))for h,r,p in deal(a,b,t,d))
if __name__=='__main__':
    verify('RANK')
    data=get(W/'cases.json')
    raw=[]
    for z in data:
        raw.append(dict(id=z['id'],cost=[str(oracle(side))for side in z['ends']]))
    log(W/'prices/unseen.json',raw)
    print(len(raw))
