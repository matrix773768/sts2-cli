"""Offline runner. A frozen MC anchor provides fixed adjacent-C targets to TD."""
from train12 import *
from witness12 import Decoder
def line(m):
    sink=io.BytesIO();torch.save(m.state_dict(),sink)
    return sink.getvalue()
def load(path,arch):
    model=net.Model(**arch)
    model.load_state_dict(torch.load(path,map_location='cpu',weights_only=True))
    return model.eval()
def draw(data,rng,n):
    return rng.integers(data.size,size=n)
def capabilities(m,b,p,idx,ip):
    y=b.arr['f'][idx]
    r=b.predict(m,idx)
    bce=F.binary_cross_entropy_with_logits(r['raw'][:,:,0],y[:,:,0],reduction='none')
    lbin=reduce(bce,y[:,:,3])
    lnum=reduce(F.smooth_l1_loss(r['f'][:,:,1:],y[:,:,1:3],reduction='none').mean(2),y[:,:,4])
    sides=p.predict(m,ip)['f'][:,0]
    diff=(sides-p.arr['m'][ip]).view(-1,2,3)
    delta=diff[:,0]-diff[:,1]
    p4=F.smooth_l1_loss(delta,torch.zeros_like(delta),reduction='none',beta=.25).mean(0)
    return lbin+lnum,p4,y,r
def witness(m,decoder,blind,d,idx):
    x=d.predict(m,idx)
    g=d.arr['good'][idx]
    a=d.arr['act'][idx]
    def loss(scores):
        def good(mask):return scores.masked_fill(~mask,-1e5).logsumexp(1)
        return (good(g!=0)-good(g>0)).mean()
    return loss(decoder(x,a)),loss(blind(dict(g=x['g'].detach(),a=x['a'].detach()),a,True))
def design(arm,seed,dose,pre,steps):
    return dict(arm=arm,seed=seed,dose=dose,arch=config(arm),pre=0 if arm in ('K0','Kjoint')else pre,
         retain=arm not in ('K0','Kpre'),w=arm not in ('K0','Kpre','Kjoint','KA'),steps=steps)
def train(cfg,folder,tag):
    guard()
    out=W/folder/tag
    if (out/'run.json').exists():return
    t=time.perf_counter()
    seed=cfg['seed'];arm=cfg['arm'];half=cfg['dose']=='half'
    torch.manual_seed(seed)
    m=net.Model(**cfg['arch'])
    startsha=hashlib.sha256(line(m)).hexdigest()
    train=Values('train',half);test=Values('dev')
    a=Batch('ability','train');v=Batch('ability','dev')
    w=Batch('witness','train');p=Batch('pairs','train')
    teacher=None
    if arm=='TD':
        source=out.parent/f'KB_{seed}_full';meta=read(source/'run.json')
        assert digest(source/'value.pt')==meta['sha']
        teacher=meta['sha']
        train.td(load(source/'value.pt',meta['cfg']['arch']))
    torch.manual_seed(42012+seed)
    action=Decoder(m.w);blind=Decoder(m.w)
    wrng=np.random.default_rng(18000+seed)
    rng=np.random.default_rng(seed)
    sums=Counter();grad=defaultdict(float);scales=Counter();trace=[]
    exposure=Counter();visited=set();tested=False
    order=hashlib.sha256()
    seen_w=Counter()
    best=float('inf')
    initial=metrics(test,m,v)
    print(tag,'start',initial['criterion'],flush=True)
    for phase,n in enumerate((cfg['pre'],cfg['steps'])):
        if not n:continue
        pars=list(m.parameters())+([] if phase or not cfg['w']else list(action.parameters())+list(blind.parameters()))
        opt=torch.optim.AdamW(pars,lr=.0024,weight_decay=.01)
        krng=np.random.default_rng(8000+seed+phase*1000)
        checkpoint=sorted(set([1,n//4,n//2,3*n//4,n]))
        start=time.perf_counter()
        for i in range(1,n+1):
            if i==int(n*.72):
                for g in opt.param_groups:g['lr']*=.32
            opt.zero_grad(set_to_none=True)
            loss=0
            if phase:
                loss,pieces,idx=value_step(m,train,rng,arm)
                order.update(idx.tobytes())
                exposure.update(train.keys[int(j)][1]for j in idx)
                visited.update(idx.tolist())
                for name,component in zip(('base','pair','stage','target','variance'),pieces):
                    sums[name]+=component.item()
            if not phase or cfg['retain']:
                idx=draw(a,krng,40)
                ip=(krng.integers(p.size//2,size=12)[:,None]*2+np.arange(2)).reshape(-1)
                k,p4,gt,ans=capabilities(m,a,p,idx,ip)
                if not tested and arm!='noP4':
                    probe=torch.autograd.grad(p4.mean(),m.result[-1].weight,retain_graph=True)[0]
                    assert probe.abs().sum()>0
                    scales['p4_grad']=probe.norm().item()
                    scales['p4_disabled_other_diff']=((k+p4.mean()*0)-k).abs().item()
                    for f in range(1,7):
                        use=a.arr['q'][idx,:,0]==f
                        aux=reduce((ans['f'][:,:,0]-gt[:,:,0]).square(),use*gt[:,:,3])
                        g=torch.autograd.grad(aux,m.result[-1].weight,retain_graph=True)[0]
                        scales[f'Q{f}_grad']=g.norm().item()
                    tested=True
                scales['valid_abilities']+=int(gt[:,:,3].sum())
                scales['valid_moments']+=int(gt[:,:,4].sum())
                for j in idx:seen_w['A',int(j)]+=1
                if arm!='noP4':
                    for j in ip:seen_w['P',int(j)]+=1
                sums['knowledge']+=k.item()
                for j,u in enumerate(p4):sums['p4_'+str(j)]+=u.item()
                loss=loss+(1 if not phase else .04)*(k+(.45*p4.mean()if arm!='noP4'else 0))
            if not phase and cfg['w']:
                idx=draw(w,wrng,24)
                z,z0=witness(m,action,blind,w,idx)
                loss=loss+.32*(z+z0)
                sums['W']+=z.item();sums['blind']+=z0.item()
                for j in idx:seen_w['W',int(j)]+=1
            assert torch.isfinite(loss)
            loss.backward()
            if i in checkpoint:
                for name,x in m.named_parameters():
                    if x.grad is not None:grad[name]+=x.grad.norm().item()
                if not phase and cfg['w']:
                    grad['W']+=sum(x.grad.norm().item()for x in action.parameters())
            torch.nn.utils.clip_grad_norm_(pars,2.0)
            opt.step()
            if i in checkpoint:
                guard(False)
                score=metrics(test,m,v)
                trace.append(dict(phase=phase,i=i,elapsed=time.perf_counter()-start,loss=loss.item(),metrics=score))
                print(tag,phase,i,round(score['plan'],4),round(score['brier'],4),round(time.perf_counter()-start,2),flush=True)
                if phase and score['criterion']<best:
                    chosen=i;best=score['criterion'];weights=line(m);chosen_metrics=score
        if not phase:
            put(out/'pre.pt',line(m))
            if cfg['w']:
                put(out/'w.pt',line(action));put(out/'blind.pt',line(blind))
    put(out/'value.pt',weights)
    restored=load(out/'value.pt',cfg['arch'])
    cold=metrics(test,restored,v)
    assert all(cold[j]==r for j,r in chosen_metrics.items()if j!='seconds')
    save(out/'used.gz',dict(value=sorted(visited),aux=[[k,i,n]for (k,i),n in sorted(seen_w.items())]))
    save(out/'run.json',dict(cfg=cfg,initial=initial,init_sha=startsha,chosen=chosen,metrics=cold,sha=digest(out/'value.pt'),
        params=sum(x.numel()for x in m.parameters()),curve=trace,order=order.hexdigest(),teacher=teacher,
        sums=sums,grad=grad,counts=scales,exposure=exposure,rows=len(visited),pool=len(train.ids),wall=time.perf_counter()-t))
def scout():
    train(design('KB',120,'full',240,480),'pilot','KB_joint')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
