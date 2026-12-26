"""Signed b2 bindings -> native public frames. No outcomes are passed through."""
from ctx import *
from trial import Probe
from math5 import prior
def groups(part):
    dev,entries,guard=authorized(part)
    pool=read(POOL/'map.gz')
    out=defaultdict(list)
    for r in panel():
        k=r['entry_key']
        if entries[k]['part']==part:
            guard(r)
            out[r['world_key']].append(r)
    assert sum(map(len,out.values()))==initial()['panel_audit_and_splits']['summary'][part][0]
    return pool,guard,out
def sample(part,n):
    # Identity and room only, no encounter, deck, label, cost or support.
    data=[r for r in math1.read(M/'panel-split.csv') if r['part']==part]
    data.sort(key=lambda r:sha(('math1-real/'+r['entry']).encode()))
    used=Counter();chosen=[]
    for j in range(n):
        room=('Weak','Normal')[j%2]
        r=min((r for r in data if r['room']==room),key=lambda r:used[r['world_key']])
        data.remove(r);used[r['world_key']]+=1;chosen.append(r['entry'])
    return chosen
def attach():
    sys.path.insert(0,str(R/'experiments/combat-kernel-1'))
    import common25 as c
    c.K=c.DL=M
    return c
def recover(part,mode,j,n):
    c=attach()
    pool,guard,gs=groups(part)
    chosen=set(sample(part,8))if mode=='mini'else None
    p=Probe('g3');start=time.perf_counter();out=[]
    old=read(J/'split.gz')
    for m in sorted(gs)[j::n]:
        selected=[r for r in gs[m]if not chosen or r['entry_key']in chosen]
        if not selected:continue
        for r in selected:guard(r)
        x=pool[m];src=c.xp.getdata(x)
        assert c.nf.canon(src['seed'])['master']==m
        for r in selected:
            b=c.bound(r,src,x)
            inp=dict(seed=b['seed'],prefix=b['prefix'],init=True)
            guard(r)
            f,=p(**inp)
            assert f['board']['hp']==b['entry'] and f['deck']==b['public']['deck']
            assert f['enc'][:2]==[r['enc'],r['room']]
            if old[m]!='excluded':
                domain=old[m];k=int(r['rank'])
                assert f['board']==read(J/f'coverage/{domain}/{k}.gz')['init']['board']
                prior(inp,k,domain);prior(f,k,domain)
            out.append(dict(r=r,request=inp,f=f,hash=b['hash']))
    peak=[meter()[1],meter(p.p)[1]];p.close()
    file=M/f'{part}-{mode}/{j}.gz'
    sig=put1(file,out)
    t=time.perf_counter()-start
    print(part,mode,j,len(out),round(t,3),file.stat().st_size,peak,flush=True)
    put1(file.with_suffix('.json'),dict(hash=sig,seconds=t,peak=peak,count=len(out),size=file.stat().st_size))
def survey(part,mode,n):
    safe1(4e9)
    secs=groupwork(__file__,[(part,mode,j,n)for j in range(n)])
    base=M/f'{part}-{mode}'
    logs=[read(base/f'{j}.json')for j in range(n)]
    assert sum(v['count']for v in logs)==(8 if mode=='mini'else initial()['panel_audit_and_splits']['summary'][part][0])
    put1(base/'index.json',dict(shards=logs,elapsed=secs,free=safe1()))
    print('recovered',part,secs)
def frames(part):
    dev,ent,guard=authorized(part)
    base=M/f'{part}-all'
    seen=set()
    for j,v in enumerate(read(base/'index.json')['shards']):
        p=base/f'{j}.gz';assert hashfile(p)==v['hash']
        for row in read(p):
            guard(row['r']);key=row['r']['entry_key']
            assert key not in seen;seen.add(key)
            yield row
    assert seen=={k for k,r in ent.items()if r['part']==part}
if __name__=='__main__':
    part,mode,*nums=sys.argv[1:]
    if len(nums)==1:survey(part,mode,int(nums[0]))
    else:recover(part,mode,*map(int,nums))
