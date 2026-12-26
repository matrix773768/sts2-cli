"""P controller uses an immutable public construction per process. No hidden deck order is sent to P."""
from battles import *
def boot2(path,which='g1'):
    src=inspect.getsource(host.boot).replace("read(K/f'build/{label}", "read(J/f'build/{label}").replace('c.boot(path)','c.boot(path,mask=0)')
    env=dict(vars(host),J=J,K=Z2);exec(src,env)
    env['boot'](path,which)
    for k in ('engine','c','bb','live','nv'):setattr(host,k,env[k])
    assert host.bb.config('P',False)==read(DOC/'SEARCH.json')['runtime']['cfg'][0]
def run(name,i,cell):
    root=Z2/'war'/name;cfg=read(root/'start.json')
    if cfg['official']:assert unlock()['battle_plan_sha256']==hashfile(Z2/'battle.json')
    out=Z2/'phys'/name;path=out/f'fixture-{i}-{cell}.json'
    save(path,req(0,i,cell)['control'])
    os.environ['OPT5_CELL']=str(path)
    begin=time.monotonic()
    boot2(Z2/f'hosts/{name}-{i}-{cell}-{time.time_ns()}')
    p=Probe('g3')
    ready=time.monotonic()-begin;logs=[]
    for pt in cfg['plan']:
        if pt['enc']!=i:continue
        safe()
        s=pt['master'];x=req(s,i,cell)
        assert read(path)==x['control']
        start=[time.perf_counter_ns(),host.live.arena.cpu()]
        w,timer=host.play(x['seed'],'P')
        end=[time.perf_counter_ns(),host.live.arena.cpu()]
        assert w['world']==x['seed']and w['por']['cap']==192 and not w['por']['counts'][0]
        assert w['status']in ('BattleVictory','Death')and all(r['stats']['steps']<=192 for r in w['search_log'])
        f,=p(**x)
        assert w['audit_root_public']['board']==f['board'],(s,i,cell)
        row=dict(tape=w['tape'])
        v=verify_physical(p,x,row)
        assert v['settled']==w['settled'][0]['hp']and v['init']==sha(raw(f['board']))
        first,env,wall=w['opt5']
        cpu=end[1]-start[1]-env
        assert cpu>=0
        logs.append(dict(s=s,i=i,cell=cell,arm='P',row=row,original=w,start=start,end=end,cpu=cpu,
                env=env,wall=end[0]-start[0],inner=timer,**v))
        if len(logs)%40==0:print('P',name,i,cell,len(logs),now(),flush=True)
    p.close()
    if logs:
        save(out/f'{i}-{cell}.gz',dict(ready=ready,seconds=time.monotonic()-begin,logs=logs))
        print('P done',name,i,cell,len(logs),sum(v['cpu']for v in logs)/1e9,flush=True)
def allp(name,n):
    cfg=read(Z2/'war'/name/'start.json')
    todo=[(str(i),str(c))for i in ORDER for c in (1,3)]
    t=0;out=Z2/'phys'/name
    for j in range(0,len(todo),n):
        jobs=[('job',name,i,c)for i,c in todo[j:j+n]if not (out/f'{i}-{c}.gz').exists()]
        if jobs:t+=multi('p_arm.py',jobs)
    manifest('phys/'+name,[out/f'{i}-{c}.gz'for i,c in todo]+[out/f'fixture-{i}-{c}.json'for i,c in todo],elapsed=t)
def data_p(name):
    d=verified('phys/'+name);z={}
    for filename in d['files']:
        if filename.endswith('.gz'):
            for row in read(Z2/filename)['logs']:
                k=row['s'],row['cell'];assert k not in z;z[k]=row
    return z
if __name__=='__main__':
    cmd,name,*a=sys.argv[1:]
    if cmd=='job':run(name,*map(int,a))
    else:allp(name,int(a[0]))
