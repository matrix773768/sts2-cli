"""Linear same-root action contrasts, no indicator of the teacher's action."""
from collections import Counter
from functools import lru_cache
from math import isfinite


def route_features(nodes,root):
    @lru_cache(None)
    def visit(node,depth):
        _,room,edges = nodes[node]
        counts = Counter({room:1.})
        counts["branch"] = min(2,len(edges)-1)/2 if edges else 0.
        if edges and depth:
            for child in edges:
                for k,v in visit(child,depth-1).items():
                    counts[k] += .78*v/len(edges)
        return counts
    row = {"now/"+nodes[root][1]:1.}
    for name,count in visit(root,6).items():
        row["path/"+name] = count*.8
    return row


def card_features(s,projection):
    deck = s["deck"]
    if len(projection["deck"])==len(deck):
        return {"skip":1.}
    if len(projection["deck"])!=len(deck)+1:
        return {}
    card = projection["deck"][-1]
    name = card["kind"]
    return {"id/"+name:1.3,"class/"+card["card_type"]:.5,
        "upgraded":.5*min(1,card["level"]),"cost":max(-1,min(4,card["cost"]))/6,
        "duplicate":.35*min(2,sum(c["kind"]==name for c in deck)),
        "attack":max(0,card["damage"])/24,"block":max(0,card["block"])/20}


def features(req,option):
    s = req["public"]
    kind = req["decision"]["kind"]
    hp = s["hp"]/max(1,s["max"])
    if kind=="route":
        x = route_features(req["nodes"],option["node"])
    elif kind=="card":
        x = card_features(s,option["projection"])
    elif kind=="rest":
        gain = option["projection"]["hp"]-s["hp"]
        x = {"heal":float(gain>0),"restored":gain/20,"danger":float(gain>0 and hp<.45)}
    else:
        return {}
    values = dict(x)
    for k,v in x.items():
        if k.startswith("id/"):
            continue
        values["stage/"+k] = v*(.7 if s["act"]==2 else -.7)
        values["health/"+k] = v*(hp-.7)
        values["later/"+k] = v*(((s["pos"] or [0,0])[1]-7)/14)
        if k.endswith("/Shop"):
            values["cash/"+k] = v*min(2,s["gold"]/180)
    assert all(isfinite(v) for v in values.values())
    return values


def path_values(req,profile):
    s = req["public"]
    nodes = req["nodes"]
    hp = s["hp"]/s["max"]
    act = str(s["act"])
    values = profile[act].copy()
    values["Shop"] += profile["shop"]*min(1.,s["gold"]/200)
    values["RestSite"] += profile["heal"]*max(0.,.90-hp)
    values["Elite"] -= profile["danger"]*max(0.,.75-hp)

    @lru_cache(None)
    def best(node):
        _,room,edges = nodes[node]
        return values.get(room,0.) + profile["discount"]*max((best(child) for child in edges),default=0.)
    return [best(o["node"]) for o in req["decision"]["candidates"]]


def evaluate(req,model):
    d = req["decision"]
    base = d["base"]
    kind = d["kind"]
    if kind not in model["scope"]:
        return base,None
    if kind=="route" and req["public"]["act"] not in model.get("route_acts",(1,2)):
        return base,None
    opts = d["candidates"]
    if kind=="card" and not any("None" in o["action"] for o in opts):
        return base,None
    if kind=="rest" and (req["public"]["hp"]==req["public"]["max"] or len(opts)!=2):
        return base,None
    if kind=="route" and "path" in model:
        scores = path_values(req,model["path"])
    elif kind=="card" and "deck_plan" in model:
        scores = build_scores(req,model["deck_plan"])
    elif kind=="rest" and "upgrade_at" in model:
        s = req["public"]
        prefer_heal = s["hp"]/s["max"] < model["upgrade_at"][str(s["act"])]
        scores = [float((o["projection"]["hp"]>s["hp"])==prefer_heal) for o in opts]
    else:
        weights = model["weights"][kind]
        scores = [sum(weights.get(k,0.)*v for k,v in features(req,o).items()) for o in opts]
    assert all(isfinite(v) for v in scores)
    ids = [o["id"] for o in opts]
    best = max(range(len(opts)),key=scores.__getitem__)
    if scores[best]-scores[ids.index(base)] > model["margin"][kind]:
        return ids[best],scores
    return base,scores


def build_scores(req,profile):
    s = req["public"]
    cards = Counter(c["kind"] for c in s["deck"])
    length = len(s["deck"])
    attacks = sum(c["card_type"]=="Attack" for c in s["deck"])
    scores = []
    for opt in req["decision"]["candidates"]:
        deck = opt["projection"]["deck"]
        if len(deck)==length:
            scores.append(min(1.15,.10+.12*max(0,length-16)))
            continue
        c = deck[-1]
        key = c["kind"]
        score = profile.get(key,.2)
        if c["card_type"]=="Attack" and attacks<8 and s["act"]==1:
            score += .62
        if c["card_type"]=="Attack" and attacks>12 and c["block"]==0:
            score -= .35
        if c["block"]>0 and s["act"]==2:
            score += .24
        if key=="PerfectedStrike":
            score += .10*sum(v for name,v in cards.items() if "Strike" in name)
        score += .18*int(c["level"]>0)
        score -= .36*cards[key]
        if opt["id"]==req["decision"]["base"]:
            score += .55
        scores.append(score)
    return scores
