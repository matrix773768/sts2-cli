"""Summarize the sealed paired run panel and its naturally visited combat roots."""
import gzip
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import numpy as np

E = Path(__file__).resolve().parent / "evidence"
ARMS = ("light", "l0", "g2", "guide")
SYNERGIES = {
    "body_block": ({"BodySlam"}, {"DefendIronclad", "ShrugItOff", "IronWave", "Impervious"}),
    "strength_multihit": ({"Inflame", "SpotWeakness", "DemonForm"}, {"TwinStrike", "Whirlwind", "Pummel"}),
    "draw_energy": ({"PommelStrike", "ShrugItOff", "BattleTrance"}, {"Offering", "Bloodletting", "SeeingRed"}),
}

def mean(values):
    return round(float(np.mean(values)), 5) if len(values) else None

def counts(rows, field):
    total = Counter()
    for r in rows:
        total.update(r[field])
    return total

def arm_stats(rows, seconds):
    totals = dict(status=Counter(r["status"] for r in rows), seeds=len(rows), seconds=seconds,
                  sec_per_run=seconds/len(rows), decision_wall=sum(r["infer_s"] for r in rows),
                  scores=sum(r["score_calls"] for r in rows))
    for k in ("coverage","adapter","flags","gains","drinks"):
        totals[k] = counts(rows, k)
    floors = [r["final"]["floor"] for r in rows]
    totals.update(floor_mean=mean(floors), floor_median=float(np.median(floors)), floor_max=max(floors),
                  steps=sum(r["steps"] for r in rows))
    totals["resources"] = {}
    for k,fn in dict(hp=lambda s:s["hp"], max_hp=lambda s:s["max_hp"], gold=lambda s:s["gold"],
                     belt=lambda s:len(s["potions"]), relics=lambda s:len(s["relics"]),
                     deck=lambda s:len(s["deck"]), upgraded=lambda s:sum(c[1]>0 for c in s["deck"])).items():
        totals["resources"][k] = {t:mean([fn(r[t]) for r in rows]) for t in ("opening","final")}
    acts = {}
    for act in (1,2,3):
        pairs=[(r["seed"],b) for r in rows for b in r["battles"] if b["act"]==act]
        roots=[b for _,b in pairs]
        seen={s for s,b in pairs if b["room"]=="Boss"}
        passed={s for s,b in pairs if b["room"]=="Boss" and b["status"]=="Victory"}
        loss=[b["net_loss"] for b in roots if b["net_loss"] is not None]
        synergy=Counter()
        for b in roots:
            ids={c[0] for c in b["deck"]}
            synergy.update(k for k,(x,y) in SYNERGIES.items() if x & ids and y & ids)
        acts[act]=dict(reach=sum(r["final"]["act"]>=act for r in rows),boss_seen=len(seen),boss_pass=len(passed),
            roots=len(roots),donors=len({s for s,_ in pairs}),
            decks=len({tuple(sorted(json.dumps(c) for c in b["deck"])) for b in roots}),
            rooms=Counter(b["room"] for b in roots), results=Counter(b["status"] for b in roots),
            hp_net=sum(loss), hp_net_mean=mean(loss), net_known=len(loss),
            hp_open_mean=mean([b["hp"] for b in roots]),
            hp_end_mean=mean([b["end"] for b in roots if b["end"] is not None]),
            upgrade_hist=Counter(sum(c[1]>0 for c in b["deck"]) for b in roots), synergy=synergy,
            potions=Counter(k for b in roots for k in b["potions"]),
            relics=Counter(k for b in roots for k,_ in b["relics"]), roots_per_min=len(roots)*60/seconds)
    totals["acts"]=acts
    totals["all_decks"]=len({tuple(sorted(json.dumps(c) for c in b["deck"])) for r in rows for b in r["battles"]})
    totals["late_roots_min"]=(acts[2]["roots"]+acts[3]["roots"])*60/seconds
    return totals

def main():
    seeds=json.loads((E/"freeze.json").read_text())["seeds"]
    times=json.loads((E/"formal-time.json").read_text())["arms"]
    arms={}; vectors={}
    for arm in ARMS:
        rows=json.load(gzip.open(E/f"formal-{arm}.gz"))
        assert [r["seed"] for r in rows]==seeds and all(r["arm"]==arm and len(r["actions"])==r["steps"] for r in rows)
        arms[arm]=arm_stats(rows,times[arm])
        vectors[arm]=np.array([[r["final"]["floor"],r["status"]=="Victory",*[r["final"]["act"]>=a for a in (1,2,3)]] for r in rows])
    ix=np.random.default_rng(6202).integers(len(seeds),size=(10000,len(seeds)))
    paired={}
    for a,b in combinations(ARMS,2):
        d=vectors[b]-vectors[a]
        ci=np.percentile(d[ix].mean(axis=1),[2.5,97.5],axis=0)
        paired[f"{b}-{a}"]={k:[round(float(n),6) for n in (v,lo,hi)] for k,v,lo,hi in
            zip(("floor","clear","act1","act2","act3"),d.mean(axis=0),*ci)}
    out=dict(arms=arms,paired=paired,zero_clear_upper=1-.05**(1/len(seeds)))
    (E/"analysis.json").write_text(json.dumps(out,indent=1)+"\n")

if __name__=="__main__":
    main()
