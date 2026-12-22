"""Resumable paired synthetic training and evaluation for steps on aggregates."""
from aggregate import *
from guide_fit import save,restore
import math
STAGES=(512,2048,8192,16384,32768,49152)
def model_dir(k,seed):
    assert k in ('packed','rich')
    return D/'agg-fit'/k/str(seed)
def model(k,seed,step,device='cuda',training=False):
    net=FoldGuide(k).to(device)
    if k=='transfer':
        old=restore('profile',seed,step,device)
        net.load_state_dict(old.state_dict())
        return net.eval()
    if k in ('match','correlation'):return net.eval()
    folder=model_dir(k,seed)
    recipe=js(folder/'recipe.json')
    assert all(fh(p)==v for p,v in recipe['source'].items())
    f=folder/f'{step}.pt'
    meta=js(f.with_suffix('.json'))
    assert meta['sha']==fh(f)
    weights=torch.load(f,map_location=device,weights_only=True)
    net.load_state_dict(weights['weights'])
    if not training:return net.eval()
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    opt.load_state_dict(weights['adam'])
    torch.set_rng_state(weights['rng'].cpu());torch.cuda.set_rng_state(weights['cuda'].cpu())
    s=np.random.default_rng();s.bit_generator.state=meta['stream']
    return net,opt,s
def subset(data,flavor,n):
    c,idx,x,y,ops=data
    p=ops[:,:n]
    obs=x[:,:,:4*n];z=y[:,:4*n]
    if flavor in ('min','max','sum','range'):p=np.full_like(p,['max','min','sum','range'].index(flavor))
    elif flavor=='duplicate':
        obs=np.repeat(x[:,:,:n],4,-1)
        z=np.repeat(y[:,:n],4,-1)
        p=np.zeros_like(p)
    else:assert flavor=='mix'
    return obs,readout(z,p),p
def measure(data,net,n,width,flavor,device):
    features,goal,ops=subset(data,flavor,n)
    paths,hit,q=infer(net,features,goal,ops,width,device)
    return correctness(data,features,goal,ops,paths,hit)
def summary(data,z):
    cases=data[0];rows=[]
    for size,split in sorted(set(r[:2]for r in cases)):
        k=[j for j,t in enumerate(cases)if t[:2]==(size,split)]
        rows.append(dict(size=size,split=split,n=len(k),fit=sum(z['hit'][k]>0),exact=sum(z['query_ok'][k]),correct=np.sum(z['num'][k]),mae=np.mean(z['mae'][k]),full_aggregate=np.sum(z['aggregate_ok'][k]),range_ok=np.sum(z['novel_op'][k])))
    return rows
def fit(k,seed,stop=49152,reserve=8100):
    assert stop in STAGES and not (X/'freeze.json').exists()
    d=model_dir(k,seed)
    seed_all(seed)
    b=96;r=np.random.default_rng(seed+989001)
    net=FoldGuide(k).cuda()
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    files='agg_run.py aggregate.py numbers_io.py guide_fit.py flat.py guide.py family_check.py numeric_search.py lab.py families.json'.split()
    put(d/'recipe.json',dict(kind=k,seed=seed,stages=STAGES,batch=b,source={p:fh(p)for p in files},params=sum(v.numel()for v in net.parameters())))
    start=max([int(v.stem)for v in d.glob('*.json')if v.stem.isdigit()]+[0])
    if start>=stop:return
    if start:net,opt,r=model(k,seed,start,training=True)
    data=aggregated_cases(861711,3,8)
    torch.cuda.reset_peak_memory_stats()
    print(now(),k,seed,start,stop,flush=True)
    saved=start
    for i in range(start,stop,512):
        s=time.perf_counter();losses=[];hist=Counter()
        for u in range(i,i+512):
            n=[4,8,16,16,32][int(r.integers(5))]
            hist[n]+=1
            lr=.00008+.0007*(1+math.cos(math.pi*u/(STAGES[-1]-1)))
            opt.param_groups[0]['lr']=lr
            losses.append(optimize(net,opt,batch_agg(r,b,n,'cuda')))
        loss,acc=torch.stack(losses).mean(0).tolist()
        assert 0<=loss<30
        step=i+512;sec=time.perf_counter()-s;speed=512/sec
        row=dict(step=step,seconds=sec,rate=speed,loss=loss,top=acc,lr=lr,distribution=dict(hist),health=safety(),gpu=torch.cuda.max_memory_allocated())
        stop_now=left()<reserve or (X/'PAUSE').exists()
        if step in STAGES or step%4096==0 or stop_now:
            save(d,step,net,opt,r);saved=step
        if step in STAGES:
            net.eval()
            v=measure(data,net,16,4,'mix','cuda')
            row['dev']=summary(data,v)
            net.train()
            print(now(),k,seed,step,round(loss,4),round(speed,2),[int(q['exact'])for q in row['dev']],flush=True)
        with open(d/'progress.jsonl','ab')as fp:fp.write(raw(row)+b'\n')
        state('aggregate-development',k,f'seed {seed} step {step} saved {saved}',round((stop-step)/speed))
        if stop_now:return
def setting(panel):
    if panel=='dev':return aggregated_cases(850013,10,16),['mix','max','sum','range','duplicate'],[4,8,16,32],[4]
    if panel=='curve':return aggregated_cases(850014,8,20),['mix'],[4,8,16,32],[4]
    if panel=='beam':return aggregated_cases(850015,8,20),['mix'],[8,16],[1,4,16]
    if panel=='broad':return aggregated_cases(850016,8,24,wide=True),['mix','min','sum','range'],[4,16,32],[4]
    raise AssertionError(panel)
def evaluate(k,seed,stage,panel,device='cuda'):
    seed_all(832)
    output=D/'agg-eval'/f'{panel}-{k}-{seed}-{stage}'
    if (output/'result.json').exists():return
    data,modes,ns,widths=setting(panel)
    net=model(k,seed,stage,device)
    c,p,x,y,o=data
    put(output/'info.json',dict(kind=k,seed=seed,step=stage,panel=panel,device=device,source=fh('agg_run.py'),cases=c,positions=p,x=sha(x.tobytes()),y=sha(y.tobytes()),operator=sha(o.tobytes())))
    t=time.perf_counter();rows=[]
    for mode in modes:
        for w in widths:
            for n in ns:
                dest=output/f'{mode}-{w}-{n}.npz'
                if dest.with_suffix('.json').exists():
                    note=js(dest.with_suffix('.json'))
                    assert note['sha']==fh(dest)
                else:
                    s=time.perf_counter()
                    z=measure(data,net,n,w,mode,device)
                    if dest.exists():assert np.array_equal(z['actions'],get_np(dest)['actions'])
                    else:save_np(dest,**z)
                    note=dict(sha=fh(dest),seconds=time.perf_counter()-s,health=safety(),values=summary(data,z))
                    put(dest.with_suffix('.json'),note)
                rows+=[dict(mode=mode,width=w,shots=n,**v)for v in note['values']]
                if mode=='mix'and n==16:print(now(),output.name,w,[int(q['exact'])for q in note['values']],flush=True)
    put(output/'result.json',rows)
    print('time',output.name,round(time.perf_counter()-t,1),flush=True)
def sequence(commands):
    for arg in commands:
        if left()<8300 or (X/'PAUSE').exists():break
        panel,k,seed,step,device=arg.split(',')
        with job('ag-'+arg.replace(',','-')):
            if panel=='fit':fit(k,int(seed),int(step))
            else:evaluate(k,int(seed),int(step),panel,device)
if __name__=='__main__':sequence(sys.argv[1:])
