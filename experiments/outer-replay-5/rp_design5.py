"""Register public inputs, namespaces, finite panels and budgets before production labels exist."""
from domain5 import *
from rp_pool5 import put5,owners,POOL,CONTROL,CASE,BOSS
from collections import defaultdict,Counter
from statistics import fmean
import math

DESIGN=JOB/"design"
PRESETS=dict(broad=768,paired=96,real=192,refresh=48)
RANK=("H","resource","V4","single","joint")
MODES=("full-no-manual","low-no-manual","full-actual")
IDENTITY="O96-SF8"


def seq(name,t):
    return sig(["rp5-population/v1",name,t["key"]])


def balanced(sizes,target,label):
    quotas=Counter()
    assert sum(sizes.values())>=target
    order=sorted(sizes,key=lambda k:sig(["rp5-balance",label,k]))
    while sum(quotas.values())<target:
        for k in order:
            if quotas[k]<sizes[k]:
                quotas[k]+=1
                if sum(quotas.values())==target:
                    return quotas
    return quotas


def strength(t):
    m=t["marks"]
    x=t["public"]
    return (len(m),m[0]["z"],m[-1]["hp"]/m[-1]["cap"],m[-1]["z"],x["tail"] or x["fairy"],len(x["potions"]),-t["index"])


def profile(t,raw):
    m=t["marks"]
    if len(m)>1:
        return "entered_weak_last" if m[1]["z"]<.25 else "entered_stronger_last"
    parent=raw.get(t["origin"])
    if parent and abs(m[0]["z"]-parent["marks"][0]["z"])>=.2:
        return "gain" if m[0]["z"]>parent["marks"][0]["z"] else "dip"
    if m[0]["z"]>=.75:
        return "near"
    if m[0]["z"]<.4:
        return "weak"
    return "ordinary"


def sample(data,n):
    # Give each mechanism an independent hash-chosen physical representative first.
    groups=defaultdict(list)
    raw={t["index"]:t for t in data["rows"]}
    for t in raw.values():
        groups[t["mechanism"]].append(t)
    entries=[min(g,key=lambda t:seq("member",t)) for g in groups.values()]
    uniform=sorted(entries,key=lambda t:seq("uniform",t))[:math.ceil(n/4)]
    strata=defaultdict(list)
    picked={t["mechanism"] for t in uniform}
    for t in entries:
        if t["mechanism"] not in picked:
            strata[profile(t,raw)].append(t)
    allot=balanced({g:len(v) for g,v in strata.items()},n-len(uniform),("strata",data["meta"]["seed"]))
    records=[]
    def take(t,part,count,size):
        copies=len(groups[t["mechanism"]])
        records.append(dict(key=t["key"],seed=t["seed"],kind=part,profile=profile(t,raw),
                      quota=count,eligible=size,copies=copies,p_member=1/copies,p_stage=count/size,
                      conditional_joint=count/size/copies))
    for t in uniform:
        take(t,"uniform",len(uniform),len(entries))
    for g,vs in sorted(strata.items()):
        for t in sorted(vs,key=lambda x:seq("stratum",x))[:allot[g]]:
            take(t,g,allot[g],len(vs))
    assert len(records)==n
    return records


def spec(t):
    return dict(key=t["key"],ref=t["file"],id=IDENTITY,state=t["state"],seed=t["seed"],cut=t["cut"],
                index=t["index"],original=t["status"],owner="H",enemy=t["enemy"],
                mechanism=t["mechanism"],public_hash=t["full_features"])


def choose(rows,n,role,rule):
    # Each step is either deterministic (p=1 conditional on the parent sample)
    # or a fresh fixed uniform hash draw in the remaining eligible stratum.
    out=[]
    rest=list(rows)
    for i in range(n):
        group=rule[i%len(rule)]
        options=[]
        if group=="manual":
            options=[t for t in rest if any(p!="FairyInABottle" for s,p in t["public"]["potions"])]
        elif group=="weak":
            options=[t for t in rest if t["marks"][0]["z"]<.50]
        elif group=="late":
            options=[t for t in rest if len(t["marks"])==2]
        elif group=="frontier":
            options=[t for t in rest if t["lineage"] and t["lineage"].get("regress")]
        if not options:
            options=rest
            group="any" if group!="top" else group
        key=(role,i)
        t=max(options,key=strength) if group=="top" else min(options,key=lambda q:seq(key,q))
        out.append(dict(seed=t["seed"],key=t["key"],kind=group,eligible=len(options),
                   p_stage=1 if group=="top" else 1/len(options)))
        rest=[r for r in rest if r["key"]!=t["key"]]
    return out


def main():
    gate(3500000000)
    verify_backend()
    trial=read(JOB/"pilot/pilotA/accept.json.gz")
    assert len(trial)==5 and {t["seed"] for t in trial}==CONTROL
    assert {t["actual"] for t in trial}==set(BOSS)
    for v in trial:
        c=v["entrance"]
        assert c["natural_roster"]==c["assay_roster"]
        assert set(c["inventory_diff"])<=set(("floor","hp"))
        assert not c["board_diff"] or (v["seed"]==1921423620 and c["board_diff"]==["hp"] and
                c["real"]["hp"]-c["standard"]["hp"]==20)
    census=owners()
    worlds={t["meta"]["seed"]:t for t in census}
    assert len(worlds)>=24 and not set(worlds)&(CONTROL|{CASE})
    group={s:d["meta"]["mechanisms"] for s,d in worlds.items()}
    by_key={t["key"]:t for q in census for t in q["rows"]}
    parts={p:[] for p in PRESETS}
    quotas={p:balanced(group,PRESETS[p],p) for p in ("broad","real","paired")}
    real_by_seed={}
    for s,data in sorted(worlds.items()):
        sampled=sample(data,quotas["broad"][s])
        parts["broad"].extend(sampled)
        rows=[by_key[x["key"]] for x in sampled]
        assert len(rows)==len({t["mechanism"] for t in rows})
        paired=choose(rows,quotas["paired"][s],"resource",["manual","manual","manual","any"])
        parts["paired"].extend(paired)
        real=choose(rows,quotas["real"][s],"real",["top","top","late","any","top","weak","top","frontier"])
        real_by_seed[s]=[by_key[x["key"]] for x in real]
        parts["real"].extend(real)
    # Fixed historical ranks only. No new keys, refresh or selection estimates here.
    available={s:len(v) for s,v in real_by_seed.items() if any(len(t["marks"])>1 for t in v)}
    if sum(available.values())<PRESETS["refresh"]:
        available={s:len(v) for s,v in real_by_seed.items()}
    qs=balanced(available,PRESETS["refresh"],"refresh")
    for s,n in sorted(qs.items()):
        parts["refresh"].extend(choose(real_by_seed[s],n,"refresh",["top"]))
    assert all(len(v)==len({x["key"] for x in v})==PRESETS[k] for k,v in parts.items())
    selected={v["key"]:spec(by_key[v["key"]]) for v in parts["broad"]}
    routes=dict(standard=dict(n=4,tag="train-std",enemies=BOSS,modes=MODES,
                     sources={"full-no-manual":"broad","low-no-manual":"paired","full-actual":"paired"}),
                development=dict(n=8,tag="rp5-chain-dev",sources="real"),
                held_refresh=dict(n=24,tag="rp5-chain-refresh",sources="refresh"))
    gate2=dict(worlds=8,changed=3,z12_positive=3,z12_mean_gt=0,without_largest_gt=0,
           p12_nondecrease=True,delivery_nondecrease=True,minimum_pairs=4,target_pairs=8,budget_core_s=1680)
    protocol=dict(options=RANK,folds=[["qualify",6,4],["screen",2,16],["confirm",1,48]],
       common="same parent seed, stage and key index, no sharing across stages",
       priority=["p12","z12","p1","z1","carry","-index"],minimum=[1,5],gate2=gate2,
       target="world-paired stable and p12; diagnostic z12, z2, z1, p1 and inherited resources",
       visible="RP3 public() and first boss only, never last identity, score or future RNG",
       split="leave the entire world out in archive ranking, no engineering, no refresh or prior assessments in training",
       slices="independent dev p1>=0.5; within-world pairs abs(dev p1 diff)<=.25 and abs(dev z12 diff)>=.10, read 24 fresh",
       failure="no metric for technical unresolved, retain original allocation, no replacement, halt incomplete arm",
       escalation="P2 only if gate before 07:11:35, estimate first by 04:51:35; 8 or 4 pairs, else none",
       sizes={k:len(v) for k,v in parts.items()},namespaces=routes,controls=sorted(CONTROL),historic_only=CASE,
       order_of_reduction=["P2","extra replicates","extra model and shadow variants","P1 by world","P0 by world"])
    plan=dict(at=now().isoformat(),basis=pin(POOL/"index.json"),code=sha(HERE/"rp_design5.py"),
              identity=IDENTITY,assay=pin(JOB/"stage5a/backend.json"),chain=pin(JOB/"stage2/backend.json"),
              pilot=pin(JOB/"pilot/pilotA/accept.json.gz"),protocol=protocol,entries=selected,parts=parts,
              worlds=sorted(worlds))
    print(len(worlds),sum(group.values()),{k:dict(Counter(by_key[v["key"]]["enemy"] for v in a)) for k,a in parts.items()})
    print({k:sum(len(by_key[v["key"]]["marks"])==2 for v in a) for k,a in parts.items()})
    print(put5(DESIGN/"training.json.gz",plan),flush=True)


if __name__=="__main__":
    main()
