"""Verify initial parity, public bindings and genuinely differentiable shared updates."""
from time import perf_counter

import numpy as np
import torch

from joint_paths import ARMS,OUT,RAW,SEARCH2,SEARCH21,open_pin,read,save,sha
from draw_fit import state
from draw_model import ProbabilityEncoder
from general_cache import get_tensors
from general_runtime import Runtime
import general_runtime
from general_model import inputs
from joint_cache import read_cache
from joint_fit import params_delta,update
from joint_metrics import predict
from joint_model import initial
from joint_objectives import Sampler,flatten_natural,gradient_report,objective,prepared,split_optim
from joint_rows import PublicRows
from runtime_audit import parity


@torch.inference_mode()
def predecessor_parity(model,cache,data,device):
    torch.set_num_threads(1)
    audit=read(OUT/"data-audit.json")
    old=state(audit["probability_features"])["cache"]
    rdiff=0.
    common=0.
    resource=0.
    for ids in torch.arange(len(old["weights"])).split(192):
        x=get_tensors(old,ids)
        ref=model.r.cpu()(*x)
        states,match=torch.unique(cache["mapstate"][ids],sorted=True,return_inverse=True)
        y=model.r_inputs(cache,ids,states,match)
        test=model.r(y[0],y[1],match,y[2],y[3])
        rdiff=max(rdiff,float((test-ref).abs().max())*8)
        common=max(common,float((y[0]-x[0]).abs().max()))
        # The differentiable cache interns identical boards across roots. Match
        # resource rows through each candidate's map in its own cache.
        valid=cache["resources"][states[match]]>0
        difference=(y[1][match]-x[1][x[2]]).abs()*valid[...,None]
        resource=max(resource,float(difference.max()))
        for a,b in zip(x[3:],y[2:],strict=True):assert torch.equal(a,b)
    assert rdiff<=.0005 and common<=.00015 and resource<=.00015,(rdiff,common,resource)
    c_diff=0.
    exact_menu=0
    for z in old["records"].values():
        now={r["root"]["id"]:r for r in data["records"][z[0]["split"]]}
        for block in range(0,len(z),128):
            planned=z[block:block+128]
            rows=[now[a["root"]["id"]] for a in planned]
            raw=predict(model,cache,rows)
            for a,b in zip(planned,raw,strict=True):
                assert set(a["det"])==set(b["c"])
                for k,v in a["det"].items():c_diff=max(c_diff,abs(b["c"][k]-v))
                exact_menu+=all(a["det"][k]==b["c"][k] for k in a["det"])
    assert c_diff<=.00025,c_diff
    return dict(R_original_max_HP=rdiff,common_max=common,resource_max=resource,C_original_max_HP=c_diff,
                roots_exact_C=exact_menu,R_boundaries=len(old["weights"]))


@torch.inference_mode()
def privacy(model):
    general_runtime.RAW=RAW
    cases={r["id"]:r for r in read(SEARCH2/"features-main.json")["roots"] if r["split"]=="dev"}
    prepared=read(SEARCH21/"gate.json")
    selected=[q["root"] for q in prepared["witnesses"]]
    result=[]
    with Runtime() as rt:
        encoder=ProbabilityEncoder(model.c)
        for rid in selected:
            q=read(open_pin(cases[rid]["recipe"]))
            job=q["root"]["job"]
            w,_,_=rt.run(dict(job,one_step=True,s1_input=True),deck=q["deck"])
            orig,_,_=rt.run(dict(job,one_step=True),engine="reference",deck=q["deck"])
            m=w["search_log"][0]
            parity(m,orig["search_log"][0])
            ctx=m["s1_context"]
            actions=[a["native"] for a in ctx["actions"]]
            base=encoder.material(ctx,q["deck"],actions)
            reader=PublicRows()
            for a in actions:reader.add_r(ctx,q["deck"],a)
            tensors=reader.pack(base["weights"],base["meta"])
            ix=torch.arange(len(actions))
            baseline=model.r_losses(tensors,ix)
            assert float((baseline-model.r(*inputs(base))).abs().max())*8<.0005
            for seed in (2026131,2026132,2026133):
                alt,_,_=rt.run(dict(job,one_step=True,s1_input=True,paired_sample=seed),deck=q["deck"])
                showing=alt["search_log"][0]["s1_context"]
                assert showing==ctx
                other=encoder.material(showing,q["deck"],actions)
                archive=PublicRows()
                for a in actions:archive.add_r(showing,q["deck"],a)
                flat=archive.pack(other["weights"],other["meta"])
                assert all(torch.equal(v,flat[k]) if isinstance(v,torch.Tensor) else v==flat[k] for k,v in tensors.items())
                assert torch.equal(baseline,model.r_losses(flat,ix))
            bindings=[a["hand_slot"] for a in ctx["actions"]]
            for i,slot in enumerate(bindings):
                if slot is not None:assert tensors["weights"][i,slot,0]==0
            result.append(dict(id=rid,actions=len(actions),seeds=3))
    return result


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    dev="cuda" if torch.cuda.is_available() else "cpu"
    cache,ledger=read_cache()
    raw=cache["tensors"]
    joint,orig=initial()
    parity_result=predecessor_parity(joint,raw,cache,dev)
    hidden=privacy(joint)
    tdata={k:v.to(dev) if isinstance(v,torch.Tensor) else v for k,v in raw.items()}
    rows=cache["records"]["train"]+flatten_natural(cache["natural"])
    c,r=(x.to(dev) for x in prepared(rows))
    rng=np.random.default_rng(131313)
    sampler=Sampler(rows)
    indices=[torch.as_tensor(sampler.draw(rng),dtype=torch.long,device=dev) for _ in range(20)]
    stats={}
    for name in ARMS:
        net,ident=initial()
        assert ident==orig
        net.freeze_shared(name=="F-Joint")
        net.to(dev)
        old={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
        opt=split_optim(net)
        par=net.parameter_groups()
        params={kind:sum(v.numel() for v in pieces) for kind,pieces in par.items()}
        trainable=sum(x.numel() for x in net.parameters() if x.requires_grad)
        ix=indices[0]
        g=gradient_report(net,tdata,c.subset(ix),r.subset(ix))
        cr=objective(net,tdata,c.subset(ix),r.subset(ix))[-1]
        separate={}
        for tag,group in (("C",par["c"]),("R",par["r"])):
            d=torch.autograd.grad(cr,group,retain_graph=True,allow_unused=True)
            separate[tag]=float(torch.stack([x.square().sum() for x in d if x is not None]).sum().sqrt())
            assert separate[tag]>0
        if dev=="cuda":torch.cuda.synchronize()
        start=perf_counter()
        for ix in indices:
            update(net,opt,tdata,c.subset(ix),r.subset(ix))
        if dev=="cuda":torch.cuda.synchronize()
        cost=perf_counter()-start
        delta=params_delta(net,old)
        shared=("ids","encode","player","enemy","read")
        if name=="F-Joint":
            assert all(not delta[k]["changed"] for k in shared)
        else:
            assert all(delta[k]["changed"] for k in shared)
            for term in ("C","R"):
                assert all(g["norms"][term][k]>0 for k in ("ids","encode"))
        assert delta["C"]["changed"] and delta["R"]["changed"]
        stats[name]=dict(params=params,trainable=trainable,CR_updates=separate,gradients=g,changes=delta,
                        updates=len(indices),seconds=cost,peak_MiB=torch.cuda.max_memory_allocated()/2**20 if dev=="cuda" else None)
    save(OUT/"gate.json",dict(passed=True,identity=orig,device=dev,initial=parity_result,hidden=hidden,arms=stats))
    print("gate",parity_result,{k:(v["trainable"],v["seconds"]) for k,v in stats.items()},flush=True)


if __name__=="__main__":run()
