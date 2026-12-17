"""Separate file-by-file replay of saved networks, monitors, optimizer state and deterministic actions."""
from codec14 import *
from pools14 import pools,digest
from reference import rp14_metrics as reference
import csv
def greedy(a):
    def first(y):
        return np.argmax(y==y.min(-1,keepdims=True),axis=-1)
    if a.shape[-1]==4:return first(a)[...,None]
    h=first(a[...,0:4])
    k=np.take_along_axis(a[...,4:20],h[...,None]*4+np.arange(4),axis=-1)
    j=h*4+first(k)
    last=np.take_along_axis(a[...,20:],j[...,None]*4+np.arange(4),axis=-1)
    return np.stack((first(a[...,20:]),j*4+first(last)),-1)
@torch.no_grad()
def inference(net,pack,indices=None):
    net.eval()
    if indices is None:indices=torch.arange(pack.h.numel())
    results=[]
    for start in range(0,len(indices),256):
        i=indices[start:start+256]
        raw=net(*pack.get(i))
        prob=torch.sigmoid(raw[:,0])
        results.append(prob*pack.h[i]+(1-prob)*raw[:,1]*20)
    return torch.cat(results).cpu().numpy()
def same(x,y):
    if isinstance(x,dict):return set(x)==set(y) and all(same(x[k],y[k]) for k in x)
    if isinstance(x,list):return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
    if torch.is_tensor(x):return torch.equal(x,y)
    return x==y
def run():
    safe(False)
    spec=read(LOCK14)
    sources=read(JOB/'scores.json')
    assert sources['selection']==sha(JOB/'selection.json')
    assert all(sha(RES/k)==v for k,v in sources['outputs'].items())
    assert r.init_device()=='cuda'
    dev,train=[cached(x,'cuda') for x in ('dev','train')]
    selected=read(JOB/'selection.json')
    assert sources['start']>selected['time']
    caches=[cached(n)[0] for n in ('held','transfer')]
    for n in (0,12):
        caches.append(restore(torch.load(CACHE/f'old{n}.pt',map_location='cpu',weights_only=True))[0])
    targets=[]
    for k in ('held','transfer','rp12_held','rp12_transfer'):
        with np.load(RES/(k+'.npz'),allow_pickle=False) as data:targets.append((data['pred'],data['action']))
    with (RES/'stopping.csv').open(encoding='utf8') as f:early={(x['pool'],int(x['seed']),x['group']):x for x in csv.DictReader(f)}
    with np.load(RES/'updates.npz') as z:
        trace,rate=z['trace'],z['rates']
    keys=pools()
    ledger=[]
    for j,(pool,seed,arm) in enumerate(spec['runs']):
        safe(False)
        ref=selected['runs'][j]
        z=read(open_pin(ref))
        order=keys[pool]
        rng=np.random.default_rng(r.CFG['draw'][r.RUNS.index(seed)])
        local=np.hstack([rng.permutation(len(order)) for _ in range((143968+len(order)-1)//len(order))])[:143968]
        stream=order[local].reshape(4499,32)
        meta=z['meta']
        assert digest(stream)==meta['draw'] and digest(local)==meta['local'] and digest(order)==meta['indices']
        assert np.count_nonzero(np.bincount(stream.ravel()))*4==meta['distinct']
        rates=np.array([[lr*reference.lr_factor(t,arm=='B') for lr in (.0001,.00035)] for t in range(1,4500)])
        assert np.array_equal(rates,rate[j]) and np.isfinite(trace[j]).all()
        assert int((trace[j,:,3]>2).sum())==z['clipped'] and z['skipped']==z['nonfinite']==0
        start=r.load(seed)
        assert r.fingerprint9(start)==z['initial']
        cpu=r.load(seed)
        gpu=r.load(seed).to('cuda')
        checks=z['checks']
        minima=[[],[]]
        root=open_pin(ref).parent
        for h,ob in enumerate(checks):
            safe(False)
            t=ob['step']
            path=root/f'{t}.pt'
            assert sha(path)==ob['file']
            state=torch.load(path,weights_only=True,map_location='cpu')
            assert state['t']==t and state['meta']==meta and state['decay']==(arm=='B')
            if j==0 and t in (562,1125,1687,2250):
                initial=torch.load(JOB/f'pilot/pilot-{t}.pt',map_location='cpu',weights_only=True)
                assert (pool,seed,arm)==('full',91061,'A')
                assert same(initial,state)
            if t in (2250,4499):
                assert np.array_equal(state['stream'].numpy(),stream) and len(state['cpu']) and len(state['cuda'])
                opt=r.optimizer(cpu);opt.load_state_dict(state['opt'])
                assert {int(x['step']) for x in opt.state.values()}=={t}
                assert all(g['weight_decay']==.01 and g['lr']==rates[t-1,i] for i,g in enumerate(opt.param_groups))
                if pool in ('full','half') and (t==2250 or arm=='A'):
                    prev=read(HIST13/'model'/str(meta['distinct'])/str(seed)/'result.json.gz')
                    old=torch.load(open_pin(prev['middle' if t==2250 else 'last']),map_location='cpu',weights_only=True)
                    assert all(same(old[k],state[k]) for k in ['net','opt','cpu','cuda'])
                if arm=='B' and pool in ('full','half') and t==2250:
                    origin=torch.load(root.parent/(str(seed)+'-A')/'2250.pt',weights_only=True,map_location='cpu')
                    assert all(same(origin[k],state[k]) for k in ('net','opt','stream','cpu','cuda','ema'))
            for i,key in enumerate(['net','ema']):
                obs=ob['observations'][i]
                cpu.load_state_dict(state[key])
                gpu.load_state_dict(state[key])
                assert r.fingerprint9(cpu)==obs['weight']
                assert all(torch.equal(tensor,start.state_dict()[name]) for name,tensor in state[key].items()
                           if t==0 or name.split('.')[0] in r.CFG['freeze'])
                for label,data,idx in [('train',train,order[:1024]),('dev',dev,np.arange(400))]:
                    where=torch.tensor((idx[:,None]*4+np.arange(4)).ravel(),device='cuda')
                    pred=inference(gpu,data[0],where).astype('float64').reshape(-1,4)
                    residual=pred-data[1][torch.tensor(idx,device='cuda')].cpu().numpy()
                    assert sha256(pred.tobytes()).hexdigest()==obs[label]['hash']
                    assert abs(float((residual*residual).mean())-obs[label]['mse'])<1e-9
                    assert abs(float(residual.mean())-obs[label]['bias'])<1e-9
                if t:minima[i].append((float((residual**2).mean()),t,obs['weight']))
                for k,pack in enumerate(caches):
                    if k>=2 and (pool not in ('full','half') or t!=4499):continue
                    at=(j,h,i) if k<2 else (j,i)
                    x,choice=targets[k]
                    computed=inference(cpu,pack).reshape(x[at].shape)
                    assert np.array_equal(computed,x[at]) and np.array_equal(greedy(computed),choice[at])
        for i,label in enumerate('AC' if arm=='A' else 'BD'):
            mse,t,weight=min(minima[i])
            pick=early.pop((pool,seed,label))
            assert int(pick['step'])==t and pick['hash']==weight and abs(float(pick['mse'])-mse)<1e-9
        ledger.append(dict(run=j,pool=pool,seed=seed,arm=arm,files=len(checks),weights=2*len(checks),
                  endpoints=2*len(checks)*(117*8+23*2*84),optimizer=2))
        print('audited',j,pool,seed,arm,flush=True)
    assert not early
    table('cold.csv',ledger)
    emit('cold.json',dict(outputs=sources['outputs'],checkpoints=sum(v['files'] for v in ledger),
          weights=sum(v['weights'] for v in ledger),monitor_equal=True,full_state=True,pilot_pairs_equal=4,
          peak=torch.cuda.max_memory_allocated()))
if __name__=='__main__':run()
