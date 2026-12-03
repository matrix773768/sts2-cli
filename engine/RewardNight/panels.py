"""Greedy evaluation on paired natural worlds, with assisted migration reported separately."""
from collections import Counter,defaultdict
from night_inputs import *

def panel(split):
    name="dev" if split=="development_donors" else "final"
    path=LOG/f"{name}-panel.json.gz"
    if path.exists():return zipped(path)
    batches=[zipped(p) for p in sorted((LOG/"supply"/split).glob("*.json.gz"))]
    lo,hi=CFG[split]
    assert {j["seed"] for b in batches for j in b["worlds"]}==set(range(lo,hi+1))
    groups=defaultdict(list)
    for b in batches:
        for r in b["roots"]:
            assert not r["assist"] and not r["history"]
            groups[(r["act"],r["room"],r["boss"])].append(r)
    cap=40 if name=="dev" else 160
    natural=[r for g in groups.values() for r in sorted(g,key=lambda r:stable(r["seed"],r["floor"],r["enc"]))[:cap]]
    extra=[]
    if name=="dev":
        for st in (2,3,4):
            rr=[r for r in zipped(OLD/"course-roots.json.gz") if r["stock"]=="9B" and r["seed"]%19==0 and r["boss"]==st]
            extra.extend(sorted(rr,key=lambda r:stable(r["id"]))[:8])
    data=dict(natural=natural,late=extra);save(path,data);return data

def one(r):
    item={k:r[k] for k in ("seed","rng","floor","status","steps","actions_hash","boss","pass","interventions")}
    if r["task"]=="C":
        item["settled"]=r["settled"]
        item["turn"]=r["round"]
        item["enc"]=r["settled"][0]["enc"] if r["settled"] else None
        item["milestone"]=False
        if item["enc"]=="TEST_SUBJECT_BOSS":
            item["milestone"]=r["status"]=="BattleVictory" or any(k=="TestSubject" and m==313 for _,en in r["trace"] for k,h,m in en)
        if item["enc"]=="QUEEN_BOSS":
            item["milestone"]=any(k=="Queen" and c>=1 for t,h,b,p,ai in r["turns"] for k,c,m in ai)
    if r["task"]=="A" and r["status"]=="Victory":
        assert not r["interventions"] and len(r["tape"])==r["steps"]; item["tape"]=r["tape"]
    return item

def evaluate(w,split,tag,weight):
    cfg_key="development_donors" if split=="dev" else "confirmation_donors"
    p=panel(cfg_key); lo,hi=CFG["development_full" if split=="dev" else "confirmation_full"]
    results={};stats={};ranks={}
    for label,jobs in [("natural",[fight(r,id=r["id"]) for r in p["natural"]]),
                       ("migration",[fight(r,h,id=r["id"]) for r in p["late"] for h in (0,75,100)]),
                       ("full",[full(seed) for seed in range(lo,hi+1)])]:
        part=[]; groups=defaultdict(list)
        for i in range(0,len(jobs),32):
            if time.time()>=deadline("deadline")-90:raise TimeoutError("reserved archival time")
            chunk=jobs[i:i+32]
            for j,r in zip(chunk,rows(w,chunk),strict=True):
                item=one(r)
                if label!="migration":assert not item["interventions"] and not j["assist"]
                if label!="full":item.update(id=j["id"],stage=stage(j),boss_stage=j["boss"],hp_arm=j["pct"])
                part.append(item)
                if label!="full":groups[f'{stage(j)}/boss{j["boss"]}/H{j["pct"]}'].append(item)
        results[label]=part
        if label=="full":
            ranks["full"]=[sum(r["status"]=="Victory" for r in part),sum(r["floor"] for r in part)/len(part),sum(len(r["pass"]) for r in part)]
            stats[label]=dict(n=len(part),rank=ranks["full"],status=Counter(r["status"] for r in part))
        else:
            def summarize(g):
                return dict(n=len(g),wins=sum(r["status"]=="BattleVictory" for r in g),settled_hp=sum(r["settled"][0]["hp"] if r["settled"] else 0 for r in g),milestone=sum(r["milestone"] for r in g))
            stats[label]={k:summarize(g) for k,g in groups.items()}
            if label=="natural":
                normal=summarize([r for r in part if not r["boss_stage"]])
                late=summarize([r for r in part if r["boss_stage"]>=2])
                ranks["natural"]=[normal["wins"]/max(1,normal["n"]),normal["settled_hp"]/max(1,normal["n"])]
                ranks["late"]=[late["wins"],late["milestone"],late["settled_hp"]/max(1,late["n"])]
    result=dict(weight=weight,rank=ranks,stats=stats)
    save(LOG/split/f"{tag}.json.gz",dict(result=result,episodes=results));return result
