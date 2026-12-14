"""Public-state action ranking and strictly matched single-intervention probes."""
from resume_job import *
from continuations import play as anchor_play,roots as orig_roots
from choice import digest,eligible
from rl_natural import request_for
from rl_policy import public_request,ActorCritic
from agent3 import stripped
import rl2_rollout as roll
import rl2_timing as timer
from signals import encode
from credit_fit import vectors
from math import isfinite
import torch
import numpy as np
import bandit

native=roll.native
tables={}
net=None


def prepare(config):
    global net,tables
    net=None
    tables={}
    if "checkpoint" in config:
        net=ActorCritic().eval()
        data=torch.load(open_pin(config["checkpoint"]),weights_only=False,map_location="cpu")
        net.load_state_dict(data["model"])
    for k,rule in config["rules"].items():
        if rule["source"]=="pair":
            fit=read(open_pin(rule["model"]))
            info=fit["kinds"][k]
            target=np.array(fit["objectives"][rule["objective"]])
            mats=np.array([info["full"]]+info["parts"])@target
            tables[k]={key:mats[:,i] for i,key in enumerate(info["variables"])}
    bandit.prepare(config)


@torch.no_grad()
def score(m,k,b,rule):
    source=rule["source"]
    opts=m["decision"]["candidates"]
    if source=="first_card":
        assert k=="card"
        if any(o["projection"] is None for o in opts):
            return
        nonempty=[i for i,o in enumerate(opts) if "None" not in o["action"]]
        if not nonempty or "None" not in opts[b]["action"]:
            return
        j=nonempty[0]
        return j,[float(i==j) for i in range(len(opts))],0.
    if source=="m3":
        if any(o["projection"] is None and k!="route" and o["action"]!="ConfirmDeckSelection" for o in opts):
            return
        s,x,idx=stripped(m)
        assert idx==b
        alpha=rule["alpha"]
        prior=roll.prior(len(opts),b,alpha)
        z=net(s[None],x[None],prior[None])[0][0]
        v=z.tolist()
        return int(z.argmax()),v,0.
    pair=encode(m)
    if not pair:
        return
    ctx,items=pair
    if source=="pair":
        keys=tables[k]
        scores=[]
        for features in vectors(ctx,items,k):
            total=np.zeros(6)
            for key,value in features.items():
                if key in keys:
                    total+=value*keys[key]
            scores.append(total)
        values=np.stack(scores)
        v=values[:,0].tolist()
        best=max(range(len(v)),key=v.__getitem__)
        # Delete-one-fold jackknife for a contrast, used only as a gate.
        theta=values[best,1:]-values[b,1:]
        noise=float(theta.std()*np.sqrt(len(theta)-1))
        return best,v,noise
    if source in ("table","camp"):
        v=bandit.rate(k,ctx,items,rule)
        j,_=bandit.distribution(v,b,items,dict(rule,margin=0.),k,ctx[0])
        return j,v,0.
    if source=="legacy_rank":
        from orl_rank import evaluate
        index,values=evaluate(m,rule["config"])
        if values is not None:
            return [o["id"] for o in opts].index(index),values,0.
        return
    raise AssertionError(source)


def choose(raw,policy,intervention):
    m=public_request(raw)
    d=m["decision"]
    k=d["kind"]
    a=m["public"]["act"]
    opts=d["candidates"]
    ids=[o["id"] for o in opts]
    base_id=d["base"]
    b=ids.index(base_id)
    assert len(ids)==len(set(ids))
    legal=[j for j in range(len(m["legal"])) if j!=m["mask"]]
    assert all(i in legal and m["legal"][i]==o["action"] for i,o in zip(ids,opts))
    receipt=dict(step=m["step"],act=a,kind=k,base=base_id,choice=base_id,reason="fallback",seconds=0.)
    if intervention and intervention["step"]==m["step"]:
        assert digest(m)==intervention["root"] and eligible(m) and intervention["action"] in ids
        receipt.update(reason="intervention",choice=intervention["action"])
        return receipt["choice"],receipt
    rule=policy["rules"].get(k)
    if not rule or a not in rule.get("acts",[1,2]) or len(ids)<2 or ids!=legal:
        return base_id,receipt
    scored=score(m,k,b,rule)
    if not scored:
        return base_id,receipt
    j,v,noise=scored
    assert len(v)==len(ids) and all(map(isfinite,v)) and isfinite(noise)
    margin=rule.get("margin",0.)
    if isinstance(margin,list):
        margin=margin[a-1]
    pick=j if v[j]-v[b]>margin+rule.get("sigma",0.)*noise else b
    if rule["source"]=="m3" and not margin:
        pick=j
    if rule.get("tie_safe") and v[j]==v[b]:
        pick=b
    if k=="card":
        skip="None" in opts[b]["action"]
        if rule.get("veto"):
            # Decide whether the original card is worth adding. Never replace it by a third option.
            null=[i for i,o in enumerate(opts) if "None" in o["action"]]
            if not skip and len(null)==1:
                pick=null[0] if v[null[0]]>v[b]+margin else b
            else:
                pick=b
        if rule.get("skip_only") and not skip:
            pick=b
        if rule.get("keep_skip") and skip:
            pick=b
        if rule.get("take_only") and "None" in opts[pick]["action"]:
            pick=b
    receipt.update(reason="learned",scores=v,noise=noise,best=ids[j],index=pick,
        choice=ids[pick],policy=native.SPEC["model"]["sha256"])
    return receipt["choice"],receipt


def targeted(seed,world):
    by_step={r["step"]:r for r in world["rows"]}
    for f in orig_roots(seed,world):
        if f["kind"] not in ("route","card"):
            yield f
            continue
        m=public_request(request_for(world,by_step[f["step"]]))
        assert digest(m)==f["root"]
        opts=m["decision"]["candidates"]
        ids=[o["id"] for o in opts]
        b=ids.index(f["original"])
        j,v,_=score(m,f["kind"],b,{"source":"m3","alpha":0.})
        alt=ids[j]
        label="raw"
        if f["kind"]=="card":
            null=[o["id"] for o in opts if "None" in o["action"]]
            if len(null)==1 and null[0]!=f["original"]:
                alt=null[0]
                label="skip"
        if alt==f["original"]:
            alt=f["action"]
            label="random"
        assert alt in ids and alt!=f["original"]
        yield dict(f,action=alt,selection=label)


def setup(spec):
    timer.initialize(spec)
    policy=native.POLICY
    assert policy["method"]=="credit"
    prepare(policy)
    native.decide=choose
    if spec["roots"]:
        # Retain the RL-1 fork engine's identical prefix, snapshot and digest checks.
        native.play=anchor_play
        native.roots=targeted if policy.get("targeted") else orig_roots
