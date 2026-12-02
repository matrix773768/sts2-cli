"""Reproducible, disjoint panels and denominators for the REP-9B report."""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean,pvariance
import math
from common import *

def pct(x):return round(100*mean(x),2)
def q(values,levels=(.1,.25,.5,.75,.9)):
    x=sorted(values)
    return [round(x[max(0,math.ceil(t*len(x))-1)],4) for t in levels] if x else []
def effective(counts):
    return round(sum(counts.values())**2/sum(x*x for x in counts.values()),2) if counts else 0
def collect_course():
    roots={r["id"]:r for r in read(WORK/"course-roots.json.gz")}
    catalog={r["root"]:r for r in read(WORK/"catalog.json.gz")}
    base={r["root"]:r for r in read(WORK/"census-0.json.gz")}
    out=dict(diversity=[],quality=[],allocated=[],encounters=[],by_origin=[],cost=read(WORK/"donor-cost.json.gz"))
    for stage in (2,3,4):
        for stock in ("9A","9B","all"):
            xs=[r for r in roots.values() if r["boss"]==stage and (r["stock"]==stock or stock=="all")]
            worlds=Counter(r["seed"] for r in xs);ancestors=Counter(r["ancestor"] for r in xs)
            out["diversity"].append(dict(stage=stage,stock=stock,roots=len(xs),worlds=len(worlds),
                       builds=len({catalog[r["id"]]["build"] for r in xs}),ancestor=len(ancestors),
                       effective=effective(worlds),origins=dict(Counter(r["origin"] for r in xs)),
                       top5=pct([sum(n for k,n in worlds.most_common(5))/len(xs)])))
    def summarize(xs):
        return dict(n=len(xs),win=sum(x["win"] for x in xs),late=sum(x["late"] for x in xs),
                    hp=q([x["hp"] for x in xs]),ratio=q([100*x["hp"]/x["max_hp"] for x in xs]),
                    settled=round(mean(x["settled"] for x in xs),2),turn=round(mean(x["turn"] for x in xs),2))
    for h in (0,75,100):
        rows=read(WORK/f"census-{h}.json.gz")
        for stage in (2,3,4):
            xs=[r for r in rows if roots[r["root"]]["boss"]==stage]
            out["quality"].append(dict(stage=stage,h=h,changed=sum(x["run_hp"]!=base[x["root"]]["run_hp"] for x in xs),
                    under=sum(x["hp"]*100<h*x["max_hp"] for x in xs),**summarize(xs)))
            for enc in sorted({roots[r["root"]]["enc"] for r in xs}):
                sub=[r for r in xs if roots[r["root"]]["enc"]==enc]
                out["encounters"].append(dict(stage=stage,h=h,enc=enc,n=len(sub),win=sum(r["win"] for r in sub),
                            late=sum(r["late"] for r in sub),second=sum(bool(r["second"]) for r in sub)))
            for stock,origin in sorted({(roots[r["root"]]["stock"],roots[r["root"]]["origin"]) for r in xs}):
                sub=[r for r in xs if (roots[r["root"]]["stock"],roots[r["root"]]["origin"])==(stock,origin)]
                out["by_origin"].append(dict(stage=stage,h=h,stock=stock,origin=origin,**summarize(sub)))
    for stage in (2,3,4):
        for h in (0,75,100):
            xs=[r for r in read(WORK/"allocated.json.gz") if r["slot"]["stage"]==stage and (h==0 or r["slot"]["hp"]==h)]
            freq={k:Counter(catalog[r["slot"]["root"]][k] for r in xs) for k in ("root","world","build","ancestor")}
            out["allocated"].append(dict(stage=stage,h=h,unique={k:len(c) for k,c in freq.items()},
                   max_count={k:max(c.values()) for k,c in freq.items()},effective=effective(freq["world"]),
                   origins=dict(Counter(roots[r["slot"]["root"]]["origin"] for r in xs)),**summarize([r["metrics"] for r in xs])))
    costs=defaultdict(Counter)
    for path in (WORK/"donors").glob("*.json.gz"):
        for d in read(path)["worlds"]:
            j=d["job"];k=("assisted" if j["assist"] else "direct")+("/sample" if j["sample"] else "/greedy")
            costs[k].update(dict(n=1,steps=d["steps"],interventions=len(d["interventions"])))
            costs[k][d["status"]]+=1
            for r in d["entries"]:costs[k]["boss"+str(r["boss"])]+=1
    out["donors"]=costs;return out

def collect_reward():
    rows=read(WORK/"offline.json.gz");keys=("legacy","linear","sqrt","square","survival")
    out=dict(panel=[],boss=[],pairs={},examples=[],affected=[],survival=[])
    for source in ("natural","reconstructed","latest","repeats","direct","R3","combat","case"):
        xs=[r for r in rows if r["source"]==source]
        diff=[r for r in xs if abs(r["legacy"]-r["linear"])>1e-6]
        out["affected"].append(dict(source=source,n=len(xs),changed=len(diff),enc=dict(Counter(r["enc"] for r in diff))))
        for stage in (0,1,2,3,4):
            sub=[r for r in xs if stage in (0,r["stage"])]
            if not sub:continue
            summary={}
            for key in keys:
                v=[r[key] for r in sub];summary[key]=dict(mean=round(mean(v),5),var=round(pvariance(v),5),q=q(v))
            out["panel"].append(dict(source=source,stage=stage,n=len(sub),loss=sum(not r["win"] for r in sub),values=summary))
    for enc in sorted({r["enc"] for r in rows}):
        xs=[r for r in rows if r["source"]=="natural" and r["enc"]==enc and not r["win"]]
        out["boss"].append(dict(enc=enc,n=len(xs),supported=sum(r["p"]>0 for r in xs),
              changed=sum(abs(r["legacy"]-r["linear"])>1e-6 for r in xs),
              min=round(min(r["p"] for r in xs),5),max=round(max(r["p"] for r in xs),5)))
    paired=defaultdict(list)
    for r in rows:
        if r["source"] in ("latest","repeats") and r["sample"] and r["stage"]>=2 and r["h"]==100:paired[r["id"]].append(r)
    assert len(paired)==384 and all(len(g)==8 for g in paired.values())
    def sign(x):return 0 if abs(x)<=1e-6 else (1 if x>0 else -1)
    stats=defaultdict(Counter);examples={}
    for rid,group in paired.items():
        for a,b in combinations(group,2):
            if a["win"] or b["win"]:continue
            for oldk,newk in (("legacy","linear"),("linear","sqrt"),("linear","square"),("linear","survival")):
                old=sign(a[oldk]-b[oldk]);new=sign(a[newk]-b[newk]);outcome="same" if old==new else "resolved" if old==0 else "tied" if new==0 else "reversed"
                stats[oldk+"/"+newk][outcome]+=1
                if outcome in ("reversed","resolved"):
                    examples.setdefault(oldk+"/"+newk+"/"+outcome,dict(a=a,b=b))
    out["pairs"]=stats;out["examples"]=examples
    for stage in (1,2,3,4):
        xs=[r for r in rows if r["source"]=="natural" and r["stage"]==stage and not r["win"]]
        out["survival"].append(dict(stage=stage,n=len(xs),milestones=dict(Counter(r["milestones"] for r in xs))))
    return out

if __name__=="__main__":
    write(WORK/"course-metrics.json.gz",collect_course());write(WORK/"reward-metrics.json.gz",collect_reward())
