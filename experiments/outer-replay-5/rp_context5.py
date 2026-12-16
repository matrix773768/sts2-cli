"""P uses the first landed state. Q sees the pre-action menu and public map only."""
from domain5 import *
from rp_points5 import POINTS,BRANCH
from rp_pool5 import put5
from rp_batch5 import origin
from rp_features3 import public,digest
from rp_vector4 import encode,ENEMIES
from rp_context4 import changes
from collections import Counter
from functools import lru_cache
from statistics import fmean
import re,numpy as np

RULE=JOB/"design/public-actions.json.gz"
ROOMS=("Elite","RestSite","Shop","Monster","Unknown","Treasure")
def opportunity(visible,pos,via=None):
    graph=visible["map"]
    assert all(len(g)==3 for g in graph)
    @lru_cache(None)
    def paths(i):
        coord,kind,to=graph[i]
        suffix=[t for c in to for t in paths(c)]
        return [[kind]+z for z in suffix or [[]]]
    if via is not None:
        assert via in visible["moves"]
        tracks=paths(via)
    elif pos is None:
        tracks=[t for c in visible["moves"] for t in paths(c)]
    else:
        nodes=[j for j,t in enumerate(graph) if t[0]==pos]
        assert nodes
        tracks=[t for i in nodes for c in graph[i][2] for t in paths(c)]
    tracks=tracks or [[]]
    remaining=dict(paths=len(tracks),floors=max(map(len,tracks)))
    for k in ROOMS:
        v=[z.count(k) for z in tracks]
        remaining[k]=[min(v),fmean(v),max(v)]
    remaining["optional"]=remaining["Elite"][2]>remaining["Elite"][0]
    remaining["after_elite"]=fmean(int(any("RestSite" in z[j+1:] for j,p in enumerate(z) if p=="Elite")) for z in tracks)
    remaining["start"]=graph[via][1] if via is not None else None
    return remaining


def initial(row):
    # Whitelist pre-state properties. No source action, RNG, tape suffix,
    # post state, reward outcome or old scores.
    return dict(pre=row["ov_pre"],menu=row["menu"],offers={k:row["offers"][k] for k in ("cards","shop","rest")},
           candidates=[{k:t[k] for k in ("node","id","projection")} for t in row["ov"]["candidates"]],
           category=row["ov"]["kind"])


def describe(menu,graph,a):
    item=next(q for q in menu["candidates"] if q["id"]==a)
    choice=menu["menu"][a]
    role=choice.split(" ")[0]
    state=menu["pre"]
    off=menu["offers"]
    price=0
    content=None
    through=item["node"] if role=="Move" else None
    digits=re.findall(r"\d+",choice)
    idx=int(digits[0]) if digits else None
    if role=="RestOption":
        role=off["rest"][idx].split(" ")[0]
    elif role=="SmithCard":
        # Use the visible card delta in the deterministic upgrade projection,
        # never a card in a realized future deck.
        delta=changes(state,{**state,**item["projection"]})
        content=delta.get("cards")
        assert content
    elif role=="PickCardReward":
        if "None" in choice:
            role="skip"
        else:
            content=off["cards"][idx]
    elif role.startswith("ShopBuy"):
        shop=off["shop"]
        group={"ShopBuyCard":"cards","ShopBuyPotion":"potions","ShopBuyRelic":"relics"}[role]
        obj,price=shop[group][idx][:2]
        content=obj
    elif role=="ShopRemoveCard":
        content=state["deck"][idx]
        price=off["shop"]["removal_cost"]
    else:
        assert role in ("Move","LeaveShop")
    return dict(role=role,choice=choice,price=price,content=content,remaining=opportunity(graph,state["pos"],through))


def fixed_inputs(p):
    parent=origin(p["parent"])
    w=parent["world"]
    row=next(q for q in w["rows"] if q["step"]==p["step"])
    assert sig([row["rp_rng"],row["ov_pre"],row["offers"],row["menu"],row["mask"]])==p["state"]
    v=initial(row)
    out={}
    for arm,choice in p["actions"].items():
        q=describe(v,p["visible"],choice)
        out[arm]=q
    return out


def freeze():
    gate(250000000)
    pairs={}
    for p in read(POINTS)["points"]:
        pairs[p["name"]]=fixed_inputs(p)
    plan=dict(source=pin(POINTS),actions=pairs,code=sha(HERE/"rp_context5.py"),fit="ridge 6.0, equal world weight",
        target="24 new keys, unconditional z12 on delivered descendant. p12 and z1 readouts only.",
        P="first visible state immediately after locked action, no future continuation",
        Q="pre-action legal pair contrast. compare only the two measured alternatives. tie X.",
        time=now().isoformat())
    print(put5(RULE,plan),flush=True)


def maps(m):
    return np.array([np.log1p(m["paths"])/5,m["floors"]/15,float(m["optional"]),m["after_elite"]]+
        [x/4 for label in ROOMS for x in m[label]]+[float(m["start"]==k) for k in ROOMS])


def summary(x):
    return np.array([x["hp"]/100,x["cap"]/100,x["hp"]/x["cap"],x["gold"]/300,
         len(x["potions"])/3,len(x["relics"])/25,len(x["cards"])/40,sum(c["level"]==0 for c in x["cards"])/30,
         sum(c["level"]>0 for c in x["cards"])/18,sum(bool(c["enchantments"]) for c in x["cards"])/6,
         (x["belt"]-len(x["potions"]))/3,int(x["tail"]),int(x["fairy"])])


def tokens(items):
    h=np.zeros(192)
    for x,w in items:
        v=int(digest(x)[:16],16)
        h[v%len(h)]+=w if v//len(h)%2 else -w
    return h


def qvector(x,o):
    item=o["content"]
    name=item.get("kind") if isinstance(item,dict) and "kind" in item else item
    price=o["price"] or 0
    acts=tokens([(("role",o["role"]),1.),(("name",name),.6),(("spec",item),.3)])
    c=summary(x)
    g=maps(o["remaining"])
    a=np.r_[acts,g,price/150,price/max(1,x["gold"]),(x["gold"]-price)/300]
    return np.r_[a,np.outer(a,c).ravel()*.18]


def pvector(post,menu,phase):
    x=summary(post)
    # Only the bag part is read; no future or unknown enemy label.
    _,bag=encode(post,ENEMIES[0])
    return np.r_[x,maps(menu),bag*.22,tokens([(("phase",phase),.5)])]


def fit(xs,y,w,test,penalty,intercept):
    x=np.array(xs)
    y=np.array(y)
    w=np.asarray(w,dtype=float)
    w/=w.mean()
    mu=np.average(x,axis=0,weights=w) if intercept else np.zeros(x.shape[1])
    center=np.average(y,weights=w) if intercept else 0.
    d=(x-mu)*w[:,None]**.5
    beta=np.linalg.solve(d@d.T+np.eye(len(y))*penalty,(y-center)*w**.5)
    return (np.asarray(test)-mu)@d.T@beta+center


def shadow(lines):
    pred={}
    for seed in sorted({s["seed"] for s in lines}):
        learn=[s for s in lines if s["seed"]!=seed]
        held=[s for s in lines if s["seed"]==seed]
        freq=Counter(s["seed"] for s in learn)
        weight=[1/freq[s["seed"]] for s in learn]
        diff=lambda v,k:v["Y"][k]-v["X"][k]
        q=fit([diff(s,"Q") for s in learn],[diff(s,"z12") for s in learn],weight,[diff(s,"Q") for s in held],6.,False)
        both=[s[a] for s in learn for a in "XY"]
        test=[s[a]["P"] for s in held for a in "XY"]
        p=fit([v["P"] for v in both],[v["z12"] for v in both],np.repeat(weight,2),test,6.,True)
        for i,s in enumerate(held):
            pred[s["name"]]=dict(q_diff=float(q[i]),x_p=float(p[2*i]),y_p=float(p[2*i+1]),
                train_worlds=len(freq),train_n=len(learn),q_pick="Y" if q[i]>0 else "X",
                random="XY"[int(sig(["rp5-random",s["name"]])[:8],16)%2])
    return pred


if __name__=="__main__":
    freeze()
