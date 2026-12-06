"""Prospective candidate policies using only public effects and the frozen scores."""
from itertools import zip_longest

import loop_paths  # Register the shared research module paths.
from search_census import rank


def axes(a,b):
    """Physical difference magnitudes, with no sign or assigned strategic utility."""
    if a.get("terminal") or b.get("terminal"):
        return (0.,abs(a["hp"]-b["hp"]),0.,float(a.get("terminal")!=b.get("terminal")),0.)
    enemy=phase=0.
    for x,y in zip_longest(a["enemies"],b["enemies"]):
        if x is None or y is None:
            enemy+=6
            phase+=3
            continue
        enemy+=abs(x["hp"]-y["hp"])/6+abs(x["block"]-y["block"])/5+2*((x["hp"]>0)!=(y["hp"]>0))
        phase+=sum(x[k]!=y[k] for k in ("intent","previous_intent","consecutive","visible_intents","powers","attack"))
    player=(abs(a["hp"]-b["hp"])/2+abs(a["block"]-b["block"])/4+abs(a["energy"]-b["energy"])
            +abs(a["stars"]-b["stars"])+2*(a["potions"]!=b["potions"]))
    cards=sum((a[k]!=b[k])+.25*abs(len(a[k])-len(b[k])) for k in
              ("hand","discard","exhaust","play","top","bottom","bag"))
    effects=sum(a[k]!=b[k] for k in ("powers","relics","choice","phase"))
    return (enemy,player,cards,phase,effects)


def redundant(a,b):
    # Public identity and near-effect equality are diagnostic only.
    return sum(axes(a,b))<.5


def menu(m,budget):
    if not m["has_reference"] or "chosen" not in m:return [],None
    scored=m["scores"]
    assert len(scored)==len(m["options"])
    rows=[dict(id=f"{budget}:{i}",family="D",path=o["actions"],endpoint=o["end"],score=scored[i],
               native=i,budget=budget,reference=o["reference"]) for i,o in enumerate(m["options"])]
    return rows,rows[m["chosen"]]["id"]


def question(m):
    if not m["has_reference"] or "chosen" not in m or len(m["options"])<2:return None
    opts=m["options"]
    a=opts[m["chosen"]]["end"]
    contenders=[j for j in range(len(opts)) if j!=m["chosen"]]
    diffs=[axes(a,opts[i]["end"]) for i in contenders]
    nearest=min(contenders,key=lambda i:(abs(m["scores"][i]-m["scores"][m["chosen"]]),i))
    return dict(eligible=True,branches=len(opts),near_redundant=redundant(a,opts[nearest]["end"]),
                diversity=sum(max(x) for x in zip(*diffs,strict=True)),
                touches=sum(m["stats"].get(k,0) for k in ("budget","cut","steps")))


def policies(m,budget,identity):
    rows,anchor=menu(m,budget)
    if anchor is None:return {},rows
    by={r["id"]:r for r in rows}
    base=by[anchor]
    options=[r for r in rows if r["id"]!=anchor]
    n=sorted(options,key=lambda r:(abs(r["score"]-base["score"]),r["native"]))[:3]
    u=sorted(options,key=lambda r:rank("loop-uniform",identity,budget,r["native"]))[:3]
    selected=[base]
    available=list(options)
    axis_start=int.from_bytes(rank("loop-axes",identity,budget)[:2],"big")%5
    low=int.from_bytes(rank("loop-low",identity,budget)[:2],"big")%8==0
    score_order={r["id"]:i/max(1,len(options)-1) for i,r in enumerate(sorted(options,key=lambda r:(-r["score"],r["native"])))}
    for j in range(min(3,len(available))):
        axis=(axis_start+j)%5
        def key(row):
            ds=[axes(other["endpoint"],row["endpoint"]) for other in selected]
            minimum=min(sum(d) for d in ds)
            raw=min(d[axis] for d in ds)
            near=minimum<.5
            score=score_order[row["id"]]
            token=rank("loop-public-M",identity,budget,j,row["native"])
            rand=int.from_bytes(token[:2],"big")/65535
            return (not near,min(4,raw)+.30*min(7,minimum)+.35*(1-score)+.16*rand,token)
        if low and j==2:
            pool=[r for r in available if score_order[r["id"]]>=.5 and all(not redundant(r["endpoint"],q["endpoint"]) for q in selected)]
            chosen=max(pool,key=lambda r:rank("loop-low-tail",identity,budget,r["native"])) if pool else max(available,key=key)
        else:chosen=max(available,key=key)
        selected.append(chosen)
        available.remove(chosen)
    return {k:[anchor]+[r["id"] for r in v] for k,v in (("N",n),("U",u),("M",selected[1:]))},rows
