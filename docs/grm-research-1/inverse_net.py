"""Neural ranking of valid inverse branches. No length or latent shape supplied."""
from inverse_domain import *
from flat import seed_all,torch,nn,F
from guide import candidate_values
def expand_intervals(v,lo,hi):
    a=lo[:,None];b=hi[:,None]
    dest=v.clamp_min(1)
    infinity=hi.new_tensor(LARGE)
    # int32 bounds, LARGE is larger than every reachable product/offset here.
    ll=torch.stack(((a-v).relu(),torch.div(a+dest-1,dest,rounding_mode='floor'),(v-b).relu(),torch.where(a>0,a+v,0)),2).flatten(1,2)
    uh=torch.where(b>=LARGE,infinity,b-v)
    mh=torch.where(v==0,torch.where(a==0,infinity,-1),torch.where(b>=LARGE,infinity,torch.div(b,dest,rounding_mode='floor')))
    hh=torch.stack((uh,mh,torch.where(a==0,infinity,v-a),(b+v).clamp_max(LARGE)),2).flatten(1,2)
    return ll,hh
class Peel(nn.Module):
    def __init__(self,kind='learn',width=40):
        super().__init__()
        self.kind=kind
        def add(k,v):self.register_buffer(k,torch.as_tensor(v,dtype=torch.long))
        add('i',ix[::4,0].copy());add('j',ix[::4,1].copy())
        add('tag',np.repeat(FORM,4))
        add('bits',BIT);add('cost',(FORM>0).astype(np.int32)+1)
        add('op',np.tile(np.arange(4),len(BIT)))
        add('nb',np.array([n.bit_count() for n in range(256)]))
        if kind in ('fixed','cohere','random'):return
        self.embed=nn.Embedding(5,6)
        self.code=nn.Embedding(4,6)
        self.per=nn.Sequential(nn.Linear(14,width),nn.SiLU(),nn.Linear(width,width),nn.SiLU())
        self.local=nn.Sequential(nn.Linear(width*2+12,width),nn.SiLU(),nn.Linear(width,width),nn.SiLU())
        self.head=nn.Sequential(nn.Linear(width*2,width),nn.SiLU(),nn.Linear(width,1))
    def atoms(self,x):
        a=x[:,self.i];b=x[:,self.j]
        return torch.cat([x,torch.stack((a+b,a*b,(a-b).relu(),(b-a).relu()),2).flatten(1,2)],1)
    def conditions(self,x,lo,hi,used):
        v=self.atoms(x)
        allowed=(used[:,None]&self.bits)==0
        ll,hh=expand_intervals(v,lo,hi)
        valid=allowed & (self.nb[used][:,None]+self.cost<6)
        possible=valid[:,:,None].expand(-1,-1,4).flatten(1,2)&(ll<=hh).all(2)
        return v,allowed,ll,hh,possible
    def order(self,v,lo,hi,ll,hh,possible):
        # Dead paths are masked from all pooling.
        a=v[:,:,None].expand(-1,-1,4,-1).flatten(1,2).float()
        b=lo[:,None].expand_as(a).float();c=hi[:,None].expand_as(a).float()
        if self.kind=='random':return torch.rand_like(possible.float())
        if self.kind=='fixed':
            return (-self.tag.gt(0).float()-.01*self.op.float())[None].expand_as(possible)
        if self.kind=='cohere':
            u=a-a.mean(-1,keepdim=True);w=b-b.mean(-1,keepdim=True)
            score=((u*w).mean(-1)/((u.square().mean(-1)*w.square().mean(-1)).clamp_min(1e-9).sqrt())).abs()
            return 3*score+.4*(a==b).float().mean(-1)-.5*self.tag.gt(0).float()
        l=ll.float();u=hh.float()
        vct=torch.stack((a.log1p(),b.log1p(),c.clamp_max(1e5).log1p(),l.log1p(),u.clamp(0,1e5).log1p(),(a==0).float(),(b==0).float(),(a==b).float(),(a>b).float(),(b==c).float(),(l==0).float(),(u==0).float(),(u>=LARGE).float(),(l==u).float()),-1)
        h=self.per(vct)
        hints=torch.cat((self.embed(self.tag),self.code(self.op)),-1)[None].expand(len(v),-1,-1)
        summary=self.local(torch.cat((h.mean(2),h.amax(2),hints),2))
        ctx=summary.masked_fill(~possible.unsqueeze(2),-1e4).amax(1,keepdim=True)
        ctx=ctx.masked_fill(~possible.any(1)[:,None,None],0.)
        return self.head(torch.cat((summary,ctx.expand_as(summary)),2)).squeeze(-1)
    def rank(self,x,lo,hi,used):
        v,allowed,ll,hh,possible=self.conditions(x,lo,hi,used)
        score=self.order(v,lo,hi,ll,hh,possible)
        return score.masked_fill(~possible,-1.e7),v,allowed,ll,hh,possible
    def forward(self,x,lo,hi,used):
        return self.rank(x,lo,hi,used)[0]
def packet(r,b,n,top,role,wide,device):
    return tuple(torch.as_tensor(v,device=device)for v in synth(r,b,n,top,role,wide))
def update(model,opt,batch):
    opt.zero_grad(set_to_none=True)
    score=model(*batch[:-1])
    loss=F.cross_entropy(score,batch[-1])
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
    opt.step()
    return torch.stack((loss.detach(),(score.argmax(1)==batch[-1]).float().mean()))
def pilot():
    seed_all(45789)
    d='cuda';r=np.random.default_rng(123779)
    model=Peel('learn').to(d)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,fused=True)
    modes=[(32,4,'source',16),(48,4,'source',16),(48,5,'extend',32)]
    notes=[]
    for b,top,role,n in modes:
        torch.cuda.reset_peak_memory_stats()
        for i in range(12):
            data=packet(r,b,n,top,role,False,d)
            out=model.rank(*data[:-1])
            assert out[-1][torch.arange(b,device=d),data[-1]].all()
            x,y,z,used,target=[a.cpu().numpy()for a in data]
            a=all_atoms(x)
            assert np.array_equal(out[1].cpu().numpy(),a)
            for j in range(4):
                lo,hi=inverse(y[:,None],z[:,None],a,j)
                assert np.array_equal(out[3][:,j::4].cpu().numpy(),lo)
                assert np.array_equal(out[4][:,j::4].cpu().numpy(),hi)
            update(model,opt,data)
        torch.cuda.synchronize();s=time.perf_counter()
        q=[update(model,opt,packet(r,b,n,top,role,False,d))for i in range(120)]
        loss,top1=torch.stack(q).mean(0).tolist()
        assert np.isfinite(loss)and loss<50
        note=dict(batch=b,top=top,role=role,shots=n,loss=loss,accuracy=top1,peak=torch.cuda.max_memory_allocated(),rate=120/(time.perf_counter()-s))
        notes.append(note);print(note,flush=True)
    put('inverse-pilot.json',notes)
if __name__=='__main__':
    with job('inverse-net-check'):pilot()
