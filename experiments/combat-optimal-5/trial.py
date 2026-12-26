"""Three arms on independent restorations. Offline replay is outside all timers."""
from dev import *
NATIVE='g1'
class Probe(Lab):
    def __init__(self,tag=NATIVE):
        m=read(J/'build'/tag/'meta.json')['binary'];exe=A/m['path']
        assert hashfile(exe)==m['sha256']
        env=dict(os.environ);env.pop('OPTIMAL_4',None);env.pop('OPT5_CELL',None)
        self.p=subprocess.Popen([exe,'lab'],stdin=-1,stdout=-1,env=env)
def plain(f):
    return {k:v for k,v in f.items()if k!='detail'}
def clock5(lab,pl):
    # native Lab (public frame emission and physical gameplay) separated from X.
    return (time.perf_counter_ns(),host.live.arena.cpu(),meter(pl.p)[0],meter(lab.p)[0])
def maxima(lab,pl):
    e=host.engine
    ps=[e.bridge,e.proof,e.boundary_proof,e.act_proof,e.outer_proof,host.live.paired.TRACE.p]
    return [meter()[1],meter(lab.p)[1],meter(pl.p)[1]]+[meter(getattr(p,'proc',p))[1]for p in ps if getattr(p,'proc',p)is not None]
def baseline(k,w):
    assert k in ('P','W')
    assert not w['por']['counts'][0]and w['por']['cap']==(192 if k=='P'else 2816)
    assert all(r['stats']['steps']<=w['por']['cap']for r in w['search_log'])
    assert w['status'] in ('BattleVictory','Death')
    x=slim(w)
    # Action tape, post-observation choices and stable option identifiers.
    return dict(end=x['end'],status=x['status'],steps=x['steps'],cap=x['por']['cap'],
        log=[{t:z.get(t)for t in ('step','chosen','scores','options','actor','score_only')}for z in x['log']])
def arm5(lab,pl,n,i,a,key,cfg):
    if key=='X':
        before=clock5(lab,pl)
        frames,tape,z=fight(lab,pl,n,i,a,cfg)
        after=clock5(lab,pl)
        first=z['first']
        env=after[3]-before[3]
        physwall=None
    else:
        before=clock5(lab,pl)
        w,inner=host.play(n,key)
        after=clock5(lab,pl)
        first,env,physwall=w['opt5']
        assert w['world']==n and first>0
        tape=w['tape']
        frames=lab(seed=n,init=True,actions=tape)
        assert w['audit_root_public']['board']==frames[0]['board']
        z=baseline(key,w);z['timing']=inner
        assert z['steps']==len(tape) and z['end'][0][1]==frames[-1]['settled']
    frames=list(map(plain,frames));cnt=Counter()
    r,l,h=replay(n,frames,cnt)
    assert cnt['win']+cnt['death']==1 and cnt['step']==len(tape)
    assert [f['index']for f in frames[1:]]==tape
    if key=='X'and not z['fallback']:
        assert len(z['parts'])==len(h)
        for (off,st,path,paid),v in zip(h,z['parts']):
            assert (off,st,path,paid)==(v['at'],v['root'],v['path'],v['paid'])
    net=after[1]-before[1]+after[2]-before[2]
    if key!='X':net-=env
    assert net>=0
    return dict(arm=key,n=n,i=i,a=a,before=before,after=after,first=first,env=env,env_wall=physwall,cpu=net,
        wall=after[0]-before[0],peak=maxima(lab,pl),tape=tape,paid=[f['paid']for f in frames[1:]],
        root=rid(r),init=sha(raw(frames[0])),digest=sha(raw(frames)),history=sha(raw(h)),c=cnt,loss=l,record=z)
def triple(lab,pl,s,i,a,order,cfg):
    n=seed(s,i,a)
    logs=[arm5(lab,pl,n,i,a,k,cfg)for k in order]
    assert len({z['init']for z in logs})==1
    return {z['arm']:z for z in logs}
def started(name,backend,idx=0):
    start=time.perf_counter_ns()
    # All arms inherit the same pool of processors in this worker.
    boot(name+'-'+str(idx),NATIVE)
    pl=Roll(backend);lab=Probe()
    cfg=read(K/'lock.json')['confirmation_lock']['code_and_weights']['cfg']
    assert [host.bb.config(x,False)for x in ('P','RC')]==cfg and cfg[1]['kernel']==3
    print('ready',name,idx,now(),flush=True)
    return lab,pl,dict(setup=time.perf_counter_ns()-start,peaks=maxima(lab,pl),at=now())
def calibration(backend,tag):
    lab,pl,info=started(tag,backend)
    first=list(itertools.islice(masters('development'),4))
    old=Lab()
    for j,(i,s)in enumerate(zip(ORDER,first)):
        for a in (0,1,4):
            n=seed(s,i,a)
            f=lab.start(n);assert plain(f)==old.start(n)
            cfg=config(4,work=1 if a==0 else 500000)
            z=triple(lab,pl,s,i,a,'PWX'if j%2 else 'XWP',cfg)
            assert bool(z['X']['record']['fallback'])==(a==0)
            if a==0:assert z['P']['digest']==z['X']['digest']
            m=read(J/f'smoke/{n}.json')
            for k in 'PW':assert z[k]['digest']==m[k]['digest']
            for mode in ['order','rng']:
                y=lab(seed=n,init=True,change=mode)[0];assert y==f
                for u in [f,y]:
                    r=pl.quote(opening(i,a,u),a,3,2,1000000,True)
                    if u is f:ref=r
                    else:assert list(r.items())[:-1]==list(ref.items())[:-1]
            store(f'{tag}/{n}.gz',z)
            print(i,a,[(k,x['loss'],x['cpu']//10**6,x['first']//10**6,x['env']//10**6)for k,x in z.items()],flush=True)
    store(f'{tag}/warm.json',info);lab.close();pl.close();old.close()
    print(now(),info,flush=True)
if __name__=='__main__':calibration(*sys.argv[1:])
