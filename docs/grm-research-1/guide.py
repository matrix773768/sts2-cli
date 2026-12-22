"""Learn to rank legal arithmetic reductions on a set of numeric examples. No tree tag input."""
from numbers_io import *
from flat import seed_all,torch,nn,F
def candidate_values(x,i,j,m):
    left=x[:,i];right=x[:,j]
    # indices i,j address unordered pairs; de-duplicate loading per pair
    diff=left-right
    val=torch.stack((left+right,left*right,diff.relu(),(-diff).relu()),2).flatten(1,2)
    valid=(m[:,i]&m[:,j])[:,:,None].expand(-1,-1,4).flatten(1,2)
    return val,valid
def score_corr(a,b):
    a=a-a.mean(-1,keepdim=True);b=b-b.mean(-1,keepdim=True)
    return (a*b).sum(-1)/((a.square().sum(-1)*b.square().sum(-1)).clamp_min(1e-9).sqrt())
class Guide(nn.Module):
    def __init__(self,kind='profile',width=64):
        super().__init__()
        self.kind=kind
        for name,idx in zip(('i','j'),np.array(PAIRS).T):self.register_buffer(name,torch.tensor(idx,dtype=torch.long))
        self.register_buffer('typ',torch.arange(4).repeat(len(PAIRS)))
        self.register_buffer('which',torch.as_tensor(ix[:,:2]))
        if kind in ('correlation','random','match'):return
        self.per=nn.Sequential(nn.Linear(12,width),nn.SiLU(),nn.Linear(width,width),nn.SiLU())
        self.emb=nn.Embedding(4,8)
        self.local=nn.Sequential(nn.Linear(width*2+8,width),nn.SiLU(),nn.Linear(width,width),nn.SiLU())
        self.final=nn.Sequential(nn.Linear(width*2,width),nn.SiLU(),nn.Linear(width,1))
    def forward(self,x,y,mask):
        v,ok=candidate_values(x,self.i,self.j,mask)
        a=v.float();b=y[:,None].float().expand_as(v)
        fit=(a==b).float().mean(-1)
        err=(a.log1p()-b.log1p()).abs().mean(-1)
        closeness=fit-0.01*err
        if self.kind=='random':g=torch.rand_like(fit)
        elif self.kind=='match':g=closeness*5
        elif self.kind=='correlation':g=4*(score_corr(a,b)+.25*fit)
        else:
            # Masked values never affect the max pool.
            p=x[:,self.which[:,0]].float()
            q=x[:,self.which[:,1]].float()
            l=a.log1p();t=b.log1p();dist=(l-t).abs()
            rem=(b.remainder(a.clamp_min(1))==0)&(a>0)&(b>0)
            if self.kind=='raw':
                vct=torch.stack((l,t,p.log1p(),q.log1p())*3,-1)
            else:
                vct=torch.stack((l,t,p.log1p(),q.log1p(),dist,(a-b).abs().log1p(),(a==b).float(),(a<b).float(),(a==0).float(),(b==0).float(),rem.float(),(a==1).float()),-1)
            h=self.per(vct)
            vec=torch.cat((h.mean(2),h.amax(2),self.emb(self.typ)[None].expand(x.size(0),-1,-1)),dim=-1)
            z=self.local(vec)
            summary=z.masked_fill(~ok[:,:,None],-10000).amax(1,keepdim=True)
            if self.kind=='local':summary=summary*0.
            g=self.final(torch.cat([z,summary.expand_as(z)],-1)).squeeze(-1)
        return g.masked_fill(~ok,-1e8),v,closeness.masked_fill(~ok,-1e8)
def batch(r,bank,size,n,top,device):
    x,y,m,t=draw_states(r,bank,size,n,top)
    return tuple(torch.as_tensor(a,device=device)for a in (x,y,m,t))
def training_step(net,opt,buf):
    x,y,m,t=buf
    opt.zero_grad(set_to_none=True)
    score=net(x,y,m)[0]
    loss=F.cross_entropy(score,t)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
    opt.step()
    return torch.stack((loss.detach(),(score.argmax(-1)==t).float().mean()))
def pilot():
    seed_all(973)
    r=np.random.default_rng(173)
    z=training_bank()
    result=[]
    net=Guide('profile').cuda()
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    for b,n in [(64,16),(128,16),(128,32)]:
        torch.cuda.reset_peak_memory_stats()
        for i in range(12):training_step(net,opt,batch(r,z,b,n,4,'cuda'))
        torch.cuda.synchronize()
        t=time.time()
        v=[training_step(net,opt,batch(r,z,b,n,4,'cuda'))for i in range(125)]
        score=torch.stack(v).mean(0).tolist()
        res=dict(batch=b,shots=n,updates=125,speed=125/(time.time()-t),peak=torch.cuda.max_memory_allocated(),loss=score[0],top=score[1])
        print(res,flush=True);result.append(res)
    put('guide-pilot.json',result)
if __name__=='__main__':
    with job('guide-pilot'):pilot()
