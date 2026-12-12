"""Read back all published receipts. Preserve compact comparisons, not large inference inputs."""
from collections import Counter,defaultdict
from functools import lru_cache
from time import perf_counter,sleep
import sys
import numpy as np
import orjson
import gzip
from rl2_env import JOB, HERE, read,save,open_pin,pin,active
from rl2_train import worlds
from rl2_reward import matches,parts,price
from rl_metrics import paired,summarize
sys.path.insert(0,str(HERE.parents[1]/"engine/BuildValue"))
from semantics import make_records

OUT=JOB/"audit"
ARMS="ABCD"
LABELS=["progress","weak_upgrade","weak_relic","weak_penalty","strong_upgrade","strong_relic","strong_penalty"]
RELATIONS=[("det-legacy","det-camp"),("sample-A","sample-B"),("sample-B","sample-C"),("sample-C","sample-D")]


def stats(rows):
    return dict(n=len(rows),mean=np.mean(rows,0).tolist() if len(rows) else None,
                sd=np.std(rows,0).tolist() if len(rows) else None)


@lru_cache(maxsize=16384)
def mechanisms(data):
    c=orjson.loads(data)
    rules,status,_=make_records(0,c["kind"],c)
    effects={r[3] for r in rules}
    tags={"class/"+c["card_type"],"cost/"+str(min(3,c["cost"])),status}
    if c["block"]>0 or "block" in effects:
        tags.add("defense")
    if c["damage"]>0 or c["card_type"]=="Attack":
        tags.add("attack")
    tags.update(effects&{"draw","energy","strength","lose_hp","exhaust_other"})
    if any(r[0]=="card_exhausted" for r in rules):
        tags.add("exhaust_payoff")
    if any("hp_loss" in r[1] for r in rules):
        tags.add("hp_payoff")
    if "Exhaust" in str(c["keywords"]) or effects&{"exhaust_self","exhaust_other"}:
        tags.add("exhaust")
    return tags


def tags(c):
    return mechanisms(orjson.dumps(c,option=orjson.OPT_SORT_KEYS))


def card(row,req,picked,exposed):
    s=req["public"]
    old=s["deck"]
    by_id={}
    cards=set()
    for o in req["decision"]["candidates"]:
        q=o["projection"]
        if q and q["deck"][:-1]==old:
            by_id[o["id"]]=q["deck"][-1]
            cards.update(tags(q["deck"][-1]))
    if not by_id:
        return
    choice=row["tape"][req["step"]]
    got=tags(by_id[choice]) if choice in by_id else set()
    in_deck=set().union(*(tags(c) for c in old))
    for left,right in [("exhaust","exhaust_payoff"),("lose_hp","hp_payoff"),("strength","attack"),("draw","energy")]:
        for a,b in ((left,right),(right,left)):
            if a in in_deck and b in cards:
                cards.add("pair/"+left+"+"+right)
                if b in got:
                    got=got|{"pair/"+left+"+"+right}
    for prefix in ("",f'act{s["act"]}/'):
        exposed.update(prefix+k for k in cards)
        picked.update(prefix+k for k in got)


def analyze(name):
    start=perf_counter()
    folder=JOB/"panels"/name
    plan=read(folder/"plan.json")
    spec=plan["spec"]
    checkpoint=read(open_pin(spec["model"])) if spec["model"] else {}
    alpha=checkpoint.get("alpha")
    compact=[]
    totals=Counter()
    reasons=Counter()
    exposure=Counter()
    picks=Counter()
    offers=defaultdict(list)
    entry=defaultdict(list)
    deaths=defaultdict(list)
    distribution=defaultdict(list)
    ranking=defaultdict(Counter)
    components=[]
    cpu=Counter()
    for row,digest in worlds(name):
        totals["assigned"]+=1
        if row["full"]:
            totals["full"]+=1
            verified=row["verified"]
            for key in ("b","c"):
                count=sum(len(s[2]) for s in verified["tapes"][key+"_receipts"])
                assert count==verified["counts"].get(key+"_passed",0)
                totals[key]+=count
            totals["rejected"]+=len(verified["rejected"])
            totals["fights"]+=row["fights"]
            cpu.update(row["cost"])
        if row["resolved"]:
            totals["resolved"]+=1
            book=row["reward"]
            matches(book["R"],price(parts(**{k:book[k] for k in "FBUND"})))
            matches(book["R"],np.array(book["prefix"])+sum(np.array(t["reward"]) for t in book["transitions"]))
            matches([book["D"]],[sum(max(d-.15,0) for _,_,d,*_ in row["ordinary"])])
            if row["death"]:
                deaths[str(row["death"][1])].append(book["R"])
            for a,h,s in row["boss"]:
                entry[str(a)].append([h,h/s["max"],s["max"],len(s["deck"]),sum(c["level"]>0 for c in s["deck"]),
                    len(s["relics"]),len(s["potions"]),row["metrics"]["clear"+str(a)]])
            assert len(row["boss"])==sum(row["metrics"].get(f"reach{a}",0) for a in [1,2])
            metrics=row["metrics"]
            for a in (1,2):
                for k in ("a%d_ordinary"%a,"a%d_elite"%a):
                    metrics.setdefault(k,0)
            transitions={t["step"]:t for t in book["transitions"]}
            controls={d["step"]:d for d in row["decisions"]}
            for m in row["menus"]:
                s=m["public"]
                step=m["step"]
                d=m["decision"]
                chosen=row["tape"][step]
                if d["kind"]=="card":
                    card(row,m,picks,exposure)
                if d["kind"]=="rest" and len(d["candidates"])>=2:
                    cond="low" if s["hp"]/s["max"]<.35 else "mid" if s["hp"]/s["max"]<.75 else "high"
                    option=next(o for o in d["candidates"] if o["id"]==chosen)
                    if option["projection"]:
                        offers[cond].append(int(option["projection"]["hp"]>s["hp"]))
                if spec["mode"]=="legacy":
                    continue
                r=controls[step]
                assert r["choice"]==chosen and r["base"]==d["base"]
                reasons[r["reason"]]+=1
                if r["reason"] not in ("sample","greedy"):
                    continue
                ids=[o["id"] for o in d["candidates"]]
                assert ids==[j for j in range(len(m["legal"])) if j!=m["mask"]]
                assert all(m["legal"][o["id"]]==o["action"] for o in d["candidates"])
                probs=np.array(r["probs"])
                assert abs(probs.sum()-1)<1e-9 and min(probs)>0
                b=ids.index(r["base"])
                i=ids.index(chosen)
                assert r["policy"]==checkpoint["checkpoint"]["sha256"]
                if r["reason"]=="sample":
                    assert abs(np.log(probs[i])-r["logp"])<1e-9
                    assert i==np.searchsorted(probs.cumsum(),r["uniform"],side="right")
                else:
                    assert i==probs.argmax()
                prior=np.full(len(ids),(1-alpha)/len(ids))
                prior[b]+=alpha
                z=np.log(probs/prior)
                order=np.argsort(-z)
                margin=z.max()-z[b]
                act_kind=str(s["act"])+"/"+d["kind"]
                for k in ("all",act_kind):
                    distribution[k].append([float(i!=b),probs[b],-sum(probs*np.log(probs)),sum(z*probs),
                        float(probs.argmax()!=b),float(margin>1e-5),margin,float(sum(z>z[b]+1e-5)+1)])
                ranking[act_kind].update([str(len(ids))+"/"+",".join(map(str,order))])
                t=transitions[step]
                matches(price(t["parts"]),t["G"])
                components.append([r["old_v"],*t["parts"],*t["G"]])
        compact.append({k:v for k,v in row.items() if k in ("seed","status","resolved","metrics","flags","deck",
            "relics","deck_id","ordinary","exposure","picks","choices","death","ledger","sampled","overrides","distribution")})
    result=read(folder/"result.json")
    assert totals["full"]==result["full"] and totals["resolved"]==result["effective"]
    if name.startswith("pilot-"):
        save(OUT/(name+".json"),dict(totals=totals,cpu=cpu,digest=digest))
        return
    summary=summarize(compact)
    losses=np.array([e[2] for r in compact if r["resolved"] for e in r["ordinary"]])
    auxiliary={}
    if components:
        x=np.array(components)
        for i,arm in enumerate(["AB","C","D"],1):
            g=x[:,8+i]
            a=g-x[:,0]
            terms=np.column_stack((x[:,1:8],g,a))
            std=terms.std(0)
            corr=np.mean((terms-terms.mean(0))*(a-a.mean())[:,None],0)/np.maximum(std*a.std(),1e-12)
            auxiliary[arm]=dict(fields=LABELS+["G","advantage"],mean=terms.mean(0).tolist(),
                corr=corr.tolist(),ev=1-a.var()/max(g.var(),1e-12))
    summary.update(totals=totals,cpu=cpu,experience=digest,receipt=pin(folder/"result.json"),
        policies={k:stats(x) for k,x in distribution.items()},orders={k:v.most_common(12) for k,v in ranking.items()},
        reasons=reasons,advantage=auxiliary,act_boss={k:stats(x) for k,x in entry.items()},
        reward=stats([r["ledger"]["R"] for r in compact if r["resolved"]]),
        by_death={k:stats(x) for k,x in deaths.items()},rest_heal={k:stats(x) for k,x in offers.items()},
        damage={str(k):float((losses>k).mean()) for k in (.15,.30,.50)},
        categories={k:[v,picks[k],picks[k]/v] for k,v in exposure.items()},seconds=perf_counter()-start)
    save(OUT/(name+".json.gz"),compact)
    save(OUT/(name+".json"),summary)
    print(name,totals["resolved"],round(summary["seconds"],1),flush=True)


def compare():
    all_pairs=RELATIONS+[("det-legacy","det-"+a) for a in ARMS]+[
        ("det-"+a,"det-"+b) for a,b in zip(ARMS,ARMS[1:])]+[
        ("sample-"+("A0" if a=="A" else "B0"),"sample-"+a) for a in ARMS]
    values={}
    for i,(left,right) in enumerate(all_pairs):
        l,r=[read(OUT/(name+".json.gz")) for name in (left,right)]
        result=paired(l,r)
        result["primary"]=i<4
        values[right+"~"+left]=result
    maximum=0.
    for i,d in enumerate(sorted([v for v in values.values() if v["primary"]],key=lambda v:v["exact_mcnemar_two_sided"])):
        maximum=max(maximum,(4-i)*d["exact_mcnemar_two_sided"])
        d["holm"]=min(1.,maximum)
    save(OUT/"paired.json",values)


def main():
    while True:
        active()
        complete=(JOB/"natural.done").exists()
        for f in sorted((JOB/"panels").glob("*/result.json")):
            if not (OUT/(f.parent.name+".json")).exists():
                analyze(f.parent.name)
        if complete:
            compare()
            return
        if "--watch" not in sys.argv:
            return
        sleep(60)


if __name__=="__main__":
    main()
