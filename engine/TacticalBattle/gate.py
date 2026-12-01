"""Persist engineering results and preregister the wall endpoint before training."""
from collections import Counter
import numpy as np
from base import *
from roots import bank,load
from runner import seal

def gate():
    summary={}
    cross=read(OUT/"cross.json")
    assert len(cross)==7 and all(max(r["errors"].values())<4e-5 and r["observed"]["observed_next_intent"]>0 for r in cross.values())
    assert all(cross[a+"/96"]["isolation"]["native_bitwise_all_menus"] for a in ARMS[1:])
    for a in ARMS:
        folder=WORK/"engineering"/a
        cp=torch.load(folder/"latest.pt",map_location="cpu",weights_only=False)
        init=start(a)
        assert cp["rep6b"]==seal(a) and cp["state"]["step"]==3
        updates=[read(folder/f"update-{j:06}.json") for j in (1,2,3)]
        assert all(r["effective"]==4096 and r["ppo"]["epochs"]==2 and r["ppo"]["parity"]<4e-5 for r in updates)
        assert all(all(e[5] in ("Death","BattleVictory") for e in r["episodes"]) for r in updates)
        if a!="R0":
            for k,v in init["model"].items():
                if not k.startswith(("memory.","value","critic","classes.","outcome.")):assert torch.equal(cp["model"][k],v),k
        summary[a]=[dict(wall=r["wall_s"],collect=r["collect_s"],learn=r["learn_s"],ppo=r["ppo"]) for r in updates]
    d=WORK/"resume-proof"
    restored=torch.load(d/"latest.pt",map_location="cpu",weights_only=False)
    assert restored["rep6b"]==cp["rep6b"] and restored["state"]["step"]==3
    inv=[read(p) for p in sorted(d.glob("invocation-*.json"))]
    assert [x["exit_code"] for x in inv]==[75,0,0] and inv[-1]["reason"]=="wall budget"
    diffs={k:float((v-restored["model"][k]).abs().max()) for k,v in cp["model"].items()}
    rng_equal=restored["rng"]==cp["rng"] and all(torch.equal(restored[k],cp[k]) for k in ("cpu_rng","cuda_rng"))
    draws_equal=cp["state"]["exposures"]==restored["state"]["exposures"]
    assert rng_equal and draws_equal
    state=init["state"];g=bank(state)
    groups={};worlds=set()
    for key,encs in g.items():
        roots=[r for rows in encs.values() for r in rows]
        groups[key]=dict(roots=len(roots),remaining=sum(max(0,64-state["exposures"].get(r["id"],0)) for r in roots),encounters=len(encs))
        worlds.update(r["seed"] for r in roots)
    confirm={r["seed"] for r in load(OUT/"panel.json.gz")}
    assert not worlds.intersection(confirm)
    save(OUT/"engineering.json",dict(smoke=summary,resume=dict(invocations=inv,maximum_parameter_difference=max(diffs.values()),
        equal_rng=rng_equal,equal_exposures=draws_equal),root_groups=groups,training_worlds=len(worlds),confirm_worlds=len(confirm),world_overlap=0))
    save(OUT/"contract.json",dict(start="060fcfb",budget_per_arm_s=1800,order=list(ARMS),quota={"C":4096},minibatch=768,epochs=2,workers=8,
         prepare_threads=2,replay_limit=4e-5,exit=[49152,393216],frozen_outside=file_hash(OUTSIDE/"capacity.bin"),
         candidate="latest fully committed by equal wall deadline",common="largest shared multiple of 12 completed updates",
         confirmation_panel=file_hash(OUT/"panel.json.gz"),fresh_runs={"greedy":[2130000000,512],"sample":[2131000000,256]},
         sources={a:seal(a) for a in ARMS}))
if __name__=="__main__":gate()
