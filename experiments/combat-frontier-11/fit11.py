"""Offline graph, paired training chains. Only value state_dict leaves this process."""
from lab11 import *
from net11 import *
import copy
torch.set_num_threads(1)
class Witness(nn.Module):
    def __init__(self,w):
        super().__init__()
        self.head=mlp(3*w,w,1)
    def forward(self,a,u,action):
        card,enemy=action.long().unbind(2)
        i=torch.arange(len(a))[:,None]
        t=torch.cat((a[i,card],a[i,(enemy-1).clamp_min(0)]*(enemy>0).unsqueeze(2)),2)
        n=u.size(1)
        return self.head(torch.cat((t[:,None].expand(-1,n,-1,-1),u[:,:,None].expand(-1,-1,card.size(1),-1)),3)).squeeze(-1)
class Data:
    def __init__(self,g,stage,frac=1):
        src=W/'tensors'/stage
        self.meta=read(src/f'{g}.gz')
        self.cols={p.stem[len(g)+1:]:torch.from_numpy(np.load(p))for p in src.glob(g+'_*.npy')}
        self.n=len(self.meta)
        info=self.cols['info'].numpy()
        self.allowed=np.array([int(sig([a[0],'dose'])[:7],16)/16**7<frac for a in self.meta])
        self.indices=np.flatnonzero(self.allowed)
        self.nat=np.flatnonzero((info[:,6]==1)&self.allowed)
        self.up=np.flatnonzero((self.cols['F'][:,0,3].numpy()>0))
        d=defaultdict(list);v=defaultdict(list);self.by=defaultdict(list)
        for i,(r,a,col,j,t,n,nt)in enumerate(info):
            if not self.allowed[i]:continue
            self.by[(r,a,col)].append(i)
            if j==0:
                d[r,col].append(i);v[r,a,self.meta[i][-1]].append(i)
        self.pairs=np.array([(g[0],k) for g in d.values()for k in g[1:]],dtype=int).reshape(-1,2)
        self.var=np.array([(g[0],np.var([float(self.cols['Y'][k,0])for k in g],ddof=1))for g in v.values()if len(g)>1])
        self.runs=list(self.by.values())
        self.target=self.cols['Y'][:,0].clone()
    def td(self,m):
        with torch.no_grad():
            y=torch.cat([self.pred(m,k)[0] for k in torch.arange(self.n).split(256)])
            for row in self.runs:
                for a,b in reversed(list(zip(row,row[1:]))):
                    self.target[a]=.7*self.target[b]+.3*y[b]
    def pred(self,m,k):
        c=self.cols
        mu,v,p,*_=m(c['cx'][k],c['cz'][k],c['qs'][k])
        l=c['info'][k,4].long()
        return mu.gather(1,l[:,None]).ravel(),v.gather(1,l[:,None]).ravel(),p
    def knowledge(self,m,head,k):
        c=self.cols;gt=c['F'][k]
        r=len(k)
        _,_,_,raw,f,a,u=m(torch.cat([c['cx'][k],c['dx'][k]]),torch.cat([c['cz'][k],c['dz'][k]]),c['qs'][k].repeat(2,1,1))
        y=gt[:,:,:3].repeat(2,1,1)
        binary=F.binary_cross_entropy_with_logits(raw[:,:,0],y[:,:,0])
        regression=F.smooth_l1_loss(f[:,:,1:],y[:,:,1:])
        if head is None:return binary+regression,None,f.detach(),None,None,None
        good=c['good'][k]
        use=(good.max(2).values>0)&(good.min(2).values<0)
        scores=head(a[r:],u[r:],c['action'][k])
        def total(mask):return scores.masked_fill(~mask,-1e4).logsumexp(-1)
        loss=(total(good!=0)-total(good>0))[use].sum()/use.sum().clamp_min(1)
        return binary+regression,loss,f.detach(),scores.detach(),good,use
@torch.inference_mode()
def evaluate(data,m,w):
    vals=[];scores=[]
    for k in np.array_split(data.up,min(18,max(1,len(data.up)//128))):
        ab,loss,f,s,g,use=data.knowledge(m,w,k)
        y=data.cols['F'][k,:,:3];c,d=f.chunk(2)
        hit=g.gather(2,s.masked_fill(g==0,-1e5).argsort(2,descending=True))>0
        scores.append(torch.stack(((c[:,:,0]-y[:,:,0]).square().mean(1),((d[:,:,0]>=.5)==y[:,:,0]).float().mean(1),
                (c[:,0,0]-y[:,0,0]).square(),(c[:,:,1]-y[:,:,1]).abs().mean(1)*15),1))
        vals.append(torch.stack((hit[:,:,0],hit[:,:,:4].any(2),g[:,:,0]>0),2)[use].float())
    f=torch.cat(scores).mean(0);hit=torch.cat(vals).mean(0)
    out=torch.cat([torch.stack(data.pred(m,k)[:2],1)for k in torch.arange(data.n).split(128)])
    err=80*(out[:,0]-data.cols['Y'][:,0])
    t=data.cols['info'][:,4]>0
    p=data.pairs
    pair=err[p[:,0]]-err[p[:,1]]
    return dict(brier=f[0].item(),joint=f[2].item(),p2=f[1].item(),m1=f[3].item(),top=hit.tolist(),decisive=sum(map(len,vals)),
        mae=err.abs().mean().item(),plan=err[~t].abs().mean().item() if (~t).any()else 0,
        pair=pair.abs().mean().item()if len(pair)else 0,mean=err.mean().item())
def run(a,d,arch,arm,seed,steps,pre,tag,frac=1):
    start=time.monotonic()
    torch.manual_seed(seed)
    m=Value(**arch)
    torch.manual_seed(98127+seed)
    w=Witness(m.w)
    best=1e10;chosen=0;curve=[]
    for phase,nsteps in enumerate([pre if arm in ('KA','KB','Kpre')else 0,steps]):
        if not nsteps:continue
        use_w=arm=='KB'and not phase
        use_q=not phase or arm in ('KA','KB','Kjoint')
        rng=np.random.default_rng(seed+phase*700);krng=np.random.default_rng(seed+phase*3500)
        opt=torch.optim.AdamW([*m.parameters(),*w.parameters()],lr=.003,weight_decay=.01)
        elapsed=time.monotonic();cum=0
        if phase and tag=='td':a.td(m)
        for i in range(1,nsteps+1):
            if i==int(nsteps*.72):
                for gr in opt.param_groups:gr['lr']*=.32
            opt.zero_grad(set_to_none=True)
            if phase:
                nr=rng.choice(a.nat if len(a.nat)else a.indices,32)
                group=rng.choice(a.pairs,24)
                batch=np.concatenate((nr,rng.choice(a.indices,48),group.ravel()))
                mu,v,proc=a.pred(m,batch)
                target=a.cols['Y'][batch]
                e=mu-a.target[batch]
                lval=e.square().mean()
                lpair=(e[-48:].view(-1,2).diff(dim=1)).square().mean()
                lp=F.smooth_l1_loss(proc,target[:,1:])
                # Single-column residual path is a detached noisy second moment, never zero-fill.
                lv=F.smooth_l1_loss(v,(mu-target[:,0]).detach().square())
                if len(a.var):
                    k,y=rng.choice(a.var,16).T
                    lv=lv+F.smooth_l1_loss(a.pred(m,k.astype(int))[1],torch.tensor(y,dtype=v.dtype))
                loss=lval+(.55*lpair if tag!='absolute' else 0)+(.25*lp if tag!='noZ' else 0)+.30*lv
            if use_q:
                ka=krng.choice(a.up,32 if phase else 64)
                q,wl,*_=a.knowledge(m,w if use_w else None,ka)
                loss=loss+.03*q if phase else q+(.4*wl if use_w else 0.)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(),1.)
            opt.step()
            cum+=loss.item()
            if i in (1,nsteps//2,nsteps) or (phase and i==nsteps//4):
                met=evaluate(d,m,w)
                z=dict(phase=phase,i=i,loss=cum/i,elapsed=time.monotonic()-elapsed,**met)
                curve.append(z)
                if phase:
                    score=met['mae']+.6*met['plan']+.3*met['pair']
                    if score<best:
                        best=score;chosen=i;save=copy.deepcopy(m.state_dict());offline=copy.deepcopy(w.state_dict())
        if not phase:print('pre',tag,arm,seed,round(met['brier'],4),met['top'],round(time.monotonic()-elapsed,2),flush=True)
    m.load_state_dict(save);w.load_state_dict(offline)
    key=f'{tag}_{arm}_{seed}'
    base=H/'models';base.mkdir(parents=True,exist_ok=True)
    path=base/(key+'.pt')
    with path.open('xb')as f:torch.save(save,f)
    if arm=='KB':
        with (base/(key+'.offline')).open('xb')as f:torch.save(offline,f)
    params=sum(v.numel()for v in save.values())
    info=dict(key=key,file=path.name,sha=digest(path),arm=arm,seed=seed,arch=arch,n=len(a.indices),f=frac,
         params=params,nonlex=params-save['tok.weight'].numel(),pre=pre,steps=steps,chosen=chosen,curve=curve,
         seconds=time.monotonic()-start,metrics=next(x for x in curve if x['i']==chosen and x['phase']))
    log(base/(key+'.json'),info)
    print(key,chosen,info['metrics'],info['seconds'],flush=True)
def main(tag,seed='110',arms='K0,KA,KB'):
    guard();seed=int(seed)
    d=Data('dev','main')
    frac=.5 if tag=='half'else 1.
    a=Data('train','scale'if tag=='pilot'else'main',frac)
    if tag=='pilot':
        for arch in ('Pool','Full','Hier','Fixed'):
            run(a,d,dict(arch='Hier'if arch=='Fixed'else arch,w=32,fixed=arch=='Fixed'),'KB',seed,90,90,'bounded'+arch)
    else:
        plan=verify('M')
        for arm in arms.split(','):
            guard()
            run(a,d,dict(arch=plan['arch'],w=plan['width'],readback='off'if tag=='aux'else 'numbers'if tag=='num'else'all'),
                arm,seed,plan['steps'],plan['pre'],tag,frac)
if __name__=='__main__':main(*sys.argv[1:])
