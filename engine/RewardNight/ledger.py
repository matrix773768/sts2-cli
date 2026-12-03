"""Reconcile immutable receipts to the committed PPO chain, all slots and fixed world panels."""
import sqlite3
from collections import Counter,defaultdict
from datetime import timezone,timedelta
import numpy as np
from night_inputs import *

def clock(t):
    return datetime.fromtimestamp(t,timezone(timedelta(hours=8))).isoformat(timespec="seconds")
def frac(n,d):return n/d if d else None
def intervals(a,b):
    x=np.asarray(a,dtype=float)-np.asarray(b,dtype=float)
    bs=np.random.default_rng(100109)
    if not len(x):return None
    means=np.concatenate([x[bs.integers(len(x),size=(100,len(x)))].mean(1) for _ in range(20)])
    return [float(x.mean()),*map(float,np.quantile(means,[.025,.975]))]

def collect():
    from final_contract import apply_reservation
    apply_reservation()
    lock=read(LOG/"confirm-lock.json");previous=INDEX["best"]["files"]["weights"]["sha256"]
    latest=lock["candidates"].get("10a-latest",{}).get("sha256");series=[]
    strata=defaultdict(Counter);world=Counter();world_f=Counter();untranslated=Counter()
    hp_dist=defaultdict(Counter)
    version=read(LOG/"reward-proof.json")
    for p in sorted((LOG/"updates").glob("*.gz")):
        rec=zipped(p);q=rec["stat"];assert q["u"]==len(series)+1 and q["generation"]==previous
        assert q["ppo"]["parity"]<4e-5 and sum(d["selected"] for d in rec["draws"])==sum(q["frames"].values())==4096
        for d in rec["draws"]:
            k=f'{d["stage"]}/H{d["hp"]}/{d["origin"]}';g=strata[k]
            g["draws"]+=1;g["effective"]+=d["selected"];g["executed"]+=d["executed"];g["valid"]+=int("terminal_reward" in d)
            g["h0_hp_sum"]+=d["h0"];g["entry_hp_sum"]+=d["entry"];g["wins"]+=d["status"]=="BattleVictory"
            hp_dist[k+"/H0"][d["h0"]]+=1;hp_dist[k+"/entry"][d["entry"]]+=1
            world[d["world"]]+=1;world_f[d["world"]]+=d["selected"]
            if "terminal_reward" not in d:untranslated[d["status"]]+=1
        previous=q["weights"];series.append(q|{"saved_at":p.stat().st_mtime})
        if previous==latest:break
    if latest:assert previous==latest
    paths=list((LOG/"supply/training_worlds").glob("*.gz"))
    counts=Counter();builds=set();families=set();seedset=set();seconds=0;policies=Counter()
    for p in paths:
        b=zipped(p);seconds+=b["seconds"];policies[b["policy"]]+=len(b["worlds"])
        for w in b["worlds"]:
            assert w["seed"] not in seedset
            seedset.add(w["seed"]);counts["assisted_protocol" if w["assist"] else "natural_protocol"]+=1
            counts["worlds_with_intervention"]+=bool(w["interventions"])
        for r in b["roots"]:builds.add(r["build"]);families.add(r["ancestor"])
    with sqlite3.connect(f"file:{(LOG/'course.sqlite').as_posix()}?mode=ro",uri=True) as db:
        def caps(by):
            return [db.execute(f"select max(n) from (select count(*) n from draw group by {by}{col})").fetchone()[0] for col in ("w","b","a","r")]
        limits=dict(all=caps(""),window=caps(f'(u-1)/{CFG["window_updates"]},'))
        assert all(x<=y for x,y in zip(limits["all"],CFG["limits_all_night"])) and all(x<=y for x,y in zip(limits["window"],CFG["limits_window"]))
        limits.update(reservations=db.execute("select count(*) from draw").fetchone()[0],dimensions=[db.execute(f"select count(distinct {c}) from draw").fetchone()[0] for c in ("w","b","a","r")])
    dev=sorted([(int(p.name.split(".")[0]),zipped(p)["result"]) for p in (LOG/"dev").glob("*.gz")])
    natural_sets={};summary={};runs={};pairs={}
    for tag,pin in lock["candidates"].items():
        v=zipped(LOG/"final"/f"{tag}.json.gz");eps=v["episodes"];assert v["result"]["weight"]==pin["sha256"]
        full=eps["full"]; assert [r["seed"] for r in full]==list(range(CFG["confirmation_full"][0],CFG["confirmation_full"][1]+1))
        assert all(not r["interventions"] for r in full+eps["natural"])
        natural_sets[tag]=[r["id"] for r in eps["natural"]];runs[tag]=full
        def fights(rows):
            return dict(n=len(rows),wins=sum(r["status"]=="BattleVictory" for r in rows),hp=sum(r["settled"][0]["hp"] if r["settled"] else 0 for r in rows),status=Counter(r["status"] for r in rows))
        summary[tag]=dict(status=Counter(r["status"] for r in full),wins=sum(r["status"]=="Victory" for r in full),n=len(full),
             floor=float(np.mean([r["floor"] for r in full])),max_floor=max(r["floor"] for r in full),ordinary=fights([r for r in eps["natural"] if not r["boss_stage"]]),
             bosses={i:fights([r for r in eps["natural"] if r["boss_stage"]==i]) for i in range(1,5)},
             run_bosses={i:[sum(i in r["pass"] for r in full),sum(i in r["boss"] for r in full)] for i in range(1,5)})
    assert all(g==next(iter(natural_sets.values())) for g in natural_sets.values())
    for name,run in runs.items():
        for ref in ("latest8213","9c1-best"):
            if name!=ref:pairs[f"{name} minus {ref}"]=intervals([r["floor"] for r in run],[r["floor"] for r in runs[ref]])
    n=sum(world.values());nf=sum(world_f.values())
    donor_worlds=set(range(CFG["confirmation_donors"][0],CFG["confirmation_donors"][1]+1))
    final_worlds=donor_worlds|{r["seed"] for r in next(iter(runs.values()))}
    assert len(final_worlds)==2048 and final_worlds.isdisjoint(seedset|set(world))
    assert not final_worlds.intersection(range(CFG["development_donors"][0],CFG["development_donors"][1]+1))
    assert not final_worlds.intersection(range(CFG["development_full"][0],CFG["development_full"][1]+1))
    save(LOG/"hp-distributions.json.gz",hp_dist)
    save(LOG/"training-curve.json.gz",series)
    save(LOG/"development-curve.json.gz",dev)
    result=dict(updates=len(series),frames=nf,draws=n,stages=strata,worlds=len(world),world_ess=n*n/sum(x*x for x in world.values()),
                max_share=max(world.values())/n,frame_ess=nf*nf/sum(x*x for x in world_f.values()),frame_max_share=max(world_f.values())/nf,
                exposure=limits,unresolved_training=untranslated,donors=dict(worlds=len(seedset),families=len(families),builds=len(builds),seconds=seconds,
                protocol=counts,checkpoints=len(policies)),final=summary,paired_floor_delta_ci=pairs,
                reward_pairs=len(version["cases"][0]),max_parity=max(q["ppo"]["parity"] for q in series),
                compute=dict(first=clock(series[0]["saved_at"]),last=clock(series[-1]["saved_at"]),update_seconds=sum(q["wall"] for q in series),
                             collection_seconds=sum(q["collection"] for q in series),learner_seconds=sum(q["learn"] for q in series),
                             gpu_peak=max(q["ppo"]["peak_gpu_bytes"] for q in series),
                             learner_rss_peak=max([read(LOG/"restored.json")["resources"]["peak_learner_rss_bytes"]]+
                                 [read(p)["peak_learner_rss_bytes"] for p in (LOG/"inventory").glob("*.json")])))
    save(LOG/"ledger.json",result);return result
if __name__=="__main__":collect()
