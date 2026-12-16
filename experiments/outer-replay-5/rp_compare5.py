"""Cross-check growth gains on the preassigned 16 and 48 key panels, retaining missing delivery."""
from rp_tables5 import *


def read_csv(name):
    with (RESULTS/"growth"/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def main():
    gate(80000000,False)
    obs=defaultdict(dict)
    for t in read_csv("roles"):
        obs[t["name"]][t["arm"]]=t
    detail=[]
    for name,group in sorted(obs.items()):
        x,y=group["X"],group["Y"]
        assert x["panel"]==y["panel"]
        if not int(x["panel"]):
            continue
        d=dict(name=name,seed=int(x["seed"]),group=x["group"],x=x["chosen"],y=y["chosen"],
               action_X=x["role"],action_Y=y["role"],both=bool(x["chosen"] and y["chosen"]))
        for n in (24,16,48):
            suff="" if n==24 else "_"+str(n)
            for key in ("z12","p12","p1","first","wins","reach"):
                a,b=[float(t[key+suff] or 0) for t in (x,y)]
                d[f"{key}_{n}"]=b-a
                d[f"{key}_{n}_X"]=a
                d[f"{key}_{n}_Y"]=b
                if not y["chosen"]:
                    assert not b
            for t in (x,y):
                if t["chosen"]:
                    assert int(t["wins"+suff])<=int(t["first"+suff])<=n
        d["stable"]=int(y["stable"])-int(x["stable"])
        left,right=d["z12_24"],d["z12_48"]
        d["nonzero_both"]=bool(left and right)
        d["same_sign"]=left*right>0 if d["nonzero_both"] else None
        detail.append(d)
    assert len(detail)==len({t["seed"] for t in detail})==12
    table("growth/held",detail)
    held=[]
    for sub in ("assigned","arrived"):
        group=[t for t in detail if t["both"] or sub=="assigned"]
        cols=[k for k in detail[0] if k.startswith(("z12_","p1_","p12_"))]
        held.extend(trend(group,cols+["stable","same_sign"],subset=sub))
    table("growth/held_summary",held)
    moves=read_csv("paired")
    worlds=[]
    for column in sorted(set(t["pair"] for t in moves)):
        keyed=defaultdict(list)
        for row in moves:
            if row["pair"]==column:
                keyed[int(row["seed"])].append(row)
        for s,v in sorted(keyed.items()):
            worlds.append(dict(seed=s,pair=column,n=len(v),nodes=[t["name"] for t in v],
                    **{k:avg(float(t[k]) for t in v) for k in ("p1","z1","z12","p12","reach")}))
    table("growth/by_world",worlds)
    print("held",[(t["name"],t["z12_24"],t["z12_48"]) for t in detail])
    print("48-key",explain(detail,"z12_48"))


if __name__=="__main__":
    main()
