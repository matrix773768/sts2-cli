"""Matched sparse endpoint nets, no planner or trajectory information in forward()."""
from samples5 import *
import torch
from torch import nn
import torch.nn.functional as F
WIDTH,H2,D=48,32,65536
DEVICE='cuda'
SCHEMA=0x050302
SCALE=[8.,24.]
def expand(first,length):
    j=np.cumsum(np.r_[0,length])
    return np.repeat(first-j[:-1],length)+np.arange(j[-1]),j
def mask5(codes,arch):
    if arch=='base':return codes<32768
    if arch=='anon':return codes&16384==0
    if arch=='full':return np.ones(len(codes),bool)
    raise ValueError(arch)
def tensor(x,dtype=torch.float32):
    return torch.as_tensor(x,dtype=dtype,device=DEVICE)
class Corpus:
    def __init__(self,names,arch,limit=0):
        self.groups=[];self.refs=[];self.n=[];self.length=[0];self.a=[];self.b=[]
        self.hist=np.zeros(D,np.int64)
        self.flags=[];self.rows=[]
        used=set()
        for name in names.split(','):
            k=0
            for part in get(f'data/{name}/parts.json')['parts']:
                m,(lengths,kinds,v,f)=chunk(part)
                assert lengths.sum()==len(kinds)
                assert np.isfinite(v).all() and abs(v).max()<256, (part, abs(v).max())
                codes=(kinds&65535).astype(np.int32)
                use=mask5(codes,arch)
                codes=codes[use];self.hist+=np.bincount(codes,minlength=D)
                ends=np.r_[0,np.cumsum(use,dtype=np.int32)][np.cumsum(lengths)]
                add=0;n=0
                for j,g in enumerate(m):
                    domain,world,entry,idx,room,_,items=g
                    if limit and k>=limit:break
                    assert (domain,world,entry,idx)not in used
                    used.add((domain,world,entry,idx))
                    self.groups.append(g);self.refs.append([part,j])
                    self.n.append(len(items));k+=1
                    for _,c,_,end,loss,y,z,_ in items:
                        self.rows.append([c,end,loss,sum(y)/len(y),sum(z)/max(1,len(z)),int(domain>0)])
                    n+=len(items)
                if n:
                    add=ends[n-1]
                    off=self.length[-1]
                    self.length.extend(ends[:n]+off)
                    self.a.append(tensor(codes[:add],torch.int32));self.b.append(tensor(v[use][:add]))
                    self.flags.append(f[:n])
                if limit and k>=limit:break
        self.flags=np.concatenate(self.flags);self.length=np.asarray(self.length,dtype=np.int64)
        self.cnt=len(self.n);self.n=np.array(self.n);self.off=np.cumsum(np.r_[0,self.n])
        self.data=tensor(np.array(self.rows,np.float32))
        self.a=torch.cat(self.a);self.b=torch.cat(self.b)
        worlds=Counter(g[1]for g in self.groups)
        w=np.array([worlds[g[1]]**-.5 for g in self.groups]);w/=w.mean()
        self.w=tensor(w);self.worlds=set(worlds)
        print(names,arch,self.cnt,len(self.rows),int(self.length[-1]),len(self.worlds))
    def batch(self,ids):
        ix,starts=expand(self.off[ids],self.n[ids])
        links,off=expand(self.length[ix],self.length[ix+1]-self.length[ix])
        links=tensor(links,torch.long)
        return (self.a[links],self.b[links],tensor(off,torch.int32)),self.data[tensor(ix,torch.long)],tensor(np.repeat(np.arange(len(ids)),self.n[ids]),torch.long),tensor(self.n[ids]),self.w[tensor(ids,torch.long)]
class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.table=nn.Parameter(torch.randn(D,WIDTH)*.013)
        self.bias=nn.Parameter(torch.zeros(WIDTH))
        self.hidden=nn.Linear(WIDTH,H2);self.out=nn.Linear(H2,3)
    def forward(self,a,b,off):
        v=F.embedding_bag(a,self.table,off,mode='sum',per_sample_weights=b,include_last_offset=True)
        z=self.out(F.relu(self.hidden(F.relu(v+self.bias))))
        return torch.cat([F.softplus(z[:,:2])*z.new_tensor(SCALE),z[:,2:]],1)
    def export5(self,arch,hist):
        mode=['base','full','anon'].index(arch)
        data=struct.pack('<8s5I2f',b'N5PAID01',SCHEMA,mode,D,WIDTH,H2,*SCALE)
        weight=self.table.detach().cpu().numpy().copy()
        weight[hist==0]=0.
        return data+weight.astype('<f').tobytes()+b''.join(v.detach().cpu().numpy().astype('<f').tobytes()for v in [self.bias,self.hidden.weight.T,self.hidden.bias,self.out.weight.T,self.out.bias])
def output(net,batch):
    mat,y,owner,n,w=batch
    p=net(*mat)
    c,e,dead,yp,yd,f=y.T
    paid=(1-e)*(p[:,0]*(1-f)+p[:,1]*f)
    risk=f*((1-e)*p[:,2].sigmoid()+dead*e)
    score=c+paid+128*risk
    return p,paid,risk,score
def loss5(net,x):
    _,y,idx,n,w=x
    p,paid,risk,score=output(net,x)
    c,e,dead,yp,yd,f=y.T
    abs5=(paid-yp)/(8+16*f)
    err=(score-(c+yp+128*yd))/(8+48*f)
    mean=torch.zeros_like(n).index_add_(0,idx,err)/n
    pair=2*(err-mean[idx]).square()
    death=F.binary_cross_entropy_with_logits(p[:,2],yd,reduction='none')*f*(1-e)
    weight=(w/n)[idx]
    return ((abs5.square()+1.3*pair+1.4*death)*weight).sum()/len(n)
@torch.no_grad()
def predict5(net,v):
    net.eval();ys=[]
    for j in range(0,v.cnt,192):
        m,p,r,s=output(net,v.batch(np.arange(j,min(j+192,v.cnt))))
        ys.append(torch.stack([p,r,s],1).cpu().numpy())
    return np.vstack(ys)
def summary(v,pred):
    y=np.array(v.rows);a=y[:,5]==0
    score0=y[:,0]+y[:,3]+128*y[:,4]
    best=np.minimum.reduceat(score0,v.off[:-1])
    found=np.minimum.reduceat(np.where(pred[:,2]==np.repeat(np.minimum.reduceat(pred[:,2],v.off[:-1]),v.n),np.arange(len(y)),len(y)),v.off[:-1])
    s=score0[found]-best
    return [float(k)for k in (np.abs(y[a,3]-pred[a,0]).mean(),np.abs(y[~a,3]-pred[~a,0]).mean(),s[a[v.off[:-1]]].mean(),s[~a[v.off[:-1]]].mean(),np.mean((pred[~a,1]-y[~a,4])**2))]
def train(dest,arch,seed,sets,test,epochs,batch,lr,limit=0):
    guard();seed,epochs,batch,lr,limit=int(seed),int(epochs),int(batch),float(lr),int(limit)
    np.random.seed(seed);torch.manual_seed(seed);torch.cuda.reset_peak_memory_stats()
    torch.backends.cuda.matmul.allow_tf32=False
    npgen=np.random.default_rng(seed)
    t=elapsed()
    a=Corpus(sets,arch,limit);v=Corpus(test,arch)
    assert not a.worlds&v.worlds
    net=Net().to(DEVICE)
    with torch.no_grad():net.table[tensor(a.hist==0,torch.bool)]=0.
    opt=torch.optim.AdamW(net.parameters(),lr=lr,weight_decay=.01,fused=True)
    info=dict(arch=arch,seed=seed,sets=sets,test=test,epochs=epochs,batch=batch,lr=lr,limit=limit,
       model=[D,WIDTH,H2],scale=SCALE,torch=torch.__version__,schema=SCHEMA,read=elapsed()-t,
       support=int((a.hist>0).sum()),steps=[])
    save('weights/'+dest+'/train.json',info)
    save('weights/'+dest+'/hist.gz',a.hist.astype('<i4').tobytes())
    torch.cuda.synchronize()
    for ep in range(epochs):
        t0=elapsed()
        net.train();order=npgen.permutation(a.cnt)
        opt.param_groups[0]['lr']=lr*min(1.,0.15+1.65*(epochs-ep-1)/epochs)
        ls=torch.tensor(0.,device=DEVICE)
        for j in range(0,a.cnt,batch):
            x=a.batch(order[j:j+batch]);opt.zero_grad(set_to_none=True)
            loss=loss5(net,x);loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),3.)
            opt.step();ls+=loss.detach()*len(x[3])
        loss=float(ls)/a.cnt;dt=elapsed()-t0
        check=ep==0 or ep+1==epochs or (ep+1)%4==0
        rec=dict(epoch=ep+1,seconds=dt,loss=loss)
        if check:
            pred=predict5(net,v);rec.update(val=summary(v,pred))
            print(ep+1,round(loss,4),[round(z,4)for z in rec['val']],round(dt,3),flush=True)
        info['steps'].append(rec)
    w=net.export5(arch,a.hist)
    info.update(sha=save('weights/'+dest+'/model.bin',w),wall=elapsed()-t,mem=torch.cuda.max_memory_allocated(),reserve=torch.cuda.max_memory_reserved())
    save('weights/'+dest+'/pred.gz',pred.astype('<f').tobytes())
    save('weights/'+dest+'/meta.json',info)
    print('done',dest,info['mem'],round(info['wall'],2))
if __name__=='__main__':train(*sys.argv[1:])
