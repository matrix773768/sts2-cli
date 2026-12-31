"""Conditional optimal-continuation prices on OP4 live observations.
The old integer DP is only queried after all actions and native outcomes are recorded.
"""
from trial import peak,ram
from duolive import *
def solve(i,a):
    ready()
    rid=7 if i==7 else 19
    start=time.perf_counter()
    inp=W/f'duoreal-{i}-{a}.gz'
    assert read(inp.with_suffix('.check'))['sha']==digest(inp)
    raw=orjson.loads(gzip.open(inp).read())
    old=op.read(op.K/f'gap/{op.cell(rid,a)}.gz')
    seen={p['s']:p for p in old['rows']if p['arm']=='P'}
    t=old['t']
    assert len(seen)==len(raw)
    target=W/f'pairquote-{i}-{a}.gz'
    if target.exists():
        assert digest(target)==read(target.with_suffix('.check'))['sha']
        return
    tag='k'+str(op.width(a,t))
    first=True
    entries=[];counts=collections.Counter()
    with closing(op.DP(tag))as oracle:
        @lru_cache(None)
        def full(g,h,b,e,d,depth):
            nonlocal first
            low,high,_,path,c,st,menu,_=oracle.call(int(first),a,depth,g,b,h,e,d,True)
            first=False
            if len(entries)%40==0:
                ready(False)
                assert peak(oracle.p)<5.5e9 and ram()>4e9
            assert set(menu)==set(op.segments(a,g,h,e,d))
            return low,high,word4(path),{word4(k):z for k,z in menu.items()}
        def upper(x):return math.inf if x=='inf'else F(x)
        def gap(l,u,x,y):
            return str(max(F(0),F(x)-upper(u))),str(upper(y)-F(l))
        for s in raw:
            v=s['master'];p=seen[v];assert p['k']==s['root']
            for y in s['rows']:
                for row,(off,z,st,k,fee,offer,opts)in enumerate(y['log']):
                    g,h,b,e,d=st
                    depth=max(1,t-z)
                    l,u,w,m=full(tuple(g),tuple(h),tuple(b),e,d,depth)
                    assert m[k][0]==fee
                    prices=[gap(l,u,*m[q][1:])for q in [k]+opts]
                    miss=None
                    if offer:
                        miss=gap(l,u,min(F(m[q][1])for q in offer),min(upper(m[q][2])for q in offer))
                    if y['m']=='P':
                        orig=p['log'][row]
                        assert orig['off']==off and orig['start']==st and orig['paid']==fee and word4(orig['act'])==k
                        assert tuple(prices[0])==(orig['lo'],orig['hi']),(prices[0],orig)
                    counts[y['m']]+=1
                    counts['interval']+=int(any(x!=y for x,y in prices)or (miss!=None and miss[0]!=miss[1]))
                    entries.append([v,y['m'],row,z,l,u,w,prices,miss])
        receipt=dict(i=i,a=a,t=t,engine=digest(op.K/f'build/{tag}/dp.exe'),unique=full.cache_info().misses,counts=counts,
            n=len(entries),parent=digest(inp),peak=peak(oracle.p),time=time.perf_counter()-start)
    with gzip.open(target,'xb',compresslevel=3)as f:f.write(orjson.dumps(entries))
    dump(target.with_suffix('.check'),dict(receipt,sha=digest(target)))
    print(i,a,counts,round(receipt['peak']/1e6),round(receipt['time'],2),flush=True)
def run():
    for i,a in grid4:
        if (W/f'pairquote-{i}-{a}.check').exists():continue
        if not (W/f'duoreal-{i}-{a}.check').exists():continue
        ready()
        assert ram()>10e9,ram()
        ret=subprocess.run([sys.executable,'-B',__file__,str(i),str(a)])
        if ret.returncode:print('failed',i,a,ret.returncode,flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:solve(*map(int,sys.argv[1:]))
    else:run()
