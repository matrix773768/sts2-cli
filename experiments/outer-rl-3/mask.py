"""Replicate RL-2 B, deleting only the explicit base indicator in the learned residual."""
from night import *
import cohort as stock
from agent3 import stripped
import rl2_train as adapter
import rl_ppo
import torch

def fit(g):
    active()
    spec=read(JOB/f"models/M{g-1}.json")
    name="M"+str(g)
    block="train-B1" if g==1 else "mask-"+str(g)
    adapter.features=stripped
    adapter.JOB=HISTORY if g==1 else JOB
    def load(block,unused,deadline):
        plan,digest,rows=adapter.batch(block,"B",deadline)
        assert plan["spec"]["checkpoint"]==spec["checkpoint"]
        if g==1:
            assert digest==read(TWO/"checkpoints.json")["B1"]["experience"]
        return plan,digest,rows
    rl_ppo.JOB=JOB
    rl_ppo.load_batch=load
    report=JOB/f"checkpoints/{name}.json"
    if not report.exists():
        rl_ppo.train(block,"M",name)
    data=read(report)
    assert data["parent"]==spec["checkpoint"] and data["generation"]==g and data["updates"]==192
    open_pin(data["checkpoint"])
    target=JOB/f"models/{name}.json"
    cfg=dict(checkpoint=data["checkpoint"],alpha=.3,method="mask")
    if not target.exists():
        save(target,cfg)
    assert read(target)==cfg
    print(name,data["decisions"],data["epochs"][-1]["kl"],flush=True)


def put(name,spec):
    path=JOB/f"models/{name}.json"
    if not path.exists():
        save(path,spec)
    assert read(path)==spec


def run():
    verify_backend()
    for g in range(1,4):
        active()
        if g>1:
            stock.supervise("mask-"+str(g),4310100000+10000*(g-1),768,"sample","M"+str(g-1))
        fit(g)
    put("B3",dict(read(HISTORY/"models/B3.json"),method="marked"))
    put("raw",dict(read(JOB/"models/M3.json"),alpha=0.))
    for label,mode,model in [("legacy","legacy",None),("bare","greedy","raw"),("masked","greedy","M3"),
                              ("control","sample","B3"),("sample","sample","M3")]:
        active()
        if left()<11000:
            break
        stock.supervise("check-"+label,3170100000,1024,mode,model)


if __name__=="__main__":
    with exclusive("mask"):
        if "pilot" in sys.argv:
            fit(1)
            stock.supervise("pilot-mask",3170000000,40,"sample","M1")
        else:
            run()
