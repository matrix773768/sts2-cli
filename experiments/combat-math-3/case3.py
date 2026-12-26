"""Post hoc DEV balancing case and a two-turn target reachability certificate."""
from proof3 import *
from functools import lru_cache
from rules4 import draws
@lru_cache(None)
def reach(g,b,t,target):
    if not t:return F(0)
    opts,n=draws(4,g[-1],b)
    return sum(F(w,n)*hand(g,h,r,3,0,t,target)for h,r,w in opts)
@lru_cache(None)
def hand(g,h,b,e,d,t,target):
    best=F(0)
    for k in rules4.legal(4,g,h,e):
        if k=='E':
            cost,[y]=rules4.end(g,d);v=reach(y,b,t-1,target)
        else:
            y,h1,e1,d1,paid=rules4.step(4,g,h,e,d,k)
            if not y[target+1]:return F(1)
            if k=='R':
                opts,n=rules4.extra(4,h1,b,y[-1],7)
                v=sum(F(w,n)*hand(y,z,r,e1,d1,t,target)for z,r,w in opts)
            else:v=hand(y,h1,b,e1,d1,t,target)
        best=max(best,v)
        if best==1:break
    return best
def main():
    f=[r for r in math3.read(D2/'FORKS.csv')if r['scope']=='war'and r['enc']=='7'and r['id'].endswith('-1')and r['base']=='c'and r['other']=='plus']
    good=[r for r in f if r['dead0']=='1'and r['dead1']=='0']
    s=int(max(good,key=lambda r:int(r['first_step']))['id'][:-2]);assert s==988613
    put3('balance.json',dict(s=s,why='Main historical draw has zero Cplus improvements vs C. Take latest of the two reversals in C/plus. No change to the frozen candidate, new sample or 15-root denominator.'))
    p=Probe('g3')
    try:r=restore(s,p,'c','plus')
    finally:p.close()
    put3(f'secondary/{s}.gz',r)
    print(s,r['at'],r['hp'],r['root'],r['a'],r['b'],r['outcome'])
    certify(s,'secondary')
    x=read(Z3/'main/955071.gz');out=[]
    for k,(_,[(turn,g,b,h,e,d,w)],_) in zip(('plus','g6'),x['chosen']):
        g=tuple(g);b=tuple(b)
        row=dict(arm=k,right=[[t,str(reach(g,b,t,1))]for t in (1,2)],left=[[t,str(reach(g,b,t,0))]for t in (1,2)])
        out.append(row);print(row)
    put3(D3/'REACH.json',out)
if __name__=='__main__':main()
