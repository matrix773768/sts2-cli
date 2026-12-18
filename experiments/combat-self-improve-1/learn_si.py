"""One learner state per chain. No exploration, old rows, curriculum or checkpoint selection."""
from si import *
from rp_roots_si import order
import gc,json
import pools as nn
from library import ShardRows,compact,valid_c,public_fields
torch=nn.torch
SLOTS=[(r,k,n) for r in TIERS for k,n in [('natural',40),('persistent',20),('open',20)]]
def rng(seed):return np.random.Generator(np.random.PCG64(int(key('paired-draw',seed)[:16],16)))
def lineage(t,r,g,name,expected):
    assert r['status']=='FULL' or (r['status']=='unresolved' and not r['C'] and r['Y']==None and r['faults'])
    assert r['gen']==g and r['producer']==name and r['hash']==expected
    assert r['entry']==t['entry'] and r['root']==t['root']
def public_only(b):
    allowed='gold energy powers potions max_hp bag choice max_energy potion_slots turn hand terminal bottom block discard phase exhaust relics top round stars enemies hp play'
    assert set(b)==set(allowed.split()) and public_fields(b) and valid_c(b)
    assert all(set(e)==set('kind block previous_intent powers attack visible_intents max_hp intent consecutive hp'.split()) for e in b['enemies'])
    fields=set('kind affliction block target cost_modifiers level tags base_cost keywords variables enchantments cost card_type damage replay'.split())
    assert all(set(c)==fields for zone in ('top','bottom','hand','discard','exhaust','play') for c in b[zone])
    assert all(set(c)==fields for c,_ in b['bag'])
    return True
def pack(p,raw,rows,g,name,expected,target):
    tick=time.perf_counter()
    codec=ShardRows();ids=[];meta=[];index=[]
    for j,(t,r) in enumerate(zip(rows,raw,strict=True)):
        if not j%512:safe()
        lineage(t,r,g,name,expected)
        index.append(len(ids))
        if r['status']!='FULL':continue
        f=load(r['packet']);a=f['a'];w=a['world'];single,=w['settled']
        assert a['tensor']==expected and a['version']==name and f['generation']==g and f['entry']==r['entry']
        deck=[codec.card(c) for c in w['audit_root_public']['deck']]
        assert len(single['cs'])==r['C'] and single['hp']==r['Y']
        for k,(step,b) in enumerate(single['cs']):
            assert b['turn']==k+2 and public_only(b)
            ix=codec.board(compact(b,codec),deck,codec.cards)
            assert min(ix)>0 and step==r['clocks'][k][0]
            meta.append((j,k,len(ix),1+len(b['enemies']),b['hp'],r['Y']))
            ids.append(ix)
    table=np.asarray(codec.table,dtype='f4');meta=np.array(meta,dtype=np.int32)
    a=np.zeros((len(ids),max(map(len,ids))),dtype=np.int32)
    for k,ix in enumerate(ids):a[k,:len(ix)]=ix
    ref=put_np(target,rows=a,table=table,meta=meta,offset=np.asarray(index,dtype=np.int32))
    return ref,time.perf_counter()-tick
class Pool:
    def __init__(self,source,rows):
        with np.load(open_pin(source)) as f:
            self.tab=torch.as_tensor(f['table'],device='cuda')
            self.indices=torch.as_tensor(f['rows'],device='cuda')
            self.meta=f['meta'];self.offset=f['offset']
        self.length=self.meta[:,2];self.groups=self.meta[:,3];self.h=self.meta[:,4].astype('f8')
        self.count=np.bincount(self.meta[:,0],minlength=len(rows))
        assert np.array_equal(self.offset,np.cumsum(self.count)-self.count)
        self.pools=[]
        for room,k,n in SLOTS:
            ix=[j for j,r in enumerate(rows) if r['room']==room and r['source']==k and self.count[j]]
            assert ix
            self.pools.append((np.array(ix),n))
    def sample(self,gen):
        u=gen.random((256,160,2));draw=np.empty((256,160),dtype=np.int32)
        i=0
        for ids,n in self.pools:
            a=u[:,i:i+n,:];j=ids[(a[:,:,0]*len(ids)).astype('i4')]
            draw[:,i:i+n]=self.offset[j]+(a[:,:,1]*self.count[j]).astype('i4')
            i+=n
        assert i==160
        return draw
    @torch.no_grad()
    def predict(self,model):
        model.eval();order=np.argsort(self.length,kind='stable');w=np.empty(len(order),dtype='f8')
        for k in range(0,len(order),640):
            rows=order[k:k+640]
            val=model(*nn.Data.batch(self,rows))
            w[rows]=self.h[rows]-val.cpu().numpy()
        return w
def labels(meta,w):
    assert np.isfinite(w).all()
    ret=np.empty(len(w),dtype=np.float64)
    for i in range(len(w)-1,-1,-1):
        if i==len(w)-1 or meta[i+1,0]!=meta[i,0]:z=float(meta[i,5])
        else:z=.30*w[i+1]+.70*z
        ret[i]=meta[i,4]-z
    return ret
def digest_opt(state):
    out=hashlib.sha256()
    out.update(packed(state['param_groups']))
    for i,v in sorted(state['state'].items()):
        for k,b in sorted(v.items()):
            out.update(packed([i,k,list(b.shape),str(b.dtype)]));out.update(b.detach().cpu().contiguous().numpy().tobytes())
    return out.hexdigest()
def fingerprint(m,opt,gen,step):
    states=opt.state_dict()
    if step:
        assert len(states['state'])==len(list(m.parameters()))
        assert all(v['step'].item()==step for v in states['state'].values())
    else:assert not states['state']
    return dict(step=step,hash=nn.tensors(m),moments=digest_opt(states),sampler=hashlib.sha256(json.dumps(gen.bit_generator.state,sort_keys=True).encode()).hexdigest(),
        cpu=nn.digest(torch.get_rng_state().numpy()),cuda=nn.digest(torch.cuda.get_rng_state().cpu().numpy()))
def hydrate(prev,seed):
    ck=nn.load_torch(prev);m=nn.wide.architecture('W40');m.load_state_dict(ck['weights'],strict=True)
    nn.efficient(m.cuda());opt=nn.optimizer(m);gen=rng(seed)
    assert opt.param_groups[0]['weight_decay']==.01
    if prev==WEIGHT['ckpt']:
        torch.manual_seed(seed)
        opt.param_groups[0]['lr']=5e-5;step=0
        assert nn.tensors(m)==WEIGHT['hash']
    else:
        assert ck['seed']==seed
        opt.load_state_dict(ck['opt']);gen.bit_generator.state=json.loads(ck['sampler'])
        torch.set_rng_state(ck['cpu']);torch.cuda.set_rng_state(ck['cuda']);step=ck['step']
        assert ck['stamp']==fingerprint(m,opt,gen,step)
    return m,opt,gen,step
def preceding(mode,g,arm,seed):
    if g==1:return WEIGHT['ckpt']
    return done(mode,g-1)['final'][tag(arm,g-1,seed)]['ref']
def producer(arm,g,seed):
    return W if arm=='F' or g==1 else tag('S',g-1,seed)
def fit(mode,g):
    start=time.perf_counter();safe();nn.setup();gc.disable();p=path(mode,g)
    steps=256 if mode=='pilot' else plan()['steps_per_gen']
    evidence=read(p/'certified.json');rows=order(mode,g);refs=sources(mode,g)
    assert set(refs)==set(evidence['proof'])
    root=p/'learning.json'
    if not root.exists():
        features={};prep={}
        for n,r in refs.items():
            raw=load(evidence['proof'][n]);dest=p/'inputs'/(n+'.npz')
            expected=WEIGHT['hash'] if n==W else nn.load_torch(r)['hash']
            if dest.exists():features[n]=pin(dest);prep[n]=0
            else:features[n],prep[n]=pack(p,raw,rows,g,n,expected,dest)
        put(root,dict(inputs=features,prep=prep,proof=pin(p/'certified.json'),generation=g,steps=steps,seed=seeds(mode),lr=5.e-5))
    cfg=read(root);assert cfg['proof']==pin(p/'certified.json')
    data={k:Pool(v,rows) for k,v in cfg['inputs'].items()}
    init=time.perf_counter()-start
    print('loaded',g,round(init,2),cfg['prep'],flush=True)
    schedule=[(a,s) for s in seeds(mode) for a in ('F' if g==1 else 'FS')]
    state={tag(a,g,s):preceding(mode,g,a,s) for a,s in schedule}
    dev=nn.Data();blocks=[];final={}
    for i in range(0,steps,256):
        for a,s in schedule:
            safe();name=tag(a,g,s);n=producer(a,g,s);d=data[n]
            base=p/'models'/name/str(i+256);prev=state[name]
            r=next(base.glob('*/block.json'),None)
            if r:
                v=read(r);assert v['source']==prev and v['plan']==pin(root) and v['name']==name
                record=pin(r)
            else:
                folder=base/str(time.time_ns());tick=time.perf_counter()
                m,opt,gen,step=hydrate(prev,s)
                assert step==(g-1)*steps+i
                before=fingerprint(m,opt,gen,step)
                w=d.predict(m);draw=d.sample(gen);target=labels(d.meta,w)[draw].astype('f4')
                assert nn.tensors(m)==before['hash']
                stats=nn.update(d,m,opt,draw,target,np.full(256,5.e-5))
                step+=256;stamp=fingerprint(m,opt,gen,step)
                assert stamp['hash']!=before['hash']
                yhat,metrics=nn.predict(dev,m) if i+256==steps else (np.zeros(0),{})
                ref=nn.save_torch(folder/'v.pt',dict(weights=m.state_dict(),opt=opt.state_dict(),stamp=stamp,seed=s,hash=stamp['hash'],
                     name=name,step=step,width='W40',cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),sampler=json.dumps(gen.bit_generator.state)))
                packet=put_np(folder/'a.npz',draw=draw,target=target,w=w,stats=stats,pred=yhat)
                v=dict(name=name,producer=n,seed=s,source=prev,ref=ref,plan=pin(root),data=packet,before=before,after=stamp,dev=metrics,
                    peak=torch.cuda.max_memory_allocated(),wall=time.perf_counter()-tick)
                record=put(folder/'block.json',v)
            print(name,v['after']['step'],round(v['wall'],2),flush=True)
            state[name]=v['ref'];blocks.append(record)
            final[name]=dict(ref=v['ref'],stamp=v['after'])
    out=dict(plan=pin(root),final=final,blocks=blocks,steps=steps,wall=time.perf_counter()-start,init=init,gpu=torch.cuda.get_device_name())
    if g==1:
        out['fork']={tag(a,g,s)+'/'+a:final[tag(a,g,s)] for a in 'FS' for s in seeds(mode)}
        for a,s in schedule:
            c=state[tag(a,1,s)]
            for b in 'FS':
                assert fingerprint(*hydrate(c,s))==out['fork'][tag(b,1,s)+'/'+b]['stamp']
    print(put(p/'learn.json',out))
