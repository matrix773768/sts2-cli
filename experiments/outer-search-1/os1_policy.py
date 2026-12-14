"""Deterministic public-menu policies. No environment, seed, future or tape access."""
from hashlib import sha256
import orjson


def fingerprint(x):
    return sha256(orjson.dumps(x,option=orjson.OPT_SORT_KEYS)).hexdigest()


def cards(req):
    d=req["decision"]
    if d["kind"]!="card":
        return None
    ids=[o["id"] for o in d["candidates"]]
    legal=[i for i in range(len(req["legal"])) if i!=req["mask"]]
    if len(ids)<2 or ids!=legal or d["base"] not in ids:
        return None
    deck=req["public"]["deck"]
    options=[]
    for o in d["candidates"]:
        label=req["legal"][o["id"]]
        post=o["projection"]
        if not label.startswith("PickCardReward {") or label!=o["action"] or not post:
            return None
        if "None" in label:
            if len(post["deck"])!=len(deck):
                return None
            options.append(("-",0))
        else:
            if len(post["deck"])!=len(deck)+1 or post["deck"][:-1]!=deck:
                return None
            c=post["deck"][-1]
            options.append((c["kind"],c["level"]))
    if options.count(("-",0))!=1:
        return None
    return ids,options


def prefer(req,policy,choices):
    ids,options=choices
    s=req["public"]
    base=req["decision"]["base"]
    if policy["method"]=="skip":
        return ids[options.index(("-",0))]
    if policy["method"]=="table":
        table=policy["table"]
        a=s["act"]-1
        scores=[table.get(name,[0.,0.])[a]+level*policy.get("up",0) for name,level in options]
        j=ids.index(base)
        i=max(range(len(ids)),key=lambda k:(scores[k],k==j))
        if scores[i]>scores[j]+policy["margin"]:
            return ids[i]
        return base
    from os1_extensions import choose
    return choose(req,policy,choices)


def act(req,policy,gate=None):
    d=req["decision"]
    base=d["base"]
    step=req["step"]
    action=base
    cause="legacy"
    if d["kind"]=="card" and policy.get("method","identity")!="identity":
        choices=cards(req)
        if choices is None:
            cause="fallback"
        else:
            cause="candidate"
            action=prefer(req,policy,choices)
            assert action in choices[0]
            if gate is not None:
                if step<gate["first"]:
                    assert action==base
                if step==gate["first"]:
                    assert gate["root"]==fingerprint(req) and action==gate["alt"]!=base
                if (step==gate["first"])!=(gate["arm"]=="first"):
                    cause="held"
                    action=base
    receipt=dict(step=step,kind=d["kind"],base=base,choice=action,reason=cause,
                 act=req["public"]["act"],seconds=0.)
    if action!=base:
        receipt["root"]=fingerprint(req)
    return action,receipt
