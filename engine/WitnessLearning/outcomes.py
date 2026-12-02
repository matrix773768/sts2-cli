"""Paired, world-clustered uncertainty and stratified outcome accounting; no model selection."""
from collections import Counter, defaultdict
import numpy as np
from settings import *

DRAWS = 4096


def average(rows, keys):
    return {k:float(np.mean([r[k] for r in rows])) for k in keys} if rows else {k:None for k in keys}


def interval(a, b, keys, cluster):
    groups = defaultdict(list)
    for x,y in zip(a,b,strict=True):
        assert x[cluster] == y[cluster]
        groups[x[cluster]].append([y[k]-x[k] for k in keys])
    arrays = list(groups.values())
    sums = np.array([np.sum(g,axis=0) for g in arrays],dtype=float)
    counts = np.array([len(g) for g in arrays])
    rng = np.random.default_rng(903001)
    values = []
    for _ in range(DRAWS // 64):
        sample = rng.integers(len(counts),size=(64,len(counts)))
        values.extend(sums[sample,:].sum(axis=1)/counts[sample].sum(axis=1)[:,None])
    bounds = np.quantile(values,[.025,.975],axis=0)
    return {k:dict(delta=float(sums[:,i].sum()/counts.sum()),low=float(bounds[0,i]),high=float(bounds[1,i]))
            for i,k in enumerate(keys)}


def cells(a,b,key):
    return dict(loss_loss=sum(not l[key] and not r[key] for l,r in zip(a,b,strict=True)),
                loss_win=sum(not l[key] and bool(r[key]) for l,r in zip(a,b,strict=True)),
                win_loss=sum(bool(l[key]) and not r[key] for l,r in zip(a,b,strict=True)),
                win_win=sum(bool(l[key]) and bool(r[key]) for l,r in zip(a,b,strict=True)))


def natural(prefix):
    a,b=[gz(RUN/(prefix+tag+"-natural.json.gz")) for tag in "AB"]
    assert [(r["id"],r["seed"],r["entry"]) for r in a]==[(r["id"],r["seed"],r["entry"]) for r in b]
    assert len(set(r["id"] for r in a))==len(a)
    labels = defaultdict(list)
    for i,r in enumerate(a):
        room = "Normal" if r["room"]=="Weak" else r["room"]
        for label in ("all",f"Act{r['act']}",room,f"Act{r['act']}/{room}"):
            labels[label].append(i)
        if r["boss"]:labels["Boss"+str(r["boss"])].append(i)
    keys=("win","hp","loss","potions")
    report={}
    for label,ix in labels.items():
        left=[a[i] for i in ix];right=[b[i] for i in ix]
        stat=dict(n=len(ix),worlds=len({r["seed"] for r in left}),A=average(left,keys),B=average(right,keys),
                  wins=[sum(r["win"] for r in recs) for recs in (left,right)],pairs=cells(left,right,"win"))
        if label=="all":
            stat["paired_world_bootstrap"]=interval(left,right,keys,"seed")
            stat["victor_net_hp_loss"]=[average([r for r in recs if r["win"]],["loss"])["loss"] for recs in (left,right)]
        report[label]=stat
    return report


def complete(prefix):
    a,b=[gz(RUN/(prefix+tag+"-full.json.gz")) for tag in "AB"]
    assert [r["seed"] for r in a]==[r["seed"] for r in b]
    assert len(set(r["seed"] for r in a))==len(a)
    def measure(rows):
        for r in rows:
            r["act2"]=int(r["act"]>=2);r["act3"]=int(r["act"]>=3)
        return dict(n=len(rows),mean=average(rows,["floor","act2","act3"]),statuses=Counter(r["status"] for r in rows),
                boss={s:dict(reached=sum(s in r["boss"] for r in rows),passed=sum(s in r["pass"] for r in rows))
                      for s in (1,2,3,4)})
    scores={k:measure(v) for k,v in (("A",a),("B",b))}
    scores["paired_world_bootstrap"]=interval(a,b,["floor","act2","act3"],"seed")
    return scores


def autonomy():
    report={}
    fields=("exact_sequence","exact_signature","known_good","met_effect","met_vector","alternative_effect",
            "matched_boundary","early_win","damage","hp","win","reward","terminal_hp","executed_length")
    for epoch,tag in ((0,"A"),(1,"epoch-001"),(5,"B"),(10,"epoch-010"),(20,"epoch-020"),(50,"epoch-050")):
        rows=gz(RUN/(tag+"-autonomous.json.gz"))
        if epoch==0:a=rows
        assert [(r["world"],r["id"]) for r in rows]==[(r["world"],r["id"]) for r in a]
        parts={"all":rows,"setup_combo":[r for r in rows if r["combo"]],"whole_turn":[r for r in rows if r["full"]]}
        for cat in sorted({r["category"] for r in rows}):
            parts["class_"+cat]=[r for r in rows if r["category"]==cat]
        report[epoch]={label:dict(n=len(rs),means=average(rs,fields)) for label,rs in parts.items()}
        if epoch==5:
            stat=report[epoch]["all"]
            stat["paired_world_bootstrap"]=interval(a,rows,["exact_sequence","met_effect","met_vector","win","terminal_hp"],"world")
            stat["pairs"]={k:cells(a,rows,k) for k in ("met_effect","met_vector","win")}
    return report


if __name__=="__main__":
    save(RUN/"outcomes.json",dict(bootstrap=dict(draws=DRAWS,seed=903001,unit="paired world",quantiles=[.025,.975]),
         panels={k:dict(natural=natural(p),complete=complete(p))
                 for k,p in (("primary",""),("replication","replication-"))}, autonomy=autonomy()))
