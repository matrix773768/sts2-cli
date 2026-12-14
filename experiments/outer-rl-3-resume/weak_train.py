"""Matched new MC-PPO training at alpha=.10 or 0. Use the archived optimizer and sampler."""
from resume_job import *
from agent3 import stripped
import rl2_train
import rl_ppo
from rl2_rollout import prior
from time import time
from math import log
import torch


def batch(block,arm,deadline):
    plan=read(JOB/f"panels/{block}/plan.json")
    spec=plan["spec"]
    policy=read(open_pin(spec["model"]))
    assert spec["mode"]=="sample" and policy["alpha"]==(.1 if block.startswith("weak") else 0.) and policy["method"]=="mask"
    rows=[]
    for w,digest in rl2_train.worlds(block):
        assert time()<deadline
        if not w["resolved"]:
            continue
        menus={m["step"]:m for m in w["menus"]}
        rewards={t["step"]:t for t in w["reward"]["transitions"]}
        for d in w["decisions"]:
            if d["reason"]!="sample":
                continue
            assert d["policy"]==policy["checkpoint"]["sha256"]
            s,o,b=stripped(menus[d["step"]])
            assert abs(log(d["probs"][d["index"]])-d["logp"])<1e-8
            rows.append((s,o,prior(len(o),b,policy["alpha"]),torch.tensor(d["probs"]),d["index"],
                         d["logp"],d["old_v"],rewards[d["step"]]["G"][1],(d["act"],d["kind"])))
    spec["checkpoint"]=policy["checkpoint"]
    return plan,digest,rows


def setup():
    active()
    verify_backend()
    ancestor=read(EARLY/"models/M0.json")["checkpoint"]
    assert ancestor==read(EARLY/"checkpoints/M1.json")["parent"]
    init=torch.load(open_pin(ancestor),weights_only=False,map_location="cpu")
    assert init["generation"]==0
    assert all(torch.count_nonzero(init["model"][f"actor.{key}"])==0 for key in ("bias","weight"))
    fixed(JOB/"models/W0.json",dict(checkpoint=ancestor,alpha=.1,method="mask"))
    assert rl2_train.JOB==JOB
    rl_ppo.JOB=JOB
    rl_ppo.load_batch=batch
    # RL-0 spells the same budget field 'deadline'. Only adapt that field in memory.
    def config(path):
        value=read(path)
        if path==JOB/"start.json":
            assert value["end"]==END.isoformat()
            return dict(value,deadline=value["end"])
        return value
    rl_ppo.read=config
    lock=JOB/"weak-plan.json"
    repeat=read(JOB/"repeat-plan.json")["plan"]
    plan=dict(alpha=.1,initial=ancestor,compare="repeat-a10",weak="repeat-weak",first=repeat["first"],
              count=repeat["count"],reward=1,updates_per_generation=192,train_first=[4310100000,4310110000,4310120000],dose=768)
    if not lock.exists():
        assert not (JOB/"panels/repeat-legacy").exists()
        save(lock,dict(plan=plan,when=now().isoformat()))
    assert read(lock)["plan"]==plan
    fixed(JOB/"models/X0.json",dict(checkpoint=ancestor,alpha=0.,method="mask"))
    free=JOB/"free-plan.json"
    extra=dict(plan,alpha=0.,weak="repeat-free",evaluation=[.1,0.],priority="common alpha first")
    if not free.exists():
        assert not (JOB/"panels/free1").exists() and not (JOB/"panels/repeat-legacy").exists()
        save(free,dict(plan=extra,when=now().isoformat()))
    assert read(free)["plan"]==extra
    return plan


def train(plan,free=False):
    letter="X" if free else "W"
    alpha=0. if free else .1
    for g,first in enumerate(plan["train_first"],1):
        active()
        block=("free" if free else "weak")+str(g)
        prev=letter+str(g-1)
        name=letter+str(g)
        old=HISTORY/"panels/train-B1" if g==1 else EARLY/f"panels/mask-{g}"
        assert read(old/"plan.json")["seeds"]==list(range(first,first+plan["dose"]))
        stock.supervise(block,first,plan["dose"],"sample",prev)
        active()
        dest=JOB/f"checkpoints/{name}.json"
        if not dest.exists():
            rl_ppo.train(block,letter,name)
        c=read(dest)
        assert c["block"]==block and c["generation"]==g and c["updates"]==192
        assert c["parent"]==read(JOB/f"models/{prev}.json")["checkpoint"]
        open_pin(c["checkpoint"])
        fixed(JOB/f"models/{name}.json",dict(checkpoint=c["checkpoint"],alpha=alpha,method="mask"))
        print(name,c["decisions"],round(c["epochs"][-1]["kl"],6),flush=True)


def evaluate(plan,raw=False):
    active()
    fixed(JOB/"models/X3-a10.json",dict(read(JOB/"models/X3.json"),alpha=.1))
    for name,mode,model in [("repeat-legacy","legacy",None),("repeat-a10","greedy","a10"),
                            ("repeat-weak","greedy","W3"),("repeat-free","greedy","X3-a10")]:
        active()
        stock.supervise(name,plan["first"],plan["count"],mode,model)
    if raw:
        active()
        stock.supervise("repeat-zero",plan["first"],plan["count"],"greedy","X3")


if __name__=="__main__":
    plan=setup()
    if len(sys.argv)>1:
        with exclusive("sequence"):
            if "train" in sys.argv:
                train(plan)
            if "free" in sys.argv:
                train(plan,True)
            if "evaluate" in sys.argv:
                evaluate(plan,"raw" in sys.argv)
    else:
        print(plan["first"],plan["count"],plan["alpha"],flush=True)
