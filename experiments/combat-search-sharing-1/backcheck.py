"""Independent bottom-up reconstruction from compact traces, in milli-HP."""
from envss import *
import math
from verifyss import decision
from collections import namedtuple
Child=namedtuple('Child','p g via base link delta low high opened ready')
def near(x,y,tol=1e-5):
    assert abs(x-y)<=tol,(x,y,tol)
def clip(x,k):return min(k,max(-k,x))
def choose(a):
    j=0
    for k,x in enumerate(a):
        if x<a[j]-1.e-8:j=k
    return j
def replay(t,m,record=None):
    tracked=Counter()
    state={}
    n_receivers=n_applied=n_inputs=0
    weights=[0.,0.,0.]
    strict=m not in (8,9,10,14)
    for i in reversed(range(len(t))):
        level,old,reach,idx,acts=t[i]
        prices=[]
        for j,(hp,b,v,lb,ub,done,edges)in enumerate(acts):
            if not edges:
                near(b,v)
                prices.append(b)
                continue
            n_inputs+=1
            group=[]
            near(sum(row[0]for row in edges),1.,1.e-8)
            for w,p,cost,base,k,*_ in edges:
                assert 0<=p<=w+1e-9 and w>0.
                if k==-1:
                    group.append(Child(p,w-p,cost,base,k,0.,0.,0.,False,False))
                else:
                    assert k>i and t[k][0]==level+1
                    x,l,h,seen,complete=state[k]
                    group.append(Child(p,w-p,cost,base,k,x-base,l,h,seen,complete))
            sources=[a for a in group if a.ready or (not strict and a.opened)]
            def infer(dest):
                avg=lambda seq:sum(seq)/len(sources)
                if m in (5,9,11):return avg(s.delta for s in sources)
                if m in (6,7,10,14):
                    pairs=[]
                    for z,s in enumerate(sources):
                        dif=s.base-dest.base
                        delta=sources[(z+int(m==7))%len(sources)].delta
                        pairs.append((1./(1.+(dif/1e4)**2),delta+.35*dif))
                    return sum(w*x for w,x in pairs)/sum(w for w,x in pairs)
                return avg(s.delta for s in sources)+.5*(avg(s.base for s in sources)-dest.base)
            cost=hp*1000.
            receivers=[]
            for a in group:
                self_delta=a.delta
                gap_delta=clip(self_delta,3000.)
                if m==1:gap_delta=0.
                if m==3:gap_delta=self_delta
                if m>3 and m not in (11,12,17,18)and(a.ready or (a.opened and not strict)):
                    gap_delta=clip(self_delta,9000.)if m in (13,16)else self_delta
                if m>3 and m not in (15,16) and sources and not a.opened and a.low+1e-8<a.high:
                    guess=infer(a)
                    if m in (13,17,18):guess=clip(guess,3000. if m==18 else 9000.)
                    gap_delta=min(a.high,max(a.low,a.base+guess))-a.base
                    self_delta=0. if m==14 else gap_delta
                    n_receivers+=1
                    receivers.append([a.link,a.p,a.g,a.base,self_delta,gap_delta])
                    weights[0]+=a.p;weights[1]+=a.g
                    weights[2]+=(a.p*abs(self_delta)+a.g*abs(gap_delta))/1000.
                cost+=a.p*(a.via+a.base+self_delta)+a.g*(a.via+a.base+gap_delta)
            if m==2:near(cost,v,.0001)
            assert lb-.0001<=cost and (ub is None or cost<=ub+.0001)
            prices.append(cost)
            if receivers:
                n_applied+=1
                if record is not None:
                    record.append(dict(node=i,at=j,reach=reach,old=v/1000.,value=cost/1000.,
                        receivers=receivers,sources=[list(x)for x in sources]))
        pick=choose(prices)
        lo=min(a[3]for a in acts)
        hi=min(a[4]if a[4]!=None else math.inf for a in acts)
        any_open=any(a[6] for a in acts)
        state[i]=(prices[pick],lo,hi,any_open,any_open and all(a[5]or a[6]for a in acts))
        if i>0 and pick!=old:tracked['diff']+=1
        tracked['states']+=1;tracked['actions']+=len(acts)
    return pick,prices,[n_inputs,n_receivers,n_applied,tracked['diff']],weights,tracked

def review(data):
    s=data['s'];log=data['trace']['tree']
    c=Counter()
    decision(s,c)
    assert len(log)==len(s['details'])==s['nodes']
    for m,pre,post,quote,counts,usage,exposure,ns,ncols in s['ss']:
        winner,cost,stats,mass,counter=replay(log,m)
        assert winner==pre and stats==[counts[t]for t in(0,5,6,7)],(winner,pre,stats,counts,m)
        for x,y in zip(cost,quote,strict=True):near(x/1000.,y,1.e-9)
        for x,y in zip(mass,usage[:3],strict=True):near(x,y,1.e-8)
        near(sum(exposure[:3]),1.,1e-7)
        c.update(counter);c['modes']+=1
    c['roots']+=1
    return c
def inspect(series):
    counts=Counter()
    for f in sorted((OUT/'detail'/series).glob('*.gz')):
        try:counts.update(review(read(f)))
        except Exception:print(f.name);raise
    assert counts['roots']
    print(series,counts)
    return counts
if __name__=='__main__':inspect(sys.argv[1])
