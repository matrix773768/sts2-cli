"""Use the unchanged RL-0 optimizer, replacing only the rollout adapter."""
from rl2_env import JOB, END, read, save, pin, open_pin, exclusive, active
from rl2_rollout import features, prior
from hashlib import sha256
from time import time
import gzip
import orjson
import numpy as np
import torch
import rl_ppo as original


def worlds(block):
    folder=JOB/"panels"/block
    plan=read(folder/"plan.json")
    result=read(folder/"result.json")
    assert result["families"]==len(plan["seeds"]) and open_pin(result["plan"])==folder/"plan.json"
    digest=sha256()
    for seed in plan["seeds"]:
        receipt=read(folder/f"{seed}.receipt.json")
        assert receipt["seed"]==seed and receipt["spec"]==plan["spec"]
        digest.update(bytes.fromhex(receipt["file"]["sha256"]))
        raw=orjson.loads(gzip.decompress(open_pin(receipt["file"]).read_bytes()))
        assert raw["spec"]==plan["spec"] and raw["seed"]==seed
        r,=raw["worlds"]
        assert r["seed"]==seed and r["full"]==receipt["full"] and r["resolved"]==receipt["effective"]
        if r["resolved"]:
            assert r["full"] and r["reward"]["replayed"]
        else:
            assert r["full"] or (r["status"] in ("NativeCMismatch","NativeTerminalMismatch") and open_pin(r["quarantine"]))
        yield r,digest.hexdigest()


def batch(block,arm,deadline):
    assert arm in "ABCD"
    plan=read(JOB/"panels"/block/"plan.json")
    spec=plan["spec"]
    policy=read(open_pin(spec["model"]))
    alpha=policy["alpha"]
    assert spec["mode"]=="sample" and alpha==(.8 if arm=="A" else .3)
    rows=[]
    for r,digest in worlds(block):
        assert time()<deadline
        if not r["resolved"]:
            continue
        menus={m["step"]:m for m in r["menus"]}
        rewards={m["step"]:m for m in r["reward"]["transitions"]}
        for d in r["decisions"]:
            if d["reason"]!="sample":
                continue
            assert d["policy"]==policy["checkpoint"]["sha256"]
            s,o,b=features(menus[d["step"]])
            assert abs(np.log(d["probs"][d["index"]])-d["logp"])<1e-8
            rows.append((s,o,prior(len(o),b,alpha),torch.tensor(d["probs"]),d["index"],d["logp"],d["old_v"],
                         rewards[d["step"]]["G"][{"A":1,"B":1,"C":2,"D":3}[arm]],(d["act"],d["kind"])))
    spec["checkpoint"]=policy["checkpoint"]
    return plan,digest,rows


def fit(block,arm,g):
    name=arm+str(g)
    active()
    with exclusive("fit-"+name):
        original.JOB=JOB
        original.load_batch=lambda block,unused,deadline:batch(block,arm,deadline)
        report=JOB/f"checkpoints/{name}.json"
        if not report.exists():
            original.train(block,arm,name)
        rec=read(report)
        assert rec["block"]==block and rec["arm"]==arm and rec["generation"]==g
        assert rec["parent"]==read(JOB/f"models/{arm if g>1 else ('A' if arm=='A' else 'B')}{g-1}.json")["checkpoint"]
        open_pin(rec["checkpoint"])
        target=JOB/f"models/{name}.json"
        spec=dict(checkpoint=rec["checkpoint"],alpha=.8 if arm=="A" else .3)
        if not target.exists():
            save(target,spec)
        assert read(target)==spec
        print(name,rec["decisions"],rec["updates"],rec["baseline"]["explained_variance"],rec["epochs"][-1]["kl"],flush=True)
