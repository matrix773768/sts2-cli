"""Paired supervised FP32 training. No actual-D imports or trajectory replays."""
from base13 import *
from cache13 import checkset,batches
from features13 import Frame,NAMES
from net13 import Model,torch
import numpy as np,itertools,gc
def data(name,public_keys=False):
    t=time.perf_counter()
    s=checkset(name);it=iter(batches(name));meta=[];targets=[];chunks=[]
    while True:
        rows=list(itertools.islice(it,4096))
        if not rows:break
        f=Frame([x[-2] for x in rows],public_keys)
        chunks.append(f)
        for c,u,k,i,b,y in rows:meta.append((c,u,k,i));targets.append(y)
        if len(chunks)%16==0:
            print('prepared',len(meta),round(time.perf_counter()-t,2),private_bytes(),flush=True);guard(15000000)
    assert len(meta)==sum(s['rows'].values()) and len(set((k,i)for c,u,k,i in meta))==len(meta)
    assert len(set(m[1]for m in meta))==s['ancestors'] and sig(meta)==s['selection']
    assert all(group(u)==s['partition']for c,u,k,i in meta)
    q=object.__new__(Frame);q.keys=[];q.reasons=[];q.tick=Counter();q.size=len(meta);q.tab={}
    for k in f.tab:
        dims=list(f.tab[k].shape)
        if len(dims)>1:dims[1]=max(x.tab[k].shape[1] for x in chunks)
        q.tab[k]=np.zeros((len(meta),*dims[1:]),f.tab[k].dtype)
    offset=0;cardoffset=0;tabs=[]
    for x in chunks:
        q.keys.extend(x.keys);q.reasons.extend(x.reasons);q.tick.update(x.tick)
        x.tab['cid']+=cardoffset
        for k,v in x.tab.items():
            view=q.tab[k][offset:offset+x.size]
            if v.ndim==1:view[:]=v
            else:view[:,:v.shape[1]]=v
        offset+=x.size;cardoffset+=len(x.cards);tabs.append(x.cards);x.tab.clear()
    q.cards=np.concatenate(tabs)
    assert np.isfinite(q.cards).all() and np.isfinite(q.tab['g']).all()
    print(name,q.size,q.cards.shape,q.reasons.count('ok'),private_bytes(),round(time.perf_counter()-t,2),flush=True)
    return q,meta,torch.tensor(targets,dtype=torch.float32)
def init(seed):
    torch.manual_seed(seed);return Model().float()
def serial(m):
    b=io.BytesIO();torch.save(m.state_dict(),b)
    return b.getvalue()
def fp(m):
    return sig({k:sha(t.detach().numpy().tobytes())for k,t in m.state_dict().items()})
def load(arm,seed):
    p=stage('models')['weights'][arm+str(seed)]
    path=W/p['file'];assert digest(path)==p['sha']
    model=init(seed);model.load_state_dict(torch.load(path,map_location='cpu',weights_only=True))
    assert fp(model)==p['state']
    return model.eval()
@torch.inference_mode()
def valid(model,arm,validation):
    q,meta,y=validation;out=[]
    model.eval()
    for i in range(0,len(meta),128):
        ix=np.arange(i,min(len(meta),i+128))
        a,b=model(q.args(ix,16,domain=13002),marginal=arm=='M')
        out.append(torch.stack([a,b],1))
    model.train()
    pred=torch.cat(out).numpy();assert np.isfinite(pred).all()
    # Equal sized, one observation per (owner,cell) by construction.
    assert len(set(m[:2] for m in meta))==len(meta) and len(set(Counter(m[0]for m in meta).values()))==1
    return ((pred-y.numpy()[:,None])**2).mean(0,dtype=np.float64).tolist(),pred
def experiment(d,train,tune,seed,arm,part):
    t=time.perf_counter()
    q,meta,y=train;m=init(seed)
    n=d['batch'];count=len(meta);assert count==4*d['train']==262144
    initial=fp(m);opt=torch.optim.AdamW(m.parameters(),lr=.002,weight_decay=.01,foreach=True)
    rng=np.random.default_rng([13001,seed]);order=np.random.default_rng([13010,seed])
    curves=[];cost=Counter();vlog=[];first={};updates=0;rolling=[];answer=[]
    plan=hashlib.sha256();used=Counter()
    for epoch in range(d['epochs']):
        ids=order.permutation(count)
        assert np.array_equal(np.sort(ids),np.arange(count))
        plan.update(ids.tobytes())
        for j in range(0,count,n):
            k=d['ks'][updates%len(d['ks'])]
            ix=ids[j:j+n];a=time.perf_counter()
            x=q.args(ix,k,rng)
            plan.update(x['hands'].numpy().tobytes())
            target=y[ix]
            u=updates+1
            lr=.002*u/128 if u<=128 else .00025+.00175*(1+math.cos(math.pi*(u-128)/(d['steps']-128)))/2
            for grp in opt.param_groups:grp['lr']=lr
            b=time.perf_counter()
            opt.zero_grad(set_to_none=True)
            zero,pos=m(x,marginal=arm=='M')
            l0=(zero-target).square().mean();lp=(pos-target).square().mean();loss=.5*(l0+lp)
            c=time.perf_counter()
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(m.parameters(),4.,error_if_nonfinite=True)
            if updates==0:
                pars=dict(m.named_parameters())
                ids_opt={id(p)for g in opt.param_groups for p in g['params']}
                snap={s:p.detach().clone()for s,p in pars.items()if s.startswith(('hand.','read.','query.'))}
                for s,v in snap.items():
                    p=pars[s];assert id(p) in ids_opt and p.grad is not None
                    first[s]=[p.grad.norm().item()]
            opt.step()
            if updates==0:
                for s,v in snap.items():first[s].append((v-pars[s].detach()).norm().item())
            end=time.perf_counter()
            cost.update(sample=b-a,forward=c-b,back=end-c)
            updates+=1;used[k]+=1
            rolling.append([l0.item(),lp.item(),norm.item(),x['valid'].sum().item()])
            if updates%128==0:
                curves.append([updates,lr,*np.mean(rolling,0).tolist()])
                rolling.clear()
            if updates%512==0:
                print(seed,arm,updates,np.round(curves[-1][2:4],3),round(end-t,1),private_bytes(),flush=True)
                guard(15000000)
        err,pred=valid(m,arm,tune)
        stem=f'learn/{part}/{arm}{seed}_{updates}'
        ckpt=stem+'.pt'
        put(W/ckpt,serial(m));put(W/(stem+'.bin'),pred.tobytes())
        vlog.append(dict(step=updates,score=sum(err)/2,mse=err,file=ckpt,sha=digest(W/ckpt),state=fp(m),tune=sha(pred.tobytes())))
        print('tune',arm,seed,updates,err,flush=True)
    assert updates==d['steps'] and used[16]*2>=updates
    for layer in ('read.','hand.','query.'):
        assert all(sum(v[i]for k,v in first.items()if k.startswith(layer))>0 for i in (0,1))
    record=dict(seed=seed,arm=arm,initial=initial,exposure=plan.hexdigest(),used=used,cost=cost,
        first=first,curve=curves,epochs=vlog,seconds=time.perf_counter()-t,code=code('learn13.py','net13.py','features13.py','deal13.py'))
    save(W/f'learn/{part}/{arm}{seed}.gz',record)
    return record
def fit(part='a'):
    d=stage('design');guard(110000000)
    amendment=stage('arrival')
    assert amendment['design']==digest(W/'design.json')
    check(dict(d['code'],**amendment['updates']))
    torch.set_num_threads(d['threads']);torch.use_deterministic_algorithms(True)
    assert not (W/'models.json').exists()
    train=data('train');tune=data('tune',True)
    assert len(set(x[1]for x in train[1]))==stage('start')['members']['train']
    assert not set(x[1]for x in train[1])&set(x[1]for x in tune[1])
    table={};results={}
    for seed in d['seeds']:
        for arm in d['arms']:
            key=arm+str(seed)
            file=W/f'learn/{part}/{key}.gz'
            r=read(file) if file.exists()else experiment(d,train,tune,seed,arm,part)
            check(r['code']);results[key]=r
            table[key]=min(r['epochs'],key=lambda v:v['score'])
            gc.collect()
        for item in ('initial','exposure','used'):assert results['H'+str(seed)][item]==results['M'+str(seed)][item]
    print('chosen',{k:[x['step'],x['mse']]for k,x in table.items()})
    freeze('models',weights=table,run=part,design=digest(W/'design.json'),report=str(d['report']),
        code=code('learn13.py','net13.py','features13.py','deal13.py'),exposure={k:r['exposure']for k,r in results.items()})
