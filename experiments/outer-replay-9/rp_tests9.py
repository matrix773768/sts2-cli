"""Small gradient, invariance, public interface and overfit tests. No held labels."""
from rp_groups9 import *
from risk9 import *
from dataset8 import build_data,targets
import itertools

def configure(device=None):
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    return device or ('cuda' if torch.cuda.is_available() else 'cpu')

def unit_math():
    x=torch.tensor([[0.,999.,-12.,33.],[1.,1.,1.,1.],[12.,42.,40.,9.]],requires_grad=True,dtype=torch.double)
    s=torch.tensor([267.,120.,20.],dtype=torch.double)[:,None]
    a=pair6(x/s)
    b=centered(x/s).mean(1)
    ga=torch.autograd.grad(a.sum(),x)[0]
    gb=torch.autograd.grad(b.sum(),x)[0]
    assert torch.allclose(a,b,atol=1e-12,rtol=1e-12) and torch.allclose(ga,gb,atol=1e-12,rtol=1e-12)
    assert torch.allclose(pair6((x+982.)/s),a) and torch.allclose(ga.sum(1),torch.zeros_like(a))
    for p in itertools.permutations(range(4)):
        assert torch.allclose(pair6(x[:,p]/s),a)
        for r in x.tolist():assert decide([r[i] for i in p],p)==decide(r)
    n=dict(a=0,k=0,key='a',actor=98,won=1,start=80,z=None,end=88,net=-8)
    assert targets(n,dict(n,start=999,end=0,net=999,won=0))==[0,80,88,0.,0,999]
    v=torch.tensor([[1,80,0,.5,1,999],[0,70,78,1,1,-8],[0,70,70,0,0,0],[0,70,66,1,1,9.]],dtype=torch.float)
    for arm in MODELS9:
        torch.manual_seed(2)
        o=torch.randn(4,4,requires_grad=True)
        aux=torch.randn(4,requires_grad=True)
        def calc(w,row=o):
            return objective9(arm,row,w,267.,torch.full((4,),120.),.01,1.,aux)
        loss,rep=calc(v)
        assert torch.allclose(loss,rep.sum()/4,atol=1e-5,rtol=1e-5)
        if arm in M_ARMS:
            g=torch.autograd.grad(loss,o)[0]
            assert g[:,1:].abs().max()==0
        if arm=='V999':
            assert torch.equal(objective(arm,o,v,267.,.01),loss)
        if arm=='M999':
            other,g2=calc(v)
            v999=objective('V999',o,v,267.,0.)
            assert torch.allclose(other,v999)
            assert torch.allclose(torch.autograd.grad(other,o)[0],torch.autograd.grad(v999,o)[0])
        altered=v.clone()
        if arm in H_ARMS:altered[:,:5]=0
        elif arm=='Hybrid':altered[:,5]+=17
        else:altered[:,5]=0
        assert torch.allclose(calc(altered)[0],loss)
        dead=v.clone();dead[:,0]=1;dead[:,2]=0;dead[:,4]=0
        z,w=calc(dead);assert torch.isfinite(z) and torch.allclose(z,w.sum()/4,rtol=1e-5)
    return dict(value_diff=float((a-b).detach().abs().max()),grad_diff=float((ga-gb).abs().max()),
        permutations=24,net_recovery=True,shift=True,unused_head_removed=True)

def interface(nets,db,data,atlas,s0):
    cases={}
    for b in data:
        u=db[b['t']['id']]
        if u['region'] not in cases:cases[u['region']]=u
    assert len(cases)==4
    errors=[]
    for reg,u in cases.items():
        x=assemble(u,[0]*len(u['menus']))
        altered=dict(x,hp=1,instances=[],deck=x['deck'][::-1],seed=1,tape=[9],history=42,offers=['future'],after={})
        all_e=ALL[reg]
        try:score_one('M999-P',nets['M999-P'],x,next(e for e in atlas if e not in all_e),atlas,s0)
        except ValueError as exc:assert str(exc)=='out-of-region encounter'
        else:raise AssertionError('accepted invalid region')
        for h in ['N','H']:
            public=public8(x,h)
            assert public8(altered,h)==public
            assert (public8(dict(x,max=x['max']+1),h)==public)==(h=='H')
            diff=public8(dict(x,gold=x['gold']+9),h)
            changed=Batch8([(public,all_e[0]),(diff,all_e[0])],atlas,'cpu',h=='H')
            assert changed.encoded==2 and changed.keys[0]!=changed.keys[1]
            assert not set(public)&{'seed','instances','history','tape','after','offers','choices'}
            pack=Batch8([(public,e) for e in all_e],atlas,'cpu',h=='H')
            assert pack.encoded==1
            with torch.inference_mode():
                for a,net in nets.items():
                    if (a in H_ARMS)!=(h=='H'):continue
                    net.eval()
                    raw=net(*pack.get(torch.arange(6)))
                    cached=pack.many(net,torch.arange(6))
                    assert torch.allclose(raw,cached,atol=2.e-5,rtol=1.e-5)
                    batched=mean_hp(a,raw,pack.h,s0)
                    direct=score_one(a,net,altered,all_e[0],atlas,s0)
                    d=abs(float(batched[0])-direct)
                    assert d<.001
                    errors.append(d)
                    if a in M_ARMS:assert raw.shape==(6,1)
                    if a=='Hybrid':
                        saved=deepcopy(net.aux.state_dict())
                        net.aux.bias.fill_(900.)
                        assert torch.equal(raw,net(*pack.get(torch.arange(6))))
                        net.aux.load_state_dict(saved)
    return dict(regions=len(cases),cases=len(errors),max_hp_error=max(errors))

def smoke():
    gate(500000000)
    assert not LOCK.exists()
    gc.disable()
    device=configure()
    units=unit_math()
    d=fast(PR/'corpus.json.gz');db=fast(PR/'problems.json.gz');g=fast(GROUPS)
    data=d['data']['train']
    s0=g['scale']
    atlas=d['meta']['atlas']
    nets,init,_=initialize(MODELS9,RULES['seeds'][0],'cpu')
    units['interface']=interface(nets,db,data,atlas,s0)
    nets={a:n.to(device) for a,n in nets.items()}
    subset=data[:2]
    pack,ix,y,_,_=build_data(db,subset,atlas,device,True)
    indices=torch.tensor([v for r in g['groups'] if r['block']<2 for v in r['rows']],device=device)
    scales={v['enemy']:v['rms'] for v in g['scales']}
    se=torch.tensor([scales[r['enemy']] for r in g['groups'] if r['block']<2 for _ in r['rows']],device=device)
    z={h:x.get(ix[h][indices]) for h,x in pack.items()}
    fits={}
    for a,n in nets.items():
        n.train()
        loss_history=[]
        opt=torch.optim.AdamW(n.parameters(),lr=.00035,weight_decay=.01,foreach=True)
        for j in range(160):
            opt.zero_grad(set_to_none=True)
            o=n(*z[a in H_ARMS])
            aux=n.auxiliary(*z[True]) if a=='Hybrid' else None
            loss,_=objective9(a,o,y[indices],s0,se,.01,1.,aux)
            loss_history.append(loss.detach())
            loss.backward()
            torch.nn.utils.clip_grad_norm_(n.parameters(),2.,error_if_nonfinite=True)
            opt.step()
        v=torch.stack(loss_history).cpu().tolist()
        assert min(v[-10:])<v[0],(a,v[0],v[-1])
        fits[a]=dict(first=v[0],last=v[-1],best=min(v))
        print(a,fits[a],flush=True)
    print(put5(DES/'tests.json',dict(math=units,device=device,init=init,fit=fits,indices=indices.cpu().tolist())))
if __name__=='__main__':smoke()
