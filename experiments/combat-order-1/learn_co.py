"""Two independent optimizers, one paired root sampler. No outcome access in loss or selection."""
from co import *
import torch,json,io
from order_co import margin
from torch.nn.functional import log_softmax,softplus
def configure(seed):
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    torch.manual_seed(seed)
def positives(row):
    return [e for e in row['edges'] if e[-1]>=-1 and str(e[0]) in row['paths'] and str(e[1]) in row['paths']]
def admit(role):
    p=Z/role;a=obj(p/'admitted.json.gz')
    assert a['source']==pin(p/'index.json.gz')
    roots=[];by={k:[] for k in TIERS};start=None;stats=Counter();menus=[];ix=0
    for j,cert in enumerate(a['rows']):
        if type(cert)!=list:stats['technical']+=1;continue
        item=load(cert[0]);group=[]
        for z in item['rows']:
            if start is None:start=z['base']
            assert z['base']==start
            es=positives(z)
            if not es:continue
            m=[]
            for ids,X,u,*_ in z['menus']:
                x=np.array(X,'f4');v=np.array(u,'f4')
                m.append((x,v))
            pairs=[]
            for i,k,h,d,b,gap in es:
                l,r=[z['paths'][str(v)] for v in [i,k]]
                shared=0
                while shared<min(len(l),len(r)) and l[shared]==r[shared]:shared+=1
                assert shared<len(l) and shared<len(r)
                route=[]
                for sign,vs in [(1,l),(-1,r)]:
                    for menu,act in vs[shared:]:
                        if len(m[menu][1])>1:route.append((menu,act,sign))
                pairs.append((np.array([z['x'][str(v)][:40] for v in (i,k)],'f4'),margin(d,b),
                              1 if h=='H' else .35,route,ix))
                stats['shared_prefix']+=int(shared>0);stats['steps']+=len(route);ix+=1
            near=[a for a,e in enumerate(es) if -.5<=e[-1]<=0]
            group.append(len(roots));roots.append((m,pairs,near,j,z['step']))
        if group:by[item['room']].append(group)
    assert start and all(by.values())
    return roots,by,np.array(start,'f4'),dict(stats,roots=len(roots),pairs=ix,eligible={k:len(v) for k,v in by.items()})
def choose(by,roots,rng):
    out=[];fallback=0
    for room in TIERS:
        groups=by[room]
        for i in rng.choice(len(groups),16,replace=len(groups)<16):
            g=groups[i];j=g[int(rng.integers(len(g)))]
            menus,pairs,near,*_=roots[j];n=min(4,len(pairs))
            k=min((n+1)//2,len(near));fallback+=(n+1)//2-k
            first=[int(v) for v in rng.choice(near,k,replace=False)] if k else []
            pool=[v for v in range(len(pairs)) if v not in first]
            tail=[int(u) for u in rng.choice(pool,n-k,replace=False)] if pool else []
            out.append([j,first+tail])
    return out,fallback
def feed(roots,chosen):
    samples=[];actions=[];sel=[];trace=[]
    for root,indices in chosen:
        m,pairs,*_=roots[root]
        for i in indices:
            x,g,w,path,uid=pairs[i]
            for j,act,s in path:actions.append(m[j]);sel.append((len(samples),act,s))
            samples.append((x,g,w/len(indices)));trace.append(uid)
    x,d,w=zip(*samples)
    slots=np.array(sel,dtype=np.int64);length=max(len(u) for _,u in actions)
    base=np.full((len(sel),length),-1e9,'f4');H=np.zeros((*base.shape,64),'f4')
    for j,(z,u) in enumerate(actions):
        base[j,:len(u)]=u;H[j,:len(u)]=z
    return (torch.from_numpy(np.stack(x)),torch.tensor(d),torch.tensor(w),torch.from_numpy(base),torch.from_numpy(H),
        torch.from_numpy(slots)),trace
def init(a):
    head=torch.nn.Sequential(torch.nn.Linear(40,32),torch.nn.Tanh(),torch.nn.Linear(32,1,bias=False))
    actor=torch.nn.Parameter(torch.tensor(a[1:]))
    opt=lambda params,rate:torch.optim.AdamW(params,lr=rate,weight_decay=.01,foreach=False)
    return head,actor,opt(head.parameters(),.001),opt([actor],.00003)
def state(m,rng,step):
    h,a,l,b=m
    return dict(step=step,head=h.state_dict(),actor=a.detach(),lo=l.state_dict(),ao=b.state_dict(),
        rng=json.dumps(rng.bit_generator.state,sort_keys=True),torch=torch.get_rng_state())
def restore(ck,m,rng):
    h,a,l,b=m
    h.load_state_dict(ck['head']);a.data.copy_(ck['actor']);l.load_state_dict(ck['lo']);b.load_state_dict(ck['ao'])
    rng.bit_generator.state=json.loads(ck['rng']);torch.set_rng_state(ck['torch'])
    for k in (l,b):assert all(v['step']==ck['step'] for v in k.state.values())
def digest(ck):
    h=hashlib.sha256()
    def hash1(v):
        if type(v) in (list,tuple):
            for i in v:hash1(i)
        elif isinstance(v,dict):
            for k,x in sorted(v.items()):hash1(k);hash1(x)
        elif torch.is_tensor(v):h.update(v.detach().cpu().contiguous().numpy().tobytes())
        else:h.update(repr(v).encode())
    hash1(ck);return h.hexdigest()
def step(m,batch,base,audit):
    x,d,w,ref,H,q=batch;h,a,l,b=m
    l.zero_grad(set_to_none=True);b.zero_grad(set_to_none=True)
    y=h(x).squeeze(-1)
    ll=((d-(y[:,0]-y[:,1])).clamp_min(0).square()*w).sum()/32
    raw=ref+H@(a-base)
    v=log_softmax(raw,1);u=log_softmax(ref,1);gain=v-u
    policy= gain.gather(1,q[:,1,None]).flatten()
    gaps=torch.zeros(len(w)).index_add_(0,q[:,0],q[:,2].float()*policy)
    kl=-(u.exp()*gain).sum(1).mean()
    la=(softplus(-gaps)*w).sum()/32+.02*kl
    if audit:
        # Reconstruct both loss scalars independently using probabilities and hinge distances.
        with torch.no_grad():
            alt=torch.relu(d-y[:,0]+y[:,1]);assert abs(float((alt.square()*w).sum()/32-ll))<2e-5
            val=raw-torch.logsumexp(raw,dim=1,keepdim=True)
            delta=(val-u)[torch.arange(len(q)),q[:,1]]*q[:,2]
            scores=torch.bincount(q[:,0],weights=delta,minlength=len(w))
            assert abs(float(torch.sum(w*torch.logaddexp(-scores,torch.zeros_like(w)))/32+.02*kl-la))<3e-5
    ll.backward();la.backward()
    norm=[float(torch.nn.utils.clip_grad_norm_(p,1.,error_if_nonfinite=True)) for p in [h.parameters(),[a]]]
    l.step();b.step()
    return [float(ll.detach()),float(la.detach()),float(kl.detach()),float(-(v.exp()*v).sum(1).mean().detach()),*norm,
             int((raw.argmax(1)!=ref.argmax(1)).sum()),len(ref)]
def main(mode,audit):
    safe();p=Z/mode;q=p/'model';tick=time.perf_counter();torch.set_num_threads(1)
    roots,by,start,stats=admit(mode)
    steps=32 if mode=='pilot' else plan()['steps']
    init_s=time.perf_counter()-tick;print('ready',stats,init_s,flush=True)
    receipts=[]
    for seed in seeds(mode):
        configure(seed);rng=np.random.default_rng(int(key('draw',seed)[:16],16))
        m=init(start);base=torch.tensor(start[1:]);records=[];hits=Counter();exposure=Counter();fallback=0;chain=[]
        for j in range(steps):
            if not j%32:safe()
            draw,n=choose(by,roots,rng);fallback+=n;hits.update(z[0] for z in draw)
            batch,items=feed(roots,draw);exposure.update(items)
            records.append([sig(draw),step(m,batch,base,audit)])
            if j+1 in (steps//2,steps):
                pack=state(m,rng,j+1);stamp=digest(pack);path=q/f'{seed}-{j+1}.pt'
                if not audit:
                    st=io.BytesIO();torch.save(pack,st);atomic(path,st.getvalue())
                ck=torch.load(path,weights_only=True,map_location='cpu')
                assert digest(ck)==stamp
                chain.append([pin(path),stamp])
                if not audit and j+1<steps:
                    m=init(start);restore(ck,m,rng)
                    assert digest(state(m,rng,j+1))==stamp
        h,a,_,_=m
        head=[h[0].weight.tolist(),h[0].bias.tolist(),h[2].weight[0].tolist()]
        actor=[float(start[0]),*a.tolist()]
        assert actor!=start.tolist()
        data=dict(head=head,actor=actor,W=WEIGHT['hash'],seed=seed,hash=sig([actor,head]),steps=steps,initial=sig(start.tolist()),
            chain=chain,trace=records,roots=len(hits),pairs=len(exposure),fallback=fallback,draws=sum(exposure.values()),
            draws_max=max(exposure.values()),root_max=max(hits.values()),p99=float(np.percentile(list(hits.values()),99)))
        dst=q/f'{seed}.json.gz'
        if audit:assert load(pin(dst))==data
        else:put(dst,data)
        receipts.append(pin(dst));print(seed,steps,records[-1],time.perf_counter()-tick,flush=True)
    print(put(p/('frozen.json' if audit else 'fit.json'),dict(models=receipts,admission=pin(p/'admitted.json.gz'),stats=stats,steps=steps,
        init=init_s,wall=time.perf_counter()-tick,repeat=audit)))
