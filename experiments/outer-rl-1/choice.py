"""A deterministic policy receives only pre-action public features and legal options."""
from hashlib import sha256
import orjson
from rl_policy import public_request


def digest(value):
    return sha256(orjson.dumps(value,option=orjson.OPT_SORT_KEYS)).hexdigest()


def eligible(req):
    d = req["decision"]
    opts = d["candidates"]
    ids = [o["id"] for o in opts]
    legal = [i for i in range(len(req["legal"])) if i != req["mask"]]
    assert d["base"] in ids and len(set(ids)) == len(ids)
    assert all(i in legal and req["legal"][i]==o["action"] for i,o in zip(ids,opts))
    if len(legal)<2 or ids != legal:
        return False
    return d["kind"]=="route" or all(o["projection"] is not None for o in opts)


def decide(raw, policy, intervention):
    req = public_request(raw)
    d = req["decision"]
    base = d["base"]
    choice = base
    scores = None
    if eligible(req):
        if policy.get("scope"):
            from orl_rank import evaluate
            choice,scores = evaluate(req,policy)
        reason = "policy"
        if intervention and intervention["step"]==req["step"]:
            assert intervention["root"]==digest(req)
            choice = intervention["action"]
            reason = "intervention"
    else:
        reason = "fallback"
    assert choice in [o["id"] for o in d["candidates"]]
    return choice,dict(step=req["step"],kind=d["kind"],act=req["public"]["act"],
        base=base,choice=choice,reason=reason,scores=scores,seconds=0.)
