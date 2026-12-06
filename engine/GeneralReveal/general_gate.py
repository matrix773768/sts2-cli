"""Native witnesses, exact old scoring and CPU/CUDA regression for resource reading."""
from time import perf_counter_ns
import sys

import torch

from general_paths import OUT,PREVIOUS,open_pin,read,save
from general_runtime import Runtime,p
from general_model import R0,R1,Judge,ResourceEncoder,draw_law,inputs
from shared_model import Encoder,facts
from runtime_audit import parity
from pipeline import digest


def conditions():
    result=[]
    for row in read(OUT/"production-pilot.json")["roots"]:
        if row["kind"]!="paired":continue
        bundle=read(open_pin(row["file"]))
        root=next(t for t in bundle["roots"] if t["root"]["id"]==row["id"])
        if root["kind"]=="paired":
            result.append(read(open_pin(root["recipe"])))
    return result


def make_fixture(rt,enc):
    old=read(PREVIOUS/"production-pilot.json")
    row=next(t for t in old["files"] if t["selected"])
    a=read(open_pin(row["asset"]))
    root=read(open_pin(a["recipe"]))
    job=root["entry"]["job"]
    deck=root["entry"]["deck"]
    rt.fixture=open_pin(read(PREVIOUS/"fixture-build.json")["binary"])
    result={}
    cards=("ShrugItOff","Skim","BattleTrance")
    vectors={}
    for energy in (1,3):
        w,_,_=rt.run(dict(job,s1_fixture=energy,s1_input=True,one_step=True),engine="fixture")
        m,=w["search_log"]
        c=m["s1_context"]
        acts={a["binding"]["card"]:a for a in c["actions"] if a["binding"]["card"] in cards}
        op=[acts[k]["native"] for k in cards]
        vals=enc.material(c,deck,op)
        vectors[energy]=vals
        assert all(x["hand"]==len(c["board"]["hand"])-1 for x in vals["facts"])
        assert [x["draw_request"] for x in vals["facts"]]==[1,4,3]
        assert [x["payment_energy"] for x in vals["facts"]]==[energy-1,energy-1,energy]
        assert vals["facts"][0]["block"]==c["board"]["hand"][acts[cards[0]]["hand_slot"]]["block"]
        assert all(x["code"] in {"clean_current_pile","clean_reshuffle"} for x in vals["facts"])
        v=[]
        if energy==3:
            for name,i in zip(cards,op,strict=True):
                chosen,_,_=rt.run(dict(job,s1_fixture=energy,witness=True,audit_force=[i]),engine="fixture")
                f,=chosen["settled"]
                assert chosen["search_log"][0]["step"]==1
                check,=p.sim([dict(job,s1_fixture=energy,open=True,search=False,
                                   force=[a[1] for a in f["actions"]])],rt.fixture)
                assert check["settled"]==chosen["settled"]
                one,two=[x["board"] for x in chosen["rows"][:2]]
                assert len(two["hand"])-len(one["hand"])+1==vals["facts"][cards.index(name)]["draw_request"]
                if name=="ShrugItOff":assert two["block"]-one["block"]==vals["facts"][0]["block"]
                v.append(dict(name=name,y=f["hp"],before=len(one["hand"]),after=len(two["hand"]),
                              block_delta=two["block"]-one["block"],native_verified=True,first_search_step=1))
        # Exact pieces of the public marginal calculation independent of native outcomes.
        if energy==3:
            b=dict(c["board"])
            sample=b["bag"][0][0]
            b.update(top=[sample],bag=[[sample,4]],bottom=[sample],discard=[sample,sample])
            law,_,_=draw_law(b,acts["Skim"],facts(b,acts["Skim"])[2])
            assert law==[1.,.75,.75,.75,.75,0.,0.,0.]
            b.update(bag=[[sample,1]])
            law,code,_=draw_law(b,acts["Skim"],facts(b,acts["Skim"])[2])
            assert law==[1.,1.,1.,.5,.5] and code=="clean_reshuffle"
            enchanted=dict(b,discard=[dict(sample,enchantments=[["PerfectFit",1]]),sample])
            law,code,_=draw_law(enchanted,acts["Skim"],facts(enchanted,acts["Skim"])[2])
            assert law==[1.,1.,1.,None,None] and code=="partial_shuffle_hook"
            hybrid=dict(b,powers=b["powers"]+[["Invention",1]])
            law,_,_=draw_law(hybrid,acts["Skim"],facts(hybrid,acts["Skim"])[2])
            assert all(w is None for w in law)
        result[str(energy)]=dict(cards=list(zip(cards,vals["facts"])),witnesses=v)
    return result,vectors


def run(output):
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    with Runtime() as rt:
        shared=p.value().model
        shared.load_state_dict(rt.model)
        old=Encoder(shared)
        enc=ResourceEncoder(shared)
        torch.manual_seed(1312026)
        r0,r1=R0(),R1()
        r1.base.load_state_dict(r0.base.state_dict())
        fixtures,vectors=make_fixture(rt,enc)
        assert not torch.equal(r1.query(vectors[1]["base"]),r1.query(vectors[3]["base"]))
        fixed=conditions()
        rows=[]
        targets=0
        for pack in fixed[:15]:
            c=pack["public"]
            job=pack["root"]["job"]
            prev,_,_=rt.run(dict(job,one_step=True),engine="reference")
            new,_,_=rt.run(dict(job,one_step=True,s1_input=True))
            m=new["search_log"][0]
            parity(m,prev["search_log"][0])
            ctx=m["s1_context"]
            deck=pack["deck"]
            actions=[a["native"] for a in ctx["actions"]]
            v=enc.material(ctx,deck,actions)
            assert torch.equal(old.features(ctx,deck,actions),v["base"])
            assert torch.equal(r0(*inputs(v)),r1(*inputs(v)))
            h,known,unknown=v["weights"].unbind(-1)
            assert not torch.any((h>0)&((known>0)|(unknown>0)))
            for i,a in enumerate(ctx["actions"]):
                if a["hand_slot"] is not None: assert h[i,a["hand_slot"]]==0
            for i,a in enumerate(ctx["actions"]):
                for j,b in enumerate(ctx["actions"][:i]):
                    if a["hand_slot"] is not None and a["hand_slot"]==b["hand_slot"] and a["target"]!=b["target"]:
                        assert not torch.equal(r1.query(v["base"][i]),r1.query(v["base"][j]))
                        targets+=1
            actor=[ctx["actor"]]
            equal=enc.material(ctx,deck,actor)
            for seed in (271828,314159):
                alt,_,_=rt.run(dict(job,one_step=True,s1_input=True,paired_sample=seed))
                showing=alt["search_log"][0]["s1_context"]
                assert showing==ctx
                changed=enc.material(showing,deck,actor)
                assert all(torch.equal(a,b) for a,b in zip(inputs(equal),inputs(changed),strict=True))
            # Count actual inquiry at both old and new menus under a warmed lane.
            a=perf_counter_ns()
            for _ in range(4):old.features(ctx,deck,actor)
            b=perf_counter_ns()
            for _ in range(4):r1(*inputs(enc.material(ctx,deck,actor)))
            end=perf_counter_ns()
            rows.append(dict(root=pack["root"]["id"],device="cpu",menu=len(actions),exact_c=True,
                             legacy_encode_ns=(b-a)/4,resource_inference_ns=(end-b)/4,
                             unknown_support=int((unknown>0).sum()),known_support=int((known>0).sum())))
        assert targets>0
        x=inputs(vectors[3])
        optim=torch.optim.AdamW(r1.parameters(),lr=.0006)
        for _ in range(2):
            optim.zero_grad()
            (r1(*x)-1).square().mean().backward()
            optim.step()
        grad={k:float(z.grad.norm()) for k,z in r1.named_parameters() if z.grad is not None}
        assert grad["query.weight"]>0 and grad["kv.weight"]>0
        assert all(z.grad is None for z in shared.parameters())
        cpu=r1(*x).detach()
        assert not torch.equal(cpu,r0(*x).detach())
        cuda=None
        if torch.cuda.is_available():
            clone=R1()
            clone.load_state_dict(r1.state_dict())
            clone.cuda()
            a=clone(*(a.cuda() for a in x)).detach().cpu()
            maximum=float((cpu-a).abs().max())*8
            assert maximum<=.0001,maximum
            optim=torch.optim.AdamW(clone.parameters(),lr=.0006)
            optim.zero_grad()
            (clone(*(b.cuda() for b in x))-1).square().mean().backward()
            optim.step()
            replay=R1();replay.load_state_dict(clone.cpu().state_dict())
            maximum_after_cpu=float((replay(*x)-clone(*x)).detach().abs().max())*8
            assert maximum_after_cpu==0
            cuda=dict(device=torch.cuda.get_device_name(),max_hp_delta=maximum,after_gpu_step_cpu_restore=maximum_after_cpu)
        p1=fixed[0]["root"]["job"]
        old_b,m0,_=rt.run(p1,engine="reference")
        shadow,m1,stamps,_=rt.deployment(p1,Judge(r1,"R1",0,admit=False))
        assert old_b["hash"]==shadow["hash"] and old_b["settled"]==shadow["settled"]
        assert digest([(a,s) for _,a,s in m0])==digest([(a,s) for _,a,s in m1])
    save(OUT/output,dict(fixtures=fixtures,rows=rows,target_variants=targets,gradients=grad,cuda=cuda,
        params=dict(R0=sum(x.numel() for x in r0.parameters()),R1=sum(x.numel() for x in r1.parameters())),
        shadow_menus=len(m0),shadow_r=len(stamps),proof="exact original C and zero residual",
        partial_shuffle_hook_mask=True))
    print("resource gate",len(rows),targets,cuda,flush=True)


if __name__=="__main__":run(sys.argv[1] if len(sys.argv)>1 else "gate.json")
