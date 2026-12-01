"""Paired forward/backward cost and fail-closed preflight checks. No Adam steps."""
from diagnose import *
from capacity import OrderedLinear
from curriculum_ppo import update
from common import save
from statistics import median
import copy

def guard_cases(net,rows):
    out={}
    def reject(name,mutate,expected):
        batch=copy.deepcopy(rows[:4])
        mutate(batch)
        opt=torch.optim.Adam(net.parameters())
        try:update(net,opt,batch,4,4)
        except ValueError as e:
            assert expected in str(e) and not opt.state,e
            out[name]=str(e)
        else:raise AssertionError(name)
    reject("chosen",lambda b:b[1].__setitem__(4,b[1][1].m),"binding")
    reject("physical",lambda b:b[1][1].act.__setitem__((0,2),-1),"binding")
    reject("entity",lambda b:b[1][1].act.__setitem__((0,0),b[1][1].n),"binding")
    reject("task",lambda b:b[1].__setitem__(9,"Z"),"task")
    reject("behavior_value",lambda b:b[1].__setitem__(6,float("nan")),"nonfinite")
    reject("behavior_logp",lambda b:b[1].__setitem__(5,b[1][5]-.001),"parity")
    hook=net.value.register_forward_hook(lambda m,i,o:o.clone().index_fill_(1,torch.tensor([1],device=o.device),float("nan")))
    try:reject("unselected_value",lambda b:None,"nonfinite")
    finally:hook.remove()
    return out

def check():
    configure()
    cp=load(RUN/"latest.pt")
    rows=pickle.loads((OUT/"selected.pkl").read_bytes())
    db=read(WORK/"dataset.json")
    net=network("B2",db,"cuda")
    net.load_state_dict(cp["model"])
    fail=guard_cases(net,rows)
    corpus=Rollout([r[1] for r in rows],"B2","cuda",True,False)
    d=corpus.select(torch.arange(768,1536))
    # Check exact row-order scalar FP32 summation and the analytic linear derivative.
    torch.manual_seed(713)
    x=torch.randn(13,455,device="cuda",requires_grad=True)
    w,b=net.actor_ctx[0].weight,net.actor_ctx[0].bias
    y=OrderedLinear.apply(x,w,b)
    ref=b.detach().expand_as(y).clone()
    for i in range(x.shape[1]):
        ref=ref+x.detach()[:,i,None]*w.detach()[:,i]
    assert torch.equal(y,ref)
    dy=torch.randn_like(y)
    actual=torch.autograd.grad(y,(x,w,b),dy)
    expected=torch.autograd.grad(F.linear(x,w,b),(x,w,b),dy)
    grads=[float((a-c).abs().max()) for a,c in zip(actual,expected)]
    assert max(grads)<1e-6
    times={}
    for backward in (False,True):
        samples=[[],[]]
        for pair in range(17):
            for fixed in (bool(pair%2),not bool(pair%2)):
                # Same rows and physical weights, no optimizer, alternating order after warm-up.
                net.zero_grad(set_to_none=True)
                torch.cuda.synchronize()
                start=perf_counter()
                with torch.set_grad_enabled(backward):
                    li,lp,v,_=net(d,direct_actor=True,ordered_pool=fixed)
                    if backward:(lp.square().mean()+v.square().mean()).backward()
                torch.cuda.synchronize()
                if pair>=3:samples[fixed].append(perf_counter()-start)
        times["forward_backward" if backward else "forward"]={k:dict(median_ms=median(a)*1000,
                states_per_s=768/median(a),samples_s=a) for k,a in zip(("old","ordered"),samples)}
    return dict(guard_rejections=fail,linear_exact=True,gradient_errors=grads,paired=times)
if __name__=="__main__":
    save(HERE/"controls.json",check())
