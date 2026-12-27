"""Offline-only single-head inference export. Precommitted three-chain grid."""
from allocate4 import *
from design4 import *
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import model1 as f
from model1 import torch
MIX=['Rand','Focus','Raw','Same']
def normal():
    q=np.frombuffer((Z3/'G2a/PC.bin').read_bytes(),dtype='<f4',offset=5,count=714).copy().reshape(2,357)
    norm=q.copy()
    with np.errstate(divide='ignore'):norm[1]=1/q[1]
    return norm,q
def pack_arm(arm,ms,base=None):
    original='Focus' if arm in ('Raw','Same') else arm
    receipt=read_arm(original)
    mlist=values(original)
    assert len(mlist)==receipt['menus']
    y=np.full(407788,np.nan,'f4')
    menus=[];masks=[];neg=0;single=0
    for mid,entries in mlist.items():
        assert ms[mid]['split']==0
        indices=[]
        for i,(_,_,_,ys) in entries.items():
            q=ms[mid]['f'][i][0]
            if q<0:
                assert not ys
                continue
            if -1 in ys or (arm in MIX and not np.isfinite(base[q])):
                masks.append([mid,i]);continue
            if arm in MIX:
                assert len(ys)==8
                search=sum(ys[::2])/4
                ordinary=sum(ys[1::2])/4
                target=search+.4*(float(base[q])-ordinary)
                if arm=='Raw':target=search
                if arm=='Same':target=.5*(float(base[q])+ordinary)
            else:target=sum(ys)/len(ys)
            assert not np.isfinite(y[q])
            y[q]=target
            neg+=int(target<0)
            indices.append(q)
        if indices:
            menus.append(indices)
            single+=int(len(indices)==1)
    data=np.zeros((len(menus),13),'i4')
    for k,ids in enumerate(menus):
        data[k,0]=len(ids);data[k,1:len(ids)+1]=ids
    meta=dict(arm=arm,menus=len(menus),rows=int(np.isfinite(y).sum()),negative=neg,masks=masks,single=single,
              ids=sha(data.tobytes()),targets=sha(y.tobytes()),receipt=pin(OUT/f'budget/{original}.json'))
    save(f'fit/{arm}.json',meta)
    print('pack',arm,meta['menus'],meta['rows'],neg,len(masks),flush=True)
    return y,data,meta

def sample(rng,pool,count):
    r=pool[rng.integers(0,len(pool),count)]
    n=r[:,0]
    i=rng.integers(0,n);j=(i+rng.integers(1,np.maximum(2,n)))%n
    z=np.arange(count)
    return np.stack([r[z,1+i],r[z,1+j]])
def train(arm,chain,cfg,norm,rawnorm,gpu,subset,base=None):
    dev='cuda'
    X,Y=gpu
    dest=arm+chain
    seed=cfg['seeds'][chain]
    steps=cfg['steps']
    d=OUT/dest;d.mkdir()
    torch.cuda.reset_peak_memory_stats()
    torch.manual_seed(seed)
    rng=np.random.default_rng(seed)
    mo=f.Price('C',norm).to(dev)
    mo.inv.copy_(torch.tensor(rawnorm[1],device=dev))
    init=sha(b''.join(v.cpu().numpy().tobytes() for v in mo.state_dict().values()))
    opt=torch.optim.AdamW(mo.parameters(),lr=.002,weight_decay=.0005)
    log=[];losses=[];h=hashlib.sha256();states=[]
    torch.cuda.synchronize()
    t1=stamp()
    for step in range(1,steps+1):
        if arm not in MIX:ids=sample(rng,subset,384)
        elif step<=2000:ids=sample(rng,base,384)
        else:ids=np.hstack([sample(rng,base,192),sample(rng,subset,192)])
        h.update(ids.tobytes())
        ix=torch.as_tensor(ids.ravel(),device=dev,dtype=torch.long)
        b=X[ix]
        if arm not in MIX or step<=2000:target=Y[int(arm not in MIX),ix]
        else:target=Y[batch_mode,ix]
        xx=b[:,16:]
        parent=torch.cat((b[:384,16:56],b[:384,:16]),1)
        err=(mo(xx)-target)/8
        u,v=err.chunk(2)
        approx=(mo.resource(parent)*(xx[:384,341:]-xx[384:,341:])).sum(1)
        loss=err.square().mean()+2*(u-v).square().mean()+.25*((approx-target[:384]+target[384:])/8).square().mean()
        for group in opt.param_groups:group['lr']=.0025*(.1+.9*(1-step/steps))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(mo.parameters(),5.)
        opt.step()
        losses.append(loss.detach())
        if step in (1000,2000,3000):
            value=torch.stack(losses).mean().item()
            assert np.isfinite(value)
            log.append(dict(step=step,loss=value,batch=h.hexdigest(),state=sha(b''.join(v.cpu().numpy().tobytes() for v in mo.state_dict().values()))))
            losses=[]
    torch.cuda.synchronize()
    tm=duration(t1,stamp())
    mo.cpu().eval()
    mo.export(d/'C.bin')
    buf=(d/'C.bin').read_bytes()
    assert buf[:5]==b'NN01C' and buf[5:5+714*4]==rawnorm.tobytes()
    with (d/'C.pt').open('xb') as out:torch.save(dict(arm='C',state=mo.state_dict()),out)
    digest4=save(d/'PC.bin',b'NN2PC'+buf[5:])
    result=dict(sha=digest4,target='remaining gross HP paid before settlement, pending chance, infinite HP',
        arm=arm,features='NN2PC,357,static40',seed=seed,steps=steps,init=init,log=log,chain=chain,clock=tm,
        torch=str(torch.__version__),vram=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved(),
        design=pin(OUT/'design.json'),fit=pin(OUT/f'fit/{arm}.json'),code=pin(HOME/'learn4.py'))
    if arm in MIX:
        assert log[:2]==get(f'B4{chain}/model.json')['log'][:2]
    save(d/'model.json',result)
    assert verify_weight(dest)==digest4
    print(dest,digest4[:12],log[-1]['loss'],tm['wall']/1e9,result['vram'],flush=True)
def run(arms):
    global batch_mode
    cfg=design()
    guard()
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    assert torch.cuda.is_available()
    ms=get('menus.gz')
    norm,rawnorm=normal()
    X=torch.tensor(np.array(features()),device='cuda')
    batch_mode=torch.tensor(([0]*192+[1]*192)*2,device='cuda')
    by,bgroup,_=pack_arm('B4',ms)
    for arm in arms:
        assert arm in STUDENTS
        requested='Focus' if arm in ('Raw','Same') else arm
        assert (OUT/f'budget/{requested}.json').is_file()
        y,groups,meta=pack_arm(arm,ms,by)
        Y=torch.tensor(np.stack((by,y)),device='cuda')
        for key in SEEDS:
            if (OUT/(arm+key)/'model.json').is_file():
                assert verify_weight(arm+key)
                continue
            train(arm,key,cfg,norm,rawnorm,(X,Y),groups,bgroup)
if __name__=='__main__':run(sys.argv[1:])
