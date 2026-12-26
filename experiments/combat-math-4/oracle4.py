"""Independent Python menu, physical combinations and G implementation for tiny R event witnesses."""
from trial4 import *
from functools import lru_cache
from math import prod
from statistics import mean
def clamp(x):return min(1.,max(x,0.))
@lru_cache(None)
def gleaf(g,b):
    assert g[0]==7
    hp=[max(1.,g[j+1]+.82*g[j+8]-5.3*g[j+3]) if g[j+1]else 0. for j in (0,1)]
    rate=13.6;total=max(1.,sum(hp)-((b[0]*5/sum(b)-2)*2 if sum(b)>=5 else 0))
    total_value=0.
    for k in range(10):
        alive=clamp(.5+(total-rate*(k+.91))/(rate*1.2))
        if alive==0:break
        damage=[prod(rules4.attack(g,j))if hp[j]else 0 for j in (0,1)]
        saved=max(clamp(.5+(rate*(k+1)-hp[j])/(rate*1.3))*damage[j]for j in (0,1))if min(hp)else 0
        total_value+=alive*max(.5,sum(damage)-saved-5.05)
        _,[g]=rules4.end(g,0)
    return total_value+total*.012
def legal_menu(st,limited):
    g,h,b,e,d=st;paths=list(rules4.segments(4,g,h,e))
    rows=[]
    for path in paths:
        if limited:
            if any(k=='D'and any(x[0]in 'SB'for x in path[:j])for j,k in enumerate(path)):continue
            if 'S1 S0'in dp.show(path):continue
            if path[-1]=='R'and len(path)>1 and sum(b)and not any(x[0]=='B'for x in path):continue
        c,opts,n,length=rules4.boundary(4,*st,path)
        assert length==len(path) and (not opts or sum(x[-1]for x in opts)==n)
        y=opts[0][1]if opts else (0,)*11
        w=int(''.join(format(dp.ACT.index(k),'x')for k in path),16)
        metric=sum(y[1:3])-3*sum(y[3:5])
        rows.append(((c,bool(opts),metric,w),path,y,c,opts,n))
    if not limited:return rows
    rows.sort();ret=[]
    for row in rows:
        if row[1][-1]=='R':ret.append(row)
    end=[a for a in rows if a[1][-1]!='R']
    for k in range(6):
        j=k%2
        def rank(row):
            key,path,y,c,opts,n=row
            return (c,key[2])if k==0 else (key[2],c)if k==1 else (y[1+j]-(7*y[j+3]if k>3 else 0),c)
        r=min(end,key=rank)
        if r not in ret:ret.append(r)
    return ret
def best(st,limited):
    candidates={}
    for _,path,y,c,options,n in legal_menu(st,limited):
        value=c
        for tick,g,b,h,e,d,w in options:
            value+=w/n*(gleaf(g,b)if tick else best((g,h,b,e,d),limited)[0])
        candidates[path]=value
    k=min(candidates,key=candidates.get)
    return candidates[k],dp.show(k),len(candidates)
def event(g,b):
    rows=[];opts,den=rules4.draws(4,0,b);assert sum(w for h,r,w in opts)==den
    for h,r,w in opts:
        row=dict(hand=dp.hand(h),weight=w,den=den)
        for k in ['A','B']:
            value,path,count=best((g,h,r,3,0),k=='B')
            row[k]=value;row[k+'path']=path;row[k+'n']=count
        rows.append(row)
    return rows
def main():
    allrows=[]
    for r in read(Z4/'roots.gz')[:5]:
        n=r['name'];data={}
        for k in 'AB':
            x=read(Z4/f'runs/one/{n}-{k}.gz')
            data[k]={(tuple(g),tuple(b)):v for g,b,v in x['events']}
        a,b=data['A'],data['B'];assert set(a)==set(b)
        assert min(b[k]-v for k,v in a.items())>=-1e-7
        worst=max(a,key=lambda k:b[k]-a[k]);rows=event(*worst)
        for key,m in data.items():
            ref=sum(x[key]*x['weight']/x['den']for x in rows)
            assert abs(ref-m[worst])<1e-8,(key,ref,m[worst])
        w=max(rows,key=lambda x:x['B']-x['A'])
        info=dict(id=n,common=len(a),worse=sum(b[k]>v+1e-7 for k,v in a.items()),gap=b[worst]-a[worst],
            g=' '.join(map(str,worst[0])),bag=dp.hand(worst[1]),**w)
        print(n,info['common'],info['worse'],round(info['gap'],3),w)
        allrows.append(info);put4(f'audit/{n}.gz',dict(state=worst,rows=rows))
    table(D4/'FILTER.csv',allrows)
if __name__=='__main__':main()
