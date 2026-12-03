"""Use REP-11C's unmodified fit loop; intercept its saves for REP-11D bookkeeping."""
import math,os,shutil
from contract import *
import train
from compact import load_training
from train_scale import torch,store_state
def run():
    before=pins()
    save(OUT/"frozen-before.json",before)
    origin=historical("latest");best=historical("best")
    a=torch.load(origin,map_location="cpu",weights_only=False)
    assert a["step"]==32768 and a["optimizer"]["state"] and a["rng"] and len(a["curves"])==128
    assert min(a["curves"],key=lambda x:x["score"])["step"]==32000
    if not checkpoint("latest").exists():
        shutil.copyfile(origin,checkpoint("latest"))
        shutil.copyfile(best,checkpoint("best"))
    train.OUT=OUT;train.MODELS=MODELS;train.STEPS=TARGET
    data=load_training(196608);assert len(data)==229345
    panel=train.historical_panel()
    resumed=torch.load(checkpoint("latest"),map_location="cpu",weights_only=False)
    first=resumed["step"];prior_scores=[r["score"] for r in resumed["curves"] if r["step"]>32768]
    interval_best=min(prior_scores,default=math.inf)
    boundary=now()
    print("loaded",len(data),first,boundary,flush=True)
    def observe(path,state):
        nonlocal interval_best,boundary
        row=state["curves"][-1]
        if not all(math.isfinite(row[k]) for k in ("train_bce","dev_natural_bce","dev_group_cf_bce","score")):
            raise FloatingPointError(f"nonfinite metric at {state['step']}; previous checkpoint preserved")
        if path!=checkpoint("latest"):
            store_state(path,state);return
        step=state["step"]
        if row["score"]<interval_best:
            store_state(checkpoint("interval-best"),state);interval_best=row["score"]
        if step in MILESTONES:store_state(checkpoint(step),state)
        store_state(path,state)
        end=now()
        with (LOG/"boundaries.jsonl").open("a",encoding="utf8") as f:
            import json
            f.write(json.dumps(dict(step=step,epoch=end,wall_seconds=end-boundary,train_and_dev_seconds=row["seconds"]))+"\n")
        boundary=end
    train.store_state=observe
    # Check admission slightly early so the in-flight 256-update window finishes inside the reserve.
    train.fit("B-XL",data,panel,CUTOFF-45)
    curve=read(OUT/"B-XL-curve.json")
    save(OUT/"training-end.json",dict(step=curve[-1]["step"],finished=now(),start=first,eligible=len(data),
        selection_worlds=2048,outcome="target" if curve[-1]["step"]==TARGET else "budget"))
if __name__=="__main__":run()
