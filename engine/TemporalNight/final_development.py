"""Evaluate an unevaluated last checkpoint on its already frozen developer panel."""
from argparse import ArgumentParser
from time import time

import torch

from act_native import p, source_pins
from act_train import DEV as ACT, comparative, execute, seeds
from full_native import DEV as FULL, build_pins
from full_train import evaluate, outcome_order
from night_paths import RAW, cutoff, read, save, sha


def bind(pin):
    path=RAW/pin["path"]
    assert sha(path)==pin["sha256"]
    return path


def act(lanes,end):
    pth=ACT/"learning.json"
    if not pth.exists() or not (ACT/"end.json").exists():
        return "missing"
    r=read(pth)
    marker=read(ACT/"end.json")
    g=marker["latest"]["generation"]
    if str(g) in r["points"]:
        return "already-evaluated"
    backend=read(ACT/"backend.json")
    state=p.native.model_from(bind(marker["latest"]["deployment"]),"cpu")
    panel=seeds("N5-dev")
    measured=execute(f"dev-last-{g:03}",backend["winner"],source_pins(),panel,end,lanes,
                     candidate=backend["candidate"],model=state)
    if measured["verified"]==len(panel):
        measured["vs_initial"]=comparative(r["points"]["0"],measured,panel)
        r["points"][str(g)]=dict(measured,role="final diagnostics after the deployment choice was frozen")
        save(pth,r)
        return "final-replay-complete"
    return "time-limited"


def full(lanes,end):
    pth=FULL/"learning.json"
    if not pth.exists() or not (FULL/"end.json").exists():
        return "missing"
    r=read(pth)
    g=r["latest"]["generation"]
    if str(g) in r["evaluations"]:
        return "already-evaluated"
    record=read(ACT/"end.json")
    backend=read(ACT/"backend.json")
    base=p.native.model_from(bind(record["best"]["deployment"]),"cpu")
    actor=p.native.learning.Value().eval();critic=p.native.learning.Value().eval()
    obj=torch.load(bind(r["latest"]["deploy"]),map_location="cpu",weights_only=True)
    assert obj["identity"]==dict(contract=sha(FULL/"contract.json"),generation=g)
    actor.load_state_dict(obj["actor"]);critic.load_state_dict(obj["full_critic"])
    measured=evaluate(f"dev-last-{g:03}",actor,critic,r["latest"],backend,source_pins(),build_pins(),base,lanes,end)
    if measured["verified"]==measured["allocated"]:
        r["evaluations"][str(g)]=measured
        best=int(max(r["evaluations"],key=lambda k:(outcome_order(r["evaluations"][k]),-int(k))))
        r["best"]=best
        r["best_checkpoint"]=read(FULL/"points"/f"{best:03}.json")
        save(pth,r)
        prior=read(FULL/"end.json")
        save(FULL/"end.json",dict(prior,best=best,final_evaluation=time()))
        return "final-replay-complete"
    return "time-limited"


if __name__ == "__main__":
    ap=ArgumentParser()
    ap.add_argument("--lanes",type=int,default=12)
    cli=ap.parse_args()
    torch.set_num_threads(1)
    stop=cutoff()-300
    results={}
    for k, fn in (("N5",act),("N6",full)):
        if time()+120<stop:
            results[k]=fn(cli.lanes,stop)
    print(results,flush=True)
