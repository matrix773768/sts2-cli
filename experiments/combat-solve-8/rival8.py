
"""Attempt explicit policy witnesses disproving a near-optimality claim."""
from inter8 import *
from policyread8 import unpack,terminal
FIELDS='unit lo hi visited cuts positive checked outcomes low_ns check_ns work rows cycles cutoff high_ns count'.split()
def duel(u,v,cfg):
    g,s=subject(v)
    at=NS();ints=iter(map(int,u.call(g,'tight',s,*cfg)))
    a={k:next(ints)for k in FIELDS}
    pi=[]
    for _ in range(a['count']):
        act,lo,hi,h,b,r,n=(next(ints)for _ in range(7))
        sparse=[[next(ints),next(ints)]for _ in range(n)]
        pi.append([str(h),str(b),str(r),sparse,act,lo,hi])
    assert next(ints,None)is None and bool(pi)==(a['hi']!=INF)
    return dict(a,elapsed=NS()-at,cfg=cfg,pi=pi)
def run(tag,source,name,turns='11',budget='230000',goal='64',margin='200'):
    preflight()
    candidates=read(Z/f'proof/{source}.gz')['rows']
    stops=read(Z/'stops/stops21.gz')['stops']
    cfg=[int(turns),int(budget),4096,int(goal)*10**9,int(margin)]
    rows=[]
    with worker8(tag)as u:
        for x in candidates:
            if x['conclusion']!='undecided':continue
            i=x['i'];v=stops[i];assert v['rank']==x['rank']
            y=duel(u,v,cfg);price=F(x['price'])
            assert y['lo']<=price*10**9
            y.update(i=i,rank=x['rank'],stop=v['id'],old=x['lower'],price=x['price'])
            print(i,v['rank'],float(price),y['lo']/1e9,y['hi']/1e9,y['visited'],y['work'],y['count'],y['cycles'],
                  round(y['elapsed']*1e-9,3),timestamp(),flush=True)
            rows.append(y)
    save(f'proof/{name}.gz',dict(tag=tag,ref=source,rows=rows))
if __name__=='__main__':run(*sys.argv[1:])
