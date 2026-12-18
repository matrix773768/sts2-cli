"""Matched-width models, indexed DATA-1 pool and full-suffix updates."""
from session import *
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
from dataset import Dataset
import ct1_returns as ret
sys.path[:0]=[str(REPO/'engine/CapacityPilot'),str(REPO/'engine/CombatValue')]
import model as wide
import torch
wide.SEED=26121800
def setup():
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision('highest')
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    assert torch.cuda.is_available()
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(wide.SEED)
    assert wide.Value.__module__=='train'

def init(width,dtype=torch.float32):
    source=torch.load(open_pin(B40),map_location='cpu',weights_only=True)
    assert source['identity']['updates']==98304 and source['identity']['arm']=='B40'
    model,meta=wide.initialize(source['weights'],width,dtype)
    assert sum(p.numel() for p in model.parameters())=={'W40':154673,'W160':475073}[width]
    return model,meta

def tensors(m):
    h=hashlib.sha256()
    for k,v in m.state_dict().items():
        h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def save_torch(p,q):
    b=io.BytesIO();torch.save(q,b);return atomic(p,b.getvalue())
def load_torch(ref):return torch.load(open_pin(ref),map_location='cpu',weights_only=True)

def order(v,seed,n):
    rng=np.random.default_rng(seed)
    a=np.empty((n,160),np.int32)
    for i in range(n):
        for j,g in enumerate(TIERS):
            a[i,j*80:(j+1)*80]=v.draw(rng,80,2,g,'P0','train',True,('fresh',))
    return a
def schedule(n):
    l=np.full(n,.00035,dtype=np.float64)
    l[n//2:]*=.55+.45*np.cos(np.pi*np.arange(1,n//2+1)/(n//2))
    return l
def points(n):return sorted({256,1024,*range(n//16,n+1,n//16)})
class Data:
    def __init__(self):
        self.v=v=Dataset(verify=True)
        ref=read(R/'inputs.json');assert ref['source']==pin(RELEASE)
        with np.load(open_pin(ref['map'])) as src:
            self.ids,self.local,self.next,self.battle,self.h,self.y=[src[k] for k in ('ids','local','next_id','battle','h','y')]
            self.indices=torch.as_tensor(src['table'],device='cuda')
        self.n=len(self.next)
        self.all=v.points[self.ids]
        self.dev=np.arange(self.n,len(self.ids))
        self.length=self.all['len'];self.groups=self.all['groups']
        self.pool=ret.prepare(self.h,self.y,self.next,self.battle)
        self.dev_tiers=v.fights[self.all['battle'][self.dev]]['group']
        self.tab=torch.as_tensor(np.array(v.table),device='cuda')
        assert not self.tab.requires_grad
        assert np.all(self.local[self.ids]==np.arange(len(self.ids)))
    def metrics(self,yhat):
        y=self.all['y'][self.dev];err=yhat-y
        assert np.isfinite(err).all()
        q={}
        for g in TIERS:
            mask=self.dev_tiers==self.v.number('group',g)
            e=err[mask];q[g]=dict(C=len(e),rmse=np.sqrt(np.mean(e**2)),bias=e.mean(),death=yhat[mask&(y==0)].mean())
        q['balanced']=np.sqrt(np.mean([q[g]['rmse']**2 for g in TIERS]))
        return q
    def batch(self,rows):
        n=int(self.length[rows].max())
        return (self.tab,self.indices.index_select(0,torch.as_tensor(rows,device='cuda'))[:,:n],int(self.groups[rows].max()))
    @torch.no_grad()
    def infer(self,model,rows,chunk=1024):
        model.eval()
        out=[];sort=np.argsort(self.length[rows],kind='stable')
        for i in range(0,len(rows),chunk):
            ix=rows[sort[i:i+chunk]];out.append(model(*self.batch(ix)))
        w=np.empty(len(rows),np.float64)
        w[sort]=self.all['h'][rows[sort]].astype('f8')-torch.cat(out).cpu().numpy()
        return w
    def target(self,model,arm,draw):
        assert draw.shape==(256,160) and draw.min()>=0 and draw.max()<self.n
        if arm.endswith('-MC'):
            return np.asarray(self.h[draw]-self.y[draw],np.float32),None,None
        plan=ret.plan(self.pool,draw.ravel())
        w=self.infer(model,plan.predict)
        loss=ret.compute(self.pool,plan,w,.7)
        return loss.astype('f4').reshape(-1,160),w,plan.predict

def update(data,m,opt,draw,y,lr):
    m.train();score=[]
    lens=data.length[draw].max(axis=1);groups=data.groups[draw].max(axis=1)
    batches=data.indices.index_select(0,torch.as_tensor(draw.ravel(),device='cuda')).view(256,160,-1)
    truth=torch.as_tensor(y,device='cuda')
    for i,rate in enumerate(lr):
        opt.param_groups[0]['lr']=float(rate)
        opt.zero_grad(set_to_none=True)
        z=(m(data.tab,batches[i,:,:lens[i]],int(groups[i]))-truth[i]).square().mean()/64
        z.backward()
        grad=torch.nn.utils.clip_grad_norm_(m.parameters(),10)
        opt.step()
        score.append(torch.stack((z.detach(),grad)))
    stats=torch.stack(score).cpu().numpy()
    assert np.isfinite(stats).all() and all(torch.isfinite(x).all() for x in m.parameters())
    return stats
def optimizer(m):return torch.optim.AdamW(m.parameters(),lr=.00035,weight_decay=.01,fused=True)
def spread(m):
    w=m.encode[0].weight.detach()
    return float((w[40:80]-w[:40]).square().mean().sqrt()) if len(w)>40 else 0.
def predict(data,m):
    pred=data.infer(m,data.dev)
    return pred,data.metrics(pred)
