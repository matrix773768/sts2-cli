"""Finite public development roots, cheap integrity checks, opponent-independent rollouts."""
from orchard import *
from statistics import fmean,median
def suite(tiny):
    arms={k:handle(k)for k in 'D0 D1 MU P1 P3 P5 P51'.split()}
    if tiny:arms|={k:handle(k)for k in ['D2','P32']}
    for q in [15000,60000,240000]:
        for a in 'CGR':arms[a+str(q//1000)]=replace(handle(a),fuel=q)
    arms['stop']=Setup(0,0,2,0,0,0,18)
    arms['tick']=Setup(fuel=1)
    return arms
def begin():
    rows=oldrows()
    spec=dict(tags=['v1'],grid={a:asdict(c)for a,c in suite(True).items()},keys={i:rows[i]['key']for i in CASES},
              n=128,salt='scout-2',devonly=True,started=time.time())
    save('scout.json',spec)
def run():
    f=get('scout.json');rows=oldrows()
    with service('v1')as h:
        for ix,x in enumerate(CASES):
            r=rows[x];assert r['key']==f['keys'][x]
            for a,c in suite(ix<2).items():
                assert f['grid'][a]==asdict(c)
                path=f'scout/{x}-{a}.gz'
                if (OUT/path).exists():continue
                y=a=='D0'
                v=quote2(h,r,c,flags=(2 if a in ('D1','D2','MU','P3','P51','P32')else 0)+1+32,shift=number(f['salt'],r['key']),n=f['n']if y else 0)
                d=decode(v);save(path,v)
                print(x,a,d['j'],round(d['quote']/1e9,3),d['total']//1000000,d['work'],d['issue'],flush=True)
def track(v):
    u=v['U'];t=[u[0]]
    for j in u[1:]:
        if j[6]!=t[-1][6]or j[0]==0:t.append(j)
    return t
def check(x,a,v):
    q=decode(v)
    if a in ['D1','D2','MU']:
        ref=get(f"base/{x}-"+('W0' if a=='MU'else a)+'.gz')['run']
        assert q['failed']==0 and v['F']==ref['F'],(x,a,q['failed'],[(b,c)for b,c in zip(v['F'],ref['F'])if b!=c][:2])
        key=lambda w:sorted((k[1],*k[3:8])for k in w['O'] if k[0]==0)
        assert key(ref)==key(v),(x,a)
    if a in ('stop','tick'):
        assert q['failed']and v['F']==get(f"scout/{x}-D{q['finished']}.gz")['F'],(x,a,q)
    assert [h[-1]for h in v['F']]==v['U'][-1][10:]
def ys(v):
    m=len(v['F']);q=[[] for _ in range(m)]
    for i,j,y in v['Y']:
        assert j==len(q[i])
        q[i].append(y)
    assert len(set(map(len,q)))==1
    return q
def report():
    rows=[];cands=[]
    for i,x in enumerate(CASES):
        y=ys(get(f'scout/{x}-D0.gz'))
        ix=[j for j,r in enumerate(zip(*y))if min(r)>=0]
        ays=[fmean(q[k]for k in ix)for q in y]
        for a in suite(i<2):
            v=get(f'scout/{x}-{a}.gz');d=decode(v)
            check(x,a,v)
            s=d['j'];t=v['U'][-1][7];m=dist2(v)
            row=dict(rank=x,arm=a,tickets=len(ix),continuation=ays[s],minY=min(ays),short=ays[s]-min(ays),flips=len([1 for b,c in zip(v['U'],v['U'][1:]) if b[6]!=c[6]]),
               runner=t,margin=v['U'][-1][9]/1e9,other2=dist2(v,t)['reach2'],other3=dist2(v,t)['reach3'],
               **d,**m)
            rows.append(row)
            for j,b in enumerate(v['F']):
                cands.append(dict(rank=x,arm=a,candidate=j,word=b[2],len=b[3],fee=b[4],shallow=b[8]/1e9,open=b[9],price=b[10]/1e9,actual=ays[j],regret=ays[j]-min(ays),chosen=int(s==j)))
    table('SCOUT.csv',rows);table('CANDIDATES.csv',cands)
    for a in suite(True):
        g=[r for r in rows if r['arm']==a]
        print(a,len(g),' '.join(f"{fmean(t[k]for t in g)/b:.3f}"for k,b in [('total',1e6),('short',1),('reach2',.01),('reach3',.01)]),[r['j']for r in g])
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
