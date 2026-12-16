"""Fixed-label, balanced-update V7 fine-tunes. No imports or reads from confirmation results."""
from domain12 import *
from rp_native12 import done,files,fast,find,MOVES,put5,RULE,DOSE
from risk12 import *
from copy import deepcopy
import gc
MODEL=JOB/'model'
FIT=MODEL/'trained.json'
DATASET=MODEL/'information.json.gz'
def ready(g):
    z=fast(done(g))
    assert z['complete'] and z['lock']==pin(files(g))
    d=fast(files(g))
    ok={};bad=[]
    for q,v,r in zip(d['questions'],z['audit'],z['refs'],strict=True):
        assert q['id'] not in ok
        if 'partial' in v:
            bad.append(q['id'])
        else:
            assert v['counts']['battles']==4*q['n']
            ok[q['id']]=dict(ref=r,task=v['task'],q=q)
    return ok,bad
def information():
    target=read(DOSE)
    groups=target['sets']
    joint=bool(groups['k4'])
    phases=['K1','dev']+(['K3'] if joint else [])
    audit={g:ready(g) for g in phases}
    first=audit['K1'][0]
    n=[x for x in groups['natural'] if x in first]
    m=[x for x in groups['mix'] if x in first]
    dev=[x for x in groups['dev'] if x in audit['dev'][0]]
    k=[x for x in groups['k4'] if x in first and x in audit['K3'][0]]
    t=min(len(n),len(m),4*len(k) if joint else target['t'])
    t-=t%4
    assert t>=min(400,target['t']*.95) and dev
    # If a technical hole exists, retain a balanced count by locked hash only.
    priority=lambda x:sig(['valid12',x])
    n=sorted(n,key=priority)[:t]
    k=sorted(k,key=priority)[:t//4]
    rest=sorted(set(m)-set(k),key=priority)
    m=sorted(k+rest[:t-len(k)],key=priority)
    assert len(n)==len(m)==t and (not joint or len(k)*4==t)
    z=dict(arms={NAT:n,CARD:m,ABS:m,**({K4:k} if joint else {})},dev=dev,
           dose=pin(DOSE),rule=pin(RULE),training=CFG,steps=steps(t),T=t,labels=4*t,
           removed={g:b for g,(_,b) in audit.items()},receipts={g:pin(done(g)) for g in phases},
           added=len(k)*12,overlap=len(set(n)&set(m)))
    if not DATASET.exists():put5(DATASET,z)
    assert fast(DATASET)==z
    print('training count',t,'dev',len(dev),'unresolved',{g:len(b) for g,(_,b) in audit.items()},flush=True)
    return z,{g:a for g,(a,_) in audit.items()}
def labels(z):
    b=fast(open_pin(z['ref']))
    t=b['t'];q=z['q']
    assert t['moves']==MOVES and sig(t)==z['task'] and t['enemy']==q['enemy'] and t['n']==q['n']
    mat=np.full((4,t['n']),np.nan)
    for row in b['rows']:
        assert row['h']=='N' and np.isnan(mat[row['a'],row['k']])
        mat[row['a'],row['k']]=row['net']
    assert np.isfinite(mat).all()
    return mat
def dataset(z,ledger,device):
    atlas,scales=catalog()
    # Decode each single-key receipt once. No K3 truths enter this table.
    core={};payload={}
    for g in ('dev','K1'):
        for i,(key,b) in enumerate(ledger[g].items()):
            if i%500==0:
                gate()
                gc.collect()
            u=find(key);q=b['q']
            assert sig(u)==q['digest'] and key not in core
            core[key]=[(view(u,p),q['enemy']) for p in MOVES]
            payload[key]=labels(b).mean(1)
    def pack(ids,four=False):
        ys=[]
        for ident in ids:
            y=payload[ident]
            if four:
                extra=ledger['K3'][ident]
                assert dict(extra['q'],n=1)==ledger['K1'][ident]['q']
                y=(y+labels(extra).sum(1))/4
            ys.append(y)
        items=[o for i in ids for o in core[i]]
        return make_set(items,ys,device)
    val=pack(z['dev'])
    sets={name:pack(ids,name==K4) for name,ids in z['arms'].items() if name!=ABS}
    sets[ABS]=sets[CARD]
    return sets,val
def store_checkpoint(f,o):
    t=f.with_suffix('.'+str(time.time_ns())+'.stage')
    with t.open('xb') as out:
        torch.save(o,out);out.flush();os.fsync(out.fileno())
    t.rename(f)
    return pin(f)
def weights(seed,arm):
    return MODEL/str(seed)/arm
def read_best(f,device='cpu'):
    x=fast(f/'selection.json.gz')
    y=torch.load(open_pin(x['selected']),weights_only=True,map_location='cpu')
    net=load(x['seed'])
    net.load_state_dict(y)
    assert fingerprint9(net)==x['hash']
    return net.eval().to(device)
@torch.no_grad()
def train_subset(net,pack,n):
    net.eval()
    values=torch.cat([mean(net,pack,j) for j in torch.arange(n*4,device=pack.device).split(256)])
    return values.cpu().numpy().reshape(-1,4)
def fit(arm,seed,updates,train,val,device):
    gate()
    torch.manual_seed(seed)
    root=weights(seed,arm)
    root.mkdir(exist_ok=True,parents=True)
    file=root/'selection.json.gz'
    stamp=pin(DATASET)
    if file.exists():
        assert fast(file)['dataset']==stamp
        read_best(root)
        return pin(file)
    net=load(seed).to(device)
    start=fingerprint9(net)
    frozen={k:v.detach().clone() for k,v in net.state_dict().items() if k.split('.')[0] in CFG['freeze']}
    opt=optimizer(net)
    count=len(train[1])
    order=stream(count,updates,CFG['draw'][RUNS.index(seed)])
    schedule=sha256(order.tobytes()).hexdigest()
    draws=torch.tensor(order,device=device)
    curve=[];best=None
    checkpoints=[round(i*updates/8) for i in range(9)]
    truth=val[1].cpu().numpy().astype('float64')
    sample=min(1024,count);actual=train[1][:sample].cpu().numpy().astype('float64')
    t=time.time()
    previous=0
    # Only complete checkpoint receipts for this exact input can resume a run.
    prior=sorted(root.glob('progress-*.json'))
    if prior:
        state=fast(prior[-1])
        assert state['input']==stamp and state['stream']==schedule and state['initial']==start
        ck=torch.load(open_pin(state['file']),map_location='cpu',weights_only=True)
        net.load_state_dict(ck['net']);opt.load_state_dict(ck['opt'])
        best=ck['best'];chosen=ck['chosen'];curve=state['curve']
        previous=curve[-1]['step']
        base=np.asarray(curve[0]['dev']['chosen']);ref=np.asarray(curve[0]['subset']['chosen'])
    for step in checkpoints:
        if prior and step<=previous:continue
        gate()
        assert now()<PRED
        stats=[]
        for j in range(previous,step):
            if j%128==0:gate()
            stats.append(update(net,opt,train,draws[j],arm!=ABS))
        dev=pred(net,val[0]).reshape(-1,4)
        sub=train_subset(net,train[0],sample)
        if step==0:base=dev.argmin(1);ref=sub.argmin(1)
        m=metrics(dev,truth,base)
        q=metrics(sub,actual,ref)
        means=torch.stack(stats).mean(0).tolist() if stats else []
        curve.append(dict(step=step,dev=m,subset=q,objective_abs_card_grad=means,elapsed=time.time()-t))
        if best is None or m['cost']<best[0]:
            best=(m['cost'],step)
            chosen={k:w.detach().cpu().clone() for k,w in net.state_dict().items()}
        assert all(torch.equal(w,net.state_dict()[k]) for k,w in frozen.items())
        if step in (checkpoints[4],updates):
            out=root/f'step-{step}-{time.time_ns()}.pt'
            blob=dict(net=net.state_dict(),opt=opt.state_dict(),best=best,chosen=chosen)
            receipt=store_checkpoint(out,blob)
            put5(root/f'progress-{step:06}.json',dict(input=stamp,stream=schedule,initial=start,file=receipt,curve=curve))
        previous=step
    selected=store_checkpoint(root/f'selected-{time.time_ns()}.pt',chosen)
    net.load_state_dict(chosen)
    assert best[1]==min(curve,key=lambda c:c['dev']['cost'])['step']
    out=put5(file,dict(arm=arm,seed=seed,steps=updates,dataset=stamp,schedule=schedule,initial=start,
        selected=selected,hash=fingerprint9(net),best=best,curve=curve,examples=count,
        complete_passes=order.size//count,uses=[int(np.bincount(order.ravel()).min()),int(np.bincount(order.ravel()).max())]))
    read_best(root)
    print('trained',seed,arm,updates,round(time.time()-t,1),flush=True)
    return out
def run():
    device=init_device()
    gate()
    z,ledger=information()
    t=time.time()
    gc.disable()
    data,val=dataset(z,ledger,device)
    gc.collect()
    print('encoded',time.time()-t,flush=True)
    selections=[]
    for seed in RUNS:
        for arm in z['arms']:
            selections.append(fit(arm,seed,z['steps'],data[arm],val,device))
    meta=dict(rows=selections,trained=now().isoformat(),inputs=pin(DATASET),device=device,
              cfg=CFG,head=HEAD,peak=torch.cuda.max_memory_allocated() if device=='cuda' else None)
    if not FIT.exists():put5(FIT,meta)
if __name__=='__main__':run()
