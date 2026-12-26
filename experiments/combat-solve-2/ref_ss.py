"""P is an isolated control, no strategy data flows back to the search."""
from drive_ss import *
def run():
    rows=read(Zss/'pilot.json');data=actual(rows)
    from panel1 import attach
    c=attach();c.K=c.DL=Zss
    import bench25 as bb
    bb.K=Zss
    path=Zss/f'hosts/P-{time.time_ns()}'
    c.prep(path,read(J/'build/g1/meta.json')['binary'],dict(adapter='SOLVE2 P'))
    c.boot(path,mask=0)
    cfg=bb.config('P',False)
    assert cfg==read(wide1.DOC/'SEARCH.json')['runtime']['cfg'][0]
    live=c.lab.live;engine=live.nv.LAB;original=engine.run
    times=[]
    def measured(*a,**kw):
        start=[time.perf_counter_ns(),live.arena.cpu()]
        result=original(*a,**kw)
        times.append([start,[time.perf_counter_ns(),live.arena.cpu()]])
        return result
    engine.run=measured;pool=read(ctx.POOL/'map.gz')
    lab=Host();u=Solver('w','wl')
    try:
        for row in rows:
            output=f"controls/{row['rank']}.gz"
            if (Zss/output).exists():continue
            x=data[row['entry']];lab.load(x,row);r=x['r']
            gate();allow(r,'build')
            ref=pool[r['world_key']]
            allow(r,'build');b=c.bound(r,c.xp.getdata(ref),ref)
            inp=x['request'];assert (b['seed'],b['prefix'])==(inp['seed'],inp['prefix'])
            allow(r,'build');times.clear()
            z=c.battle(b,dict(cfg,nframes=True))
            assert z['verified']and z['verification']=='FULL'
            w=z['world']
            assert not w['por']['counts'][0] and w['por']['cap']==192
            [start,end],=times;first,env,wall=w['opt5']
            cpu=end[1]-start[1]-env
            assert cpu>=0 and w['status'] in ('BattleVictory','Death')
            assert w['audit_root_public']['board']==x['f']['board']
            p=verify_physical(lab,inp,dict(tape=w['tape']))
            assert p['settled']==w['settled'][0]['hp']
            p.update(tape=w['tape'],record=z,cpu=cpu,before=start,after=end,env=env)
            other=play2(lab,u,inp,'w',None)
            assert 'error'not in other,other.get('error')
            assert p['init']==other['init']
            print(row['rank'],p['loss'],other['loss'])
            putss(output,dict(P=p,W=other))
    finally:u.close();lab.close();engine.close()
if __name__=='__main__':run()
