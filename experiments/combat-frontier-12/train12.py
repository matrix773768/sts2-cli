"""Paired runs. No battle or fixed-panel outcomes are used here."""
from lab12 import *
import net12 as net
from net12 import torch,F,np
import copy
def config(arm):
    return dict(arch='Hier' if arm=='noInteract'else 'Cross',
        mode={'K0':'latent','auxiliary':'aux','numbers':'numbers','mean':'mean'}.get(arm,'bound'),
        process=arm!='noZ')
class Batch:
    def __init__(self,name,group):
        path=W/'inputs'/f'{name}_{group}'
        self.keys=read(path/'keys.gz');self.size=len(self.keys)
        self.arr={p.stem:torch.from_numpy(np.load(p,mmap_mode='c'))for p in path.glob('*.npy')}
        self.ids=np.arange(self.size)
        self.group=group
    def predict(self,m,i):
        x,z,q=(self.arr[k][i] for k in ('x','z','q'))
        # Remove only trailing padding. Model handles every actual entity.
        cap=int((x[:,:,0]!=0).sum(1).max())
        return m(x[:,:max(net.MAXT,cap)],z,q)
class Values(Batch):
    def __init__(self,group,half=False):
        super().__init__('value',group)
        self.head=torch.tensor([int(k[1]=='T')for k in self.keys])
        if half:
            donors=sorted({v[2] for v in self.keys},key=lambda d:sig([12031,'dose',d]))[:50]
            self.ids=np.array([i for i,x in enumerate(self.keys)if x[2] in donors])
        self.nat=np.array([i for i in self.ids if self.keys[i][1]=='N'])
        self.plan=np.array([i for i in self.ids if self.keys[i][1]!='T'])
        groups=defaultdict(list);rep=defaultdict(list);self.seq=defaultdict(list)
        for i in self.ids:
            k,g,d,root,a,w,j,b=self.keys[i]
            self.seq[g,root,a,w].append(i)
            if j==0:
                groups[g,root,w].append(i)
                rep[g,root,a,b].append(i)
        self.pairs=np.array([(v[0],j)for v in groups.values()for j in v[1:]],dtype=int)
        self.repeats=np.array([(v[0],np.var([self.arr['y'][i].item()for i in v],ddof=1))for v in rep.values() if len(v)>1])
        self.y=self.arr['y'].clone()
    def price(self,r,i):
        h=self.head[i,None]
        return [r[k].gather(1,h).ravel()for k in ('mu','var')]
    @torch.no_grad()
    def td(self,frozen):
        frozen.eval()
        pred=torch.cat([self.price(self.predict(frozen,i),i)[0]for i in torch.arange(self.size).split(128)])
        for group in self.seq.values():
            for i,j in zip(group,group[1:]):self.y[i]=pred[j]
def reduce(x,w):return (x*w).sum()/w.sum().clamp_min(1)
def value_step(m,d,rng,arm):
    sel=lambda v,n:v[rng.integers(len(v),size=n)]
    paired=sel(d.pairs,12)
    rep=sel(d.repeats,8)
    i=np.concatenate([paired.flatten(),sel(d.nat,12),sel(d.plan,8),sel(d.ids,12),rep[:,0].astype(int)])
    data=d.arr;out=d.predict(m,i);mu,var=d.price(out,i)
    diff=mu-d.y[i];base=diff.square().mean()
    pair=diff[:24].view(-1,2).diff(dim=1).square().mean()
    stage=reduce((out['z']-data['stage'][i]).square(),data['zm'][i])
    tar=reduce((out['target']-data['target'][i]).square(),data['tm'][i])
    moment=(var[-8:]-var.new_tensor(rep[:,1])).square().mean()
    loss=base+(.55*pair if arm!='noPair'else 0)+(.22*stage+.10*tar if arm!='noZ'else 0)+.30*moment
    return loss,[base,pair,stage,tar,moment],i
def all_scores(d,m):
    outs=[]
    with torch.no_grad():
        for i in torch.arange(d.size).split(96):
            r=d.predict(m,i)
            if isinstance(d,Values):
                v=d.price(r,i)
                item=dict(mu=v[0],var=v[1],stage=r['z'],target=r['target'])
            else:item=dict(f=r['f'])
            outs.append(item)
    return {k:torch.cat([r[k]for r in outs])for k in outs[0]}
def metrics(d,m,ability=None):
    start=time.perf_counter()
    out=all_scores(d,m)
    elapsed=time.perf_counter()-start
    r=(out['mu']-d.arr['y'])*80
    p=d.pairs;diff=r[p[:,0]]-r[p[:,1]]
    scores=dict(seconds=elapsed,mae=r.abs().mean().item(),plan=r[d.plan].abs().mean().item(),
        pair=diff.abs().mean().item(),bias=r.mean().item(),
        stage=reduce((out['stage']-d.arr['stage']).abs(),d.arr['zm']).item(),
        target=reduce((out['target']-d.arr['target']).abs(),d.arr['tm']).item())
    scores['criterion']=scores['mae']+.6*scores['plan']+.3*scores['pair']
    if ability:
        a=all_scores(ability,m)['f'];gt=ability.arr['f']
        scores['brier']=reduce((a[:,:,0]-gt[:,:,0]).square(),gt[:,:,3]).item()
    return scores
def pilot(arch,count='120'):
    guard()
    t=time.monotonic()
    d=Values('train');test=Values('dev')
    torch.manual_seed(120);rng=np.random.default_rng(120)
    m=net.Model(arch=arch)
    optim=torch.optim.AdamW(m.parameters(),lr=.0025)
    logs=[];times=[];count=int(count)
    for step in range(count+1):
        if step in {0,count//3,count//2,count}:
            s=metrics(test,m);s.update(step=step);logs.append(s)
            print(arch,s,flush=True)
        if step==count:break
        tick=time.perf_counter();optim.zero_grad(set_to_none=True)
        loss,_,_=value_step(m,d,rng,'K0')
        loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1)
        optim.step();times.append(time.perf_counter()-tick)
    clock=[];shape=[]
    with torch.inference_mode():
        for n in [1,4,12,24,48]:
            trials=[]
            for j in range(24):
                idx=np.arange(j*n,(j+1)*n)
                start=time.perf_counter_ns();test.predict(m,idx);trials.append((time.perf_counter_ns()-start)/1e6)
            clock.append([n,*np.percentile(trials,[50,95]).tolist()])
    stats=dict(curve=logs,ms=clock,seconds=time.monotonic()-t,params=sum(v.numel()for v in m.parameters()),
        step=st.mean(times),throughput=64/st.mean(times),nonlex=sum(v.numel()for k,v in m.named_parameters()if not k.startswith('tok.')))
    print(arch,stats['step'],clock,flush=True)
    save(W/f'pilot/{arch}_{count}.json',stats)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
