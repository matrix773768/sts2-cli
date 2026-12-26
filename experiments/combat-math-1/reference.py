"""Same-entry P cost and terminal reference with FULL proof (outside strategy billing)."""
from real1 import *
def worker(tag,part,scope,j,n):
    from panel1 import groups
    where=M/tag/f'{part}-{scope}-P'
    assert not os.environ.get('OPTIMAL_4')
    if scope=='main':assert pinned(frozen())
    c=attach()
    import bench25 as bb
    bb.K=M
    todo=cases(tag,part,scope)[j::n]
    pool,guard,gs=groups(part)
    lookup={r['entry_key']:r for w,v in gs.items()for r in v}
    path=M/f'hosts/P-{time.time_ns()}-{j}'
    c.prep(path,read(J/'build/g1/meta.json')['binary'],dict(adapter='real P'))
    c.boot(path,mask=0)
    cfg=bb.config('P',False)
    assert cfg==read(DOC/'SEARCH.json')['runtime']['cfg'][0]
    live=c.lab.live;engine=live.nv.LAB
    orig=engine.run
    times=[]
    def charged(*args,**kw):
        start=[time.perf_counter_ns(),live.arena.cpu()]
        v=orig(*args,**kw)
        times.append([start,[time.perf_counter_ns(),live.arena.cpu()]])
        return v
    engine.run=charged
    p=Probe('g3');out=[]
    for row in todo:
        if not(row['new']['admit']or row['old']['admit']):continue
        safe1()
        r=lookup[row['entry']];guard(r)
        x=pool[row['world_key']]
        u=c.bound(r,c.xp.getdata(x),x)
        guard(r);times.clear()
        z=c.battle(u,dict(cfg,nframes=True))
        assert z['verified'] and z['verification']=='FULL'
        w=z['world']
        assert not w['por']['counts'][0]and w['por']['cap']==192
        [start,end],=times
        first,env,wall=w['opt5'];cpu=end[1]-start[1]-env
        assert cpu>=0 and w['status']in ('BattleVictory','Death')
        guard(r)
        seq=p(seed=u['seed'],init=True,prefix=u['prefix'],actions=w['tape'])
        assert seq[0]['board']==w['audit_root_public']['board']and seq[-1]['settled']==w['settled'][0]['hp']
        loss=sum(max(0,a-b)for v in seq[1:]for a,b in v['paid'])
        out.append(dict(entry=row['entry'],world_key=row['world_key'],init=sha(raw(seq[0])),board=sha(raw(seq[0]['board'])),
             rank=row['rank'],start=start,end=end,cpu=cpu,env=env,first=first,wall=end[0]-start[0],
             loss=loss,dead=int(seq[-1]['settled']==0),trace=sha(raw(seq)),full=z))
        if len(out)%10==0:print('P',j,len(out),now(),flush=True)
    p.close()
    put1(where/f'{j}.gz',out)
    print('P',j,len(out),sum(v['cpu']for v in out)/1e9,flush=True)
def execute(tag,part,scope,n):
    seconds=groupwork(__file__,[(tag,part,scope,j,n)for j in range(n)])
    base=M/tag/f'{part}-{scope}-P'
    put1(base/'done.json',dict(seconds=seconds,at=now(),shards=[hashfile(base/f'{j}.gz')for j in range(n)]))
    print('P complete',seconds,flush=True)
if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==4:execute(*args[:3],int(args[3]))
    else:worker(*args[:3],*map(int,args[3:]))
