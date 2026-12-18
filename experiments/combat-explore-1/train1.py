"""The model sees only CT1's C representation. Each trajectory is a distinct root within an arm."""
from service1 import *
import pools as nn
from library import ShardRows,compact,valid_c,public_fields
torch=nn.torch
def pack(phase):
    p=Z/phase;v=read(p/'checked.json');src=load(v['readout'])
    codec=ShardRows();ids=[];meta=[];index=[];n=0
    for j,r in enumerate(src):
        if j%300==0:safe()
        index.append(len(ids))
        if r['status']!='FULL':continue
        x=load(r['packet']);f=x['answer']['world']['settled'][0]
        deck=[codec.card(c) for c in x['trace']['root']['entry']['deck']]
        assert len(f['cs'])==r['C']==len(r['mask'])
        for k,(step,b) in enumerate(f['cs']):
            assert b['turn']==k+2 and valid_c(b) and public_fields(b)
            ix=codec.board(compact(b,codec),deck,codec.cards)
            assert min(ix)>0 and step==r['clock'][k][0]
            meta.append((j,k,len(ix),1+len(b['enemies']),b['hp'],r['hp'],{'-':0,'B':1,'Y':2}[r['mask'][k]]))
            ids.append(ix)
    table=np.asarray(codec.table,dtype='f4');meta=np.array(meta,dtype=np.int32)
    a=np.zeros((len(ids),max(map(len,ids))),dtype=np.int32)
    for k,ix in enumerate(ids):a[k,:len(ix)]=ix
    assert len(ids)==v['summary']['C'] and int((meta[:,6]!=0).sum())==v['summary']['usable']
    return put_np(p/'inputs.npz',rows=a,table=table,meta=meta,offset=np.asarray(index,dtype=np.int32))
def member(r,arm):
    k=r['kind']
    if arm=='N':return r['source']=='natural' and not k.endswith('_E')
    return k=='shared' or k.endswith('_'+arm)
def cell(r):
    name='X' if r['kind']=='extra' else 'S' if r['kind']=='shared' else r['kind'][-1]
    return (r['room'],name,r['source'])
class Pool:
    def __init__(self,phase,ref):
        self.raw=load(read(Z/phase/'checked.json')['readout'])
        with np.load(open_pin(ref)) as f:
            self.tab=torch.as_tensor(f['table'],device='cuda')
            self.indices=torch.as_tensor(f['rows'],device='cuda')
            self.meta=f['meta'];self.offset=f['offset']
        self.length=self.meta[:,2];self.groups=self.meta[:,3];self.h=self.meta[:,4].astype('f8')
        self.cells=defaultdict(list);self.empty=Counter()
        for j,r in enumerate(self.raw):
            keep=[self.offset[j]+k for k,v in enumerate(r['mask']) if v!='-']
            if keep:self.cells[cell(r)].append(keep)
            else:self.empty[cell(r)]+=1
        self.mapping={};self.merged=[]
        for room in TIERS:
            for c in ('S','G','E','X'):
                assert self.cells[room,c,'natural']
                if c=='X':continue
                for name in ('persistent','open','plain'):
                    mirrors=['S'] if c=='S' else ['G','E']
                    if not all(self.cells[room,a,name] for a in mirrors):
                        merged=sum((self.cells[room,c,t] for t in ('persistent','open','plain')),[])
                        assert merged
                        self.mapping[room,c,name]=merged;self.merged.append([room,c,name])
    def sample(self,seed,n):
        streams={}
        def bucket(room,c,k,size):
            label=(room,c,k)
            if label not in streams:
                pool=self.mapping.get(label,self.cells[label])
                g=np.random.default_rng(int(key('learn',seed,*label)[:16],16))
                j=g.integers(len(pool),size=n*size);u=g.random(n*size)
                streams[label]=np.asarray([pool[t][int(x*len(pool[t]))] for t,x in zip(j,u)],dtype=np.int32).reshape(n,size)
            return streams[label]
        def mix(room,c):
            labels=['persistent']*(3 if c=='S' else 4)+['open']*(3 if c=='S' else 2)+['plain']
            return np.choose((np.arange(20*n).reshape(n,20)%7),[bucket(room,c,k,20) for k in labels])
        def portion(room,arm):
            return np.column_stack([bucket(room,'S','natural',20),bucket(room,'G' if arm=='N' else arm,'natural',20),
                      bucket(room,'X','natural',40) if arm=='N' else np.column_stack([mix(room,'S'),mix(room,arm)])])
        out={a:np.column_stack([portion(g,a) for g in TIERS]) for a in 'NGE'}
        for a,x in out.items():
            assert x.shape==(n,160) and self.meta[x,6].min()>0
            assert all(member(self.raw[j],a) for j in np.unique(self.meta[x,0]))
        return out
    @torch.no_grad()
    def predict(self,model):
        model.eval();order=np.argsort(self.length,kind='stable');w=np.empty(len(order),dtype='f8')
        for k in range(0,len(order),640):
            rows=order[k:k+640]
            val=model(*nn.Data.batch(self,rows))
            w[rows]=self.h[rows]-val.cpu().numpy()
        return w
    def target(self,w):
        return labels(self.meta,w)
def labels(meta,w):
    assert len(meta)==len(w) and np.isfinite(w).all()
    y=np.full(len(w),np.nan)
    for j in range(len(w)-1,-1,-1):
        b,k,_,_,h,terminal,lic=meta[j]
        if not lic:continue
        if lic==1:
            assert k==0 and meta[j+1,0]==b and meta[j+1,6]==0
            g=w[j+1]
        elif j+1==len(w) or meta[j+1,0]!=b:g=float(terminal)
        else:
            assert meta[j+1,6]==2
            g=.30*w[j+1]+.70*g
        y[j]=float(h)-g
    return y
def model_at(ref):
    ck=nn.load_torch(ref)
    m=nn.wide.architecture('W40');m.load_state_dict(ck['weights'],strict=True);nn.efficient(m.cuda())
    assert nn.tensors(m)==ck['hash']
    opt=nn.optimizer(m)
    if ref!=WEIGHT['ckpt']:
        opt.load_state_dict(ck['opt'])
        torch.set_rng_state(ck['cpu']);torch.cuda.set_rng_state(ck['cuda'])
    return m,opt
def rates(n):
    lr=np.full(n,.0001,dtype='f8')
    lr[n//2:]=.000055+.000045*np.cos(np.pi*np.arange(1,n//2+1)/(n//2))
    return lr
def apply(d,m,opt,draw,w,lr):
    truth=d.target(w)[draw].astype('f4');assert np.isfinite(truth).all()
    stats=nn.update(d,m,opt,draw,truth,lr)
    return stats,truth
def block(d,dev,p,draw,name,i,n,prev,seed,plan):
    safe();start=time.perf_counter()
    m,opt=model_at(prev);before=nn.tensors(m)
    w=d.predict(m);assert nn.tensors(m)==before
    lr=rates(n)[i:i+256];stats,y=apply(d,m,opt,draw,w,lr)
    after=nn.tensors(m);assert after!=before
    measure={};arrays=dict(w=w,truth=y,stats=stats,draw=draw,lr=lr)
    if i+256 in (n//2,n):
        pred,measure=nn.predict(dev,m);arrays.update(pred=pred)
    data=put_np(p/'rows.npz',**arrays)
    ref=nn.save_torch(p/'weights.pt',dict(weights=m.state_dict(),opt=opt.state_dict(),name=name,step=i+256,width='W40',
        cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),hash=after,seed=seed,plan=plan))
    meta=dict(before=before,after=after,name=name,source=prev,ref=ref,data=data,plan=plan,dev=measure,
        mean=float(stats[:,0].mean()),max_grad=float(stats[:,1].max()),clip=int((stats[:,1]>10).sum()),
        gpu_peak=torch.cuda.max_memory_allocated(),start=i,stop=i+256,wall=time.perf_counter()-start)
    print(name,i+256,round(meta['mean'],5),round(meta['wall'],2),flush=True)
    return put(p/'block.json',meta)
def begin(phase):
    safe();gc.disable();nn.setup()
    p=Z/phase;pilot=phase=='pilot'
    n=256 if pilot else locked()['steps']
    seeds=TRAIN[:1] if pilot else TRAIN
    mode='GE' if pilot else 'NGE'
    start=time.perf_counter()
    ref=pin(p/'inputs.npz') if (p/'inputs.npz').is_file() else pack(phase)
    d=Pool(phase,ref);dev=nn.Data()
    ck=WEIGHT['ckpt'];m,_=model_at(ck)
    pred,metric=nn.predict(dev,m)
    assert abs(float(metric['balanced'])-WEIGHT['score'])<1e-4,metric
    if not (p/'initial.npz').exists():put_np(p/'initial.npz',pred=pred)
    plan=stable(p/'learning.json',dict(input=ref,step=n,seeds=seeds,arms=mode,merged=d.merged,initial=metric,
          frozen=pin(p/'checked.json'),dev=pin(p/'initial.npz'),weight=WEIGHT,trainer=sha(Path(__file__))))
    print('ready',len(d.raw),len(d.meta),metric,d.merged,flush=True)
    paths={s:d.sample(s,n) for s in seeds};init=time.perf_counter()-start
    refs={f'{a}{s}':ck for s in seeds for a in mode};receipts=[]
    for i in range(0,n,256):
        for s in seeds:
            for a in mode:
                name=f'{a}{s}';folder=p/'models'/name/str(i+256)
                loc=next(folder.glob('*/block.json'),folder/'block.json')
                if loc.exists():
                    r=pin(loc);q=load(r);assert q['source']==refs[name] and q['plan']==plan
                else:r=block(d,dev,folder/str(time.time_ns()),paths[s][a][i:i+256],name,i,n,refs[name],s,plan)
                receipts.append(r);refs[name]=load(r)['ref']
    print(put(p/'trained.json',dict(plan=plan,steps=n,blocks=receipts,init=init,wall=time.perf_counter()-start,
        models={k:dict(ref=r,hash=nn.load_torch(r)['hash']) for k,r in refs.items()})))
