"""Expected N damage in HP. One output per candidate, no menu-dependent scoring."""
from domain12 import *
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
from risk9 import torch,np,load_bundle,fingerprint9,Batch8,public8,BuildEncoder
from rp_plan9 import MODELS9
from rp_tests9 import configure
from rp_query7 import endpoint
from functools import lru_cache
import math
RUNS=(91061,92317,93871)
CARD='Mix-Card'
NAT='Natural-Card'
ABS='Mix-Abs'
K4='Mix-K4'
V7='V7'
CFG=dict(batch=32,encoder=.0001,reader=.00035,clip=2.,wd=.01,seeds=list(RUNS),draw=[120161,120317,120871],
    check=8,minimum=512,maximum=8192,passes=12,card_weight=1.,freeze=['dispersion','progress'],
    device='FP32',optimizer='AdamW',scale=sha(TEN/'results/scales.json'),pretrained=sha(NINE/'results/manifest.json'))
def init_device():
    device=configure()
    torch.use_deterministic_algorithms(True)
    return device
def steps(n):
    return min(CFG['maximum'],max(CFG['minimum'],math.ceil(CFG['passes']*n/CFG['batch'])))
def stream(n,count,seed):
    rng=np.random.Generator(np.random.PCG64(seed))
    size=count*CFG['batch']
    return np.concatenate([rng.permutation(n) for _ in range(math.ceil(size/n))])[:size].reshape(count,-1).astype('<i8')
def load(seed):
    f=NINE/f'results/weights-{seed}.npz'
    assert sha(f)==read(NINE/'results/manifest.json')[f.name]
    return load_bundle(f,MODELS9)['V7'].eval()
@lru_cache(1)
def catalog():
    p=old('corpus.json.gz',EIGHT)
    atlas=p['meta']['atlas']
    assert sig(atlas)==old('lock.json.gz',NINE)['atlas']
    values=old('scales.json',TEN)
    scales={}
    for e in atlas:
        xs=[r['net'] for b in p['data']['train'] if b['t']['enemy']==e for r in b['N']]
        scales[e]=max(20.,(sum(x*x for x in xs)/len(xs))**.5)
        assert scales[e]==values[e]['N']
    return atlas,scales
def view(u,moves):
    # No seed, outcome, order, next menu or even display index is part of the feature codec.
    visible=dict(start=u['start'],menus=u['menus'][:len(moves)])
    return public8(endpoint(visible,moves),'N')
def mean(net,pack,ix):
    o=net(*pack.get(ix))
    p=o[:,0].sigmoid()
    return p*pack.h[ix]+(1.-p)*o[:,1]*20.
@torch.no_grad()
def pred(net,pack):
    net.eval()
    z=torch.cat([mean(net,pack,ix) for ix in torch.arange(len(pack.h),device=pack.device).split(256)])
    assert torch.isfinite(z).all()
    return z.cpu().numpy().astype(np.float64)
def objective(error,card):
    e=error[:,:3]
    centered=e-e.mean(1,keepdim=True)
    a=error.square().mean()
    b=centered.square().mean()
    return a+(CFG['card_weight']*b if card else 0),a,b
def optimizer(net):
    enc=set(BuildEncoder().state_dict())
    params=[[],[]]
    for k,p in net.named_parameters():
        p.requires_grad_(k.split('.')[0] not in CFG['freeze'])
        if p.requires_grad:params[int(k not in enc)].append(p)
    assert all(p.requires_grad for mod in (net.ids,net.entity,net.condition,net.encounter,net.loss,net.death) for p in mod.parameters())
    return torch.optim.AdamW([dict(params=p,lr=lr) for p,lr in zip(params,(CFG['encoder'],CFG['reader']))],
                              weight_decay=CFG['wd'],foreach=True)
def batch(items,device):
    atlas,scales=catalog()
    pack=Batch8(items,atlas,device,False)
    assert torch.isfinite(pack.h).all()
    return pack
def update(net,opt,data,rows,card):
    pack,truth,scale=data
    net.train()
    opt.zero_grad(set_to_none=True)
    idx=(4*rows[:,None]+torch.arange(4,device=rows.device)).flatten()
    val=mean(net,pack,idx).view(-1,4)
    loss,a,b=objective((val-truth[rows])/scale[rows],card)
    loss.backward()
    grad=torch.nn.utils.clip_grad_norm_(net.parameters(),CFG['clip'],error_if_nonfinite=True,foreach=True)
    opt.step()
    return torch.stack([loss.detach(),a.detach(),b.detach(),grad.detach()])
def rank3(p,y):
    i=[0,0,1];j=[1,2,2]
    return .5+.5*float(np.sign((p[:,i]-p[:,j])*(y[:,i]-y[:,j])).mean())
def metrics(p,y,baseline):
    ix=p.argmin(1)
    diff=np.sort(p,axis=1)
    return dict(cost=float(y[np.arange(len(y)),ix].mean()),rank=rank3(p,y),
         gap=float((diff[:,1]-diff[:,0]).mean()),switch=float((ix!=baseline).mean()),
         rmse=float(np.sqrt(np.mean(np.square(p-y)))),chosen=ix.tolist())
def make_set(items,truth,device):
    pack=batch(items,device)
    y=torch.as_tensor(np.array(truth),dtype=torch.float32,device=device)
    s=torch.tensor([[catalog()[1][e]] for _,e in items[::4]],device=device)
    assert y.shape==(len(s),4) and len(items)==4*len(s)
    pack.items=None
    return pack,y,s
def test_math():
    x=torch.randn(11,4,dtype=torch.float64,requires_grad=True)
    err,a,b=objective(x,True)
    dif=sum((x[:,i]-x[:,j]).square() for i,j in ((0,1),(0,2),(1,2))).mean()/9
    ga=torch.autograd.grad(b,x)[0]
    torch.testing.assert_close(ga,torch.autograd.grad(dif,x)[0])
    torch.testing.assert_close(b,dif)
    assert not ga[:,3].abs().max() and torch.isfinite(err)
    assert objective(x,False)[0]==a
    for n in (100,400,2000,12000):
        v=stream(n,steps(n),1)
        assert np.bincount(v.flatten()).ptp()<=1 if np.__version__.startswith('1.') else np.ptp(np.bincount(v.flatten()))<=1
