"""Retain all public phase triggers. Test early liability versus paying actual continuation work."""
from options8 import *
from giant8 import roots
def bodies(tag,label_name):
    order=cohort('dev',192)
    t=roots()
    group=[['1Boss',order['1Boss'].index([i,j]),i,j]for i,j in t]
    q=PAIR|dict(belt=1)
    arms={'U':COMMON|dict(belt=1),'E':q,
        'H':q|dict(threat=1),'X':q|dict(bridge=4),
        'L':q|dict(bridge=4,threat=1),
        'T':COMMON|dict(threat=1,belt=1),
        'R':q|dict(threat=1,event=4),
        'P':None}
    test(label_name,tag,len(group),arms,subset=group)
def ablation(label,tag,n,belt,threat):
    # All eight cells, explicit weak encounters. Only the DEV population.
    off=dict(COMMON,belt=belt,threat=threat)
    e=off|dict(turns=2,extend=4,event=3)
    ann=off|dict(turns=2,extend=4,event=5)
    arms={'U':off,'E':e,'R':e|dict(event=4),'J':ann,'S':ann|dict(event=7),
          'D':off|dict(turns=4,samples=8),'Q':e|dict(threat=2),'P':None}
    order=cohort('dev',192)
    records=[]
    for c in CELLS:
        # No donor appears twice within a room. Reuse across pilots is intentional.
        seen=set();items=list(enumerate(order[c]))
        items.sort(key=lambda u:sha(raw(['tier-dev',c,u[0]])))
        for j,(w,b)in items:
            if w in seen:continue
            seen.add(w);records.append([c,j,w,b])
            if len(seen)==n:break
    test(label,tag,n,arms,subset=sorted(records,key=lambda u:sha(raw(['schedule-tier',u]))))
if __name__=='__main__':
    if sys.argv[1]=='boss':bodies(*sys.argv[2:])
    elif sys.argv[1]=='all':ablation(sys.argv[2],sys.argv[3],*map(int,sys.argv[4:]))
    else:raise ValueError('stage')
