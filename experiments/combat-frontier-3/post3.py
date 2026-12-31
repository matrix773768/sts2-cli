"""Post-score attribution at public points only. No revised arm, tuning or outcome scoring."""
from witness3 import *
from examples3 import act
def inspect_root(h,j):
    first,shared=[get(W/f'trial/0-{j}-{m}.gz')for m in 'FU']
    y,z=first['result'],shared['result']
    idx=next(i for i,(a,b)in enumerate(zip(y['tape'],z['tape']))if a!=b)
    a,b=y['tape'][idx],z['tape'][idx]
    result=[]
    for m,cfg in [('F',F),('U',U),('I',dict(F,common=True)),('V',dict(F,erase=True))]:
        p=W/f'after/{j}-{m}.gz'
        if not p.exists():
            q=dict(**port.req(first['r']),options=dict(cfg,proof=True),save=True,force=y['tape'][:idx],at=idx,ticket=865700+j,stop=idx+1,detail_at=idx)
            receipt=measure(h,q)['log'][idx]
            record(p,receipt)
        x=get(p);backup(x)
        assert x['state']==y['log'][idx]['state']==z['log'][idx]['state']
        if m in ('F','U'):assert x['rank']==(y if m=='F'else z)['log'][idx]['rank']
        costs={k:v for k,_,v,_ in x['rank']}
        result.append(dict(j=j,at=idx,m=m,first=act(y['log'][idx]),common=act(z['log'][idx]),pick=act(x),a=a,b=b,Qa=costs[a],Qb=costs[b],gap=costs[a]-costs[b]))
    return result
if __name__=='__main__':
    with fac.closing(Planner('witness',W/f'after/{time.time_ns()}.log'))as h:
        r=inspect_root(h,38)+inspect_root(h,7)
    table('SETUP',r)
