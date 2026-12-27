"""Fit both arms with exactly the same menu masks, initialization and schedule."""
from data3 import *
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import model1 as f
from model1 import torch

def assemble(name,gen,chain):
    cfg=config(name)
    arms=['F'+gen,'G'+gen+(chain if gen=='3' else '')]
    src=rows(name)
    for arm in arms:
        d=OUT/name/arm
        w,teacher=recipe(name,arm)
        spec=get(d/'spec.json')
        assert spec['fingerprint']==verify_weight(w) and spec['teacher']==(w if teacher else 'cheap10')
        assert spec['bank']==pin(OUT/name/'bank/receipt.json') and spec['exe']==pin(executable(BUILD))
        for v,h in get(d/'receipt.json')['files'].items():assert h==digest(d/v)
    root=OUT/name/'bank'
    capacity=get(root/'receipt.json')['counts']['label_rows']
    X=np.empty((capacity,357),'f4')
    y=np.empty((capacity,2),'f4')
    fees=np.empty(capacity,'f4')
    groups=[];resources=[];ids=[];masks=[]
    pos=0
    stats=Counter()
    for k in range(cfg['workers']):
        mem=np.memmap(root/f'{k}.f32',dtype='<f4',mode='r').reshape(-1,373)
        i=0
        for b,l,r in zip(*(readlog(OUT/name/op,k) for op in ['bank',*arms]),strict=True):
            idx=b['index']
            assert l['index']==r['index']==idx and l['M']==r['M']
            start=pos
            prev=-1
            for a,u,v in zip(b['F'],l['F'],r['F'],strict=True):
                assert u[:7]==v[:7]==a
                m,j=a[:2]
                if m!=prev:
                    if pos>start:groups.append((start,pos-start,src[idx]['split']))
                    prev=m;start=pos
                if len(u)==7:
                    assert not b['M'][m][9] or a[6]
                    continue
                h=mem[i];i+=1
                if min(u[7:]+v[7:])<0:
                    masks.append([idx,m,j,int(min(u[7:])<0),int(min(v[7:])<0)])
                    stats['missing_anchor']+=int(j==0)
                    stats['missing_G1']+=int(j==b['M'][m][-1])
                    continue
                assert len(u)==len(v)==7+cfg['tickets']
                if start==pos:
                    resources.append(np.r_[h[16:56],h[:16]])
                    ids.append([idx,m])
                X[pos]=h[16:]
                y[pos]=[sum(u[7:])/cfg['tickets'],sum(v[7:])/cfg['tickets']]
                fees[pos]=a[4]
                pos+=1
            if pos>start:groups.append((start,pos-start,src[idx]['split']))
        assert i==len(mem)
    assert pos+len(masks)==capacity and len(groups)==len(ids)
    assert np.isfinite(X[:pos]).all()
    stats.update(kept=pos,menus=len(groups),masked=len(masks),different=int(np.sum(y[:pos,0]!=y[:pos,1])))
    train=np.array([k==0 for _,_,k in groups])
    starts,nums,_=np.array(groups).T
    assert pos==sum(nums)
    owners=np.repeat(np.arange(len(groups)),nums)
    mask=train[owners]
    xx=X[:pos][mask]
    norm=f.scale(xx)
    keep=np.ptp(xx,0)>0
    live=xx[:,136:336].reshape(-1,40)[xx[:,336:341].reshape(-1)>0]
    keep[136:336]=np.tile(np.ptp(live,0)>0,5)
    keep[336:341]=True
    norm[1,~keep]=np.inf
    stats.update(fit=int(mask.sum()),fit_menus=int(train.sum()),tune_menus=int((~train).sum()))
    print(arms,'paired',stats,flush=True)
    index=dict(masks=masks,stats=stats,constant=np.flatnonzero(~keep).tolist(),norm=sha(norm.tobytes()),
               bank=pin(root/'receipt.json'),label_sha={op:pin(OUT/name/op/'receipt.json') for op in arms},
               data=sha(np.array(ids).tobytes()+np.array(groups).tobytes()))
    return X[:pos],y[:pos],fees[:pos],np.array(resources),starts,nums,train,norm,index,arms

def run(name,gen,chains):
    cfg=config(name)
    guard()
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    dev='cuda'
    assert torch.cuda.is_available()
    steps=cfg.get('steps',160)
    for chain in chains:
        t0=time.perf_counter()
        seed=cfg.get('seeds',{'s':66305})[chain]
        x,y,fee,resource,starts,nums,train,norm,index,ops=assemble(name,gen,chain)
        pair=save(f'{name}/paired{gen}{chain}.json',index)
        X,Y,P=[torch.tensor(u,device=dev) for u in [x,y,resource]]
        tr=np.flatnonzero(train); va=np.flatnonzero(~train)
        vi=np.concatenate([np.arange(starts[j],starts[j]+nums[j]) for j in va])
        offsets=list(zip(np.cumsum(np.r_[0,nums[va][:-1]]),nums[va]))
        first=None
        for a,op in enumerate(ops):
            dest=(('pilot/' if name=='scout' else '')+op[:2]+chain)
            d=OUT/dest
            d.mkdir()
            torch.cuda.reset_peak_memory_stats()
            torch.manual_seed(seed)
            rng=np.random.default_rng(seed)
            mo=f.Price('C',norm).to(dev)
            init=sha(b''.join(v.cpu().numpy().tobytes() for v in mo.state_dict().values()))
            opt=torch.optim.AdamW(mo.parameters(),lr=.002,weight_decay=.0005)
            batch=hashlib.sha256()
            losses=[];log=[]
            t1=time.perf_counter()
            for j in range(1,steps+1):
                sel=tr[rng.integers(0,len(tr),384)]
                n=nums[sel];ii=rng.integers(0,n)
                jj=(ii+rng.integers(1,np.maximum(n,2)))%n
                ix=np.r_[starts[sel]+ii,starts[sel]+jj,sel]
                batch.update(ix.tobytes())
                ix=torch.tensor(ix,device=dev)
                ids=ix[:768]
                b=X[ids]
                target=Y[ids,a]
                err=(mo(b)-target)/8
                u,v=err.chunk(2)
                approx=(mo.resource(P[ix[768:]])*(b[:384,341:]-b[384:,341:])).sum(1)
                loss=err.square().mean()+2*(u-v).square().mean()+.25*((approx-target[:384]+target[384:])/8).square().mean()
                for g in opt.param_groups:g['lr']=.0025*(.1+.9*(1-j/steps))
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(mo.parameters(),5.0)
                opt.step()
                losses.append(loss.detach())
                if j%(steps//4)==0:
                    with torch.no_grad():
                        pred=torch.cat([mo(X[torch.tensor(ids,device=dev)]).clamp_min(0) for ids in np.array_split(vi,1+len(vi)//4096)]).cpu().numpy()
                    log.append(dict(step=j,loss=torch.stack(losses).mean().item(),**f.evaluate(offsets,pred,y[vi,a],fee[vi])[0]))
                    losses=[]
            assert all(np.isfinite(r['loss']) for r in log)
            mo.cpu().eval()
            mo.export(d/'C.bin')
            buf=(d/'C.bin').read_bytes()
            assert buf[:5]==b'NN01C'
            with (d/'C.pt').open('xb') as out:torch.save(dict(arm='C',state=mo.state_dict()),out)
            digest3=save(d/'PC.bin',b'NN2PC'+buf[5:])
            teacher=get(f'{name}/{op}/spec.json')
            result=dict(sha=digest3,target='remaining gross HP paid before settlement, pending chance, infinite HP',
                teacher=teacher,features='NN2PC,357,static40,mask constant from fit only',paired=pair,seed=seed,steps=steps,init=init,
                batches=batch.hexdigest(),norm=index['norm'],selection='fixed final',chain=chain,generation=gen,log=log,
                torch=str(torch.__version__),vram=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved(),
                seconds=time.perf_counter()-t1)
            if first:assert [result[k] for k in ('init','batches','norm','paired')]==[first[k] for k in ('init','batches','norm','paired')]
            else:first=result
            save(d/'model.json',result)
            assert verify_weight(dest)==digest3
            print(dest,digest3[:12],log[-1],result['seconds'],result['vram'],flush=True)
            del opt,mo
        del X,Y,P,x,y
        torch.cuda.empty_cache()
        print('pair seconds',time.perf_counter()-t0,flush=True)
if __name__=='__main__':run(*sys.argv[1:])
