"""Potion availability pilots, targeted by opening inventory only."""
from proposals8 import *
def intake(n):
    order=cohort('dev',192)
    sel=[]
    for k in ['1Normal','1Elite','1Boss','2Normal','2Elite','2Boss']:
        groups=list(enumerate(order[k]))
        groups.sort(key=lambda row:sha(raw(['belt-dev-v1',k,row[0]])))
        picked=0
        for j,(i,u)in groups:
            e=sample('dev',i,u)[1]['entry']
            if not e['potions']:continue
            sel.append([k,j,i,u]);picked+=1
            if picked==n:break
    return sorted(sel,key=lambda r:sha(raw(['order-belt',r])))
def studybelt(label,tag,n):
    arms={'U':COMMON,'E':PAIR,'B':PAIR|dict(belt=1),'D':PAIR|dict(belt=2),'C':COMMON|dict(belt=2),
        'A':COMMON|dict(belt=2,event=1,turns=2,extend=5,short=4),'P':None}
    test(label,tag,n,arms,subset=intake(n))
def inspect(tag):
    # Never use a future from the physical replay. Retaining this counterexample is mandatory.
    plan=get('reprices/devwin/plan.json')
    root=plan['rows'][18]
    req,e=sample('dev',*root['req']);req['prefix']+=root['front']
    assert root['enc']==e['enc']=='WATERFALL_GIANT_BOSS'
    with closing(Host(tag))as host:
        for idx in (0,1,2):
            for n in (10,100):
                for label,cfg in [('E',PAIR),('U',COMMON)]:
                    p=f'held_price/{tag}/{label}b{idx}n{n}.gz'
                    if not (OUT/p).exists():
                        v=host.ask(**req,cfg=cfg|dict(samples=n,belt=idx,audit=True),once=True)
                        assert v['entry']['key']==root['key']and v['s']['menus']==root['menus']
                        save(p,orjson.dumps(v))
                    q=get(p)['s']
                    a,b=[q['q'][root[k]][3]for k in ('i','j')]
                    info('controlled-offer',idx,n,label,q['winner'],round(b-a,4),q['belt'][0])
                    if idx==0 and n==10:assert q['winner']==root['i'if label=='U'else'j']
if __name__=='__main__':
    if sys.argv[1]=='probe':inspect(sys.argv[2])
    elif sys.argv[1]=='test':studybelt(sys.argv[2],sys.argv[3],int(sys.argv[4]))
    else:raise ValueError('stage')
