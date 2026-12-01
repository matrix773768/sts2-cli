"""Paired by natural world. Exposure and update counts use only committed transitions."""
from collections import Counter,defaultdict
import re
import numpy as np
from base import *
from roots import load
from evaluate import metrics
from finish_plan import COMPARISON

def interval(rows,diffs):
    worlds=sorted({r["seed"] for r in rows});groups={s:i for i,s in enumerate(worlds)}
    idx=np.asarray([groups[r["seed"]] for r in rows])
    mass=np.bincount(idx,minlength=len(worlds))
    vals=np.bincount(idx,weights=diffs,minlength=len(worlds))
    rng=np.random.default_rng(67003)
    samples=rng.integers(0,len(worlds),size=(2000,len(worlds)))
    dist=vals[samples].sum(1)/mass[samples].sum(1)
    return [float(np.mean(diffs)),*np.quantile(dist,[.025,.975]).tolist()]

def comparisons(rows,ref,fields):
    assert len(rows)==len(ref) and all(a["seed"]==b["seed"] and a.get("id")==b.get("id") for a,b in zip(rows,ref))
    return {key:interval(rows,[float(a[key])-float(b[key]) for a,b in zip(rows,ref)]) for key in fields}

def battle(rows):
    groups={}
    for a in (1,2,3):
        g=[r for r in rows if r["act"]==a]
        if g:groups["act"+str(a)]=metrics(g)
    for i in range(1,5):
        g=[r for r in rows if r["boss"]==i]
        if g:groups["boss"+str(i)]=metrics(g)
    return dict(all=metrics(rows),strata=groups)

def runs(rows):
    fights=[f for r in rows for f in r["fights"]]
    won=[f for f in fights if f[5]]
    return dict(n=len(rows),full_wins=sum(r["status"]=="Victory" for r in rows),status=Counter(r["status"] for r in rows),
        floor=np.mean([r["floor"] for r in rows]),act2=sum(r["act"]>=2 for r in rows),act3=sum(r["act"]>=3 for r in rows),
        boss=[[sum(i in r["boss"] for r in rows),sum(i in r["pass"] for r in rows)] for i in range(1,5)],
        combat_n=len(fights),winning_combat_loss=np.mean([f[3]-f[4] for f in won]) if won else None,
        combat_loss=np.mean([f[3]-f[4] for f in fights]),potions=np.mean([r["potions_used"] for r in rows]))

def case(r):
    steps=[]
    for d in r["detail"][:10]:
        menu=d["menu"][d["chosen"]]
        m=re.search(r"hand_idx: (\d+), target: (?:Some\((\d+)\)|None)",menu)
        if m:
            kind=d["board"]["hand"][int(m[1])]["kind"]
            steps.append(kind+("@"+m[2] if m[2] else ""))
        else:steps.append(menu)
    return dict(id=r["id"],enc=r["enc"],win=r["win"],hp=r["hp"],entry=r["entry"],steps=r["steps"],opening=steps)

def learning(arm):
    rows=load(OUT/arm/"ledger.json.gz");cp=start(arm);seen=Counter();by=Counter();builds=set();worlds=set();encs=set()
    costs=Counter();forecast=np.zeros(2);ever_executed=0;last={};root_groups={}
    aux=np.zeros((6,4));combination=np.zeros(3);loss=[];maxerr=0.;epochs=Counter()
    for i,r in enumerate(rows,1):
        assert r["effective"]==4096 and i==r["step"] and r["rho"]==rho(arm,i-1)
        assert len({e[0] for e in r["episodes"]})==len(r["episodes"])
        for rid,seed,key,enc,bld,status,steps,digest,fc in r["episodes"]:
            seen[rid]+=1;by[key]+=1;builds.add(bld);worlds.add(seed);encs.add(enc);forecast+=fc
            last[key]=i;root_groups[rid]=key
        for k in ("collect_s","learn_s","publish_s","prep_tail_s","worker_s","save_s"):costs[k]+=r.get(k,0.)
        ever_executed+=r["executed"]
        p=r["ppo"];maxerr=max(maxerr,p["parity"]);epochs[p["epochs"]]+=1
        stats=np.asarray(p["mechanisms"]["sums"])
        aux+=stats;loss.append(p["mechanisms"]["weighted_loss"])
        combination+=stats[5,[0,2,3]]/p["epochs"]
    inherited=cp["state"]["exposures"]
    peak=max(n+inherited.get(key,0) for key,n in seen.items())
    assert peak<=64 and by["3/boss3"]>0 and by["3/boss4"]>0
    return dict(updates=len(rows),effective=len(rows)*4096,independent=(len(rows)-96)*4096 if arm!="R0" else None,
        roots=sum(seen.values()),distinct_roots=len(seen),root_repeat=1-len(seen)/sum(seen.values()),peak_exposure=peak,
        worlds=len(worlds),builds=len(builds),encounters=len(encs),strata=by,forecast=forecast.tolist(),cost=costs,
        last_update_per_stratum=last,saturated=Counter(root_groups[k] for k,n in seen.items() if n+inherited.get(k,0)==64),
        rate=len(rows)*4096/read(OUT/"locked.json")[arm]["seconds"],executed=ever_executed,parity=maxerr,epochs=epochs,
        mean_mech_loss=float(np.mean(loss)),aux_per_optimization_pass=aux.tolist(),
        combination=dict(zip(("known","positive","candidates"),map(int,combination))))

def main():
    panels={a:load(OUT/(a+"-panel.json.gz")) for a in ("REP5",*COMPARISON)}
    common={a:load(OUT/(a+"-common-panel.json.gz")) for a in COMPARISON}
    full={a:load(OUT/(a+"-runs.json.gz")) for a in ("REP5",*COMPARISON)}
    result={}
    for a in ("REP5",*COMPARISON):
        panel=panels[a];r=dict(panel=battle(panel),full={},cases=[case(x) for x in load(OUT/(a+"-cases.json.gz"))])
        for mode in (False,True):
            one=[x for x in full[a] if x["sample"]==mode]
            base=[x for x in full["REP5"] if x["sample"]==mode]
            ref0=[x for x in full["R0"] if x["sample"]==mode]
            r["full"][str(mode)]=dict(**runs(one),paired=comparisons(one,base,["floor","potions_used"]),
                                      vs_r0=comparisons(one,ref0,["floor","potions_used"]))
        if a!="REP5":
            r.update(learning=learning(a),vs_rep5=comparisons(panel,panels["REP5"],["win","hp","potions"]),
                     vs_r0=comparisons(panel,panels["R0"],["win","hp"]),common=battle(common[a]),
                     common_vs_r0=comparisons(common[a],common["R0"],["win","hp"]),aux=read(OUT/(a+"-aux.json")))
        result[a]=r
    save(OUT/"analysis.json",result)
if __name__=="__main__":main()
