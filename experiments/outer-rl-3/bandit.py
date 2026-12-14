"""Learned absolute scores are independent of the fallback choice. Apply thresholds afterward."""
from math import log,isfinite
from hashlib import sha256
from bisect import bisect_right
from itertools import accumulate
from signals import encode
from effects import candidates
from night import open_pin,read
from rl_policy import public_request
import rl2_rollout as roll

params={}

def prepare(config):
    global params
    params={}
    for k,spec in config["rules"].items():
        if "fit" not in spec:
            continue
        data=read(open_pin(spec["fit"]))
        coeff=data["objectives"][spec["target"]]
        table=data["weights"][str(spec["ridge"])][k]
        params[k]={key:sum(v*w for v,w in zip(row,coeff,strict=True)) for key,row in table.items()}


def rate(kind,ctx,items,spec):
    if kind=="rest" and "threshold" in spec:
        healing=ctx[3]<spec["threshold"][ctx[0]-1]
        return [float((v>0)==healing) for v in items]
    weights=params[kind]
    return [sum(weights.get(f,0.)*v for f,v in row.items()) for row in candidates(ctx,items,kind)]


def distribution(values,b,items,spec,k,act):
    n=len(values)
    pool=list(range(n))
    if k=="smith":
        pool=[j for j in pool if items[j] is not None]
    j=max(pool,key=values.__getitem__) if pool else b
    margin=spec["margin"]
    if isinstance(margin,list):
        margin=margin[act-1]
    best=j if values[j]-values[b]>margin else b
    eps=spec.get("epsilon",0.)
    if not eps:
        return best,None
    base=spec.get("base",.0)
    assert 0<eps<=1 and base>=0 and base+eps<=1
    p=[eps/n for _ in values]
    p[b]+=base
    p[best]+=1.-base-eps
    assert min(p)>0 and abs(sum(p)-1.)<1.e-10
    return best,p


def choose(raw,policy,intervention):
    assert intervention is None
    m=public_request(raw)
    d=m["decision"]
    k=d["kind"]
    a=m["public"]["act"]
    opts=d["candidates"]
    ids=[o["id"] for o in opts]
    base=d["base"]
    b=ids.index(base)
    assert len(ids)==len(set(ids))
    legal=[i for i in range(len(m["legal"])) if i!=m["mask"]]
    assert all(i in legal and m["legal"][i]==o["action"] for i,o in zip(ids,opts))
    receipt=dict(step=m["step"],act=a,kind=k,base=base,choice=base,reason="fallback",seconds=0.)
    spec=policy["rules"].get(k)
    if not spec or a not in spec.get("acts",[1,2]) or len(ids)<2 or legal!=ids:
        return base,receipt
    pair=encode(m)
    if not pair:
        return base,receipt
    ctx,items=pair
    values=rate(k,ctx,items,spec)
    assert len(values)==len(ids) and all(isfinite(v) for v in values)
    best,p=distribution(values,b,items,spec,k,a)
    index=best
    if p:
        key=f'orl3/{policy["sampling_domain"]}/{roll.current_seed}/{m["step"]}'
        u=(int.from_bytes(sha256(key.encode()).digest()[:8],"big")>>11)/2**53
        index=min(len(ids)-1,bisect_right(list(accumulate(p)),u))
        receipt.update(uniform=u,probs=p,behavior_p=p[index],logp=log(p[index]),old_v=0.)
    receipt.update(reason="sample" if p else "learned",scores=values,best=ids[best],index=index,
                   choice=ids[index],policy=roll.native.SPEC["model"]["sha256"])
    return ids[index],receipt
