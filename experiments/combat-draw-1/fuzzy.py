"""Independent physical draw enumeration and action-order DP for the basic Fuzzy fight."""
from lab import *
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
cache=lru_cache(None)
pool='BCDDDDSSSSS'
@cache
def draw(b):
    if len(b)<5:
        s='BDDDDSSSSS'
        for u in b:
            if u!='C':s=s.replace(u,'',1)
        held=b
    else:s=b;held=''
    pairs=Counter()
    for pos in combinations(range(len(s)),5-len(held)):
        h=''.join(sorted(held+''.join(s[j]for j in pos)))
        u=''.join(c for j,c in enumerate(s)if j not in pos)
        pairs[h,u]+=1
    return sum(pairs.values()),pairs
@cache
def actions(h,hp,v):
    terms={}
    def f(x,w,e,g,bag,path):
        if x<=0:
            terms[path]=(0,0,0);return
        terms[path+('E',)]=(x,max(0,w-1),g)
        for c in sorted(set(bag)):
            if c=='C' or e<1+(c=='B'):continue
            damage={'S':6,'D':0,'B':8}[c]
            if w:damage=damage*3//2
            f(x-damage,w+2*(c=='B'),e-1-(c=='B'),g+5*(c=='D'),bag.replace(c,'',1),
              path+({'B':'B0','S':'S0','D':'D'}[c],))
    f(hp,v,3,0,h,())
    return terms
def attack(turn):return 0 if turn%3==1 else 6+7*((turn+1)//3)
# One common cumulative denominator per clock, with exact integer numerator.
D=math.lcm(*(math.comb(n,k)for n in range(5,12)for k in range(1,6)))
def each(t,d,hp,v,h,r):
    den=D**(d-1)
    for path,(x,w,g)in actions(h,hp,v).items():
        if x==0:yield path,(0,True),x,w
        else:
            paid=max(0,attack(t)-g)
            y,closed=prior(t+1,d-1,x,w,r)
            yield path,(paid*den+y,closed),x,w
@cache
def prior(t,d,hp,v,b):
    if d==0:return 0,False
    den,rows=draw(b);acc=0;closed=True
    for (h,r),n in rows.items():
        cost,open_=min((z,not solved)for _,(z,solved),_,_ in each(t,d,hp,v,h,r))
        acc+=n*cost;closed &= not open_
    assert D%den==0
    return acc*(D//den),closed
def rank(t,d,hp,v,h,r):
    return sorted((F(y,D**(d-1)),not closed,' '.join(seq),x,w) for seq,(y,closed),x,w in each(t,d,hp,v,h,r))
def main():
    verify();out=[]
    assert [attack(j)for j in range(6)]==[6,0,13,13,0,20]
    for hp in (58,59):
        z=get(f'truth/61-0-{hp}-0.gz')['data'];den,hands=draw(pool)
        for d in (1,2,8):
            v,closed=prior(0,d,hp,0,pool)
            assert F(v,D**d)==F(z[str(d)]['root'][0]) and closed==(d==8)
            for (h,r),n in hands.items():
                costs=rank(0,d,hp,0,h,r)
                q,=[x for x in z[str(d)]['hands']if ''.join(sorted(x['hand']))==h]
                assert {path:y for y,o,path,_,_ in costs}=={p:F(lo)for p,c,lo,hi in q['actions']}
                if d!=8:continue
                assert not costs[0][1];_,_,p,x,w=costs[0]
                den2,second=draw(r)
                for (j,b),count in second.items():
                    a1,a2,deep=[rank(1,k,x,w,j,b)for k in (1,2,7)]
                    assert not deep[0][1]
                    def regret(path):
                        val,open_=next((u,o)for u,o,m,_,_ in deep if m==path)
                        assert not open_
                        return float(val-deep[0][0])
                    out.append(dict(hp=hp,H=h,root=p,enemy=x,vul=w,J=j,remaining=b,weight=n*count,denom=den*den2,
                        one=a1[0][2],two=a2[0][2],best=deep[0][2],value=str(deep[0][0]),loss1=regret(a1[0][2]),loss2=regret(a2[0][2])))
    export('FUZZY.csv',out)
    for hp in (58,59):
        rows=[q for q in out if q['hp']==hp]
        info(hp,len(rows),sum(q['weight']for q in rows),sum(q['one']!=q['two']for q in rows),[sum(q[k]*q['weight']/q['denom']for q in rows)for k in ('loss1','loss2')])
    info(prior.cache_info(),max(out,key=lambda r:r['loss1']-r['loss2']))
if __name__=='__main__':main()
