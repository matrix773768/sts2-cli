"""One controller per worker, one native service and one separate planner per arm.
All publications are complete master shards. No outcome-dependent replacements."""
from ctx import *
from trial import Probe, Roll, fight, recipe, plain
import live5
class Candidate(Roll):
    def __init__(self,tag):
        p=M/'build'/tag/'roll.exe'
        assert hashfile(p)==read(p.parent/'meta.json')['binary']
        self.p=subprocess.Popen([p],stdin=-1,stdout=-1)
def install_fallback():
    # Launch the frozen physical policy only if the first G6 quote fails.
    # Host and planner remain metered; child CPU is added separately.
    original=host.play
    def fallback(n,key):
        global recovery
        assert key=='P'
        import inspect
        if not hasattr(host,'engine'):
            body=inspect.getsource(host.boot).replace("read(K/f'build/{label}", "read(J/f'build/{label}").replace('c.boot(path)','c.boot(path,mask=0)')
            env=dict(vars(host),J=J,K=M);exec(body,env)
            env['boot'](M/f'hosts/fallback-{time.time_ns()}','g1')
            for k in ('engine','c','bb','live','nv'):setattr(host,k,env[k])
        before=host.live.arena.cpu()-meter()[0]
        w,b=original(n,key)
        recovery=max(0,host.live.arena.cpu()-meter()[0]-before)
        return w,b
    host.play=fallback
def clock(lab,pl):
    return [time.perf_counter_ns(),meter()[0],meter(pl.p)[0],meter(lab.p)[0]]
def arm(lab,pl,s,i,a,k):
    global recovery
    recovery=0
    cfg=recipe('G6',i,a)
    n=seed(s,i,a)
    u=clock(lab,pl)
    frames,tape,rec=fight(lab,pl,n,i,a,cfg)
    v=clock(lab,pl)
    f=[plain(x) for x in frames]
    paid=[x['paid'] for x in f[1:]]
    cnt=Counter();root,loss,h=replay(n,f,cnt)
    return dict(arm=k,n=n,i=i,a=a,before=u,after=v,extra=recovery,wall=v[0]-u[0],
        peak=[meter()[1],meter(pl.p)[1],meter(lab.p)[1]],first=rec['first'],
        cpu=v[1]-u[1]+v[2]-u[2]+recovery,env=v[3]-u[3],tape=tape,paid=paid,
        root=rid(root),init=sha(raw(f[0])),digest=sha(raw(f)),history=sha(raw(h)),
        frames=[sha(raw(x))for x in f],c=cnt,loss=loss,record=rec)
def open_services(tag):
    install_fallback()
    return Probe(),{'G':Roll('v02'),'M':Candidate(tag)}
def cold(r):
    if isinstance(r,dict):return {k:cold(v)for k,v in r.items()if k not in ('ns','elapsed','first','bill')}
    if isinstance(r,(tuple,list)):return list(map(cold,r))
    return r
def worker(name,j,n):
    path=M/name;cfg=read(path/'start.json')
    plan=read(M/cfg['plan'])
    if cfg['official']:
        lock=frozen()
        assert cfg['freeze']==hashfile(M/'freeze.json') and pinned(lock)
        assert hashfile(M/cfg['plan'])==lock['controlled_plan']['hash']
        assert hashfile(M/f"build/{cfg['tag']}/roll.exe")==lock['code_and_cfg']['m']
    t=time.monotonic();lab,services=open_services(cfg['tag'])
    warm=pool1('pilot')[400+j]
    for k,pl in services.items():arm(lab,pl,warm,0,0,k)
    ready=time.monotonic()-t
    rev=cfg['reverse'];idx=list(range(len(plan)))
    if rev:idx.reverse()
    if (path/f'worker{j}.json').exists():
        assert all((path/f'{i:04}.gz').is_file()for i in idx[j::n])
        for pl in services.values():pl.close()
        lab.close()
        return
    total=0
    try:
        for index in idx[j::n]:
            file=path/f'{index:04}.gz'
            if file.exists():
                prior=read(file)
                assert prior['cluster']==plan[index] and prior['lock']==cfg['freeze']
                continue
            safe1()
            row=plan[index];s,i=row['master'],row['i'];order='MG' if (index%2)^rev else 'GM'
            decks=row['decks'][::-1] if rev else row['decks']
            logs=[]
            for a in decks:
                pair=[arm(lab,services[k],s,i,a,k) for k in order]
                logs.append(pair)
                total+=2
            put1(file,dict(cluster=row,lock=cfg['freeze'],logs=logs,worker=j))
            if not cfg['official']:
                for x,y in logs:
                    assert x['digest']==y['digest']and cold(x['record'])==cold(y['record']),(index,x['i'],x['a'])
    finally:
        for pl in services.values():pl.close()
        lab.close()
    put1(path/f'worker{j}.json',dict(ready=ready,ram=ram(),total=total,seconds=time.monotonic()-t))
def pilot(name,count,tag,n):
    seeds=pool1('pilot')
    cases=[]
    for j in range(count):
        i=(0,4,7,19)[j%4]
        cases.append(dict(i=i,master=seeds[j],decks=list(DECK) if count>=4 else [0,4]))
    put1(f'{name}/plan.json',cases)
    run(name,n,tag,f'{name}/plan.json',False,False)
def run(name,n,tag,plan,official,reverse):
    root=M/name;safe1(5e9)
    if official:
        f=frozen()
        assert n==f['work_limits']['workers'] and tag==f['code_and_cfg']['tag']
    lock=hashfile(M/('freeze.json'if official else 'initial.json'))
    conf=dict(plan=plan,tag=tag,n=n,official=official,reverse=reverse,freeze=lock,
              plan_sha=hashfile(M/plan),code=hashfile(Path(__file__)),binary=hashfile(M/'build'/tag/'roll.exe'))
    put1(root/'start.json',conf)
    if (root/'done.json').exists():
        done=read(root/'done.json')
        assert done['start']==hashfile(root/'start.json')
        assert done['shards']==[hashfile(root/f'{j:04}.gz')for j in range(len(read(M/plan)))]
        return
    t=groupwork(__file__,[('worker',name,j,n)for j in range(n)])
    files=[root/f'{j:04}.gz' for j in range(len(read(M/plan)))]
    data=dict(shards=[hashfile(p)for p in files],size=sum(p.stat().st_size for p in files),elapsed=t,
              free=safe1(),ram=ram(),at=now(),start=hashfile(root/'start.json'))
    if not official:
        arms=[u for p in files for pair in read(p)['logs']for u in pair]
        data.update(cpu=[sum(x['cpu'] for x in arms if x['arm']==k)for k in 'GM'],
            peak=[max(x['peak'][i] for x in arms) for i in range(3)],rate=len(arms)/t,
            longest=max(x['wall'] for x in arms),visits=sum(x['record']['work'] for x in arms))
        print(name,{k:v for k,v in data.items()if k!='shards'},flush=True)
    put1(root/'done.json',data)
    print(name,'complete',len(files),t,data['size'],now(),flush=True)
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='worker':worker(args[0],*map(int,args[1:]))
    elif cmd=='pilot':pilot(args[0],int(args[1]),args[2],int(args[3]))
    elif cmd in ['first','reverse']:
        lock=frozen()
        run(cmd,lock['work_limits']['workers'],lock['code_and_cfg']['tag'],'plan.json',True,cmd=='reverse')
