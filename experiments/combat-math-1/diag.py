"""Instrumented compact specialization versus unfiltered physical-subset oracle."""
from ctx import *
from pair import Candidate
from trial import Probe,opening
from rules4 import segments
from roots1 import IndependentTransition
from functools import lru_cache
@lru_cache(None)
def lower(a,g,h,b,e,d):
    return min(value(a,(g,h,b,e,d),seq)for seq in set(segments(a,g,h,e)))
def value(a,state0,seq):
    cost,tails,n,_=boundary(a,*state0,seq)
    return F(cost)+sum(F(w,n)*lower(a,y,k,r,e,d)for end,y,r,k,e,d,w in tails if not end)
def audit(p,dp,a,st,first):
    g,h,b,e,d=st
    calls,n,menu,den,bag,ns,sizes=json.loads(p.ask(' '.join(map(str,[a,*g,*h,*b,e,d,int(first)])).encode()))
    refs,base=draws(a,g[-1],b)
    assert den==base==sum(t[2]for t in bag)and sorted(refs)==sorted((tuple(x),tuple(y),z)for x,y,z in bag)
    expected=set(segments(a,g,h,e))
    found=set()
    for code,v,c,need,flip,en,block in menu:
        seq=word(code);assert seq not in found
        found.add(seq)
        assert [sum(k[0]==z for k in seq)for z in LET]==need
        pay,tails,q,length=boundary(a,*st,seq)
        assert length==len(seq)and c==pay
        if not tails:assert not any(v)and not flip
        elif flip:
            assert all((mark,y,t,u)==(0,tuple(v),en,block)for mark,y,_,_,t,u,_ in tails)
            assert q==sum(x[-1] for x in tails)
        else:
            assert seq[-1]=='E'and (en,block)==(0,0)
            ys=[r[1]for r in tails]
            opts=([tuple(v[:5]+[j]+v[6:])for j in range(3)if j!=v[5]]if v[0]==4 and (not v[6]or v[5]==2)else [tuple(v)])
            assert opts==ys and len(opts)==q
    assert found==expected
    if first:
        opts=dp.call(2,a,1,g,b,h,e,d,True)[-2]
        assert opts.keys()==found
        for seq,(_,lo,_)in opts.items():assert F(lo)==value(a,st,seq)
    return dict(ops=calls,template=n,legal=len(found),hands=len(bag),ns=ns,sizes=sizes)
def run():
    q=Candidate('check');dp=IndependentTransition();lab=Probe()
    m=Candidate('q1');reports=[];invariance=0;zero=0;counts=Counter()
    for index in range(4):
        shard=read(M/f'serial/{index:04}.gz')
        for pair in shard['logs']:
            x=pair[0];a=x['a'];i=x['i'];seed1=x['n']
            f=lab.start(seed1)
            st=opening(i,a,f)
            ref=m.quote(st,a,2,2,100000,True)
            for change in ('order','rng'):
                f0,=lab(seed=seed1,init=True,change=change)
                assert f==f0
                v=m.quote(opening(i,a,f0),a,2,2,100000,True)
                assert {k:v[k]for k in v if k!='ns'}=={k:ref[k]for k in ref if k!='ns'}
                invariance+=1
            m.clear()
            for idx,z in enumerate(x['record']['parts']):
                g,h,b,e,d=z['root'];zero+=not e
                r=audit(q,dp,a,(tuple(g),tuple(h),tuple(b),e,d),idx==0)
                reports.append(dict(i=i,a=a,j=idx,**r))
            counts.update(x['c'])
    assert len({(x['i'],x['a'])for x in reports})==28
    for x in (lab,q,m,dp):x.close()
    put1('qa/compact.json',dict(reports=reports,counts=counts,invariance=invariance,zero=zero))
    print(len(reports),invariance,zero,counts,sum(x['legal']for x in reports),reports[0],flush=True)
if __name__=='__main__':run()
