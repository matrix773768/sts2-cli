"""Pair within world, including impossible or unobserved targets in every primary denominator."""
from collections import Counter,defaultdict
import itertools, numpy as np
from demand_config import *

def mean(v):return float(np.mean(v)) if len(v) else None
def interval(v):
    x=np.asarray(v,float)
    if not len(x):return None
    rng=np.random.default_rng(904009)
    b=np.concatenate([x[rng.integers(len(x),size=(64,len(x)))].mean(1) for _ in range(64)])
    return [float(x.mean()),*map(float,np.quantile(b,[.025,.975]))]
def metrics(rr):
    z=[x["effects"] for x in rr]
    return dict(n=len(rr),met=sum(r["strict"] for r in rr),rate=mean([r["strict"] for r in rr]),
        damage=mean([v["damage"] for v in z]),loss=mean([v["player_hit_loss"] for v in z]),
        alive=sum(r["alive"] for r in rr),early=sum(r["early"] for r in rr),win=sum(r["win"] for r in rr),
        hp=mean([v["resolution_hp"] for v in z]),end_hp=mean([r["terminal_hp"] for r in rr]),
        recovery=mean([v["player_recovery"] for v in z]),healing=mean([v["player_healing"] for v in z]),
        potion=mean([v["drinks"] for v in z]),
        strength=mean([v["strength"] for v in z]),energy=mean([v["energy"] for v in z]),
        fullfight_potions=mean([r["all_potions"] for r in rr]),
        prep=sum(bool(v["prep_steps"]) for v in z),prep_met=sum(bool(v["prep_steps"]) and r["strict"] for v,r in zip(z,rr)),
        overspent_decisions=sum(sum(s[3][1]<0 for s in r["path"]) for r in rr),
        unassigned_events=sum(len(v["unassigned_events"]) for v in z),phase_changes=sum(len(v["phase_changes"]) for v in z),
        multi=sum(sum(a>0 for a in v["actual_hits"].values())>1 for v in z))
def paired(rr,ss):
    diffs=defaultdict(list)
    for r,s in zip(rr,ss,strict=True):
        assert (r["world"],r["goal"],r["state"],r["menu"])==(s["world"],s["goal"],s["state"],s["menu"])
        diffs[r["world"]].append(int(r["strict"])-int(s["strict"]))
    return dict(worlds=len(diffs),paired_world_avg_ci=interval([mean(x) for x in diffs.values()]),
                gain=sum(r["strict"] and not s["strict"] for r,s in zip(rr,ss)),
                lost=sum(s["strict"] and not r["strict"] for r,s in zip(rr,ss)))
def response(rr):
    out=Counter();deltas=defaultdict(list)
    for world,rows in itertools.groupby(rr,key=lambda r:r["world"]):
        rows=list(rows);out["roots"]+=1
        assert all((r["state"],r["menu"])==(rows[0]["state"],rows[0]["menu"]) for r in rows)
        out["first_changes"]+=len({r["first"] for r in rows})>1
        out["path_changes"]+=len({tuple((s[0],s[1]) for s in r["path"]) for r in rows})>1
        zz=np.array([r["first_logits"] for r in rows]);ii,jj=np.triu_indices(zz.shape[1],1)
        diff=zz[:,ii]-zz[:,jj]
        rev=(diff.min(axis=0)<-1e-6)&(diff.max(axis=0)>1e-6)
        out["reversal_roots"]+=bool(rev.any());out["reversed_pairs"]+=int(rev.sum());out["menu_pairs"]+=len(ii)
        for axis,label in [(0,"output"),(1,"budget")]:
            by=defaultdict(list)
            for r in rows:by[r["goal"][1-axis]].append(r)
            local=defaultdict(list)
            for v in by.values():
                low,high=sorted(v,key=lambda r:r["goal"][axis])[::len(v)-1]
                r,s=(high,low) if axis==0 else (low,high)
                for k in ("damage","player_hit_loss"):
                    val=r["effects"][k]-s["effects"][k]
                    name=label+"_"+k;local[name].append(val)
                    out[name+("_plus" if val>0 else "_minus" if val<0 else "_same")]+=1
            for k,v in local.items():deltas[k].append(mean(v))
    return dict(counts=out,deltas={k:interval(v) for k,v in deltas.items()})
def main():
    train=gz(OUT/"train.json.gz");fit=js(OUT/"fit.json")
    builds={g["build"] for g in train};goals=set(map(tuple,fit["initial_goals"]))
    output={};examples={};db=readonly(OUT/"census.sqlite")
    for panel in ("historical","historical-suffix","natural","confirmation"):
        arms={tag:gz(OUT/(panel+"-"+tag+".json.gz")) for tag in "ABC"}
        slices=defaultdict(list)
        specs={s["world"]:s for s in gz(OUT/(panel+".json.gz"))}
        for i,r in enumerate(arms["A"]):
            a,l=r["goal"];s=specs[r["world"]];slices["all"].append(i)
            if held((a,l)):slices["held"].append(i)
            if held((a,l)) and r["build"] not in builds:slices["held_unseen_build"].append(i)
            if (a,l) not in goals:slices["unseen_initial"].append(i)
            if r["build"] not in builds:slices["unseen_build"].append(i)
            if panel.startswith("historical"):
                g=s["group"]
                known=db.execute("""select flags from seen where root=? and h=? and state=? and horizon=? and full=?
                    and a>=? and l<=? and hp>0 and (horizon!='terminal' or win)""",
                    (g["root"],g["h"],g["state"],g["horizon"],g["full"],a,l)).fetchall()
                slices["known" if known else "unknown"].append(i)
                if known and all(x[0]&16 for x in known):slices["known_only_combo"].append(i)
                if g["full"]:slices["full"].append(i)
        data={}
        for k,ix in slices.items():
            part={tag:[rows[i] for i in ix] for tag,rows in arms.items()}
            data[k]=dict(metrics={t:metrics(rs) for t,rs in part.items()},paired=paired(part["C"],part["B"]))
        data["response"]={t:response(rs) for t,rs in arms.items()}
        if "unseen_build" in slices:
            data["unseen_build_response"]={t:response([rs[i] for i in slices["unseen_build"]]) for t,rs in arms.items()}
        if not panel.startswith("historical"):
            data["curve"]={}
            for tag,rr in arms.items():
                by=defaultdict(list)
                for r in rr:by[tuple(r["goal"])].append(r)
                data["curve"][tag]=[dict(a=a,l=l,**metrics(rs)) for (a,l),rs in sorted(by.items())]
        else:
            # Historical goals differ in scale. Aggregate the four relative corners.
            data["curve"]={t:[dict(corner=i,**metrics(rs[i::4])) for i in range(4)] for t,rs in arms.items()}
            witnesses={}
            for t,rs in arms.items():
                stats=Counter();deltas=[]
                for world,rows in itertools.groupby(rs,key=lambda r:r["world"]):
                    rows=list(rows)
                    low,high=sorted(specs[world]["group"]["routes"],key=lambda r:r["a"])
                    assert low["l"]<high["l"] and low["first"]!=high["first"]
                    def margin(route):
                        row=next(r for r in rows if r["goal"]==[route["a"],route["l"]])
                        slots=[m[2] for m in row["menu"]]
                        z=row["first_logits"]
                        return z[slots.index(high["first"])]-z[slots.index(low["first"])]
                    left,right=margin(low),margin(high)
                    deltas.append(right-left);stats["roots"]+=1
                    stats["low_reference_leads"]+=left<0
                    stats["high_reference_leads"]+=right>0
                    stats["directional_reversal"]+=left<0<right
                    stats["reverse_reversal"]+=left>0>right
                witnesses[t]=dict(counts=stats,paired_margin_change_ci=interval(deltas))
            data["observed_action_margins"]=witnesses
        output[panel]=data
    save(RELEASE/"responses.json",output)
    ab=gz(OUT/"prep-interventions.json.gz");counts=defaultdict(Counter)
    for r in ab:
        c=counts[r["panel"]];c["tested"]+=1;c["lost"]+=not r["substitute_strict"]
        if not r["substitute_strict"] and r["panel"] not in examples:examples[r["panel"]]=r
    save(RELEASE/"prep-interventions.json",dict(counts=counts,examples=examples))
if __name__=="__main__":main()
