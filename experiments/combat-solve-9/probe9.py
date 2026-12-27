"""Independent end8 price of a named two-part intervention. No solve-nine executable."""
from common9 import *
from policyread8 import terminal,subject
from fractions import Fraction as F
from collections import Counter
def replay_example(j=9):
    v=eligible()[j]
    g,s=subject(v)
    n=g.code[1]
    def hand(y):return [(y[0]>>(i*8))&255 for i in range(n)]
    A=(1,5,5,0);B=(1,1,5,0)
    calls=Counter()
    with worker8('end8')as u:
        def base(t):
            word,m=map(int,u.call(g,'greedy',t,180,2))
            return tuple(word.to_bytes(m,'little'))
        @lru_cache(None)
        def branch(t,path):
            fee=0
            for i,a in enumerate(path):
                if a not in u.menu(g,t):return None
                c,draw,turn,d,rows=u.step(g,t,a)
                calls['steps']+=1
                assert sum(w for w,_ in rows)==d>0
                fee+=c
                if i+1<len(path):
                    if turn or draw or len(rows)!=1 or terminal(rows[0][1]):return None
                    t=rows[0][1]
                    if t[27]or t[138]or t[243]or t[79]==2:break
            return fee,d,rows
        @lru_cache(None)
        def tail(t):
            if terminal(t):return F(0)
            calls['states']+=1
            return q(t,base(t))
        def q(t,path):
            c,d,rows=branch(t,path)
            return c+sum((w*tail(z)for w,z in rows),F())/d
        paths=[]
        for start in (base(s),A):
            fee,den,rows=branch(s,start)
            profile=[]
            for w,y in rows:
                assert not terminal(y)
                a=base(y);alt=branch(y,B)
                profile.append(dict(weight=w,hand=hand(y),enemy=list(y[3:6]),phase=y[15],
                    main=list(a),base=str(tail(y)),alt=None if alt is None else str(q(y,B))))
            paths.append(dict(start=list(start),fee=fee,den=den,rows=profile))
        def price(h,rule):
            def value(z):
                change=rule(z['hand']) and z['alt'] is not None
                return F(z['alt'] if change else z['base'])
            return h['fee']+sum((r['weight']*value(r)for r in h['rows']),F())/h['den']
        assert len(paths)==2
        ref=[price(h,lambda hand:False)for h in paths]
        samples=[]
        # A counterfactual may depend on observed presence/absence, never the draw order.
        for k in [-1,*range(n)]:
            after=[price(h,lambda hand:k<0 or hand[k]==0)for h in paths]
            samples.append(dict(absent=k,values=list(map(str,after)),strict=ref[1]>ref[0]and after[0]>ref[0]>after[1]))
        out=dict(j=j,rank=v['rank'],enemy=v['enemy'],open=hand(s),base=list(map(str,ref)),
            phases=paths,samples=samples,calls=dict(calls))
        store('independent.json',out)
        print('independent',v['enemy'],hand(s),out['base'],samples,calls)
        for h in paths:print(h['start'],[(z['weight'],z['hand'],z['main'],z['alt']is not None)for z in h['rows']][:12])
if __name__=='__main__':replay_example()
