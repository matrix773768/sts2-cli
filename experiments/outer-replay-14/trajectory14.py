"""The captured FP32 forward/backward is identical to RP13B. AdamW and EMA run outside it."""
from codec14 import *
from risk12 import mean,objective,CFG,update
from pools14 import pools,digest
import copy,math
BETA=2**(-1/128)
STEPS=4499
MID=2250
POINTS=[0,562,1125,1687,2250,2812,3374,3937,4499]
FIT=JOB/'fits'
def factor(t,decay):
    if not 1<=t<=STEPS:raise ValueError(t)
    return .1+.45*(1+math.cos(math.pi*(t-MID)/(STEPS-MID))) if decay and t>MID else 1.
class Replay:
    def __init__(self,net,opt,data):
        self.net,self.opt,self.data=net,opt,data
        self.graph=None
    def __call__(self,rows,step):
        if step<8:return update(self.net,self.opt,self.data,rows,True)
        if self.graph is None:
            self.net.train()
            pack,truth,scale=self.data
            self.static=rows.clone()
            self.graph=torch.cuda.CUDAGraph()
            self.opt.zero_grad(set_to_none=True)
            with torch.cuda.graph(self.graph):
                idx=(4*self.static[:,None]+torch.arange(4,device=self.static.device)).flatten()
                val=mean(self.net,pack,idx).view(-1,4)
                loss,a,b=objective((val-truth[self.static])/scale[self.static],True)
                loss.backward()
                self.obj=torch.stack([loss.detach(),a.detach(),b.detach()])
        self.static.copy_(rows)
        self.graph.replay()
        grad=torch.nn.utils.clip_grad_norm_(self.net.parameters(),CFG['clip'],error_if_nonfinite=True,foreach=True)
        self.opt.step()
        return torch.cat([self.obj,grad.detach().reshape(1)])

def equal_tree(x,y):
    if torch.is_tensor(x):return torch.equal(x.cpu(),y.cpu())
    if isinstance(x,dict):return x.keys()==y.keys() and all(equal_tree(x[k],y[k]) for k in x)
    if isinstance(x,(tuple,list)):return len(x)==len(y) and all(equal_tree(u,v) for u,v in zip(x,y))
    return x==y

def stream14(pool,seed):
    p=pools()[pool]
    draw=r.stream(len(p),STEPS,CFG['draw'][r.RUNS.index(seed)])
    ix=p[draw]
    counts=np.bincount(draw.ravel(),minlength=len(p))
    assert counts.min()>=6 and ix.size==143968
    meta=dict(pool=pool,seed=seed,order=sha(ORDER),indices=digest(p),local=digest(draw),draw=digest(ix),
               exposures=ix.size,distinct=len(p)*4,visits=[int(counts.min()),int(counts.max())],recipe=sig(CFG))
    return ix,meta

@torch.no_grad()
def monitor(net,pack,indices):
    data,y,_=pack
    net.eval()
    idx=(indices[:,None]*4+torch.arange(4,device=indices.device)).flatten()
    est=torch.cat([mean(net,data,j) for j in idx.split(256)]).reshape(-1,4).cpu().numpy().astype(float)
    err=est-y[indices].cpu().numpy().astype(float)
    assert np.isfinite(est).all()
    return dict(mse=float((err*err).mean()),bias=float(err.mean()),hash=sha256(est.tobytes()).hexdigest())

class Engine:
    def __init__(self,seed,data,stream,decay):
        torch.manual_seed(seed)
        self.net=r.load(seed).to('cuda')
        self.opt=r.optimizer(self.net)
        self.ema=copy.deepcopy(self.net).requires_grad_(False).eval()
        self.reader=copy.deepcopy(self.net).requires_grad_(False).eval()
        self.net_params=[v.detach() for v in self.net.parameters() if v.requires_grad]
        self.ema_params=[p for p,v in zip(self.ema.parameters(),self.net.parameters(),strict=True) if v.requires_grad]
        assert all(u.dtype==v.dtype==torch.float32 and u.data_ptr()!=v.data_ptr() for u,v in zip(self.ema_params,self.net_params,strict=True))
        self.frozen={k:v.detach().clone() for k,v in self.net.named_parameters() if not v.requires_grad}
        self.t=0;self.source=stream;self.decay=decay
        self.data=data
        self.replay=Replay(self.net,self.opt,data)
        self.initial=r.fingerprint9(self.net)
        self.rate=(CFG['encoder'],CFG['reader'])
    def advance(self):
        t=self.t+1
        f=factor(t,self.decay)
        for g,lr in zip(self.opt.param_groups,self.rate,strict=True):g['lr']=lr*f
        result=self.replay(self.source[t-1],t-1)
        with torch.no_grad():
            torch._foreach_mul_(self.ema_params,BETA)
            torch._foreach_add_(self.ema_params,self.net_params,alpha=1-BETA)
            for x,y in zip(self.ema.buffers(),self.net.buffers(),strict=True):x.copy_(y)
        self.t=t
        return result,[g['lr'] for g in self.opt.param_groups]
    def verify(self):
        steps={int(v['step'].item()) for v in self.opt.state.values()}
        assert steps==({self.t} if self.t else set())
        for net in (self.net,self.ema):
            assert all(torch.equal(self.frozen[k],v) for k,v in net.named_parameters() if k in self.frozen)
            assert all(torch.isfinite(v).all() for v in net.state_dict().values())
        assert equal_tree(dict(self.net.named_buffers()),dict(self.ema.named_buffers()))
    def observe(self,train_ix,dev):
        before=torch.get_rng_state(),torch.cuda.get_rng_state()
        values=[]
        for model in (self.net,self.ema):
            self.reader.load_state_dict(model.state_dict())
            values.append(dict(train=monitor(self.reader,self.data,train_ix),
                          dev=monitor(self.reader,dev,torch.arange(400,device='cuda')),
                          weight=r.fingerprint9(self.reader)))
        assert equal_tree(before,(torch.get_rng_state(),torch.cuda.get_rng_state()))
        return values
    def snapshot(self,meta,full):
        item=dict(t=self.t,meta=meta,decay=self.decay,net=self.net.state_dict(),ema=self.ema.state_dict())
        if full:
            item.update(opt=self.opt.state_dict(),cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),stream=self.source.cpu())
        return item
    def restore(self,item,meta):
        assert item['meta']==meta and torch.equal(self.source.cpu(),item['stream'])
        self.net.load_state_dict(item['net']);self.ema.load_state_dict(item['ema'])
        self.opt.load_state_dict(item['opt'])
        self.t=item['t']
        torch.set_rng_state(item['cpu']);torch.cuda.set_rng_state(item['cuda'])
        self.replay=Replay(self.net,self.opt,self.data)
        self.verify()
def old_check(model,n,seed):
    where=HIST13/'model'/str(4*n)/str(seed)/'result.json.gz'
    old=fast(where)
    assert old['meta']['initial']==model.initial
    key='last' if model.t==4499 else 'middle'
    obj=torch.load(open_pin(old[key]),map_location='cpu',weights_only=True)
    flags={k:equal_tree(obj[k],v) for k,v in dict(net=model.net.state_dict(),opt=model.opt.state_dict(),
                     cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()).items()}
    assert flags['net'] and flags['opt'],flags
    return dict(step=model.t,sha=old[key]['sha256'],**flags)
def write_state(path,item):
    rng=torch.get_rng_state(),torch.cuda.get_rng_state()
    h=atomic(path,lambda f:torch.save(item,f))
    assert equal_tree(rng,(torch.get_rng_state(),torch.cuda.get_rng_state()))
    return h
