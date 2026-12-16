"""Public evaluation. No proof, identifiers, offer positions, future state or labels at inference."""
from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent.with_name('outer-replay-7')))
from risk7 import (torch,nn,F,np,Risk64,Batch7,BuildEncoder,initial_roster,inputs,assemble,units,losses)
ARMS=('V7','V999','V999-T','resource','N2')
HIGH_ARMS=ARMS[1:3]
MOMENTS=HIGH_ARMS+('N2',)

def public8(state,h):
    assert h in ('N','H')
    if h=='H':
        state=dict(state,hp=999,max=999)
    return inputs(state,'full')

class Batch8(Batch7):
    def __init__(self,items,atlas,device,high):
        if high:
            assert all(s['hp']==s['cap']==999 for s,_ in items)
            # RP7 divides both query context and resource fields by 100. Express 999/999
            # as 1 in each branch. Preserve the original units outside the feature codec.
            super().__init__([(dict(s,hp=100,cap=100),e) for s,e in items],atlas,device)
            self.items=items
            self.h.fill_(999.)
        else:
            super().__init__(items,atlas,device)

class Moments(Risk64):
    def __init__(self):
        super().__init__()
        del self.death,self.progress
    def score7(self,cached,query):
        z,summary,r=cached
        q=self.encounter7(query)
        x=self.read_build(z,summary,q+self.condition(r)[:,None,:])
        return torch.cat((self.loss(x),self.dispersion(x)),-1)

def model(arm):
    assert arm in ARMS
    return Moments() if arm in MOMENTS else Risk64(arm=='resource')

def moment(raw):
    m=raw[...,0]
    v=F.softplus(raw[...,1])
    return m,m.square()+v,v

def estimate(arm,raw,h,scale):
    if arm in MOMENTS:
        m,q,v=moment(raw)
        return torch.stack((m*scale,v*scale**2),-1)
    n=units(raw,h)
    return torch.stack((n[...,1],n[...,2].square()),-1)

def objective(arm,o,y,scale,ratio):
    if arm in MOMENTS:
        m,q,_=moment(o)
        x=(y[:,5] if arm in HIGH_ARMS else y[:,1]-y[:,2])/scale
        return (m-x).square().mean()+ratio*(q-x.square()).square().mean()
    return losses(o,y[:,:5],True)[0]

@torch.inference_mode()
def infer(arm,net,pack,scale,batch=256):
    net.eval()
    out=torch.cat([estimate(arm,net(*pack.get(ix)),pack.h[ix],scale)
        for ix in torch.arange(len(pack.items),device=pack.device).split(batch)])
    assert torch.isfinite(out).all() and (out[:,1]>=0).all()
    return out.cpu().numpy()

def load_models(path,device):
    nets={}
    with np.load(path,allow_pickle=False) as bundle:
        for a in ARMS:
            net=model(a)
            net.load_state_dict({k:torch.from_numpy(bundle[a+'/'+k]) for k in net.state_dict()},strict=True)
            nets[a]=net.eval().to(device)
    return nets

def packed(catalog,tasks,atlas,device):
    """Cache every distinct public build once per protocol and every pair once per table."""
    views={}
    indices={}
    for high in (False,True):
        pos={}
        items=[]
        ids=[]
        for t in tasks:
            v=[]
            for x in t['moves']:
                state=public8(assemble(catalog[t['id']],x),'H' if high else 'N')
                from risk7 import slug
                key=slug(state),t['enemy']
                if key not in pos:
                    pos[key]=len(items)
                    items.append((state,t['enemy']))
                v.append(pos[key])
            ids.append(v)
        views[high]=Batch8(items,atlas,device,high)
        indices[high]=ids
    return views,indices

def predict8(nets,catalog,tasks,atlas,device,scale):
    views,ix=packed(catalog,tasks,atlas,device)
    pred={a:infer(a,net,views[a in HIGH_ARMS],scale) for a,net in nets.items()}
    rows=[]
    for j,t in enumerate(tasks):
        p={a:y[ix[a in HIGH_ARMS][j]] for a,y in pred.items()}
        rows.append(dict(t=t,p={a:v.tolist() for a,v in p.items()},choice={a:int(v[:,0].argmin()) for a,v in p.items()}))
    return rows
