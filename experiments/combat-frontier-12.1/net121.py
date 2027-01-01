"""Versioned, single-board public questions. No replay, dealer ids or pairing at inference."""
import net12 as net
from net12 import torch,nn,F,np
from functools import lru_cache
OPS=('maxDamage','minPaid','afterDown','paymentIfActive','paymentIfExpired',
    'defeated','returning','entry','stillReady','launch','stock','growth','joint','used','expiry','available','trigger')
SUBJECT=('','Strength','Weak','Frail','Vigor','DemonForm')
SCALE={'binary':1.,'damage':30.,'paid':20.,'pressure':30.,'power':5.}
def encode(q,origin):
    op=q['op'];s=q.get('subject','');unit=q['unit']
    a,b=q['target'],q['other']
    if a is not None and b==a:raise ValueError('ambiguous pair')
    return [a if a is not None else -1,b if b is not None else -1,1.,
        *[float(k==op)for k in OPS],*[float(k==s)for k in SUBJECT],
        *[float(k==unit)for k in SCALE],*[float(q['window']==k)for k in (0,1,2,4)],
        float(q['phase']=='C'),float(q.get('policy')=='forced wait'),q.get('limit',0)/3,q.get('block',0)/10,
        q.get('reserve',0)/3,*[float(k==origin)for k in 'CDM'],float(q.get('task')in ('R1','R2','R3','R4'))]
def deploy():
    def spec(t,op,h,u,s='',a=None,b=None,g=0,r=0,l=0,phase='D'):
        return dict(task=t,op=op,window=h,unit=u,subject=s,target=a,other=b,block=g,reserve=r,limit=l,phase=phase)
    # At C the incoming observation is D0. Shift the absolute M-before-End
    # deadlines accordingly. Backward accounting starts anew at the public cut.
    return [
        spec('R1','maxDamage',0,'damage',a=0,r=1,l=2),spec('R1','maxDamage',0,'damage',a=0,g=5,r=1,l=2),
        spec('R2','minPaid',1,'paid',a=0,l=2,phase='C'),
        spec('R3','afterDown',1,'pressure',a=0,b=1),
        spec('R4','paymentIfActive',1,'paid','Strength',a=0),
        spec('R4','paymentIfExpired',1,'paid','Weak',a=0),
        spec('Q5','afterDown',2,'pressure',a=0,b=1),
        spec('Q5','afterDown',4,'pressure',a=0,b=1),
        spec('Q5','returning',2,'binary',a=0),spec('Q5','entry',2,'binary',a=0),
        spec('Q5','defeated',2,'binary',a=0),spec('Q5','stillReady',2,'binary',a=0,b=1),
        spec('Q5','launch',2,'binary',a=0,b=1),
        *[spec('Q6','stock',h,'power',s)for h in (1,2,4)for s in SUBJECT[1:5]],
        spec('Q6','stock',1,'power','Strength',phase='C'),spec('Q6','growth',2,'power','Strength'),
        spec('Q6','trigger',2,'binary','Strength'),*[spec('Q6','joint',1,'binary',name,g=5,r=1,l=2)for name in ('Strength','Vigor','DemonForm')],
        spec('Q6','used',1,'binary','Vigor'),spec('Q6','available',1,'binary','Vigor'),
        spec('Q6','expiry',2,'binary','Weak'),spec('Q6','expiry',2,'binary','Frail')]
PUBLIC=deploy()
WIDTH=len(encode(PUBLIC[0],'C'))
class Model(net.Model):
    def __init__(self,enable=True):
        super().__init__(arch='Cross',mode='bound',process=True)
        self.enable=enable
        w=self.w
        self.register_buffer('public_templates',torch.tensor([encode(q,'C')for q in PUBLIC],dtype=torch.float32),persistent=False)
        self.decode121=net.mlp(WIDTH-3+2*w,2*w,w)
        self.answer121=net.mlp(w,w,3)
        self.bind121=net.mlp(w+3,w,w)
    def menu(self,x,q):
        # Anonymous observations are not deployable bindings. Exclude equal
        # projected descriptors conservatively even if the wire distinguishes them.
        temp=self.public_templates[None].expand(len(x),-1,-1).clone()
        i=q[:,16,2].long();j=q[:,17,2].long()
        enemies=x[:,:net.MAXT]
        desc=torch.cat((enemies[:,:,:3],enemies[:,:,4:]),2)
        same=(desc[:,:,None]==desc[:,None,:]).all(-1).sum(-1)==1
        valid=same&(enemies[:,:,1]==1)&(enemies[:,:,4]>0)&(enemies[:,:,8]==0)
        for k,idx in enumerate([i,j]):
            use=temp[:,:,k]>=0
            ok=valid.gather(1,idx.clamp(0,valid.shape[1]-1)[:,None])&(idx[:,None]<valid.shape[1])
            if k:ok=ok&(i!=j)[:,None]
            temp[:,:,k]=torch.where(use,idx[:,None].float(),-1.)
            temp[:,:,2]*=(~use|ok)
        return temp
    def response(self,prior,query,change=None):
        a=prior['a'];w=self.w
        def gather(idx):
            return a.gather(1,idx.long().clamp(min=0)[:,:,None].expand(-1,-1,w))*(idx>=0)[:,:,None]
        fields=torch.cat((query[:,:,3:],gather(query[:,:,0]),gather(query[:,:,1])),2)
        ask=self.decode121(fields)
        key=F.silu(ask+prior['g'][:,None])
        scores=self.answer121(key)
        ans=torch.cat((scores[:,:,:1].sigmoid(),scores[:,:,1:]),2)
        if change is not None:ans=ans+change
        used=self.bind121(torch.cat((key,ans),2))
        read=net.pool(used,query[:,:,2:3])
        return ans,scores,read
    def forward(self,x,z,q,mask=False,override=None,cut=False,query=None,change=None,dropped=False):
        prior=super().forward(x,z,q,mask,override,cut)
        if query is None:
            if not self.enable or mask:return prior
            query=self.menu(x,q)
        ans,scores,read=self.response(prior,query,change)
        prior.update(new=ans,logits=scores,query=query,read121=read)
        if not self.enable or dropped:return prior
        # Residual injection through the original shared process trunk.
        bound=prior['bound']+.35*read
        win=prior['win'];g=prior['g']
        stage=self.stage(torch.cat((win,g[:,None].expand_as(win),bound[:,None].expand_as(win)),2))
        parts=torch.cat((stage.flatten(1),prior['target'].sum(2).flatten(1)),1)
        tar=q[:,:,2].long().clamp(0,x.shape[1]-1)
        valid=(q[:,:,15:16]>0)&(x[:,:,1].gather(1,tar)[:,:,None]==1)
        core=prior['f']if override is None else override
        z=z.clamp(-8,8)
        price=self.value(torch.cat((g,bound,z,net.pool(core,valid),parts),1))
        prior.update(mu=z[:,:1]+price[:,:2],var=F.softplus(price[:,2:]-2.5),z=stage,bound=bound)
        return prior
def parent(seed,enable):
    from evidence12 import load
    m=load(f'KB_{seed}_full')
    torch.manual_seed(121000+seed)
    n=Model(enable)
    missing,unexpected=n.load_state_dict(m.state_dict(),strict=False)
    assert not unexpected and all('121.'in k for k in missing)
    return n
