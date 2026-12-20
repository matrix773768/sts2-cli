"""RP14-D encoder and expected-loss representation, three task readers, no menu or seed features."""
from bv import *
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
sys.path.insert(0,str(E.with_name('outer-replay-7')))
import risk7 as v7
from risk7 import nn,F,np,torch
from bv_features import Batch,Codec,token,slug
from functools import lru_cache
import public8 as pub
from labels8 import SCALE,BINARY,YF
SEEDS=(91061,92317,93871)
BOSSES=sorted(set(y for d in pub.pool().names.values() for y in d['Boss']))
ORDINARY=sorted(set(y for d in pub.pool().names.values() for k in ('Normal','Weak') for y in d[k]))
DIM=2+len(BOSSES)+len(ORDINARY)
CORES=('ids','group','tags','nums','rt','rn','res','qt','et','en','roster','ctx')
def configure():
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.use_deterministic_algorithms(True)
def fingerprint(state):
    h=hashlib.sha256()
    for k,v in sorted(state.items()):
        h.update(k.encode()+b'\0');h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
@lru_cache(1)
def priors():
    raw=load(E.with_name('outer-replay-8')/'results/corpus.json.gz')['meta']['atlas']
    assert sig(raw)==load(E.with_name('outer-replay-9')/'results/lock.json.gz')['atlas']
    result={e:v7.prior(d) for e,d in raw.items()}
    # Neutral padding for distribution heads. No actual ordinary enemy identity.
    for k in ('Weak','Normal'):
        result[k]=(np.zeros((1,3),np.int32),np.zeros((1,v7.ENEMY_NUM),np.float32),np.zeros(4,np.float32))
    return result
def side(x,is_real):
    s=x['state']
    h=dict(x['bag'])
    assert abs(sum(h.values())-1)<1e-9 and h.keys()<=set(ORDINARY)
    return [x['t'],float(is_real)]+[float(s['boss']==k) for k in BOSSES]+[h.get(k,0.) for k in ORDINARY]
def instance(c,s,real):
    data=v7.inputs(s,s['hp'] if real else 'full')
    ids=[c.add_entity(0,x['kind'],slug(x),None,None) for x in data['deck']]
    ids.extend(c.add_entity(1,k if active else k+'#inactive','{}',n,None) for k,n,active in data['relics'])
    pots=sorted(zip(s['potion_slots'],s['potions'])) if real else data['fairy']
    ids.extend(c.add_entity(2,k,'{}',None,pos) for pos,k in pots)
    c.builds.append(ids)
    return v7.resource(data)
def make_query(c,s,enemy,real):
    assert enemy in pub.targets(s)
    h=s['hp'] if real else s['max']
    ctx=[h/100,s['max']/100,h/s['max'],s['gold']/250,s['belt']/4,1.,int(s['region']=='Underdocks')]
    c.queries.append((token('encounter/'+enemy),*priors()[enemy],np.asarray(ctx,np.float32)))
    return len(c.queries)-1
class Pack:
    def __init__(self,raw):
        self.core=Batch(raw['core'])
        self.r,self.x,self.q=raw['res'],raw['side'],raw['query']
    def get(self,idx):
        return self.core.builds(idx),self.r[idx],self.x[idx],self.core.queries(self.q[idx])
class Builder:
    def __init__(self):
        self.c=Codec();self.r=[];self.x=[];self.q=[];self.qmap={}
    def add(self,x,real,enemies):
        s=x['state']
        self.r.append(instance(self.c,s,real))
        self.x.append(side(x,real))
        ids=[]
        for enemy in enemies:
            key=(enemy,s['hp'] if real else s['max'],s['max'],s['gold'],s['belt'],s['region'])
            if key not in self.qmap:self.qmap[key]=make_query(self.c,s,enemy,real)
            ids.append(self.qmap[key])
        self.q.append(ids)
    def arrays(self):
        core=self.c.arrays('cpu')
        return dict(core=[getattr(core,k) for k in CORES],res=torch.tensor(self.r,dtype=torch.float32),
             side=torch.tensor(self.x,dtype=torch.float32),query=torch.tensor(self.q,dtype=torch.int64))
class V8(v7.Risk64):
    def __init__(self):
        super().__init__()
        del self.dispersion,self.progress
        self.domain=nn.Linear(DIM,64,bias=False)
        nn.init.zeros_(self.domain.weight)
        self.direct=nn.Linear(48,1)
        self.potions=nn.Linear(48,1)
        self.suffix=nn.Sequential(nn.Linear(48,64),nn.SiLU(),nn.Linear(64,len(YF)))
    def hidden(self,b,r,x,qs):
        z,summary,_=self.cache(b,r)
        context=self.encounter7(qs)+(self.condition(r)+self.domain(x))[:,None,:]
        return self.read_build(z,summary,context)
    def current(self,h):
        return torch.cat([self.direct(h),self.death(h),self.loss(h),self.potions(h)],-1)
    def forward(self,pack,ix):
        h=self.hidden(*pack.get(ix))[:,0,:]
        return self.current(h),self.suffix(h)
def init(seed):
    torch.manual_seed(seed)
    m=V8()
    rec=load(OUT/'registration.json')['warm'][str(seed)]
    path=A/rec['source']
    assert digest(path)==rec['file']
    ema=torch.load(path,map_location='cpu',weights_only=True)['ema']
    assert fingerprint(ema)==rec['ema']
    keep={k:v for k,v in ema.items() if k.split('.')[0] not in ('dispersion','progress')}
    init=[k for k in m.state_dict() if k not in keep]
    report=m.load_state_dict(keep,strict=False)
    assert not report.unexpected_keys and report.missing_keys==init
    assert {k.split('.')[0] for k in init}=={'domain','direct','potions','suffix'}
    assert fingerprint({k:v for k,v in m.state_dict().items() if k in keep})==fingerprint(keep)
    return m,dict(pretrained=rec,copied=sorted(keep),fresh=init,excluded=sorted(set(ema)-set(keep)),start=fingerprint(m.state_dict()))
def unpack_current(z):
    return torch.stack((z[...,0]*20,z[...,1].sigmoid(),z[...,2]*20,z[...,3]),-1)
def unpack_future(z):
    p=z*torch.tensor(SCALE,device=z.device)
    p[...,list(BINARY)]=z[...,list(BINARY)].sigmoid()
    return p
def cold(ref):
    f=U/ref['path']
    assert digest(f)==ref['sha']
    d=torch.load(f,map_location='cpu',weights_only=True)
    assert d['seed']==ref['seed'] and fingerprint(d['ema'])==ref['ema']
    net=V8()
    net.load_state_dict(d['ema'],strict=True)
    return net.eval()
def publish(pt,x):
    pt.parent.mkdir(parents=True,exist_ok=True)
    tmp=pt.with_suffix('.partial')
    with tmp.open('xb') as f:
        torch.save(x,f)
        f.flush();os.fsync(f.fileno())
    assert not pt.exists()
    tmp.rename(pt)
    return dict(path=pt.relative_to(U).as_posix(),sha=digest(pt))
