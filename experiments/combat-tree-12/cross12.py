"""Cold numerical check. Recompute the shortlist, paired risks and commitment."""
import math
from collections import Counter,defaultdict
def check(costs,chosen,risk,grid,counts):
    counts['menus']+=1
    counts['candidates']+=len(costs)
    initial=min(range(len(costs)),key=costs.__getitem__)
    if not risk:
        assert not grid and abs(costs[chosen]-costs[initial])<2e-8
        return
    before,after,steps,*_=risk[0]
    assert abs(costs[before]-costs[initial])<2e-8 and after==chosen
    assert all(math.isfinite(x) and x>=0 for x in costs)
    groups=defaultdict(list)
    for stage,k,*row in grid:
        assert stage in (0,1,2) and k==len(groups[stage])
        groups[stage].append(row)
    counts['trials']+=1;counts['steps']+=steps
    counts['columns']+=len(grid)
    counts['switch']+=after!=before
    def scores(stage,ids,n):
        rows=groups[stage]
        assert len(rows)<=n
        for r in rows:
            assert r[::2]==ids and len(r)==2*len(ids)
            assert all(type(h)==int and 0<=h<=255 for h in r[1::2])
        if len(rows)<n:
            counts['cut']+=1
            assert before==after and all(k<=stage for k in groups)
            return None
        def utility(h):return h+48*int(h>0)
        def margin(i):
            d=[utility(r[1+i*2])-utility(r[1])for r in rows]
            mu=sum(d)/n
            se=math.sqrt(max(0,sum(v*v for v in d)/n-mu**2)/(n-1))
            return mu-.13*min(12,max(0,costs[ids[i]]-costs[before]))-.18*se-.28
        return [margin(j) for j in range(len(ids))]
    ids=list(range(len(costs)));ids[0],ids[before]=ids[before],ids[0]
    a=scores(0,ids,24)
    if a is None:return
    places=sorted([i for i in range(1,len(ids)) if a[i]>0],key=lambda i:-a[i])[:3]
    if not places:
        assert after==before and max(groups)==0
        return
    k=[before]+[ids[i] for i in places]
    b=scores(1,k,48)
    if b is None:return
    lead=max((b[i],i) for i in range(1,len(k)))[1]
    if b[lead]<=0:
        assert after==before and max(groups)==1
        return
    c=scores(2,[before,k[lead]],64)
    if c is None:return
    assert after==(k[lead] if c[1]>0 else before)
def packed(q,c):
    r=q['report'];cost=[x[-1]*1e-9 for x in r['F']]
    check(cost,q['j'],r.get('U12'),r.get('R12',[]),c)
    c['commits']+=q['exact']
    c['recursive']+=int(q['extra_far']>0)
def wide(z,c):
    path=[]
    for r in z['rows']:
        a=r['s']
        if a:
            assert not path
            choices=a['menu'];j=a['j']
            path=choices[j][0][:]
            check([int(row[2]*1e6+.5)*1e-9 for row in choices],j,a['risk'],a['columns'],c)
            assert 0<=a['deferred']<=a['approx']+1e-6
            assert a['atoms']>=a['exact']+a['approx']
            c.update({k:a[k]for k in ('exact','approx','atoms','commits','deferred')})
            c['recursive']+=int(a['depth']>0)
            c['transitions']+=a['work']['m']+a['work']['g']
            c['borrowed']+=a['work']['g']
            c['checked']+=a['work']['checks']
            if a['laws']:
                assert len(a['laws'])==a['exact']+a['approx']
                for _,trace,rem,weights in a['laws']:
                    mass=0.
                    for l,h,point,low,p,events in trace:
                        assert l<=point<=h and low-1e-9<=point<=low+p+1e-9
                        prob=math.prod((b-a)/n for a,b,n in events)
                        assert abs(prob-p)<1e-10
                        mass+=min(h,low+p)-max(l,low)
                    assert abs(mass+rem-1)<1e-8 and abs(sum(weights)-1)<1e-8
        assert r['a']==path.pop(0) and len(path)==r['queue']
        if r['reveal']:assert not path
    assert not path
def test():
    from env12 import OUT,read
    stats=Counter()
    import sys
    for p in (OUT/'dev'/sys.argv[1]).glob('*.gz'):
        try:
            z=read(p)['result']
            if 'math'in z:
                for q in z['math']['quotes']:packed(q,stats)
            else:wide(z,stats)
        except Exception:print(p.name);raise
    print(stats)
if __name__=='__main__':test()
