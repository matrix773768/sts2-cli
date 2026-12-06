"""Verify the public draw law, tensor path and frozen native replays."""
from copy import deepcopy
from time import perf_counter_ns

import torch

from draw_paths import BASE, OUT, RAW, open_pin, read, save
from draw_model import EXACT, REFERENCE, UNKNOWN, ProbabilityEncoder, draw_probability, initial, inputs
from general_gate import conditions, make_fixture
from general_model import ResourceEncoder
import general_runtime
from general_runtime import Runtime,p
from runtime_audit import parity


def watched(ctx, game_deck, encoder):
    cards={x["binding"]["card"]:x for x in ctx["actions"]}
    card=cards["Skim"]
    n=card["native"]
    board=ctx["board"]
    sample=board["bag"][0][0]
    arranged=dict(board,top=[sample],bag=[[sample,1]],bottom=[sample],discard=[sample,sample])
    law=draw_probability(arranged,card)
    assert law.reference==law.exact==[1.,1.,1.,.5,.5]
    unrelated=dict(arranged,relics=arranged["relics"]+[["UnreviewedRelic",None]])
    a=draw_probability(unrelated,card)
    assert a.reference==law.reference and all(x is None for x in a.exact)
    cannot=dict(unrelated,powers=unrelated["powers"]+[["NoDraw",1]])
    a=draw_probability(cannot,card)
    assert a.reference==[0.]*5 and all(x is None for x in a.exact)
    enchanted=dict(arranged,discard=[dict(sample,enchantments=[["PerfectFit",1]]),sample])
    a=draw_probability(enchanted,card)
    assert a.reference==law.reference and a.exact==[1.,1.,1.,None,None]
    full=dict(arranged,hand=board["hand"]+[sample]*(10-len(board["hand"])))
    a=draw_probability(full,card)
    assert sum(a.reference)==1==sum(a.exact)
    unknown=dict(card,hand_slot=None)
    assert draw_probability(arranged,unknown).reference is None
    x=encoder.material(ctx,game_deck,[n])
    assert x["weights"][0,card["hand_slot"],0]==0
    assert x["weights"][0,:len(board["hand"]),1:].count_nonzero()==0
    return x


def unseen_real(encoder, rt):
    profiles=[]
    picked={}
    for entry in read(BASE/"features-main.json")["roots"]:
        if entry["split"]!="dev":continue
        recipe=read(open_pin(entry["recipe"]))
        for a in recipe["routes"]:
            if "context" not in a or len(a["path"])!=1:continue
            ctx=a["context"]
            action=next(x for x in ctx["actions"] if x["native"]==a["action"])
            law=draw_probability(ctx["board"],action)
            if not law.reference or not any(law.reference):continue
            if law.status=="reference_only" and any(q.startswith("relic/") for q in law.reasons):
                picked.setdefault("unaudited_relic",(entry,recipe,a))
            if law.status=="exact":
                picked.setdefault("exact",(entry,recipe,a))
        if len(picked)==2:break
    assert "unaudited_relic" in picked
    for case,(entry,recipe,a) in picked.items():
        job=recipe["root"]["job"]
        result,_,_=rt.run(dict(job,one_step=True,s1_input=True))
        old,_,_=rt.run(dict(job,one_step=True),engine="reference")
        m,=result["search_log"]
        parity(m,old["search_log"][0])
        ctx=m["s1_context"]
        assert ctx==a["context"]
        x=encoder.material(ctx,recipe["deck"],[a["action"]])
        h,exact,unknown,reference=x["weights"].unbind(-1)
        assert reference.sum()>0 and not ((h>0)&((exact>0)|(reference>0)|(unknown>0))).any()
        if case=="unaudited_relic":assert exact.sum()==0 and unknown.sum()>0
        for seed in (132133,132137,132149):
            w,_,_=rt.run(dict(job,one_step=True,s1_input=True,paired_sample=seed))
            other=w["search_log"][0]["s1_context"]
            assert other==ctx
            z=encoder.material(other,recipe["deck"],[a["action"]])
            assert all(torch.equal(l,r) for l,r in zip(inputs(x),inputs(z),strict=True))
        profiles.append(dict(case=case,root=entry["id"],card=a["card"],law=x["laws"][0],hidden_probes=3))
    return profiles


def run():
    general_runtime.RAW=RAW
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
        encoder=ProbabilityEncoder(backbone)
        fixtures,_=make_fixture(rt,ResourceEncoder(backbone))
        from general_paths import PREVIOUS
        item=next(x for x in read(PREVIOUS/"production-pilot.json")["files"] if x["selected"])
        spec=read(open_pin(read(open_pin(item["asset"]))["recipe"]))
        entry=spec["entry"]
        w,_,_=rt.run(dict(entry["job"],s1_fixture=3,s1_input=True,one_step=True),engine="fixture")
        ctx=w["search_log"][0]["s1_context"]
        x=watched(ctx,entry["deck"],encoder)
        pmodel,origin=initial()
        args=inputs(x)
        ref=x["base"]
        assert torch.equal(pmodel(*args),pmodel.base(ref).flatten())
        with torch.no_grad():pmodel.fuse[-1].weight.fill_(.1)
        objective=pmodel(*args).sum()
        objective.backward()
        g=pmodel.fuse[0].weight.grad
        n=48+96+12
        assert g[:,n:n+32].abs().sum()>0 and g[:,80:112].abs().sum()>0
        assert all(k.grad is None for k in backbone.parameters())
        with torch.no_grad():
            pure=pmodel.reads(*args[:4]).reshape(1,4,32)
            for i in (EXACT,REFERENCE):
                changed=list(args)
                changed[3]=args[3].clone()
                changed[3][:,:,i]=0
                q=pmodel.reads(*changed[:4]).reshape(1,4,32)
                assert not torch.equal(q[:,i],pure[:,i])
                assert all(torch.equal(q[:,j],pure[:,j]) for j in range(4) if j!=i)
        proof=unseen_real(encoder,rt)
        more=[]
        for s in conditions()[:5]:
            ctx=s["paths"][0]["context"] if "paths" in s else next(x["context"] for x in s["routes"] if "context" in x)
            ids=[a["native"] for a in ctx["actions"]]
            old=ResourceEncoder(backbone).material(ctx,s["deck"],ids)
            new=encoder.material(ctx,s["deck"],ids)
            assert torch.equal(old["base"],new["base"])
            more.append(s["root"]["id"])
        save(OUT/"gate.json",dict(source=origin,params=sum(v.numel() for v in pmodel.parameters()),
            gradients={"exact":float(g[:,80:112].norm()),"reference":float(g[:,n:n+32].norm())},
            fixtures=fixtures,witnesses=proof,immutable_common=more,passed=True))
    print("gate passed",proof,flush=True)


if __name__=="__main__":run()
