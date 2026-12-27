"""Optional tactical switch, policy witnesses carried through observations."""
from inter8 import point8
from roll8 import *
LADDER=[[12,0,700,88],[14,1,1800,112],[16,2,9000,420]]
def commitment(pi):
    table=defaultdict(list)
    for h,t,a,lo,hi,hand,bag,r,sparse in pi:
        x=[0]*KEYS
        for j,c in sparse:x[j]=c
        table[(int(hand),int(bag),int(r),*x)].append((hi,h,t,a))
    return table
def summarize(d):
    return {k:sum(u[k]for u in d)for k in ['nodes','edges','hits','rows','omitted','cuts','terminals']}
def hybrid(g,s,u,arm,index):
    if arm not in ('I','L'):return quote(g,s,u,arm,index)
    at=NS();log=[];reason='continue'
    if not hasattr(g,'signed'):
        reason='limit'
        threshold=2_000_000_000 if arm=='L'else 10000
        hp=sum(s[k+3]for k in (0,1,2,57,233))
        if s[124]:reason='life'
        elif hp>48:reason='distance'
        else:
            lower=0
            for cfg in LADDER:
                v,pi=point8(u,g,s,cfg,True);log.append(v)
                lower=max(lower,v['lower'])
                if v['upper']is None:continue
                assert lower<=v['upper']
                if v['upper']-lower<=threshold:
                    g.signed=commitment(pi)
                    g.remaining=cfg[0]+1
                    g.certificate=index
                    reason='start'
                    break
    if hasattr(g,'signed'):
        # On a retained witness, a literal successor with smaller step limit
        # must exist for this observation. Replacing it by the minimum priced
        # witness among all strictly shorter options preserves the bound.
        items=[w for w in g.signed.get(s,())if w[1]<g.remaining]
        assert items,('lost',g.certificate,index,g.remaining)
        hi,steps,turns,a=min(items)
        if reason=='start':assert hi==log[-1]['upper']
        g.remaining=steps
        return dict(path=[a],cert=g.certificate,remain=steps,turnsleft=turns,
            upper=hi,mode=reason,log=log,ns=NS()-at,**summarize(log)),[]
    q,m=quote(g,s,u,'T',index)
    q.update(mode=reason,log=log,ns=NS()-at)
    for k,v in summarize(log).items():q[k]=q.get(k,0)+v
    return q,m
if __name__=='__main__':run(*sys.argv[1:],choose=hybrid)
