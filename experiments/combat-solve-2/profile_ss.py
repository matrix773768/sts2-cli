"""Second timing surface: replay only the same frozen public decision queries.
Three independently billed blocked passes per arm. No native process."""
from freeze_ss import *
def profile():
    rows=locked()
    controls=read(Zss/'plan.json')
    games=[]
    for r in rows:
        z=read(Zss/f"run/{r['rank']}.gz")['D']
        j=0;points=[]
        for q in z['quotes']:
            points.append((tuple(map(int,z['states'][j]['state'])),q));j+=len(q['path'])
        assert j==len(z['states'])
        games.append((SimpleNamespace(code=z['code']),points))
    u=Dual('final');obs=[]
    try:
        for series in range(4):
            for subset in [True,False]:
                group=[(g,v)for g,v in games if any(q['fast']for _,q in v)==subset]
                for mode in ([0,1]if series%2==0 else [1,0]):
                    start=clock2(u)
                    for rep in range(3):
                        for g,points in group:
                            for s,q in points:
                                x,m=u.plan(g,s,mode)
                                assert x['path']==q['path']and x['value']==q['value']and x['edges']==q['edges']
                    a=cost2(start,clock2(u));z=dict(series=series,reps=3,mode=mode,hot=subset,n=len(group),**a)
                    obs.append(z);print(series,subset,mode,len(group),a['cpu'],a['wall'])
        putss('profile.gz',obs)
    finally:u.close()
if __name__=='__main__':profile()
