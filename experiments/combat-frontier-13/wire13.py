"""Cold checks B--E. Probes intervene at explicit internal interfaces, never in live scoring."""
from learn13 import *
import deal13
def perturb(h):
    # Rotate one half across branches. Identity/multiplicity frequencies are preserved
    # exactly. Recombined hands can be impossible and are offline probes only.
    a=h.clone()
    a[:,:,1::2]=a[:,:,1::2].roll(1,1)
    return a
def altered(src,**kw):return dict(src,**kw)
def check_model(m,b,y,marginal):
    info={};neg={};hooks=[];stored=[]
    def negative(key,a,b):
        assert a.shape==b.shape and torch.isfinite(a).all() and torch.isfinite(b).all()
        peak=(a-b).abs().max().item()
        assert peak>5e-5,key
        neg[key]=peak
    def eq(key,a,b,atol=.00005):
        torch.testing.assert_close(a,b,rtol=.00002,atol=atol)
        info[key]=(a-b).abs().max().item()
    def forward(x=b,**kw):return m(x,marginal=marginal,inspect=True,**kw)
    def collect(name):
        def pre(layer,args):
            t=args[0];stored.append((name,list(t.shape),t.data_ptr()))
        return pre
    for name,obj in [('K/V',m.read.kv),('nonlinear',m.hand.merge)]:hooks.append(obj.register_forward_pre_hook(collect(name)))
    orig=forward();z=orig['z'];r=orig['r'];h=b['hands']
    for l in hooks:l.remove()
    assert stored[-1][0]=='K/V' and stored[-1][2]==z.data_ptr() and len(stored)==3
    info['wiring']=[x[:2]for x in stored]
    assert z.shape==(len(h),16,4,32)
    # No detached or fixed path.
    loss=(orig['y']-y).square().mean()
    loss.backward()
    groups={'hand':m.hand,'read':m.read,'query':m.query}
    norms={k:sum(p.grad.norm().item()for p in obj.parameters()if p.grad is not None)for k,obj in groups.items()}
    assert all(x>1e-9 for x in norms.values())
    info['gradients']=norms
    m.zero_grad(set_to_none=True)
    (forward(locked=z.detach())['y']-y).square().mean().backward()
    assert all(p.grad is None or p.grad.norm().item()==0 for p in m.hand.parameters())
    neg['detached']=norms['hand']
    m.zero_grad(set_to_none=True)
    with torch.no_grad():
        # Replace both the hand and the per-instance intermediate under fixed C and Z.
        h2=perturb(h)
        eq('frequency',h.flatten(1).sort().values,h2.flatten(1).sort().values)
        alt=forward(altered(b,hands=h2),locked=z)
        ctx=m.base(b);mut=ctx[:-1]+(ctx[-1]*0+2.,)
        _,v=m.branch(mut,z)
        torch.testing.assert_close(m.price(mut,v,orig['weights']),orig['y'],atol=0,rtol=0)
        for l in ('r','y'):eq('locked_'+l,orig[l],alt[l],0)
        alt=forward(altered(b,hands=h2))
        for l in ('z','r','y'):info['paired_delta_'+l]=(orig[l]-alt[l]).abs().mean().item()
        if marginal:eq('marginal',orig['y'],alt['y'],.0003)
        else:
            negative('collapse',z,alt['z'])
            negative('bypass',orig['y'],orig['y']+(h[:,:,1::2].float().mean((1,2))*.1))
        # Never change the background when checking the window input.
        changed=forward(mode='off');eq('same_Z',orig['z'],changed['z'])
        negative('window_ignored',orig['r'],changed['r'])
        negative('constant_query',orig['q'][0],changed['q'][0])
        # Alternative formula explicitly reading each enemy/time window from the same Z.
        keys,values=m.read.kv(z).chunk(2,-1);q,g,mask=orig['q']
        att=(torch.einsum('bksh,bqh->bkqs',keys,q)/math.sqrt(12)).softmax(-1)
        explicit=(torch.einsum('bkqs,bksh->bkqh',att,values)*(g*mask)[:,None]).sum(2)/4
        eq('shared',orig['r'],explicit)
        eq('reorder',orig['y'],forward(altered(b,hands=h.flip(-1)))['y'],.0003)
        eq('swap',orig['y'],forward(altered(b,hands=h.flip(1)))['y'],.0003)
        ex=torch.cat([h,h[:,:1]],1)
        w=torch.ones(ex.shape[:2]);w[:,[0,-1]]=.5
        eq('split',orig['y'],forward(altered(b,hands=ex),weight=w)['y'],.0003)
        w[:,0]=1;w[:,-1]=0
        eq('pad',orig['y'],forward(altered(b,hands=ex),weight=w)['y'],.0003)
        zero=orig['y0']
        eq('all_empty',zero,forward(weight=torch.zeros(h.shape[:2]))['y'])
        eq('zero',zero,m(altered(b,hands=None))[1])
        eq('empty',zero,m(altered(b,hands=h[:,:0]))[1])
        assert torch.isfinite(forward(altered(b,hands=h*0))['y']).all()
        negative('bad_weight',orig['weights'],orig['weights']**2)
        if not marginal:
            seq=m.progressive(b)
            single=torch.stack([zero,*[forward(altered(b,hands=h[:,:k]))['y']for k in (1,4,16)]],1)
            eq('incremental',seq,single,.0003)
            negative('premix',orig['z'],m(b,marginal=True,inspect=True)['z'])
        info['negatives']=neg
    return info
def execute(tag='wire'):
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    q,meta,y=data('pilot',True)
    ids=[i for i,v in enumerate(q.reasons) if v=='ok' and q.tab['take'][i]>=2][:96]
    assert len(ids)==96
    b=q.args(ids,16,domain=13002)
    q0=q.args(ids,0,domain=None);assert q0['hands'] is None
    for k in (1,4):assert torch.equal(b['hands'][:,:k],q.args(ids,k,domain=13002)['hands'])
    logs={}
    for seed in stage('design')['seeds']:
        for a in 'HM':
            m=load(a,seed)
            logs[str(seed)+a]=check_model(m,b,y[ids],a=='M')
            print(seed,a,logs[str(seed)+a],flush=True)
    freeze(tag,models=digest(W/'models.json'),results=logs,size=len(ids),inputs=sig([meta[i]for i in ids]))
