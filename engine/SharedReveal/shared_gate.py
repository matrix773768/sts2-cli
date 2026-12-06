"""Independent CPU and native feature acceptance, including three real card implementations."""
from collections import Counter
from time import perf_counter_ns

import torch

from shared_model import Encoder, Judge, architecture, facts
from shared_paths import OUT, PREV, open_pin, read, save, sha
from shared_runtime import Runtime,p
from runtime_audit import parity,strip_menu


def official_cases():
    data=read(OUT/"production-pilot.json")
    examples=[read(open_pin(r["asset"])) for r in data["files"] if r["selected"]]
    return [read(open_pin(t["recipe"])) for t in examples]


def original_context(rt,pack):
    root=pack["root"]
    w,_,_=rt.run(dict(root["job"],s1_input=True,one_step=True))
    frozen,_,_=rt.run(dict(root["job"],one_step=True),engine="reference")
    parity(w["search_log"][0],frozen["search_log"][0])
    assert w["hash"]==frozen["hash"]
    first=w["search_log"][0]
    return first["s1_context"],pack["entry"]["deck"]


def same_battle(rt, job, model):
    baseline,m0,_=rt.run(job,engine="reference")
    shadow,m1,stamps,_=rt.deployment(job,Judge(model,1.,admit=False))
    assert baseline["hash"]==shadow["hash"] and baseline["settled"]==shadow["settled"]
    native_menu=lambda x:{k:v for k,v in strip_menu(x).items() if k!="scores"}
    assert [native_menu(x) for x in baseline["search_log"]]==[native_menu(x) for x in shadow["search_log"]]
    assert [(i,vals) for _,i,vals in m0]==[(i,vals) for _,i,vals in m1]
    assert all(not s["released"] for s in stamps)
    return dict(menus=len(m0),r_calls=len(stamps))


def inspect_fixture(rt,job,enc,head):
    rt.fixture=open_pin(read(OUT/"fixture-build.json")["binary"])
    records={}
    tested=("ShrugItOff","Skim","BattleTrance")
    for energy in (1,3):
        q=dict(job,s1_fixture=energy,one_step=True,s1_input=True)
        w,_,_=rt.run(q,engine="fixture")
        m,=w["search_log"];ctx=m["s1_context"];b=ctx["board"]
        assert b["energy"]==energy
        chosen={a["binding"]["card"]:a for a in ctx["actions"] if a["binding"]["card"] in tested}
        assert set(chosen)==set(tested)
        order=[chosen[k]["native"] for k in tested]
        deck=job["fixture_deck"]
        x=enc.features(ctx,deck,order)
        assert all(torch.equal(x[i],enc.features(ctx,deck,[a])[0]) for i,a in enumerate(order))
        predicted=(b["hp"]-head(x).flatten()*8).detach().tolist()
        props={k:facts(b,chosen[k])[2] for k in tested}
        assert [props[k]["draw_request"] for k in tested]==[1,4,3]
        assert [props[k]["paid"] for k in tested]==[1,1,0]
        assert [props[k]["payment_energy"] for k in tested]==[energy-1,energy-1,energy]
        lines=[]
        if energy==3:
            for k in tested:
                a=chosen[k]["native"]
                played,_,_=rt.run(dict(job,s1_fixture=energy,audit_force=[a],witness=True),engine="fixture")
                f,=played["settled"]
                assert f["actions"][0][1]==a and len(played["rows"])>=2
                assert played["search_log"][0]["step"]==1
                replayed,=p.sim([dict(job,s1_fixture=energy,open=True,search=False,
                                       force=[a[1] for a in f["actions"]])],rt.fixture)
                assert replayed["settled"]==played["settled"]
                lines.append(dict(card=k,action=a,first_research=1,native_replay=True,
                                  before_hand=[a["kind"] for a in played["rows"][0]["board"]["hand"]],
                                  after_hand=[a["kind"] for a in played["rows"][1]["board"]["hand"]],
                                  early_action=f["actions"][0][2],terminal_HP=f["hp"]))
        records[str(energy)]=dict(cards=props,scores=predicted,distinct=bool(torch.unique(x,dim=0).shape[0]==3),
                                  feature=x,board=b,continuation=lines)
    assert not torch.equal(records["1"]["feature"],records["3"]["feature"])
    for r in records.values(): del r["feature"]
    return records


def run(rt):
    model=p.value().model
    model.load_state_dict(rt.model)
    encoder=Encoder(model)
    head=architecture()
    saved={k:v.clone() for k,v in model.state_dict().items()}
    optimizer=torch.optim.AdamW(head.parameters(),lr=.0006)
    rows=official_cases()
    invariance=[]
    native_activity=Counter()
    for pack in rows[:10]:
        ctx,deck=original_context(rt,pack)
        root=pack["root"]["job"]
        a=ctx["actor"]
        ks=[x["native"] for x in ctx["actions"]]
        one=encoder.features(ctx,deck,ks)
        i=ks.index(a)
        own=encoder.features(dict(ctx,source_role="F"),deck,[a])
        assert torch.equal(one[i],own[0])
        assert torch.equal(own,encoder.features(dict(ctx,source_role="R"),deck,[a]))
        for hidden in (27918,82713):
            changed,_,_=rt.run(dict(root,s1_input=True,one_step=True,paired_sample=hidden))
            new=changed["search_log"][0]["s1_context"]
            assert new==ctx
            assert torch.equal(own,encoder.features(new,deck,[a]))
        native_activity.update(menus=1,actions=len(ks))
        for current in ctx["actions"]:
            at=current["target"]
            if at is not None:
                assert current["binding"]["action"].endswith(f"target: Some({at}) }}")
                native_activity["target_bindings"]+=1
            if current["event"]: native_activity["native_events"]+=1
        loss=(head(own).flatten()-1).square().mean()
        optimizer.zero_grad();loss.backward();optimizer.step()
        assert all(t.grad is None and torch.equal(saved[k],t) for k,t in model.named_parameters())
        invariance.append(dict(id=pack["root"]["id"],equal_public=True,equal_inputs=True,actions=len(ks)))
    native_activity["conditions"]=2*len(invariance)
    shadow=[same_battle(rt,w["entry"]["job"],head) for w in rows[:5]]
    # Force exactly one legal gate opening as a native wiring witness, separate from deployment selection.
    accepted=0
    def witness(ctx,deck,index,values,backbone):
        nonlocal accepted
        allowed=accepted==0
        accepted+=int(allowed)
        return index+len(values)*allowed,dict(released=allowed)
    job=rows[0]["entry"]["job"]
    changed,_,log,_=rt.deployment(job,witness)
    outcome,=changed["settled"]
    replay=rt.verify_original(dict(job,open=True,search=False,force=[a[1] for a in outcome["actions"]]))
    assert replay["settled"]==changed["settled"] and accepted==1
    releases=[m for m in changed["search_log"] if "released" in m]
    assert len(releases)==1 and not releases[0]["has_reference"]
    selected=releases[0]
    step=selected["step"]
    path=selected["options"][selected["released"]]["actions"]
    assert [a[1] for a in outcome["actions"][step:step+len(path)]]==path
    # SEARCH-0 inputs are engineering witnesses only.
    previous=read(PREV/"reference-design.json")["pilot"][:4]
    for r in previous:
        w,_,_=rt.run(dict(r["job"],s1_input=True,one_step=True))
        m,=w["search_log"]
        from pipeline import digest
        assert digest(m["options"])==r["census"]["menu_digest"] and digest(m.get("scores"))==r["census"]["score_digest"]
    fixture=inspect_fixture(rt,dict(job,fixture_deck=rows[0]["entry"]["deck"]),encoder,head)
    clock=[]
    for pack in rows[:10]:
        ctx,deck=original_context(rt,pack)
        acts=[r["native"] for r in ctx["actions"]]
        st=perf_counter_ns()
        encoder.features(ctx,deck,acts[:1])
        middle=perf_counter_ns()
        encoder.features(ctx,deck,acts)
        clock.append(dict(candidates=len(acts),single_ns=middle-st,menu_ns=perf_counter_ns()-middle))
    save(OUT/"gate.json",dict(shadow=shadow,frozen_C=True,invariance=invariance,native_activity=native_activity,
        fixture=fixture,performance=clock,inputs=encoder.clock,fixture_engine=sha(OUT/"fixture-build.json"),
        original_gate=dict(step=step,path=path,native_replay=True),frozen_score=True,gradients_frozen=True,
        search0_roots=len(previous),parameters=sum(x.numel() for x in head.parameters())))
    print("engineering gate",native_activity,"shadow",shadow,flush=True)


if __name__=="__main__":
    with Runtime() as runtime: run(runtime)
