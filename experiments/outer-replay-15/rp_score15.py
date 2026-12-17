"""Frozen inference only. The planner cannot access the key manifest or any outcome."""
from lab15 import *
from search15 import *
from rp_recover12 import roster
import csv,io,gc
import risk12 as r
from risk12 import torch

def rows(k):return list(csv.DictReader((R14/'results'/k).read_text(encoding='utf-8-sig').splitlines()))
def load_frozen(device):
    sel=read(J14/'selection.json')
    assert sel['stopping']==sha(R14/'results/stopping.csv')
    snaps={a['path']:a['sha256'] for a in rows('snapshots.csv')}
    weights={};ledger=[]
    for seed,early in zip(SEEDS,(3937,3937,3374)):
        for label in MODELS[3]:
            arm='A' if label in ('A','Ae','C') else 'B'
            field='ema' if label in ('C','D') else 'net'
            step=early if label=='Ae' else 4499
            root=J14/'fits/full'/f'{seed}-{arm}'
            ref=next(a for a in sel['runs'] if a['path'].endswith(f'/full/{seed}-{arm}/complete.json'))
            info=fast(open_pin(ref))
            path=root/(str(step)+'.pt')
            digest=sha(path)
            check=next(x for x in info['checks'] if x['step']==step)
            assert digest==check['file']==snaps[path.relative_to(J14).as_posix()]
            assert info['trace']==sha(root/'steps.npz') and info['protocol']==sel['protocol']
            state=torch.load(path,map_location='cpu',weights_only=True)
            assert state['t']==step and state['decay']==(arm=='B') and state['meta']==info['meta']
            assert state['meta']['distinct']==95968 and state['meta']['seed']==seed
            model=r.load(seed);model.load_state_dict(state[field])
            h=r.fingerprint9(model)
            assert check['observations'][int(field=='ema')]['weight']==h
            assert any(x['pool']=='full' and int(x['seed'])==seed and x['group']==label[0] and int(x['step'])==step
                       and x['weight']==h for x in rows('curve.csv'))
            if label=='Ae':
                assert any(x['pool']=='full' and int(x['seed'])==seed and x['group']=='A' and int(x['step'])==step and
                           x['file']==digest and x['hash']==h for x in rows('stopping.csv'))
            ledger.append(dict(seed=seed,label=label,field=field,arm=arm,step=step,labels=95968,file=digest,weight=h,
                               trace=info['trace'],selection=sha(J14/'selection.json')))
            weights[label,seed]=model.requires_grad_(False).eval().to(device)
    table('weights.csv',ledger)
    return weights
def visible(start,menus,path):
    cards=[m['options'][a]['stored'] for m,a in zip(menus,path,strict=True) if a!=3]
    return r.public8(dict(start,deck=start['deck']+cards),'N')
def pack(u,p,k,device,enemies,cold):
    stop=len(p)+k
    v=dict(start=u['start'],menus=u['menus'][:stop])
    paths=[p+t for t in product(range(4),repeat=k)]
    if cold:items=[r.view(v,m) for m in paths]
    else:
        items=[visible(v['start'],v['menus'],m) for m in paths]
        for i in [0,len(paths)//2,-1]:assert items[i]==r.view(v,paths[i])
    return r.batch([(x,e) for e in enemies for x in items],device)
def compute(u,n,w,device,cold):
    out=np.empty((len(MODELS[n]),3,2,84 if n==3 else 1364),dtype='<f4')
    for k,sl in enumerate(levels(n),1):
        a=pack(u,(),k,device,u['target'],cold)
        for i,m in enumerate(MODELS[n]):
            for j,s in enumerate(SEEDS):out[i,j,:,sl]=r.pred(w[m,s],a).reshape(2,-1)
    return out
def profile(u,n,w,device,y):
    # Reconstruct just the visible descendants. No access to cached predictions.
    ans=[]
    for j,method in enumerate(DEPTHS[n]):
        torch.cuda.reset_peak_memory_stats()
        t=time.perf_counter()
        def call(p,k):
            return r.pred(w['D',SEEDS[0]],pack(u,p,k,device,u['target'][:1],True))
        selected=plan(n,method,call)
        assert selected==y[-1,0,0,j],(method,selected,y[-1,0,0,j])
        ans.append(dict(depth=n,method=method,seed=u['seed'],nodes=COST[n][method],selected=selected,
                wall=time.perf_counter()-t,peak_gpu=torch.cuda.max_memory_allocated(),base_gpu=torch.cuda.memory_allocated()))
    return ans
def run(groups,cold):
    t0=time.perf_counter()
    device=r.init_device()
    assert device=='cuda'
    w=load_frozen(device)
    print('weights ok',time.perf_counter()-t0,flush=True)
    r.catalog()
    for group in groups:
        data=fast(roster(group));outputs=[];cost=[]
        t1=time.perf_counter()
        for f in data['refs']:
            for u in fast(open_pin(f))['db']:
                gate(0,not cold)
                n=len(u['menus'])
                path=JOB/'pred'/group/(str(u['seed'])+'.npz')
                gc.collect();torch.cuda.reset_peak_memory_stats()
                t=time.perf_counter()
                z=compute(u,n,w,device,cold)
                y=select(n,z)
                wall=time.perf_counter()-t
                peak=torch.cuda.max_memory_allocated()
                if path.exists():
                    with np.load(path,allow_pickle=False) as x:assert np.array_equal(x['pred'],z) and np.array_equal(x['path'],y)
                else:
                    assert not cold
                    path.parent.mkdir(parents=True,exist_ok=True)
                    tmp=path.with_suffix('.stage')
                    with tmp.open('xb') as a:
                        np.savez_compressed(a,pred=z,path=y)
                        a.flush();os.fsync(a.fileno())
                    tmp.rename(path)
                if not outputs and group.startswith('P') and not cold:cost=profile(u,n,w,device,y)
                union=[len(set(y[:,:,i,:].ravel())) for i in range(2)]
                outputs.append(dict(seed=u['seed'],input=sig(u),ref=pin(path),wall=wall,peak=peak,union=union))
                if len(outputs)%5==1:print(group,len(outputs),union,round(wall,3),round(time.perf_counter()-t1,2),flush=True)
        dest=JOB/'pred'/(group+('-cold' if cold else '')+'.json.gz')
        if not dest.exists():
            put5(dest,dict(items=outputs,profile=cost,weights=sha(RES/'weights.csv'),roster=pin(roster(group)),
                           wall=time.perf_counter()-t1,clock=now().isoformat(),total=time.perf_counter()-t0))
        print('scored',group,len(outputs),time.perf_counter()-t1,time.perf_counter()-t0,flush=True)
if __name__=='__main__':run(sys.argv[1:],False)
