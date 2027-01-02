"""Only the physical driver gets a restored prefix. Frozen original Plan, unchanged priors."""
from native2 import *
from multiprocessing.util import Finalize
import gc
def identity(host):
    info=host.identity()
    assert not info['denied'] and info['binary']['sha256']=='254e75b32c1e0e0e74d43c0ceed85d61ad701fbc087c3189d6062e927123bf1b'
    return info
def setup(mode='normal'):
    global src,live,cfg,ready,pre
    started=time.perf_counter()
    src=boot()
    cfg=src.j.cfg('Plan')
    assert cfg['limit']==384 and cfg['roll']==6 and cfg['forecast_guard'] and not cfg.get('test8')
    # Only the legacy scratch folder used an unqualified Windows timestamp.
    # Qualify its name by PID, leaving clocks and controller calls unchanged.
    class PathClock:
        def time_ns(self):return f'{time.time_ns()}-{os.getpid()}'
        def __getattr__(self,name):return getattr(time,name)
    mod=src.h.host5
    old=mod.time
    mod.time=PathClock()
    try:live=src.n.start()
    finally:mod.time=old
    Finalize(None,live.close,exitpriority=31)
    gc.collect();gc.freeze()
    info=dict(binary=live.bin)
    ready=dict(pid=os.getpid(),elapsed=time.perf_counter()-started,info=info,config=cfg)
    pre=Pipe(PR)
    Finalize(None,pre.close,exitpriority=30)
    return ready
def choice(l):
    u=l['f6'];v=u.get('result7',{})
    return [l['step'],l['actor'],l['pending_root'],u['commit'],u.get('pick'),u.get('offer',{}).get('words'),
        v.get('values'),v.get('focus'),[[s['job'],s['values']]for s in v.get('steps',[])],l.get('scores')]
def decide(b,off=None):
    start=time.perf_counter();x=live.run(b,cfg,off)
    dt=time.perf_counter()-start
    assert not live.fence.denied
    w=x['world'];s,=w['settled']
    assert s['entry']==b['entry'] and s['enc']==b['enc']and s['room']==b['room']and s['floor']==b['floor'] and s['boss']==b['boss']
    return dict(result=x,b=b,mode='Plan',cfg=live.opts,offline=off,dt=dt)
def equiv(z):
    w=z['result']['world'];s,=w['settled']
    return dict(root=sig(w['audit_root_public']),picks=[sig(choice(l))for l in w['search_log']],
        tape=w['tape'],settled=sig(s),cs=sig(s['cs']),hp=s['hp'],potions=s['potions'],
        moves=len(w['tape']),pending=sum(bool(l['pending_root']) for l in w['search_log']))
def reference(rev=0):
    ts=read(W/'demo.gz')
    name='rev'if rev else 'normal'
    target(W/f'reference/{name}.gz')
    info=setup()
    print('boot',info['elapsed'])
    out={}
    for t in ts[::(-1 if rev else 1)]:
        b=board(t);x=decide(b);w=x['result']['world'];com=equiv(x)
        assert sig([t['public'],w['audit_root_public']['board'],t['before']])==t['opening']
        if not rev:
            y=decide(b,dict(resalt_at=0,resalt_key=1700000000000000+t['id']))
            changed=equiv(y)
            assert changed['root']==com['root'] and changed['picks'][:1]==com['picks'][:1],t['id']
            alt=dict(data=changed,dt=y['dt'])
        else:alt=None
        out[str(t['id'])]=dict(base=com,hidden=alt,dt=x['dt'])
        print(t['id'],com['hp'],com['moves'],com['pending'],round(x['dt'],3),flush=True)
    z=decide(board(ts[0]));repeat=equiv(z)
    assert repeat==out[str(ts[0]['id'])]['base']
    info['final']=identity(live)
    publish(W/f'reference/{name}.gz',dict(boot=info,items=out,cached=repeat))
def run_test(mode):reference(int(mode))


def observed(b):
    # Evidence only. Observe the pre-serialization response without changing any return value.
    import adaptive7
    old=adaptive7.Exchange.end
    events=[]
    def capture(self,*args,**kw):
        result=old(self,*args,**kw)
        events.append([self.q['step'],result['done']])
        return result
    adaptive7.Exchange.end=capture
    try:x=decide(b)
    finally:adaptive7.Exchange.end=old
    x['outbound']=events
    return x

def ticket(b,exact=False):
    """Pass only real events plus the search fields consumed by independent F7 readers."""
    z=observed(b)if exact else decide(b);w=z['result']['world']
    meta=equiv(z)
    for l in w['search_log']:
        l['options']=[dict(actions=a['actions'])for a in l['options']]
        l['prefixes']=[dict(prefix=a['prefix'],event=a['event'],reveal_action=a['reveal_action'])for a in l['prefixes'] if a.get('event')]
    z['result']={'world':{k:w[k]for k in ('world','search_log','settled','steps','status','ov_fights','ov_end','tape','audit_root_public')}}
    z['meta']=meta
    z['pid']=os.getpid()
    assert live.bin["sha256"]=="254e75b32c1e0e0e74d43c0ceed85d61ad701fbc087c3189d6062e927123bf1b"
    return orjson.dumps(z)
def lock():
    guard(150_000_000)
    normal,rev=[read(W/f'reference/{name}.gz')for name in ('normal','rev')]
    assert all(t['base']==rev['items'][i]['base'] for i,t in normal['items'].items())
    assert all(t['base']['picks'][0]==t['hidden']['data']['picks'][0] for t in normal['items'].values())
    assert any(t['base']['pending']for t in normal['items'].values())
    assert any(t['base']['tape']!=t['hidden']['data']['tape']for t in normal['items'].values())
    x=normal['boot']['final']
    files={str(Path(n).resolve().relative_to(ROOT)):digest(Path(n))for n in x['loaded']if n.endswith(('.pt','.bin','.safetensors','.npy'))}
    modules={str(Path(n).resolve().relative_to(ROOT)):digest(Path(n))for n in x['modules'].values() if n.endswith('.py')and Path(n).resolve().is_relative_to(R) and E not in Path(n).resolve().parents}
    assert files and modules
    b=read(W/'dry/322157.gz')
    assert all(b['cfg'][k]==v for k,v in normal['boot']['config'].items())
    contract=dict(arm='Plan',cfg=b['cfg'],model=files,driver=x['binary']['sha256'],code=modules,
        verification=dict(historical='truth7.cold + validate_native; original binding, lifted tape, boundary, g3',
            label=digest(F11),trace=digest(PR),source=digest(W/'intake.json'),c='every -12 after first autonomous gate, PlayerTurnStart before reset, triggers and draws',
            d='first legal same-hand decision before next C or T, pending allowed',target='signed net loss C.hp-T.hp, d=C.hp-next.hp. no clipping'))
    freeze(W/'plan.json',dict(plan=sig(contract),contract=contract,original=digest(W/'reference/normal.gz'),rev=digest(W/'reference/rev.gz')))
    print('plan',sig(contract),len(files),len(modules))
if __name__=='__main__':lock()


def online(t,exact=False):
    from verify2 import preflight
    tic=time.perf_counter()
    try:
        menu=preflight(pre,t)
        blob=ticket(board(t),exact)
        if not ready.get('checked'):
            ready['checked']=True
            info=identity(live)
            assert info['control'] and not info['denied']
        ready['served']=ready.get('served',0)+1
        if ready['served']%16==0:gc.collect()
        return blob,menu,time.perf_counter()-tic,[os.getpid(),private_bytes()]
    except Exception:
        import traceback
        error=traceback.format_exc()
        bridge=live.engine.bridge
        child=bridge.proc
        if child is not None and child.poll() is not None:
            # Preserve the native assertion and discard only the dead transport.
            # The frozen bridge will start a new copy on the next call.
            error+=f'\nexited Plan host pid {child.pid}, status {child.returncode}'
            for pipe in (child.stdin,child.stdout):
                try:pipe.close()
                except OSError:pass
            bridge.proc=None
        return None,error,time.perf_counter()-tic,os.getpid()
