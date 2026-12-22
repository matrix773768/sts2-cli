"""Fixed 32,768-step exploratory inverse ranking recipe and resumable checkpoints."""
from inverse_search import *
import math
STEPS=[512,2048,8192,16384,32768]
def where(tag,seed):
    assert tag in ('learn','extend','wide','short')
    return D/'inverse-fit'/tag/str(seed)
def load(tag,seed,step,d='cuda',full=False):
    dst=where(tag,seed)
    j=js(dst/'recipe.json')
    assert all(fh(k)==v for k,v in j['source'].items())
    file=dst/f'{step}.pt'
    meta=js(file.with_suffix('.json'))
    assert fh(file)==meta['weights']
    checkpoint=torch.load(file,map_location=d,weights_only=True)
    model=Peel().to(d)
    model.load_state_dict(checkpoint['network'])
    if not full:return model.eval()
    opt=torch.optim.AdamW(model.parameters(),lr=.001,fused=True)
    opt.load_state_dict(checkpoint['opt'])
    torch.set_rng_state(checkpoint['rng'].cpu());torch.cuda.set_rng_state(checkpoint['gpu'].cpu())
    r=np.random.default_rng();r.bit_generator.state=meta['rng']
    return model,opt,r
def inspect(model,data):
    c,p,x,y=data
    model.eval()
    z=peel_batch(model,x[:,:,:16],y[:,:16],4)
    u=peel_score(data,z,16)
    model.train()
    return {s:[int(sum(u['query_ok'][[v[1]==s for v in c]])),sum(v[1]==s for v in c)] for s in ('source','transfer','deep')}
def fit(tag,seed,stop=32768,reserve=8100):
    assert stop in STEPS and not (X/'freeze.json').exists()
    d=where(tag,seed)
    seed_all(seed)
    r=np.random.default_rng(seed+190207)
    probe=evaluation(83425,4,10)
    b=48;top=5 if tag=='extend'else 3 if tag=='short'else 4
    role='extend' if top==5 else 'source';wide=tag=='wide'
    model=Peel().cuda()
    opt=torch.optim.AdamW(model.parameters(),lr=.001,fused=True)
    files=['inverse_domain.py','inverse_net.py','inverse_search.py','inverse_fit.py','numbers_io.py','flat.py','lab.py']
    put(d/'recipe.json',dict(seed=seed,tag=tag,source={k:fh(k)for k in files},steps=STEPS,batch=b,top=top,pool=role,wide=wide,params=sum(x.numel()for x in model.parameters()),shapes={k:len(np.unique(v[:,0])) for k,v in spec(top,role).items()}))
    start=max([int(f.stem)for f in d.glob('*.json')if f.stem.isdigit()]+[0])
    if start>=stop:return
    if start:model,opt,r=load(tag,seed,start,full=True)
    saved=start
    print(now(),tag,seed,start,stop,flush=True)
    torch.cuda.reset_peak_memory_stats()
    for j in range(start,stop,256):
        s=time.perf_counter();hist=Counter();measures=[]
        for i in range(j,j+256):
            n=[4,8,16,16,32][int(r.integers(5))]
            hist[n]+=1
            lr=.00008+.0007*(1+math.cos(math.pi*i/(STEPS[-1]-1)))
            opt.param_groups[0]['lr']=lr
            measures.append(update(model,opt,packet(r,b,n,top,role,wide,'cuda')))
        loss,top1=torch.stack(measures).mean(0).tolist()
        assert 0<=loss<20
        stage=j+256;elapsed=time.perf_counter()-s
        rate=256/elapsed
        row=dict(step=stage,elapsed=elapsed,rate=rate,lr=lr,loss=loss,top=top1,shots=dict(hist),health=safety(),memory=torch.cuda.max_memory_allocated())
        pause=left()<reserve or (X/'PAUSE').exists()
        if stage in STEPS or stage%2048==0 or pause:
            blob=io.BytesIO()
            torch.save(dict(network=model.state_dict(),opt=opt.state_dict(),rng=torch.get_rng_state(),gpu=torch.cuda.get_rng_state()),blob)
            file=d/f'{stage}.pt'
            put(file.with_suffix('.json'),dict(weights=put(file,blob.getvalue()),rng=r.bit_generator.state))
            saved=stage
        if stage in STEPS:
            row['dev']=inspect(model,probe)
            print(now(),tag,seed,stage,round(rate,2),round(loss,4),round(top1,3),row['dev'],flush=True)
        with (d/'progress.jsonl').open('ab')as fp:fp.write(raw(row)+b'\n')
        state('inverse-development',tag,'seed %d step %d saved %d'%(seed,stage,saved),math.ceil((stop-stage)/rate))
        if pause:return
if __name__=='__main__':
    with job('inverse-fit-'+sys.argv[1]+'-'+sys.argv[2]):fit(sys.argv[1],*map(int,sys.argv[2:]))
