"""Pure torch value graph. Witness module lives in the offline trainer."""
import torch,math
from torch import nn
import torch.nn.functional as F
from public11 import *
def mlp(i,w,o):return nn.Sequential(nn.Linear(i,w),nn.SiLU(),nn.Linear(w,o))
class Value(nn.Module):
    def __init__(self,arch='Hier',w=32,fixed=False,readback='all'):
        super().__init__()
        self.w=w;self.arch=arch;self.fixed=fixed;self.readback=readback
        self.tok=nn.Embedding(SIZE,10,padding_idx=0)
        self.zone=nn.Embedding(12,6,padding_idx=0)
        self.player=mlp(32,w,w)
        self.card=nn.Linear(10+6+14+10,w)
        self.mass=nn.Linear(w*3,w)
        if arch=='Full':
            self.qkv=nn.Linear(w,w*3)
        if arch!='Pool':
            self.relate=nn.Linear(w,w)
            self.write=nn.Linear(w,w)
        self.glue=mlp(3*w+32,2*w,w)
        self.ask=mlp(3+w,w,w)
        self.ans=mlp(w,w,3)
        if fixed:self.presets=mlp(w,w,21)
        self.zhead=mlp(2*w+3,w,12)
        self.hp=mlp(2*w+32+3+12,2*w,4)
    def encode(self,x,z):
        ids=x[:,:,0].long()
        zone=x[:,:,1].long()
        keep=ids!=0
        weights=x[:,:,2:3]
        z=z.clamp(-8,8)
        p=self.player(z)
        facts=torch.cat((x[:,:,2:15],x[:,:,19:]),2)
        facts=facts.clamp(-8,8)
        emb=torch.cat((self.tok(ids),self.zone(zone),facts,self.tok(x[:,:,15:19].long()).sum(2)*.5),2)
        a=F.silu(self.card(emb))
        # Four relation groups: threats, upcoming cards, other stock, effects.
        kind=torch.where(zone==1,0,torch.where(zone<=5,1,torch.where(zone<9,2,3)))
        groups=(kind.unsqueeze(1)==torch.arange(4,device=x.device)[None,:,None]).float()*weights.transpose(1,2)
        pool=torch.bmm(groups,a)*.15
        base=self.mass(torch.cat((pool[:,0],pool[:,1],p),1))
        if self.arch=='Hier':
            local=torch.gather(pool,1,kind[:,:,None].expand(-1,-1,self.w))
            a=a+F.silu(self.relate(a)+self.write(local)+base[:,None,:])
        if self.arch=='Full':
            q,k,v=self.qkv(a).chunk(3,-1)
            m=torch.bmm(q,k.transpose(1,2))/math.sqrt(self.w)
            b=torch.bmm(m.masked_fill(~keep[:,None,:],-10000).softmax(-1),v)
            a=a+F.silu(self.relate(b)+self.write(a)+base[:,None,:])
        total=torch.bmm(weights.transpose(1,2).clamp(max=6),a).squeeze(1)*.1
        g=self.glue(torch.cat((z,total,a[:,0],p),1))
        return a,g,keep
    def forward(self,x,z,q,mask=False,override=None):
        z=z.clamp(-8,8)
        a,g,keep=self.encode(x,z)
        scaled=q*q.new_tensor([.1,.1,1.])
        req=self.ask(torch.cat((scaled,a[:,0:1].expand(-1,q.shape[1],-1)),2))
        weights=torch.bmm(req,a.transpose(1,2))/math.sqrt(self.w)
        u=F.silu(req+g[:,None]+torch.bmm(weights.masked_fill(~keep[:,None,:],-1e4).softmax(-1),a))
        r=self.presets(g).view(-1,7,3) if self.fixed else self.ans(u)
        f=torch.cat((r[:,:,:1].sigmoid(),r[:,:,1:]),2)
        trans=f if override is None else override
        p=trans.mean(1)
        aux=u.mean(1)
        if mask or self.readback=='off':p=p*0;aux=aux*0
        elif self.readback=='numbers':aux=aux*0
        v=torch.cat((g,aux,p),1)
        process=self.zhead(v)
        y=self.hp(torch.cat((v,z,process if self.readback!='off' else process*0),1))
        mu=z[:,:1]+y[:,:2]
        var=F.softplus(y[:,2:]-2.5)
        return mu,var,process,r,f,a,u
def online(m,x,z,q,mask=False):
    return m(torch.from_numpy(x),torch.from_numpy(z),torch.from_numpy(q),mask)
def load(rec,variant='stripped'):
    from lab11 import digest,H
    f=H/'models'/rec['file']
    assert digest(f)==rec['sha']
    m=Value(**rec['arch'])
    w=torch.load(f,weights_only=True,map_location='cpu')
    assert not any('witness'in k for k in w)
    m.load_state_dict(w,strict=True)
    return m.eval()
class Quotes:
    def __init__(self,m,mask=False):self.m=m;self.mask=mask;self.reset()
    def reset(self):
        self.counts=Counter();self.memo={};self.audit=None
    @torch.inference_mode()
    def prices(self,bs,deck,depth):
        from time import perf_counter_ns as tick
        a=tick();ct=self.counts
        ct['batches']+=1;ct['rows'+str(depth)]+=len(bs)
        # No masked positions, donor, stream or candidate IDs in the key.
        keys=[];new={}
        for b in bs:
            if b.get('terminal'):keys.append(None);ct['terminal']+=1;continue
            assert b['phase']=='PlayerTurnStart',b['phase']
            k=orjson.dumps(b,option=orjson.OPT_SORT_KEYS)
            keys.append(k)
            if k not in self.memo:new.setdefault(k,b)
        if new:
            x,z,q=pack(list(new.values()),ct)
            t=tick();mu,var,proc,raw,f,*_=online(self.m,x,z,q,self.mask)
            values=(mu[:,0]*80).tolist()
            ct['forward_ns']+=tick()-t
            assert all(math.isfinite(v) for v in values)
            self.memo.update(zip(new,values));ct['unique']+=len(new)
        values=[b['hp']if k is None else self.memo[k]for k,b in zip(keys,bs)]
        ct['quote_ns']+=tick()-a
        if self.audit is not None:self.audit.append((depth,bs,values))
        return values
