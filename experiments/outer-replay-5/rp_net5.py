"""A conditional board model, plus a three-bin mixture for *predicted* handoff.
Only public features are admitted here. No archive / world identifiers, paths or RNG."""
from rp_vector4 import encode,DIM
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

ENEMIES=("AEONGLASS_BOSS","QUEEN_BOSS","TEST_SUBJECT_BOSS")
CONFIG=dict(steps=100,lr=.007,decay=.035,width=48,replicas=[61971,90427,113849],
           dropout=.17,fields=["z","win","paid_hp","paid_belt","paid_tail","paid_fairy"],
           dimensions=[DIM,DIM,6,5],bins=[0,1/3,2/3,1],
           phase=["standard","before_first_move","handoff"],joint_rank=".90*z12+.10*p12",
           alternate="identical input and examples through first; z only, no handoff or second supervision",
           mixture="mean of the two other opponents, predicted handoff distribution, no actual HP",
           loss="weighted BCE and MSE. world-balanced within each task. masks on conditional handoff and last")
torch.set_num_threads(1)


def features(public):
    # Remove slot identities from the branch shared with handoff states.
    assert "seed" not in public and "enemy" not in public and "marks" not in public
    p=dict(public,potions=[])
    full=encode(public,ENEMIES[0])[1]
    permanent=encode(p,ENEMIES[0])[1]
    n=len(p["cards"])
    scalar=[p["cap"]/150,n/50,sum(c["level"]>0 for c in p["cards"])/30,
            len(p["relics"])/30,sum(len(c["enchantments"]) for c in p["cards"])/8,len(p["tinker_history"])/5]
    res=resources(public["hp"],public["cap"],public["potions"],public["tail"],public["fairy"])
    return [permanent,full-permanent,scalar,res]


def resources(hp,cap,belt,tail,fairy):
    return [hp/150,hp/cap,len(belt)/4,float(tail),float(fairy)]


def pack(values):
    return [torch.as_tensor(np.array(x,dtype=np.float32)) for x in zip(*values,strict=True)]


class Strength(nn.Module):
    def __init__(self):
        super().__init__()
        w=CONFIG["width"]
        self.build=nn.Sequential(nn.Dropout(CONFIG["dropout"]),nn.Linear(DIM,w),nn.Tanh())
        self.belt=nn.Linear(DIM,8,bias=False)
        self.state=nn.Sequential(nn.Linear(w+6+8+5+3,w),nn.Tanh(),nn.Dropout(.1))
        self.out=nn.Linear(w+5,3*6)
        self.carry=nn.Linear(w+5,3*3*5)
        with torch.no_grad():
            self.out.bias.view(3,6)[:]=torch.tensor([-.4,-1.5,-2.,-3.5,-4.,-4.])
            self.carry.bias.view(3,3,5)[:]=torch.tensor([0.,0.,-4.,-5.,-5.])

    def core(self,build,bottles,scalars,res,phase):
        mask=torch.zeros_like(res[:,:3])
        mask[:,phase]=1
        h=self.state(torch.cat([build,scalars,bottles,res,mask],1))
        h=torch.cat([h,res],1)
        return self.out(h).view(-1,3,6),h

    def distribution(self,h,enemy):
        q=self.carry(h).view(-1,3,3,5)[torch.arange(len(h)),enemy]
        prob=q[:,:,0].softmax(-1)
        slots=q[:,:,1:].sigmoid()
        b=(slots[:,:,0]+torch.arange(3))/3
        return prob,torch.cat([b[:,:,None],slots[:,:,1:]],2)

    def before(self,batch,first):
        cards,pots,scalars,res=batch
        trunk=self.build(cards)
        bottle=self.belt(pots)
        output,h=self.core(trunk,bottle,scalars,res,1)
        which=torch.arange(len(h))
        actual=output.sigmoid()[which,first]
        pb,slots=self.distribution(h,first)
        next_res=torch.cat([slots[:,:,0:1]*scalars[:,None,:1],slots],-1)
        # Conditional on each *predicted* inheritance bin; names of future
        # items, last enemy and actual inheritance are inaccessible here.
        b2,h2=self.core(trunk.repeat_interleave(3,0),bottle.new_zeros((len(h)*3,8)),
            scalars.repeat_interleave(3,0),next_res.reshape(-1,5),2)
        score=(pb[:,:,None,None]*b2.sigmoid().reshape(len(h),3,3,6)).sum(1)
        mask=1.-F.one_hot(first,3).float()
        marginal=(score*mask[:,:,None]).sum(1)/2
        standardized=res.clone()
        standardized[:,0]=scalars[:,0]
        standardized[:,1]=1
        standardized[:,2]=res[:,4]/4
        all_std,_=self.core(trunk,torch.zeros_like(bottle),scalars,standardized,0)
        return dict(one=actual,two=marginal,per_enemy=score,standard=all_std.sigmoid(),inheritance=pb,
                    paid=(slots*pb[:,:,None]).sum(1),joint=actual[:,1:2]*marginal[:,:2])


def forward(models,batch,first):
    with torch.inference_mode():
        values=[m.eval().before(batch,first) for m in models]
        return {k:torch.stack([x[k] for x in values]).mean(0).numpy() for k in values[0]}


def state(net):
    return {k:v.detach().numpy().tolist() for k,v in net.state_dict().items()}


def recover(weights):
    net=Strength()
    net.load_state_dict({k:torch.tensor(v,dtype=torch.float32) for k,v in weights.items()},strict=True)
    return net.eval()


class Joint:
    def __init__(self,weights):
        self.models=[recover(v) for v in weights]
    def score(self,t):
        a=pack([features(t["public"])])
        idx=torch.tensor([ENEMIES.index(t["marks"][0]["enemy"])],dtype=torch.long)
        q=forward(self.models,a,idx)["joint"][0]
        return dict(z1=.90*float(q[0])+.10*float(q[1]),sd=0.,aux=q.tolist())
