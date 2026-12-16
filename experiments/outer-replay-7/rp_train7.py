"""Optimization and seal. No confirmation results can exist at the time of selection."""
from rp_schedule7 import *
from risk7 import (torch,F,Risk64,BuildEncoder,units,losses,predict,inputs,assemble,
                  Batch7,ARMS,initial_roster,np,Evaluator,resource)
from rp_query7 import SINGLE,ENEMIES
import io,math

OUT=HERE/'results'
CACHE=JOB/'model'
PRIOR_MODEL=REPO/'experiments/m1-rep-20-outer-3/model-sealed.json'
WEIGHTS=CACHE/'selection.json'
CHOICES=DES/'choices.json.gz'

def setup():
    torch.set_num_threads(1)
    torch.manual_seed(fast(FROZEN)['train']['seed'])
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    return 'cuda' if torch.cuda.is_available() else 'cpu'

def check_transfer():
    sel=read(PRIOR_MODEL)['best']['BV64-PROGRESS']
    # Only encoder layers with identical computation; no old damage, progress, death or opt state.
    raw=torch.load(open_pin(sel['file']),weights_only=True,map_location='cpu')
    assert raw['role']=='BV64-PROGRESS' and raw['step']==sel['step']
    old=raw['weights']
    keys=list(BuildEncoder().state_dict())
    copied={k:old[k] for k in keys}
    enc=BuildEncoder()
    enc.load_state_dict(copied,strict=True)
    prev=[(4022200000,8192),(4022300000,8192),(4022410000,65536)]
    new=read(PLAN)['canon']+read(EXTRA)['canon']+read(MORE)['order']
    from rp_worlds import identity
    for a,n in prev:
        allold=[identity(i) for i in range(a,a+n)]
        for field in ['seed','master','low32','canon']:
            assert not {r[field] for r in allold}&{r[field] for r in new},field
    return copied,dict(encoder=keys,ref=dict(repo=PRIOR_MODEL.relative_to(REPO).as_posix(),sha256=sha(PRIOR_MODEL)),prior=sel,domains=prev,
        protocol='Auxiliary initialization only, legacy first-act B2-NBC. No old labels used as current measurements.')

def atlas():
    info={}
    for p in read(DESIGN)['pilots']:
        e=p['e']
        data=fast(open_pin(p['ref']))
        starts=[r['proof']['entry']['rp7']['roster'] for r in data['data']]
        value=initial_roster(starts)
        value.update(known=e in ENEMIES or e.rsplit('_',1)[0] in SINGLE,
                     region=p['reg'],support=0,engineering_keys=2)
        info[e]=value
    return info

def receipt(t):
    p,f=locations(t)
    d=fast(f)
    assert d['config']==sig(config(t)) and d['t']==t
    assert d['payload']['bytes']==p.stat().st_size and len(d['rows'])==len(t['moves'])*t['n']
    return d

def items(name):
    data=fast(PH/name/'plan.json.gz')
    return data['tasks']

def observe(name,t):
    u=problem(t['id'])
    e=t['enemy']
    ref=receipt(t)
    for i,moves in enumerate(t['moves']):
        state=inputs(assemble(u,moves),t['hp'])
        rs=[x for x in ref['rows'] if x['a']==i]
        assert [r['k'] for r in rs]==list(range(t['n']))
        for r in rs:
            assert r['start']==state['hp'] and r['net']==state['hp']-r['end']
            assert r['won']==int(r['end']>0)
            assert r['z'] is None or 0<=r['z']<=1
            assert not r['won'] or r['z'] in [None,1.]
            yield (state,e),[1-r['won'],state['hp'],r['end'],r['z'] or 0.,int(r['z'] is not None)]

def training(phases,device,demo=False):
    obs=[]
    labels=[]
    ids={}
    group={}
    refs={}
    for name in phases:
        if not demo:
            assert fast(PH/name/'closed.json.gz')['complete']
            refs[name]=pin(PH/name/'closed.json.gz')
        for t in items(name):
            assert t['group']==name and t['role']==('dev' if name=='dev' else 'train')
            if demo and (not has(t) or len(labels)>=128):
                if len(labels)>=128:
                    break
                continue
            for (s,e),y in observe(name,t):
                ent=(sig(s),e)
                i=ids.get(ent)
                if i is None:
                    i=ids[ent]=len(obs)
                    obs.append((s,e))
                group.setdefault(t['seed'],[]).append(len(labels))
                labels.append((i,y))
    ix=torch.tensor([q[0] for q in labels],device=device)
    truth=torch.tensor([q[1] for q in labels],device=device,dtype=torch.float32)
    return obs,ix,truth,group,refs

def joint_metric(net,pack,ix,y):
    pr=predict(net,pack)
    delivered=pr[ix.cpu().numpy()]
    yt=y.cpu().numpy()
    d,h,end,z,mask=yt.T
    p,mu,sd,pz,alive,second=delivered.T
    p=np.clip(p,1e-6,1-1e-6)
    bce=-np.mean(np.log(p)*d+np.log1p(-p)*(1-d))
    surv=(((alive-h+end)/20)**2*(1-d)).sum()/max(1.,(1-d).sum())
    err=((mu-h+end)/20)**2
    return dict(joint=float(bce+surv+err.mean()),bce=float(bce),survive=float(surv),
          hp_rmse=float(20*np.sqrt(err.mean())),brier=float(np.mean((d-p)**2)),
          z_mse=float(((z-pz)**2*mask).sum()/max(1.,mask.sum())))

def sample(group,params):
    rnd=np.random.default_rng(params['draw'])
    sets=[np.asarray(group[s]) for s in sorted(group)]
    loc=rnd.integers(0,len(sets),(params['steps'],params['batch']))
    which=np.empty_like(loc)
    for j,arr in enumerate(sets):
        mask=loc==j
        which[mask]=rnd.choice(arr,mask.sum())
    return which

def cpu_weights(net):
    return {k:v.detach().cpu().clone() for k,v in net.state_dict().items()}

def snapshot(arm,net,step,root):
    target=root/f'{arm}-{step}.pt'
    assert not target.exists()
    tmp=target.with_suffix('.tmp')
    with tmp.open('xb') as f:
        torch.save(dict(arm=arm,step=step,state=cpu_weights(net)),f)
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(target)
    return pin(target)

def restored(arm,pinfile,device):
    raw=torch.load(open_pin(pinfile),weights_only=True,map_location='cpu')
    assert raw['arm']==arm
    net=Risk64(arm=='resource')
    net.load_state_dict(raw['state'],strict=True)
    return net.to(device).eval()

def init_models(device,weights):
    nets={}
    for name in ARMS:
        torch.manual_seed(fast(FROZEN)['train']['seed'])
        net=Risk64(name=='resource')
        if name=='transfer':
            state=net.state_dict()
            for k,v in weights.items():
                assert k in state and state[k].shape==v.shape
                state[k]=v
            net.load_state_dict(state)
        nets[name]=net.to(device)
    for k,v in nets['plain'].state_dict().items():
        assert torch.equal(v,nets['progress'].state_dict()[k])
    return nets

def sync(device):
    if device=='cuda': torch.cuda.synchronize()

def fit(names):
    assert not WEIGHTS.exists() and not CHOICES.exists()
    assert not any((DATA/x).exists() for x in TEST)
    gate(700000000)
    device=setup()
    run=CACHE/str(time.time_ns())
    run.mkdir(parents=True)
    config=fast(FROZEN)
    params=config['train']
    tic=time.time()
    init,mapping=check_transfer()
    registry=atlas()
    tr,ix,y,groups,refs=training(names,device)
    dev,di,dy,dg,devref=training(['dev'],device)
    train_ids=set(read(PLAN)['order']['train']+read(PLAN)['old']['train']+[u['seed'] for u in read(MORE)['order']])
    assert set(groups)<=train_ids and not set(groups)&set(dg)
    assert not (set(groups)|set(dg))&{t['seed'] for name in TEST for t in items(name)}
    for j in ix.cpu().tolist():
        registry[tr[j][1]]['support']+=1
    assert all(x['support']>0 for x in registry.values())
    meta=dict(names=names,sources=sorted(groups),train=len(y),dev=len(dy),dev_sources=sorted(dg),
              unique=len(tr),unique_dev=len(dev),refs=refs|devref,config=pin(FROZEN),mapping=mapping,atlas=registry,
              device=device,torch=str(torch.__version__),at=now().isoformat(),code={p.name:sha(p) for p in [HERE/'risk7.py',HERE/'rp_train7.py']})
    pack=Batch7(tr,registry,device)
    other=Batch7(dev,registry,device)
    nets=init_models(device,init)
    opts={k:torch.optim.AdamW(n.parameters(),lr=params['lr'],weight_decay=params['wd'],foreach=True) for k,n in nets.items()}
    stream=sample(groups,params)
    meta.update(builds=pack.encoded,stream=sha256(stream.tobytes()).hexdigest(),prep=time.time()-tic)
    put5(run/'data.json.gz',meta)
    print('train',device,len(groups),len(y),pack.encoded,'dev',len(dy),'prep',meta['prep'],flush=True)
    batches=torch.tensor(stream,device=device)
    best={}
    hist=[]
    start=time.time()
    for j in range(0,params['steps'],params['check']):
        gate(200000000)
        sync(device)
        before=time.time()
        norms={a:[] for a in nets}
        for net in nets.values(): net.train()
        for v in batches[j:j+params['check']]:
            features=pack.get(ix[v])
            targets=y[v]
            for arm,n in nets.items():
                opt=opts[arm]
                opt.zero_grad(set_to_none=True)
                total,parts=losses(n(*features),targets,arm!='plain')
                total.backward()
                norms[arm].append(torch.nn.utils.clip_grad_norm_(n.parameters(),params['clip'],foreach=True).detach())
                opt.step()
        sync(device)
        end=j+params['check']
        metrics=dict(step=end,train_s=time.time()-before,dev={},grad={})
        for arm,net in nets.items():
            grad=torch.stack(norms[arm])
            assert torch.isfinite(grad).all()
            metrics['grad'][arm]=float(grad.mean())
            m=metrics['dev'][arm]=joint_metric(net,other,di,dy)
            if arm not in best or m['joint']<best[arm]['dev']['joint']:
                best[arm]=dict(step=end,dev=m,weights=snapshot(arm,net,end,run))
        metrics.update(wall=time.time()-before)
        hist.append(metrics)
        put5(run/f'{end}.json',dict(metrics=metrics,best=best))
        print(end,[round(m['joint'],4) for m in metrics['dev'].values()],round(metrics['train_s'],3),flush=True)
    print(put5(WEIGHTS,dict(meta=meta,best=best,curve=hist,wall=time.time()-start,frozen=now().isoformat())))

if __name__=='__main__':
    fit(NAMES+(['more'] if 'more' in sys.argv else []))
