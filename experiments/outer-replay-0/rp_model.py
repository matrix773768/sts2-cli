"""Public permanent-build features and a frozen multi-enemy ridge evaluator."""
from collections import Counter
from statistics import fmean


def encode(state,act):
    # Deliberately ignore order of candidates, card uids, the actual base action,
    # room trace, native counters, hidden rolls and any Oracle response.
    x=Counter({"1":1.,f"act/{act}":1.})
    for c in state["deck"]:
        x["n"]+=.05
        x["card/"+c["kind"]]+=1.
        x["type/"+c["card_type"]]+=.1
        x["upgrades"]+=min(2,c["level"])*.15
        if c["level"]:
            x["up/"+c["kind"]]+=1.
        x["cost/"+str(c["base_cost"])]+=.1
        x["damage"]+=c["damage"]*.01
        x["block"]+=c["block"]*.01
    for relic,_ in state["relics"]:
        x["relic/"+relic]=1.
        x["relics"]+=.12
    x["max_hp"]=state["max"]*.0125
    x["potions"]=float(len(state["potions"]))
    return dict(x)


def dot(coef,x):
    return sum(v*coef.get(k,0.) for k,v in x.items())


def apply(model,x,enemy=None,task="hp"):
    part=model[task]
    value=dot(part["common"],x)
    if enemy:
        value+=dot(part["residual"].get(enemy,{}),x)
    return min(1.,max(0.,value))


def estimate(model,state,act):
    x=encode(state,act)
    return apply(model,x)


def order(model,menu,act,ids):
    return [[c["id"],estimate(model,c["projection"],act),[]] for c in menu["candidates"]
            if c["id"] in ids and c["projection"]]
