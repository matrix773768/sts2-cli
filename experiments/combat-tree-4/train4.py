"""Fixed NNUE-5 representation. The trajectory and search scores never enter forward."""
from data4 import *
from learn5 import Net,expand,tensor,torch,F
def load(seed):
    weights([seed])
    payload=model(seed).read_bytes()
    n=Net()
    with torch.no_grad():
        k=36
        for p in [n.table,n.bias,n.hidden.weight.T,n.hidden.bias,n.out.weight.T,n.out.bias]:
            v=np.frombuffer(payload,'<f',p.numel(),k).copy().reshape(p.shape)
            p.copy_(torch.from_numpy(v));k+=4*p.numel()
        assert k==len(payload)
        assert n.export5('full',np.ones(65536))==payload
    return n.to('cuda')
class Matrix:
    def __init__(self):
        self.ids=[];self.w=[];self.sizes=[];self.total=0
    def append(self,file,n,use=None):
        sizes,ids,w=unpack(file,n)
        if use is not None:
            k=np.flatnonzero(np.repeat(use,sizes))
            ids,w,sizes=ids[k],w[k],sizes[use]
        assert np.isfinite(w).all()
        self.ids.append((ids&65535).astype('<i4'));self.w.append(w)
        self.sizes.append(sizes);self.total+=len(sizes)
    def finish(self):
        self.off=np.cumsum(np.r_[0,np.concatenate(self.sizes)])
        self.ids=tensor(np.concatenate(self.ids),torch.int32);self.w=tensor(np.concatenate(self.w))
        assert len(self.w)==self.off[-1]
    def inputs(self,ix):
        k,off=expand(self.off[ix],self.off[ix+1]-self.off[ix])
        kk=tensor(k,torch.long)
        return self.ids[kk],self.w[kk],tensor(off,torch.int32)
def replay(mat,small):
    lut=defaultdict(set)
    for f,j,domain in get('replay.gz'):
        if not small or f.endswith(('000','001')):lut[f].add(j)
    out=[[],[]]
    for f,ids in lut.items():
        v=get(B/(f+'.gz'))
        assert digest(B/(f+'.bin'))==v['binary']
        use=[]
        for j,(domain,world,i,k,room,n,rows)in enumerate(v['meta']):
            for _,c,_,done,death,ys,z,pi in rows:
                keep=j in ids and not done
                use.append(keep)
                if keep:out[int(domain>0)].append([sum(ys)/len(ys),sum(z)/max(1,len(z))])
        mat.append(B/(f+'.bin'),len(use),np.array(use))
    # File order follows the pinned maths -> nat2 replay list.
    assert list(lut)==sorted(lut)
    assert sum(map(len,out))==mat.total
    return [len(x)for x in out],tensor(np.array(out[0]+out[1],np.float32))
def read(src,small):
    m=Matrix()
    lens,targets=replay(m,small)
    index=[];y=[];info=get(src+'/info.json')
    for name in info['parts']:
        t=get(name+'.gz')
        assert digest(OUT/(name+'.bin'))==t['sha']
        n=m.total
        for no,i,j,weak,actual,cv,can in t['meta']:
            k=n if not can else n+1
            index.append((n,k,k if not can else n+2))
            d1=d2=0.
            if can:d1,d2=[q[1]for q in can]
            y.append((weak,actual,actual+info['alpha']*cv,int(bool(can)),d1,d2))
            n+=1+len(can)
        m.append(OUT/(name+'.bin'),n-m.total)
    m.finish();assert len(index)==info['counts']['live']
    print('loaded',lens,len(index),m.total,len(m.w))
    return SimpleNamespace(m=m,lens=lens,targets=targets,index=np.array(index),y=tensor(np.array(y,np.float32)))
def train(data,seed,arm,name,epochs,lr):
    rng=np.random.default_rng(seed);torch.manual_seed(seed)
    net=load(seed);opt=torch.optim.AdamW(net.parameters(),lr=lr,weight_decay=.002,fused=True)
    torch.cuda.reset_peak_memory_stats()
    t=elapsed();hist=[]
    ycol=0 if arm=='F'else 2 if arm in ('V','J','K')else 1
    rank=arm in ('Q','J','T','K')
    tilt=arm in ('T','K')
    assert arm in 'FRVQJTK'
    n=len(data.index);math,live=data.lens
    for ep in range(epochs):
        batch=rng.permutation(n)
        opt.param_groups[0]['lr']=lr*(1,.8,.45,.18)[ep]
        stats=torch.zeros(4,device='cuda')
        for j in range(0,n,128):
            chosen=batch[j:j+128]
            # All arms see the identical sample stream. Identical unselected
            # rows are processed without a gradient in the ablations.
            use=np.r_[rng.integers(0,math,48),math+rng.integers(0,live,48)]
            ix=np.r_[use,data.index[chosen].ravel()]
            v=net(*data.m.inputs(ix))
            old=data.targets[tensor(use,torch.long)]
            anchor=((v[:48,0]-old[:48,0])/8.).square().mean()+((v[48:96,1]-old[48:,0])/24.).square().mean()
            anchor+=1.4*F.binary_cross_entropy_with_logits(v[48:96,2],old[48:,1])
            obs=data.y[tensor(chosen,torch.long)]
            a,b,c=v[96:,0].reshape(-1,3).T
            raw=((a-obs[:,ycol])/8.).square().mean()
            eq=((b-a-obs[:,4])/8.).square()
            hard=((c-a-obs[:,5])/8.).square()
            pair=(obs[:,3]*(.5*(eq+hard) if tilt else eq)).mean()
            loss=raw+.42*anchor+(1.5*pair if rank else 0.)
            opt.zero_grad(set_to_none=True);loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(net.parameters(),2.);opt.step()
            stats+=torch.stack([loss.detach(),raw.detach(),pair.detach(),norm])*len(chosen)
        row=(stats/n).tolist()
        assert np.isfinite(row).all()
        blob=net.export5('full',np.ones(65536))
        assert len(blob)==model(seed).stat().st_size
        sha0=save(f'weights/{name}/'+('model.bin' if ep==epochs-1 else f'ep{ep+1}.bin'),blob)
        hist.append(dict(epoch=ep+1,metrics=row,sha=sha0,seconds=elapsed()-t))
    info=dict(arm=arm,seed=seed,source=digest(model(seed)),sha=sha0,epochs=epochs,lr=lr,steps=epochs*((n+127)//128),
        history=hist,elapsed=elapsed()-t,mem=torch.cuda.max_memory_allocated(),reserve=torch.cuda.max_memory_reserved(),torch=torch.__version__)
    save(f'weights/{name}/meta.json',info)
    print(name,info['steps'],round(info['elapsed'],2),[round(x,5) for x in row],info['mem'])
def run(src,arms,seedlist,prefix,epochs,lr):
    pins()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    t=elapsed();data=read(src,src.startswith('bench'))
    print('seconds',elapsed()-t)
    for seed in map(int,seedlist.split(',')):
        for a in arms:train(data,seed,a,prefix+a+str(seed),int(epochs),float(lr))
if __name__=='__main__':run(*sys.argv[1:])
