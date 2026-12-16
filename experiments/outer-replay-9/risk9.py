"""Independent BV64 evaluation, controlled initialization and the RP9 loss family."""
from domain9 import *
from risk8 import (torch,nn,F,np,Risk64,Batch8,BuildEncoder,losses,public8,assemble,units,
                   Moments,packed,moment,objective)
from copy import deepcopy
from itertools import combinations

H_ARMS=('V999','M999','M999-N','M999-P')
M_ARMS=H_ARMS[1:]
N_ARMS=('V7','Hybrid','resource')
PAIR_ARMS=('M999-P','Hybrid')
M_PARAMS=('dispersion','progress','death')

def scalar_score(net,cache,q,head):
    z,summary,r=cache
    cond=net.encounter7(q)+net.condition(r)[:,None,:]
    return head(net.read_build(z,summary,cond))

class Mean64(Moments):
    def __init__(self):
        super().__init__()
        del self.dispersion
        assert not any(hasattr(self,name) for name in M_PARAMS)
    def score7(self,cached,query):
        return scalar_score(self,cached,query,self.loss)

class Hybrid64(Risk64):
    def __init__(self):
        super().__init__()
        self.aux=deepcopy(self.loss)
    def auxiliary(self,b,r,q):
        out=scalar_score(self,self.cache(b,r),tuple(x[:,None] for x in q),self.aux)
        return out[:,0,0]

def network(arm):
    if arm=='Hybrid':return Hybrid64()
    if arm in M_ARMS:return Mean64()
    if arm=='V999':return Moments()
    if arm not in ('V7','resource'):raise ValueError(arm)
    return Risk64(arm=='resource')

def fingerprint9(net,only=None):
    from hashlib import sha256
    h=sha256()
    for k,w in sorted(net.state_dict().items()):
        if only is None or k in only:
            h.update(k.encode()+b'\0')
            h.update(w.cpu().numpy().tobytes())
    return h.hexdigest()

def initialize(arms,seed,device):
    nets={}
    for a in arms:
        torch.manual_seed(seed)
        nets[a]=network(a)
    ref=nets['V7'].state_dict()
    common=set.intersection(*(set(n.state_dict()) for n in nets.values()))
    encoder=set(BuildEncoder().state_dict())
    assert encoder|{'loss.weight','loss.bias'}<=common
    for a,n in nets.items():
        for k,v in n.state_dict().items():
            if k in ref:assert torch.equal(v,ref[k]),(k,a)
            if k.startswith('aux.'):assert torch.equal(v,ref[k.replace('aux.','loss.')])
    init={a:dict(common=fingerprint9(n,common),full=fingerprint9(n),parameters=sum(p.numel() for p in n.parameters()))
          for a,n in nets.items()}
    assert len({i['common'] for i in init.values()})==1
    return {a:n.to(device) for a,n in nets.items()},init,encoder

def mean_hp(arm,o,h,s0):
    if arm in H_ARMS:return o[...,0]*s0
    return units(o,h)[...,1]

def pair6(r):
    assert r.ndim==2 and r.shape[1]==4
    return torch.stack([(r[:,i]-r[:,j]).square() for i,j in combinations(range(4),2)],1).mean(1)

def centered(r):
    assert r.ndim==2 and r.shape[1]==4
    return (8./3.)*(r-r.mean(1,keepdim=True)).square()

def objective9(a,o,y,s0,se,ratio,weight,aux=None):
    """Return the optimized scalar and additive per-row accounting in fixed units.
    Pair allocation uses the exact centered identity. No imputation for dead N targets.
    """
    assert o.shape[0]==len(y)==len(se) and len(y)%4==0
    z=torch.zeros_like(se)
    nabs=nq=nd=npgr=habs=hq=hp=z
    if a in N_ARMS:
        total=losses(o,y[:,:5],True)[0]
        with torch.no_grad():
            d,h,end,prog,mask=y[:,:5].T
            alive=1-d
            factor=alive*len(y)/alive.sum().clamp_min(1)
            nd=F.binary_cross_entropy_with_logits(o[:,0],d,reduction='none')
            truth=(h-end)/20
            nabs=(o[:,1]-truth).square()*factor
            nq=.025*(o[:,1].square()+F.softplus(o[:,2])-truth.square()).square()*factor
            npgr=(o[:,3].sigmoid()-prog).square()*mask*len(y)/mask.sum().clamp_min(1)
    elif a=='V999':
        m,q,_=moment(o)
        x=y[:,5]/s0
        habs=(m-x).square()
        hq=ratio*(q-x.square()).square()
        total=habs.mean()+hq.mean()
    else:
        assert a in M_ARMS
        habs=((o[:,0]*s0-y[:,5])/(s0 if a=='M999' else se)).square()
        total=habs.mean()
    if a in PAIR_ARMS:
        pred=aux if a=='Hybrid' else o[:,0]
        assert pred.shape==se.shape
        residual=(pred*s0-y[:,5])/se
        hp=weight*centered(residual.reshape(-1,4)).flatten()
        total=total+hp.mean()
    report=torch.stack([v.detach() for v in (nd,nabs,nq,npgr,habs,hq,hp)],-1)
    return total,report

@torch.inference_mode()
def means(arm,net,pack,s0,limit=256):
    net.eval()
    ids=torch.arange(len(pack.items),device=pack.device)
    z=torch.cat([mean_hp(arm,net(*pack.get(ix)),pack.h[ix],s0) for ix in ids.split(limit)])
    assert torch.isfinite(z).all()
    return z.cpu().numpy()

@torch.inference_mode()
def score_one(arm,net,state,enemy,atlas,s0):
    """One post-acquisition public state, one enemy. No menu features or other actions."""
    from rp_query7 import region
    if atlas[enemy]['region']!=region(state):raise ValueError('out-of-region encounter')
    high=arm in H_ARMS
    view=public8(state,'H' if high else 'N')
    batch=Batch8([(view,enemy)],atlas,next(net.parameters()).device,high)
    return float(means(arm,net,batch,s0)[0])

def decide(values,identities=None):
    if identities is None:identities=range(len(values))
    return min(zip(values,identities,strict=True))[1]

def load_bundle(path,arms,device='cpu'):
    nets={}
    with np.load(path,allow_pickle=False) as f:
        expected=set()
        for a in arms:
            n=network(a)
            keys={k:a+'/'+k for k in n.state_dict()}
            expected.update(keys.values())
            n.load_state_dict({k:torch.from_numpy(f[u]) for k,u in keys.items()},strict=True)
            nets[a]=n.eval().to(device)
        assert set(f.files)==expected
    return nets

def scoring(arms,nets,views,ix,s0):
    return {a:means(a,nets[a],views[a in H_ARMS],s0) for a in arms}

def predict(arms,nets,db,tasks,atlas,s0):
    pack,ix=packed(db,tasks,atlas,'cpu')
    v=scoring(arms,nets,pack,ix,s0)
    rows=[]
    for i,t in enumerate(tasks):
        p={a:v[a][ix[a in H_ARMS][i]].tolist() for a in arms}
        rows.append(dict(id=t['id'],enemy=t['enemy'],moves=t['moves'],p=p,
                         choice={a:decide(q) for a,q in p.items()}))
    return rows
