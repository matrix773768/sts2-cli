"""Cold Python numerical check of new compiled receipts. Raw paths never rewritten."""
from panelss import *
from contest import first
import math
cross=hp.verify12.cross12
cold=hp.verify12.cold
def dual(s,c):
    x=s['ss']
    assert x['before']==s['risk'][0][0]and x['anchor']==s['risk'][0][1]
    assert x['adopt']==s['j']
    n=x['n'];b=x['anchor'];a=x['rival']
    costs=[int(z[2]*1.e6+.5)*1.e-9 for z in s['menu']]
    cross.check(costs,b,s['risk'],s['columns'],c)
    alt=x['alternate'];i=x['other']
    assert len(alt)==len(costs) and abs(min(alt)-alt[i])<2.e-8
    assert all(math.isfinite(v)and v>=0. for v in alt)
    if x['method']==1:
        if s['menu'][i][5]and s['menu'][i][6]>0:
            assert a==i and x['more']==[]
        else:
            cross.check(alt,a,[[i,a,0]],x['more'],c)
    else:
        cols=[]
        for r in s['columns'][:24]:
            h=[None]*len(costs)
            for j,t in zip(r[2::2],r[3::2]):h[j]=t
            cols.append(h)
        assert not x['more']
        z,_=first([[cols]],b,costs,alt,x['method'],x['weight'])
        assert z==a,(a,z,b,costs,alt)
    seen={}
    for r in s['columns']+x['more']:
        for j,h in zip(r[2::2],r[3::2]):
            k=(r[0],r[1],j)
            if k in seen:assert seen[k]==h
            seen[k]=h
    assert x['cached']>=len(seen) and x['cached']<=len(seen)+2*len(costs)
    assert s['risk'][0][2]+x['added']==s['steps']
    assert 2<=n<=96 and len(x['extra'])<=n
    if a==b:assert not x['extra']and x['added']==0
    win=b;dx=[]
    for j,h in x['extra']:
        assert type(j)==type(h)==int and 0<=j<=255 and 0<=h<=255
        dx.append(h+48*(h>0)-j-48*(j>0))
    if len(dx)==n:
        mean=sum(dx)/n
        se=(max(0,sum(v*v for v in dx)/n-mean*mean)/(n-1))**.5
        if mean>.18*se+.28:win=a
    assert win==s['j']
    c.update(duel=1,new_pairs=len(dx),adopt=int(win!=b),proposed=int(a!=b))
def decision(s,c):
    if isinstance(s.get('ss'),dict):dual(s,c)
    else:
        cross.check([int(z[2]*1.e6+.5)*1.e-9 for z in s['menu']],s['j'],s['risk'],s['columns'],c)
    assert 0<=s['deferred']<=s['approx']+1.e-6 and s['atoms']>=s['approx']+s['exact']
    if s['laws']:
        assert len(s['laws'])==s['exact']+s['approx']
        for row in s['laws']:
            _,trace,rem,weights=row[:4]
            mass=0.;found=[]
            for a,b,r,l,p,events in trace:
                assert a<=r<=b and l-1e-9<=r<=l+p+1e-9
                assert abs(math.prod((hi-lo)/den for lo,hi,den in events)-p)<1e-10
                mass+=min(b,l+p)-max(a,l)
                found.append((max(a,l),min(b,l+p)))
            assert abs(mass+rem-1.)<1.e-8 and abs(sum(weights)-1.)<1.e-8
            assert all(w>=0. for w in weights)
            if len(row)==5:
                hits=row[-1]
                assert len(hits)==len(found)
                order=sorted(range(len(hits)),key=lambda i:hits[i][0])
                left=0.;prediction=[0.]*len(hits)
                for t,i in enumerate(order):
                    lo,hi=hits[i]
                    assert max(abs(lo-found[i][0]),abs(hi-found[i][1]))<1.e-10
                    if t:assert lo>=hits[order[t-1]][1]-1.e-10
                    right=1. if t==len(order)-1 else .5*(hi+hits[order[t+1]][0])
                    prediction[i]=max(right-left,hi-lo);left=right
                assert all(abs(v-w)<1e-10 for v,w in zip(weights,[k for k in prediction if k>0.],strict=True))
            c['checked_laws']+=1
    c.update({k:s[k]for k in ('exact','approx','atoms','commits','deferred')})
    c.update(checked=s['work']['checks'],transitions=s['work']['m']+s['work']['g'])
def validate(x):
    z=x['result']
    c=Counter()
    if z['arm']=='P':
        cold.settlement(z);return c
    if z['arm']=='M':return hp.verify12.validate(x)
    cold.settlement(z)
    path=[]
    for row in z['rows']:
        s=row['s']
        if s:
            assert not path
            decision(s,c)
            path=s['menu'][s['j']][0][:]
        assert row['a']==path.pop(0)and len(path)==row['queue']
        if row['reveal']:assert not path
    assert not path
    return c
