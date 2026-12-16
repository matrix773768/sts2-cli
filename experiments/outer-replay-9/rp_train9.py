"""Train the locked six models and scalar comparator on the same groups, by initialization.
Independent numerical checkpoints are selected by dev N only; do not open any held labels.
"""
from rp_groups9 import *
from risk9 import *
from rp_tests9 import configure
from dataset8 import build_data
from collections import defaultdict
import time,os

CACHE=JOB/'model'
FIELDS=('n_death','n_abs','n_moment','n_progress','h_abs','h_moment','h_pair')

def paths(seed):
    return CACHE/str(seed)
def model_file(seed):
    return paths(seed)/'weights.npz'
def fit_file(seed):
    return paths(seed)/'selection.json.gz'

def dev_metrics(a,n,dev,blocks,s0):
    pack,ix,_,_,y=dev
    h=a in H_ARMS
    prediction=means(a,n,pack[h],s0)[ix[h].cpu().numpy()]
    k=0
    d=defaultdict(list)
    picks=[]
    for r in blocks:
        t=r['t']
        size=len(r['N'])
        if len(t['moves'][0])==1:
            assert t['moves']==[[0],[1],[2],[3]]
            i=decide(prediction[k:k+size:t['n']])
            values=(y[k:k+size,1]-y[k:k+size,2]).reshape(4,-1).mean(1)
            d[t['seed'],int(t['id'].split('-')[1])].append(float(values[i]))
            picks.append(i)
        k+=size
    assert k==len(y) and len(picks)==134
    seeds=sorted({s for s,_ in d})
    value=fmean(fmean(fmean(v) for (s,_),v in d.items() if w==s) for w in seeds)
    return dict(selected_hp=value,skips=picks.count(3),decisions=picks,worlds=len(seeds))

def summarize_rows(a,seed,step,loss_rows,scalars,ids,enemies,raw):
    # Each row is its exact additive part of the minibatch objective, prior to clipping.
    g=torch.stack(loss_rows).double().cpu().numpy().reshape(-1,len(FIELDS))
    totals=torch.stack(scalars).double().cpu().numpy()
    v=g.sum(1)
    np.testing.assert_allclose(v.reshape(-1,128).mean(1),totals[:,0],rtol=2.e-5,atol=1.e-6)
    assert np.isfinite(g).all() and np.isfinite(totals).all()
    row=dict(step=step,seed=seed,arm=a,loss=float(v.mean()),
        grad=float(totals[:,1].mean()),encoder_grad=float(totals[:,2].mean()),
        encoder_peak=float(totals[:,2].max()),clipped=float((totals[:,1]>RULES['clip']).mean()),
        **dict(zip(FIELDS,g.mean(0).tolist())))
    table=[]
    if step in (128,1024,2048):
        n,h=raw[ids,0]==1,raw[ids,5]==999
        by=enemies[ids]
        denom=max(v.sum(),1.e-12)
        for e in ['all']+sorted(set(by)):
            ok=by==e if e!='all' else np.ones(len(v),bool)
            table.append(dict(seed=seed,step=step,arm=a,enemy=str(e),n=int(ok.sum()),
                n_dead=int((n&ok).sum()),h_dead=int((h&ok).sum()),
                share=float(v[ok].sum()/denom),N_dead_share=float(v[n&ok].sum()/denom),
                H_dead_share=float(v[h&ok].sum()/denom),
                **dict(zip(FIELDS,(g[ok].sum(0)/len(v)).tolist()))))
    return row,table

def checkpoint(path,nets,opts,best,weights,log,exposure,stream,step,init):
    temp=path.with_suffix('.'+str(time.time_ns())+'.stage')
    with temp.open('xb') as f:
        torch.save(dict(params={k:n.state_dict() for k,n in nets.items()},
            opts={k:o.state_dict() for k,o in opts.items()},best=best,weights=weights,
            log=log,exposure=exposure,stream=stream,step=step,init=init,
            rng=torch.get_rng_state(),cuda=torch.cuda.get_rng_state() if torch.cuda.is_available() else None),f)
    temp.rename(path)

def export_weights(seed,weights):
    path=model_file(seed)
    if not path.exists():
        t=path.with_suffix('.'+str(time.time_ns())+'.stage')
        with t.open('xb') as f:
            np.savez_compressed(f,**{a+'/'+k:w.cpu().numpy() for a,d in weights.items() for k,w in d.items()})
        t.rename(path)
    nets=load_bundle(path,MODELS9)
    for a,n in nets.items():
        assert all(torch.equal(v,weights[a][k].cpu()) for k,v in n.state_dict().items())
    return pin(path)
def optimize(index,device,tr,dev,blocks,g,scales,enemy):
    r=RULES
    seed=r['seeds'][index]
    pack,ix,y,_,raw=tr
    path=paths(seed)
    if fit_file(seed).exists():
        old=fast(fit_file(seed))
        assert old['rules']==r and old['model']==pin(model_file(seed)) and old['groups']==pin(GROUPS)
        return
    path.mkdir(exist_ok=True,parents=True)
    tick=time.time()
    schedules=group_stream(g['groups'],r['draws'][index])
    integrity=stream_pin(schedules)
    assert integrity==g['streams'][index]
    rows=np.array([b['rows'] for b in g['groups']],dtype=np.int64)[schedules].reshape(-1,r['batch'])
    assert set(rows[:128].flatten())==set(range(len(y)))
    batches=torch.tensor(rows,device=device)
    nets,init,encoder=initialize(MODELS9,seed,device)
    enc={a:[p for k,p in n.named_parameters() if k in encoder] for a,n in nets.items()}
    opts={a:torch.optim.AdamW(n.parameters(),lr=r['lr'],weight_decay=r['wd'],foreach=True) for a,n in nets.items()}
    start=0;log=[];exposure=[];best={};weights={}
    prev=sorted(path.glob('update-*.pt'))
    if prev:
        old=torch.load(prev[-1],map_location='cpu',weights_only=True)
        assert old['stream']==integrity['digest'] and old['init']==init
        for a,n in nets.items():
            n.load_state_dict(old['params'][a],strict=True)
            opts[a].load_state_dict(old['opts'][a])
        start=old['step'];log=old['log'];exposure=old['exposure']
        best=old['best'];weights=old['weights']
        torch.set_rng_state(old['rng'])
        if device=='cuda':torch.cuda.set_rng_state(old['cuda'])
    print('start seed',seed,'resume',start,'at',now().isoformat(),flush=True)
    for j in range(start,r['steps'],r['check']):
        gate(900000000)
        end=j+r['check'];t=time.perf_counter()
        parts=defaultdict(list);scores=defaultdict(list);times=defaultdict(list)
        for net in nets.values():net.train()
        for v in batches[j:end]:
            z={h:pack[h].get(ix[h][v]) for h in pack}
            target=y[v];se=scales[v]
            for a,n in nets.items():
                if device=='cuda':
                    before,after=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
                    before.record()
                else:before=time.perf_counter()
                opt=opts[a]
                opt.zero_grad(set_to_none=True)
                out=n(*z[a in H_ARMS])
                aux=n.auxiliary(*z[True]) if a=='Hybrid' else None
                loss,contributions=objective9(a,out,target,g['scale'],se,r['ratio'],r['pair_weight'],aux)
                loss.backward()
                grads=[p.grad for p in enc[a] if p.grad is not None]
                norm=torch.linalg.vector_norm(torch.stack(torch._foreach_norm(grads,2.)))
                grad=torch.nn.utils.clip_grad_norm_(n.parameters(),r['clip'],foreach=True)
                scores[a].append(torch.stack([loss.detach(),grad.detach(),norm.detach()]))
                parts[a].append(contributions)
                opt.step()
                if device=='cuda':
                    after.record()
                    times[a].append((before,after))
                else:times[a].append(time.perf_counter()-before)
        if device=='cuda':torch.cuda.synchronize()
        elapsed=time.perf_counter()-t
        block=[]
        for a,n in nets.items():
            row,by=summarize_rows(a,seed,end,parts[a],scores[a],rows[j:end].flatten(),enemy,raw)
            exposure.extend(by)
            metric=dev_metrics(a,n,dev,blocks,g['scale'])
            kernel=sum(x.elapsed_time(y1)*.001 for x,y1 in times[a]) if device=='cuda' else sum(times[a])
            row.update(metric,arm_seconds=kernel,update_seconds=elapsed)
            block.append(row)
            if a not in best or metric['selected_hp']<best[a]['selected_hp']:
                best[a]=dict(metric,step=end,hash=fingerprint9(n))
                weights[a]={k:w.detach().cpu().clone() for k,w in n.state_dict().items()}
        log.extend(block)
        if end%512==0 or end==128:
            checkpoint(path/f'update-{end:04d}.pt',nets,opts,best,weights,log,exposure,integrity['digest'],end,init)
        print(seed,end,[round(v['selected_hp'],3) for v in block],round(time.perf_counter()-t,3),flush=True)
    ref=export_weights(seed,weights)
    print(put5(fit_file(seed),dict(at=now().isoformat(),seed=seed,index=index,rules=RULES,
        test=pin(DES/'tests.json'),groups=pin(GROUPS),model=ref,device=device,init=init,
        stream=integrity['digest'],best=best,curve=log,shares=exposure,torch=str(torch.__version__),
        latest_wall=time.time()-tick,prior_updates=start)),flush=True)

def train(indices):
    gate(1100000000)
    assert not LOCK.exists() and not (JOB/'samples').exists()
    assert read(PLAN)['rules']==RULES
    assert read(DES/'tests.json')['math']['permutations']==24
    gc.disable()
    device=configure()
    db,d,idx,_,_=source()
    g=fast(GROUPS);atlas=d['meta']['atlas']
    assert g['manifest']==sha(PR/'manifest.json') and (DES/'keys.json.gz').exists()
    tr=build_data(db,d['data']['train'],atlas,device,True)
    dev=build_data(db,d['data']['dev'],atlas,device,False)
    lookup={v['enemy']:v['rms'] for v in g['scales']}
    enemy=np.array([v['enemy'] for v in idx])
    scales=torch.tensor([lookup[e] for e in enemy],device=device,dtype=torch.float)
    print(device,'rows',len(idx),'dev',len(dev[-1]),'states',[v.encoded for v in tr[0].values()],flush=True)
    assert len(idx)==14932 and len(dev[-1])==2112
    gc.collect()
    gc.enable()
    for index in indices:
        optimize(index,device,tr,dev,d['data']['dev'],g,scales,enemy)
        gc.collect()

if __name__=='__main__':
    train([int(x) for x in sys.argv[1:]])
