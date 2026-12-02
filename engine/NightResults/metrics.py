"""Score all assigned runs. Paired uncertainty resamples worlds, not individual fights."""
from collections import Counter,defaultdict
from itertools import combinations
import re
import numpy as np
from confirm import RESULT,assets,read,zipped,save

def avg(xs):
    vals=list(xs)
    return float(np.mean(vals)) if vals else None

def paired(x,y,seeds):
    buckets=defaultdict(list)
    for a,b,seed in zip(x,y,seeds,strict=True):buckets[seed].append(a-b)
    totals=np.array([sum(v) for v in buckets.values()])
    sizes=np.array([len(v) for v in buckets.values()])
    rng=np.random.default_rng(771256)
    draws=[]
    for _ in range(32):
        ix=rng.integers(0,len(sizes),(128,len(sizes)))
        draws.extend(totals[ix].sum(1)/sizes[ix].sum(1))
    return dict(delta=float(totals.sum()/sizes.sum()),ci95=np.quantile(draws,[.025,.975]).tolist(),
                improved=sum(a>b for a,b in zip(x,y)),regressed=sum(a<b for a,b in zip(x,y)))

def natural(row):
    win=int(row["status"]=="BattleVictory")
    hp=row["final_hp"] if win else 0
    return dict(win=win,hp=hp,loss=row["entry_hp"]-hp,potions=row["potions_used"])

def combat_metrics(rows):
    wins=[r for r in rows if r["win"]]
    return dict(n=len(rows),wins=len(wins),rate=len(wins)/len(rows),hp=avg(r["hp"] for r in rows),
                loss=avg(r["loss"] for r in rows),win_loss=avg(r["loss"] for r in wins),
                potions=avg(r["potions"] for r in rows),win_potions=avg(r["potions"] for r in wins))

def summarize_full(rows):
    battles=[f for r in rows for f in r["settled"]]
    wins=[f for f in battles if f["win"]]
    boss=[]
    for stage in (1,2,3,4):
        seen=sum(stage in r["boss"] for r in rows)
        passed=sum(stage in r["pass"] for r in rows)
        boss.append(dict(seen=seen,passed=passed,conditional=passed/seen if seen else None))
    return dict(n=len(rows),wins=sum(r["status"]=="Victory" for r in rows),status=dict(Counter(r["status"] for r in rows)),
                floor=avg(r["floor"] for r in rows),act_reached=[sum(max(r["acts"]+[r["act"]])>=i for r in rows) for i in (1,2,3)],
                boss=boss,fights=len(battles),won_fights=len(wins),net_loss=avg(f["entry"]-f["hp"] for f in battles),
                win_loss=avg(f["entry"]-f["hp"] for f in wins),potions_per_run=avg(r["potions_used"] for r in rows),
                potions_per_settled_fight=avg(f["potions"] for f in battles))

def history(r):
    t=r["detail"][0]
    def action(t,j):
        a=t["menu"][j]
        slot=re.search(r"hand_idx: (\d+)",a)
        return [t["board"]["hand"][int(slot[1])]["kind"] if slot else a,a]
    picked=t["chosen"]
    order=sorted(range(len(t["logits"])),key=lambda j:-t["logits"][j])
    first_turn=[t for t in r["detail"] if t["board"]["turn"]==r["detail"][0]["board"]["turn"]]
    next_turn=next((t for t in r["detail"] if t["board"]["turn"]>first_turn[0]["board"]["turn"]),None)
    return dict(**natural(r),actions=r["steps"],first=action(t,picked),first_native=t["native"],
                entry_block=t["board"]["block"],slam_ranks=[i+1 for i,j in enumerate(order) if action(t,j)[0]=="BodySlam"],
                first_turn=[action(t,t["chosen"])[0] for t in first_turn],next_turn_target_hp=next_turn["board"]["enemies"][0]["hp"] if next_turn else None,
                initial_target_hp=t["board"]["enemies"][0]["hp"],
                ranks=[1+sum(z>t["logits"][t["chosen"]] for z in t["logits"]) for t in r["detail"][:6]])
def main():
    idx=read(RESULT/"evaluation-index.json")
    roots=zipped(assets.verify(idx["roots"]));donors=zipped(assets.verify(idx["donors"]))
    out=dict(donor_status=dict(Counter(r["status"] for r in donors)),worlds=len({r["seed"] for r in roots}),
        roots=len(roots),acts=dict(Counter(r["act"] for r in roots)),rooms=dict(Counter(r["room"] for r in roots)),
        encounters=len({r["enc"] for r in roots}),models={},paired={})
    ordered={};full={}
    for key,pins in idx["models"].items():
        if "identical_to" in pins:pins=idx["models"][pins["identical_to"]]
        natural_rows=zipped(assets.verify(pins["natural"]))
        assert all(r["id"]==j["id"] for r,j in zip(natural_rows,roots,strict=True))
        ordered[key]=list(map(natural,natural_rows))
        runs=zipped(assets.verify(pins["full"]))
        assert [r["seed"] for r in runs]==read(assets.verify(idx["lock"]))["full"]
        full[key]=runs
        out["models"][key]=dict(natural=combat_metrics(ordered[key]),full=summarize_full(runs),
                                 history={r["id"]:history(r) for r in zipped(assets.verify(pins["history"]))})
    for a,b in combinations(ordered,2):
        out["paired"][b+"-"+a]={}
        for field in ("win","hp"):
            out["paired"][b+"-"+a]["natural_"+field]=paired([r[field] for r in ordered[b]],[r[field] for r in ordered[a]],[j["seed"] for j in roots])
        for key,fn in (("win",lambda r:int(r["status"]=="Victory")),("floor",lambda r:r["floor"])):
            out["paired"][b+"-"+a]["full_"+key]=paired([fn(r) for r in full[b]],[fn(r) for r in full[a]],[r["seed"] for r in full[a]])
    lock=read(assets.verify(idx["lock"]))
    checkpoints={}
    for key,pin in lock["checkpoints"].items():
        deployment=idx["models"][key]
        if "identical_to" in deployment:deployment=idx["models"][deployment["identical_to"]]
        checkpoints[key]=dict(source=pin,weights=deployment["weights"],description=deployment["meta"])
    save(RESULT/"checkpoints.json",dict(run="rep7b1-night-01",outside_rep5_sha256=lock["outside"],
        completion=read(RESULT/"audit.json")["archival"]["completion"],policies=checkpoints))
    save(RESULT/"confirmation.json",out)
if __name__=="__main__":main()
