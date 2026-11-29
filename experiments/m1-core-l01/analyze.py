"""Summarize independently by engine. Only historical arms share a paired outcome contrast."""
from collections import Counter,defaultdict
import csv
import gzip
import hashlib
import json
import statistics
import time
import numpy as np
from evaluate import HERE,CORE,E,PANELS,ARMS,hist,sha,read,dump,gzwrite

TAGS={
 "draw":{"POMMEL_STRIKE","SHRUG_IT_OFF","BATTLE_TRANCE","OFFERING","BURNING_PACT","DARK_EMBRACE"},
 "scaling":{"INFLAME","DEMON_FORM","SPOT_WEAKNESS","LIMIT_BREAK","RUPTURE"},
 "block_convert":{"BODY_SLAM","BARRICADE","ENTRENCH"},
 "cost_energy":{"CORRUPTION","BLOODLETTING","OFFERING","SEEING_RED","BLOOD_WALL"},
}
def mean(xs):
    return statistics.mean(xs) if xs else None
def utility(r):
    if not r["terminal"]:return None
    assert r["opening_max"]==80
    return -50 if r["status"]=="Defeat" else 100-min(149,r["opening"]-r["end"])
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def donor_labels():
    src=sorted(json.load(gzip.open(HERE.parent/"m1-core5d/evidence/panel.gz"))["train"],key=lambda r:digest(["6a-donor",r["family"]]))
    donors={r["id"]:r for r in read(CORE/"logs/m1-dc1-formal/roots/families.json")}
    return [donors[r["family"]]["source"] for r in src]
def tags(j,source,n,mp):
    s=j["spec"];deck={x["id"] for x in s["deck"]};tier=s["encounter"].split("_")[-1]
    room="normal" if s["encounter"]=="OVERGROWTH_CRAWLERS" else {"NORMAL":"normal","WEAK":"normal","BOSS":"boss","ELITE":"elite"}[tier]
    return {"act":s["act"],"room":room,"hp":s["hp"],"source":source,"enemies":("unknown" if n is None else "multi" if n>1 else "single"),"mp":bool(mp),
            **{k:bool(v&deck) for k,v in TAGS.items()}}
def historical(panel,arm):
    rows=[];cost=0
    for p in sorted(hist(panel).glob(f"confirm-{arm}-*.json")):
        q=read(p);cost+=q["process_seconds"]
        assert q["arm"]==arm and q["stage"]=="confirm"
        folder=CORE/"logs"/("core"+panel)/q.get("directory",p.stem)
        raw=folder/"engine/natural.jsonl.gz"
        assert sha(raw)==q["raw"]
        with gzip.open(raw) as f:
            for receipt,line in zip(q["rows"],f,strict=True):
                b=json.loads(line);end=b["terminal"]
                assert (b["family"],b["seed"],b["status"])==(receipt["family"],receipt["seed"],receipt["status"])
                rows.append(dict(family=b["family"],seed=b["seed"],opening=receipt["opening"],opening_max=receipt["maximum"],
                    status=b["status"],reason=b.get("reason"),end=receipt["end"],end_max=end["max_hp"] if end else None,
                    terminal=end is not None,steps=b["actual_steps"],turn=end["turn"] if end else None,seconds=b["seconds"]))
    return rows,cost
def enemy_counts(panel):
    counts={}
    for p in sorted(hist(panel).glob("confirm-v2-*.json")):
        q=read(p)
        path=CORE/"logs"/("core"+panel)/q.get("directory",p.stem)/"public.gz"
        assert sha(path)==q["public"]
        for line in gzip.open(path):
            obj=json.loads(line);steps=obj["segment"]["steps"]
            counts[obj["seed"]]=len(steps[0]["observation"]["facts"]["enemies"]) if steps else None
    return counts
def resample(cells):
    # Same family multiplicities across numerator and denominator within one statistic.
    rng=np.random.default_rng(60117);m=len(cells)
    return np.concatenate([cells[rng.integers(m,size=(250,m))].sum(1) for _ in range(40)])
def interval(c,num,den):
    return np.quantile(c[:,num]/c[:,den],[.025,.975]).tolist()
def stat(rows,ci=False):
    n=len(rows);ok=[r for r in rows if r["terminal"]];w=sum(r["status"]=="Victory" for r in ok)
    u=[utility(r) for r in ok];miss=n-len(ok)
    out=dict(n=n,wins=w,complete=len(ok),win=w/n,utility=mean(u),win_missing_range=[w/n,(w+miss)/n],
             utility_missing_scenarios=[(sum(u)-50*miss)/n,(sum(u)+sum(100+r["opening_max"]-r["opening"] for r in rows if not r["terminal"]))/n],
             opening=mean([r["opening"] for r in rows]),end=mean([r["end"] for r in ok]),steps=mean([r["steps"] for r in ok]),turn=mean([r["turn"] for r in ok]),
             l0_reward=mean([1+.5*r["end"]/r["end_max"] if r["status"]=="Victory" else 0 for r in ok]),
             reasons=dict(Counter(r.get("reason",r["status"]) for r in rows if not r["terminal"])))
    if ci:
        groups=defaultdict(lambda:np.zeros(4))
        for r in rows:
            groups[r["family"]]+=[r["status"]=="Victory",1,utility(r) or 0,r["terminal"]]
        boot=resample(np.array(list(groups.values())))
        out.update(win_ci=interval(boot,0,1),utility_ci=interval(boot,2,3))
    return out
def paired(a,b):
    cells=defaultdict(lambda:np.zeros(6))
    flips=Counter();loss=[];both=0;win_losses=[[],[]]
    for x,y in zip(a,b,strict=True):
        assert (x["family"],x["seed"])==(y["family"],y["seed"])
        common=x["terminal"] and y["terminal"];wx=x["status"]=="Victory";wy=y["status"]=="Victory"
        if common:
            both+=1;flips[wx-wy]+=1
            if wx and wy:
                for arr,row in zip(win_losses,(x,y)):
                    arr.append(row["opening"]-row["end"])
                loss.append(win_losses[0][-1]-win_losses[1][-1])
        cells[x["family"]]+=[1,int(wx)-int(wy),int(common),utility(x)-utility(y) if common else 0,wx and wy,loss[-1] if wx and wy else 0]
    c=np.array(list(cells.values()));boot=resample(c);tot=c.sum(0)
    return dict(n=len(a),common=both,win_delta=tot[1]/tot[0],win_ci=interval(boot,1,0),utility_delta=tot[3]/tot[2],utility_ci=interval(boot,3,2),
                flip_to_win=flips[1],flip_to_loss=flips[-1],co_wins=len(loss),co_win_mean_hp_losses=[mean(z) for z in win_losses],co_win_hp_loss_delta=mean(loss),co_win_loss_ci=interval(boot,5,4))
def main():
    start=time.perf_counter()
    labels=donor_labels();mpnames={r["type"].upper() for r in read(HERE.parent/"m1-core6b1/evidence/native-mp.json") if r.get("method")=="get_MultiplayerConstraint" and r.get("il")=="172A"}
    summaries={};groups=[]
    for panel in PANELS:
        jobs=json.load(gzip.open(hist(panel)/"confirm.gz"));rust=json.load(gzip.open(E/(panel+"-rows.gz")))
        armies={"L0":rust};cost={"L0":read(E/(panel+"-time.json"))["wall"]};old_counts=enemy_counts(panel)
        report_arms=ARMS[panel]+(["direct"] if panel=="6a" else [])
        if panel=="6a":
            parts=sorted(hist(panel).glob("confirm-direct-*.json"))
            policies={read(p)["policy"]["id"] for p in parts}
            assert len(policies)==1 and "direct" in read(hist(panel)/"selection.json")["arms"]
            dump("historic-direct.json",dict(policy=policies.pop(),receipts={p.name:sha(p) for p in parts}))
        for arm in report_arms:
            armies[arm],cost[arm]=historical(panel,arm)
        compact=[]
        for arm,rows in armies.items():
            group=defaultdict(list)
            for i,(j,r) in enumerate(zip(jobs,rows,strict=True)):
                assert (j["family"],j["spec"]["seed"])==(r["family"],r["seed"])
                source=j.get("source",labels[(i//2)%len(labels)])
                mp={c["id"] for c in j["spec"]["deck"] if c["id"].replace("_","") in mpnames}
                if "mp" in j:assert mp==set(j["mp"])
                if arm=="L0":
                    assert [(entry,u) for entry,u,_ in r["deck"]]==[(c["id"],c["upgrade"]) for c in j["spec"]["deck"]]
                    living=sum(hp>0 for _,hp in r["enemies"])
                else:living=old_counts[r["seed"]]
                labs=tags(j,source,living,mp)
                compact.append(dict(arm=arm,**{k:r.get(k) for k in ("family","seed","opening","end","end_max","steps","turn","status","reason","seconds")} ,utility=utility(r),strata=labs))
                for k,v in labs.items(): group[k,str(v)].append(r)
            for (k,v),rs in group.items():
                u=stat(rs);groups.append(dict(panel=panel,arm=arm,dimension=k,group=v,**{x:u[x] for x in ["n","complete","wins","win","utility","opening","end","turn","steps"]}))
        summaries[panel]=dict(arms={a:stat(r,True)|dict(process_wall_s=cost[a]) for a,r in armies.items()},historic_only={a+"_minus_v2":paired(r,armies["v2"]) for a,r in armies.items() if a not in ("v2","L0")},
            rust_infer_s=sum(r["infer_s"] for r in rust),rust_encode_s=sum(r["encode_s"] for r in rust),rust_actions=sum(r["steps"] for r in rust),
            both_engines_multiplayer_flags_disagree=sum(bool(r["multiplayer"])!=bool(any(c["id"].replace("_","") in mpnames for c in j["spec"]["deck"])) for r,j in zip(rust,jobs)))
        gzwrite(panel+"-indexed.gz",compact)
    dump("summary.json",summaries)
    with (E/"strata.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=groups[0]);w.writeheader();w.writerows(groups)
    dump("analysis-time.json",{"elapsed":time.perf_counter()-start})
if __name__=="__main__":main()
