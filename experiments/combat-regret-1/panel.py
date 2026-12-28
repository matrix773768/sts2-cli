"""All public decisions along fixed E58 paths. No condition is discarded on outcome."""
from forge import *
def solve(p,r,x,levels,verify=1,width=1200,unique=None):
    n=x['n'];a=x['a'];limit=levels[-1][0]
    if unique is None:unique=min(limit+128,1250000)
    pack=[*x['s'],n,x['idx'],width,verify,len(levels),unique]
    for v in a:pack+=v[19:21]
    u=old.ask(p,r,'regret',pack+[v for z in levels for v in z])
    assert len(u['RC'])==n*len(levels)and len(u['RS'])==len(levels)
    for i,row in enumerate(u['RS']):
        assert row[:3]==[i,*levels[i]] and row[3]<=row[4] and row[6]<=levels[i][0]
        for j,e in enumerate(u['RC'][i*n:i*n+n]):
            assert e[:2]==[i,j]and e[2]<=e[5]<=e[6] and e[7]<=e[8] and e[6]>=row[3]
            if i:
                e0=u['RC'][(i-1)*n+j]
                assert e[5]>=e0[5]and e[6]<=e0[6]
        if i:assert row[3]>=u['RS'][i-1][3] and row[4]<=u['RS'][i-1][4]
    return u
def test(tag):
    pins();pop=rows('dev')
    with serve(tag)as p:
        data=[]
        for ix,j in [(0,2),(0,0),(1,1),(2,0),(3,-1),(4,-1),(5,-1),(23,-1)]:
            x,rs=read('dev',ix);u=rs[j];s=solve(p,pop[ix],u,[(0,0),(1000,0),(10000,1)])
            print(ix,j,s['RS'][-1],s['RC'][-u['n']+u['idx']])
            assert s['RS'][0][3:5]==[0,INF]
            data.append(s)
    save(f'qa/{tag}-test.gz',data)
def batch(tag,g,run,n,workers,ladder,width='1200',verify='1'):
    pins();n,workers,width,verify=map(int,[n,workers,width,verify])
    pop=rows(g);at=elapsed()
    levels=[tuple(map(int,x.split('-')))for x in ladder.split(',')]
    plan=dict(tag=tag,g=g,run=run,n=n,workers=workers,ladder=levels,width=width,verify=verify,engine=digest(OUT/f'build/{tag}/serve.exe'))
    save(f'{run}/plan.json',plan)
    def work(w,items):
        with serve(tag)as p:
            for ix in items:
                f=OUT/f'{run}/{ix}.gz'
                if f.exists():continue
                x,rs=read(g,ix);r=pop[x['i']]
                assert r['entry']==x['entry']
                rec=[]
                for q in rs:
                    try:z=solve(p,r,q,levels,verify,width)
                    except Exception:
                        print('failed',g,ix,q['id'],flush=True);raise
                    rec.append(z)
                save(f,dict(ix=ix,record=digest(OUT/f'inputs/{g}/{ix}.gz'),results=rec))
                if ix%16==0:print(ix,len(rs),round(elapsed()-at,2),watch())
    schedule(range(n),workers,work)
    print(run,n,elapsed()-at)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
