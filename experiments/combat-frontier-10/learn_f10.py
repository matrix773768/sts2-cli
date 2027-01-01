"""Three paired seeds, nested training subsets, fixed held-out development rule."""
from net_f10 import *
from vectors10 import load
import torch
from torch import nn
torch.set_num_threads(1)
class Scorer(nn.Module):
    def __init__(self,scale):
        super().__init__()
        self.register_buffer('scale',torch.from_numpy(scale))
        self.base=nn.Linear(654,64)
        self.value=nn.Linear(21,12)
        self.time=nn.Linear(27,8)
        self.combine=nn.Linear(129,40)
        self.head=nn.Linear(40,1)
        self.linear=nn.Linear(21,1)
        # No initial advantage from a random sign on a planning signal.
        nn.init.zeros_(self.linear.weight);nn.init.zeros_(self.linear.bias)
    def forward(self,x):
        z=(x*self.scale).clamp(-5,5);act=nn.functional.silu
        t=act(self.time(z[:,675:].reshape(-1,4,27))).flatten(1)
        skip=torch.cat([z[:,:14],z[:,654:661]],1)
        g=torch.cat([act(self.base(z[:,:654])),act(self.value(z[:,654:675])),t,skip],1)
        return (self.head(act(self.combine(g)))+self.linear(skip)).flatten()*10
def labels(r,stage):
    z=get(W/'labels'/stage/(r['root']+'.gz'))
    src=get(W/'jobs'/(stage+'.gz'))[z['index']] if stage not in specs else specs[stage][z['index']]
    assert sig(src)==z['request']and r['input']==src['input']
    a={(x['a'],x['u']):x['hp']for x in z['records']}
    assert len(a)==len(z['records'])==len(src['indices'])*4
    return {i:np.array([a[i,u]for u in range(4)])for i in src['indices']}
specs={}
def data(stage,top=None):
    meta,items=load(stage)
    specs[stage]=get(W/'jobs'/(stage+'.gz'))
    roots=[];raw=[];obs=[]
    for r,x in zip(meta[:top],items[:top]):
        if not (W/'labels'/stage/(r['root']+'.gz')).exists():raise RuntimeError('missing '+r['root'])
        y=labels(r,stage);indices=list(y)
        ids=indices+[indices[-1]]*(3-len(indices))
        assert 2<=len(y)<=3
        v=[np.mean(y[i])for i in ids];pairs=[(0,1),(0,2),(1,2)]
        raw.append(x[ids]);obs.append([v[i]-v[j]for i,j in pairs]+[int(len(y)==3)])
        roots.append(r)
    return roots,torch.tensor(np.stack(raw)),torch.tensor(obs,dtype=torch.float32)
def loss(m,x,y):
    q=m(x.flatten(0,1)).view(len(x),3);d=q[:,[0,0,1]]-q[:,[1,2,2]]
    l=nn.functional.smooth_l1_loss(d,y[:,:3],beta=8,reduction='none')
    return ((l[:,0]+y[:,3]*(l[:,1]+l[:,2]))/(1+2*y[:,3])).mean()
def measure(m,x,y):
    with torch.no_grad():
        q=m(x.flatten(0,1)).view(len(x),3);d=q[:,[0,0,1]]-q[:,[1,2,2]]
        a=(d-y[:,:3]).abs()
        return float(((a[:,0]+y[:,3]*(a[:,1]+a[:,2]))/(1+2*y[:,3])).mean())
def train(meth,seed,n,X,Y,A,B):
    t=time.perf_counter()
    key=f'{meth}_{seed}_{n}';torch.manual_seed(194271+seed)
    # A fixed (not learned from validation) lower bound on each feature RMS.
    scale=1./X[:n].square().mean((0,1)).sqrt().clamp(min=.32).numpy()
    scale[654+SIDES[meth]:]=0
    m=Scorer(scale)
    opt=torch.optim.AdamW(m.parameters(),lr=.0025,weight_decay=.03)
    rng=np.random.default_rng(31751+seed)
    best=(float('inf'),);points=[]
    for epoch in range(1,33):
        m.train();total=0
        for ix in np.array_split(rng.permutation(n),math.ceil(n/48)):
            opt.zero_grad(set_to_none=True);l=loss(m,X[ix],Y[ix]);l.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(),3);opt.step();total+=len(ix)*l.detach().item()
        m.eval();score=measure(m,A,B)
        points.append(dict(epoch=epoch,loss=total/n,dev=score))
        if score<best[0]:best=score,epoch,{k:x.detach().cpu().numpy().copy()for k,x in m.state_dict().items()}
    val,ep,w=best;t1=time.perf_counter()
    m.load_state_dict({k:torch.from_numpy(v)for k,v in w.items()})
    out=io.BytesIO();np.savez(out,**w);p=H/'models'/(key+'.npz');put(p,out.getvalue())
    record=dict(key=key,arm=meth,n=n,seed=seed,epoch=ep,dev=val,time=t1-t,
        sha=digest(p),version=VERSION,target=TARGET,params=sum(u.numel()for u in m.parameters()))
    reader=Model(key,record)
    with torch.no_grad():reference=m(A.flatten(0,1)).numpy()
    delta=np.max(np.abs(reader(A.flatten(0,1).numpy())-reference))
    assert delta<.0002
    record.update(coldError=float(delta))
    for bad in ({'version':'x'},{'target':'hp-paid'},{'sha':'0'*64}):
        try:Model(key,record|bad)
        except ValueError:continue
        raise AssertionError('bad model loaded')
    log(H/'models'/(key+'.json'),dict(record=record,curve=points))
    print(key,ep,round(val,4),round(t1-t,2),flush=True)
    return record
def lock():
    verify('DESIGN')
    assert all(get(H/('encoded'+s+'.json'))['roots']==n for s,n in [('train',1024),('dev',96)])
    pin('FIT',dict(epochs=32,batch=48,seeds=[0,1,2],scales=[128,256,512,1024],methods=['N0','N1','N2','NQ'],
        dev='root equal MAE over measured pairs. First minimum. No test-time seed selection. Fixed uses all 3. Battle always seed zero.',
        loss='Root equal Huber/smooth L1 beta 8 on pair scores. Native settlement HP. RMS floor .32 training only, manually scaled public inputs, 5 rms clipping.',
        primary='N2 minus N1. NQ gets reliability and work, no trace. N2 at 512 vs N0 at 1024. 128 is bring-up. 256/512/1024 nested random roots.',
        levels='near tie <=.5 observed HP. severe reversal >=5. Top is restricted to measured subset for training metrics. No absolute HP calibration.',
        extras='Development disruption controls, true short-room regression, order checks. Plan secondary first 12 divergent fixed roots by hash; max two commitments on four worlds. Battle direct final replacement, each fallback disclosed.',
        budget='additive 10 ordinary control baseline on Plan if pilot within range else set once by pre-battle measurements.',
        target=TARGET,features=VERSION),[E/k for k in ('encode_f10.py','net_f10.py','learn_f10.py','vectors10.py')]+
        [D/(k+'.json')for k in ('DESIGN','TRAINJOB','DEVJOB','NOISEJOB')]+[H/('encoded'+s+'.json')for s in ('train','dev','short')])
def main(top):
    cfg=verify('FIT');n=int(top);assert n in cfg['scales']
    guard();r,X,Y=data('train',n);dev,A,B=data('dev')
    assert set(t['donor']for t in r).isdisjoint(y['donor']for y in dev)
    records=[]
    for seed in cfg['seeds']:
        for method in cfg['methods']:
            k=f'{method}_{seed}_{n}';p=H/'models'/(k+'.json')
            record=get(p)['record']if p.exists()else train(method,seed,n,X,Y,A,B)
            records.append(record)
    log(H/f'models{n}.json',records)
if __name__=='__main__':lock()if sys.argv[1]=='lock'else main(sys.argv[1])
