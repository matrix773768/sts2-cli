"""Lock each public root before any of its continuations is tested."""
from games3 import *
from fit3 import summary
def freeze_root(svc,r,limit,wide=False,detail=False):
    h,u,p,c=svc
    f,g=h.start(r);s=g.init
    a=Planner(svc,g,r['room'],limit,detail)
    b=a.run(f,s)
    book0=a.menus[0]
    out=dict(entry=r['entry'],public=stamp(f),B=b,book=book0)
    if detail:out.update(log=a.log,boards=a.cards,tree=a.tree)
    paths={}
    for arm,model,k in [('E',0,58),('M',5,50),('m',6,50)]:
        v=vine(p,g,s,arm);out[arm]=v
        paths[arm]=v['path']
        # Search may append proposals. Compare the entire original ordered slate.
        prior=[unpackword(z[2],z[3])for z in v['F']]
        assert prior[:len(book0)]==[z['path']for z in book0]
        if arm=='m':continue
        q=req(p,g,s,'compare5',[*cfg(model,k,128),0,0,5 if arm=='E'else 6])
        assert q['T'][0][4]==v['ix'] and q['T'][0][5]==len(prior)
        assert [z[4:6] for z in q['Q']]==[[z[8],z[-1]] for z in v['F']]
        out['alloc'+arm]=q['Q']
    mixed=Planner(svc,g,r['room'],limit,False,True).run(f,s)
    out['A']=mixed
    if mixed['complete']:
        assert b['complete']and mixed['score']==b['score']
    def take(v,j=0):
        if v['complete']:return v['menu'][v['ix'][j]]['commit']
        return paths['M']
    paths.update(B=take(b),U=take(b,1),u=take(b,2),A=take(mixed),N=paths['M'])
    if wide:
        if b['complete']:w=b
        else:
            w=Planner(svc,g,r['room'],1400,False).run(f,s)
        out['H']=w
        paths.update(H=take(w),V=take(w,1))
    out['paths']=paths
    return out
def checkpilot(name):
    grid=summary('fit2')
    assert grid['choice']==96 and .90<=grid['stats']['96']['ratio']<=1.10
    pilot=get('tune.gz')['rows']
    with batch()as svc:
        for i,r in enumerate(pilot):
            w=freeze_root(svc,r,96,True,True)
            freeze=get(f'fit2/{i}.gz')['results']
            for s,k in [('E','0'),('B','96')]:
                assert w['paths'][s]==freeze[k]['decisions'][0]['path']
            save(f'{name}/{i}.gz',w)
            print(i,w['B']['complete'],w['H']['complete'],len(set(map(tuple,w['paths'].values()))))
if __name__=='__main__':checkpilot(sys.argv[1])
