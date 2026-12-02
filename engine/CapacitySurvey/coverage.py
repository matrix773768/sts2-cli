"""Per-root observed Pareto cells and equal-budget coverage, paired bootstrap by world."""
from collections import Counter,defaultdict
import numpy as np
from survey import *
from candidates import fingerprint

def cell(r):
    return r["boundary"],r["effects"]["damage"],r["effects"]["player_hit_loss"]
def frontier(cells):
    return {x for x in cells if not any(y!=x and y[0]==x[0] and y[1]>=x[1] and y[2]<=x[2] for y in cells)}
def summary(g):
    s=g["spec"];rs=g["attempts"]
    assert Counter(r["arm"] for r in rs)=={"A":1,"B":9,"C":9}
    assert [r["goal"] for r in sorted((r for r in rs if r["arm"]=="C"),key=lambda r:r["rep"])]==GRID
    assert len({r["actor_rng"] for r in rs if r["arm"]=="B"})==9
    for r in rs:
        if r["arm"]!="C":assert r["goal"] is None and r["strict"] is None
        if r["arm"]!="B":assert all(st["logits"][st["slot"]]==max(st["logits"]) for st in r["path"])
    front=frontier({cell(r) for r in rs if r["alive"]})
    base={cell(r) for r in rs if r["arm"]=="A" and r["alive"]}
    by={tag:[r for r in rs if r["arm"] in tag] for tag in ("A","B","C","AB","AC","BC","ABC")}
    cells={tag:{cell(r) for r in rr if r["alive"]} for tag,rr in by.items()}
    diag={};ablations={}
    for tag,rr in by.items():
        distinct=lambda key:len({key(r) for r in rr})
        costs=[];growth=[]
        for r in rr:
            z=r["effects"];end=g["pool"]["boards"][r["end"]]
            growth.append(fingerprint([end["powers"],end["max_hp"],z["inventory"]]))
            costs.append(fingerprint([end["energy"],end["block"],end["potions"],end["potion_slots"],end["stars"],end["gold"],z["exhausted"],growth[-1]]))
        hits=set().union(*({i for i,ok in enumerate(r["grid_met"]) if ok} for r in rr))
        diag[tag]=dict(routes=distinct(lambda r:r["physical_route"]),successor_C=len({r["successor"] for r in rr if r["successor"]}),
            effects=distinct(lambda r:(r["effects"]["damage"],r["effects"]["player_hit_loss"])),live_cells=len(cells[tag]),
            resources=len(set(costs)),growth=len(set(growth)),front=len(front&cells[tag]),new_front=len((front&cells[tag])-base),
            front_fraction=len(front&cells[tag])/len(front) if front else None,
            new_cells=len(cells[tag]-base),own_front=len(frontier(cells[tag])),grid=len(hits),grid_set=sorted(hits),
            prep_routes=len({r["physical_route"] for r in rr if r["setup_payoff"]}),prep_front=len({cell(r) for r in rr if r["setup_payoff"]}&front),
            front_only_prep=sum(all(r["setup_payoff"] for r in rs if r["alive"] and cell(r)==c) for c in front&cells[tag]),
            death=sum(r["boundary"]=="death" for r in rr),early=sum(r["early_win"] for r in rr),C=sum(r["boundary"]=="C" for r in rr),
            assigned_met=sum(r["strict"] is True for r in rr),actions=sum(len(r["path"]) for r in rr))
    for tag,other in (("B","C"),("C","B")):
        unique=(front & cells[tag])-cells[other]-base
        diag[tag]["exclusive_front"]=len(unique)
        diag[tag]["exclusive_successors"]=len({r["successor"] for r in by[tag] if r["successor"]}-{r["successor"] for r in by["A"]+by[other]})
        diag[tag]["exclusive_grid"]=len(set(diag[tag]["grid_set"])-set(diag[other]["grid_set"])-set(diag["A"]["grid_set"]))
        # Select one observed setup-dependent frontier candidate for a matched alternate-action probe.
        # Require all pooled witnesses for this cell to have setup followed by payoff.
        opts=[]
        for r in by[tag]:
            if not r["alive"] or cell(r) not in front-base or not r["setup_payoff"]:continue
            if any(not x["setup_payoff"] for x in rs if x["alive"] and cell(x)==cell(r)):continue
            for t,st in enumerate(r["path"]):
                if not st["prep"] or not st["card"]:continue
                b=g["pool"]["boards"][st["board"]];legal=g["pool"]["menus"][st["legal"]]
                import re
                def kind(a):
                    m=re.search(r"hand_idx: (\d+)",a)
                    return b["hand"][int(m[1])]["kind"] if m and a.startswith("PlayCard") else a.split(" {")[0]
                alts=[i for i,a in enumerate(legal["candidate"]) if kind(a)!=st["card"]]
                if not alts:continue
                alt=max(alts,key=lambda i:st["logits"][i])
                opts.append((stable("counterfactual",s["world"],tag,r["rep"],t),dict(rep=r["rep"],step=t,card=st["card"],
                    key=st["key"],substitute=kind(legal["candidate"][alt]),native=legal["binding"][alt][2],cell=cell(r),goal=r["goal"])))
                break
        if opts:ablations[tag]=min(opts,key=lambda x:x[0])[1]
    b=g["pool"]["boards"][rs[0]["start"]]
    return dict(world=s["world"],family=s["family"],source=s["source"],part=s["part"],kind=s["kind"],
        encounter=s["root"]["enc"],act=s["root"]["act"],room=s["root"]["room"],build=s["build"],
        hp=b["hp"],energy=b["energy"],hand=len(b["hand"]),bag=sum(n for _,n in b["bag"]),powers=len(b["powers"]),
        distinct_front=len(front),front_cells=sorted(front),arms=diag,ablations=ablations)
def aggregate(rows):
    out=dict(roots=len(rows),builds=len({r["build"] for r in rows}),encounters=len({r["encounter"] for r in rows}),
        worlds=len({r["world"] for r in rows}),acts=Counter(r["act"] for r in rows),front=sum(r["distinct_front"] for r in rows),arms={})
    keys=[k for k in rows[0]["arms"]["A"] if k not in ("front_fraction","grid_set")]
    for tag in rows[0]["arms"]:
        out["arms"][tag]={k:sum(r["arms"][tag][k] for r in rows) for k in keys}
        if tag in ("B","C"):
            out["arms"][tag].update({k:sum(r["arms"][tag][k] for r in rows) for k in ("exclusive_front","exclusive_grid","exclusive_successors")})
            out["arms"][tag]["roots_unique"]=sum(r["arms"][tag]["exclusive_front"]>0 for r in rows)
    diffs={}
    rng=np.random.default_rng(910047);n=len(rows)
    ix=rng.integers(n,size=(2048,n))
    for k in ("routes","effects","successor_C","resources","front","new_front","grid","prep_routes"):
        v=np.array([r["arms"]["C"][k]-r["arms"]["B"][k] for r in rows]);boot=v[ix].mean(axis=1)
        diffs[k]=dict(mean=float(v.mean()),ci=list(np.quantile(boot,[.025,.975])),more=int((v>0).sum()),less=int((v<0).sum()),equal=int((v==0).sum()))
    out["C_minus_B"]=diffs
    return out
def main():
    rows=[];timing=defaultdict(Counter)
    for path in sorted((OUT/"shards").glob("*/*.gz")):
        block=gz(path);rr=[summary(g) for g in block["groups"]];rows+=rr
        for tag,t in block["timing"].items():
            for label in ("all",rr[0]["source"]+"/"+rr[0]["part"]):timing[label+"/"+tag].update(t)
    expected=sum(len(gz(OUT/(s+".json.gz"))) for s in ("natural","historical"))
    assert len(rows)==len({r["world"] for r in rows})==expected
    zipout(OUT/"per-root.json.gz",rows)
    groups=defaultdict(list)
    for r in rows:
        src,part,kind=r["source"],r["part"],r["kind"]
        for k in ("all",kind,src,src+"/"+part,src+"/"+part+"/"+kind):groups[k].append(r)
    save(RESULT/"coverage.json",{k:aggregate(v) for k,v in groups.items()})
    save(RESULT/"compute.json",dict(timing=timing,attempts=19*expected,roots=expected))
if __name__=="__main__":main()
