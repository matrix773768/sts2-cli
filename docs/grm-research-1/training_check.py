"""Read-only reconstruction of learning streams and optimizer checkpoints. No candidate outputs replaced."""
from lab import *
from common import training,check
import fit
import bind
import math
torch=fit.torch
def digest(net):
    h=hashlib.sha256()
    for name,value in sorted(net.items()):
        u=value.detach().cpu()
        h.update(raw([name,str(u.dtype),list(u.shape)]))
        h.update(u.contiguous().numpy().tobytes())
    return h.hexdigest()
def same(a,b):
    if torch.is_tensor(a):
        assert torch.is_tensor(b)and torch.equal(a,b)
        return a.numel()
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        return sum(same(a[k],b[k])for k in a)
    if isinstance(a,(tuple,list)):
        return sum(same(i,j)for i,j in zip(a,b,strict=True))
    assert a==b,(a,b)
    return 0
def audit_training():
    cfg=check()
    rows=training();steps=cfg['steps']
    lengths=np.array([len(x[-1])for x in rows],np.int64)
    levels=np.array([x[0]for x in rows])
    times={(r['seed'],r['cap'],r['step']):r for r in map(json.loads,(D/'bind/timing.jsonl').read_text().splitlines())}
    ledger=[]
    for s in cfg['seeds']:
        # Reconstruct the neural curriculum, not from metric rows.
        rng=np.random.default_rng(s+718157)
        streams=[];cuts=cfg['updates']
        for k,n in enumerate(cuts):
            groups=[]
            for j in range(k+1):
                pool=np.flatnonzero(levels==j)
                take=128 if not k else 96 if j==k else (16 if k==2 else 32)
                groups.append(rng.choice(pool,(n,take)))
            streams.append(np.hstack(groups))
        a=np.vstack(streams)
        d=D/f'learn/flat/{s}';r=js(d/'recipe.json')
        assert r['stream']==sha(a.astype('<i4').tobytes())and len(np.unique(a))==r['unique']
        assert lengths[a].sum()==r['labels']and a.size==r['rows']
        log=[json.loads(y)for y in (d/'stats.jsonl').read_text().splitlines()]
        cum={0:0,32:0};nt={0:0,32:0}
        seen={0:set(),32:set()};sec={0:0.,32:0.}
        for step in steps:
            path=d/f'{step}.pt'
            assert fh(path)==js(path.with_suffix('.json'))['sha']
            ckpt=fit.previous(d,step,'cpu')
            hist=[x for x in log if x['step']<=step]
            assert sum(x['labels']for x in hist)==lengths[a[:step]].sum()
            assert sum(x['step']-x['first']+1 for x in hist)==step
            ledger.append(dict(method='flat',seed=s,step=step,updates=step,unique_id=len(np.unique(a[:step])),presented=a[:step].size,labels=lengths[a[:step]].sum(),seconds=sum(x['seconds']for x in hist),stored=path.stat().st_size,effective=digest(ckpt['weights']),recipe=r['stream'],weight_file=fh(path),seen_controls='',reconstruct=''))
            for cap in (0,32):
                v=bind.file(s,step,cap)
                info=js(v);tick=times[s,cap,step]
                assert fh(v)==tick['sha']and info['weights']==sha(raw(info['model']))
                # Full re-induction from the first recorded stream, without file export.
                recon=bind.fitone(rows,s,step,cap)
                for k in ('unique','weights','stream','keys','labels','n','rebuild'):assert info[k]==recon[k]
                subset=bind.subset(rows,s,step,cap)
                seen[cap].update(subset)
                assert len(set(subset))==len(seen[cap])==len(subset)==info['n']
                cum[cap]+=info['labels'];nt[cap]+=info['n'];sec[cap]+=tick['elapsed']
                ledger.append(dict(method='bind96'if cap else 'bind',seed=s,step=step,updates=0,unique_id=info['n'],presented=nt[cap],labels=cum[cap],seconds=sec[cap],stored=len(raw(info['model'])),effective=info['weights'],recipe=info['stream'],weight_file=fh(v),seen_controls=info['model']['seen'],reconstruct=info['rebuild']))
        print(now(),s,'stream matched',r['labels'],flush=True)
        safety()
    h=table('training-cost',ledger)
    print(put('training-verified.json',dict(files=len(ledger),table=h,streams=len(cfg['seeds']),induction_rebuilt=2*len(cfg['seeds'])*len(steps))))
def recovery(seeds):
    cfg=check();assert not Path('freeze.json').exists()
    assert seeds==cfg['seeds']
    rows=training();data=fit.inputs([a[1:]for a in rows],'cuda')
    levels=np.array([j for j,*_ in rows]);items=[]
    for s in seeds:
        d=D/f'learn/flat/{s}'
        stream=fit.indices(s,levels,cfg['updates'])
        assert sha(stream.astype('<i4').tobytes())==js(d/'recipe.json')['stream']
        samp=torch.as_tensor(stream,device='cuda')
        # 2 stage boundaries reset optimizer by design. The last interval must restore moments.
        for start,stop,begin,n in [(2048,2304,2048,4096),(6144,6528,6144,6144),(10240,12288,6144,6144)]:
            guard=safety()
            assert left()>5800 and not (X/'PAUSE').exists()
            f=D/'checkpoint-check'/str(s)/f'{stop}.json'
            if f.exists():
                item=js(f)
                assert item['target']==fh(d/f'{stop}.pt')and item['script']==fh('training_check.py')
                items.append(item);continue
            tic=time.perf_counter()
            fit.seed_all(s)
            net=fit.build('flat').cuda()
            saved=fit.previous(d,start,'cuda')
            net.load_state_dict(saved['weights'])
            torch.set_rng_state(saved['rng'].cpu())
            torch.cuda.set_rng_state(saved['cuda'].cpu())
            opt=torch.optim.AdamW(net.parameters(),lr=.0015,fused=True)
            if start>begin:opt.load_state_dict(saved['adam'])
            net.train()
            for u in range(start,stop):
                opt.param_groups[0]['lr']=.00015+.000675*(1+math.cos(math.pi*(u-begin)/(n-1)))
                opt.zero_grad(set_to_none=True)
                x=samp[u]
                loss=net(*(t[x]for t in data))
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
                opt.step()
            expected=fit.previous(d,stop,'cuda')
            values=same(net.state_dict(),expected['weights'])
            moments=same(opt.state_dict(),expected['adam'])
            assert torch.equal(torch.get_rng_state(),expected['rng'].cpu())
            assert torch.equal(torch.cuda.get_rng_state(),expected['cuda'].cpu())
            item=dict(seed=s,start=start,end=stop,source=fh(d/f'{start}.pt'),target=fh(d/f'{stop}.pt'),script=fh('training_check.py'),weights=values,optimizer_scalars=moments,stream=sha(stream[start:stop].astype('<i4').tobytes()),seconds=time.perf_counter()-tic)
            put(f,item);items.append(item)
            print(now(),s,start,stop,'reproduced',values,moments,round(item['seconds'],2),flush=True)
            state('verification','checkpoint',f'{s} {stop} rebuilt in RAM, no new weights',None)
    print(put('restoration-verified.json',dict(receipts=table('training-restore',items),replayed_updates=sum(t['end']-t['start']for t in items),matched=len(items))))
if __name__=='__main__':
    mode=sys.argv[1]
    with job('recheck-'+mode):
        if mode=='training':audit_training()
        else:
            assert mode=='restore'
            recovery(js('plan.json')['seeds'])
