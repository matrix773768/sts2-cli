from panels import *
from statistics_value import clustered
from statistics import mean
def blocks(stage,arm):
    return [load(p) for p in sorted((LOG/stage/arm).glob("*.json.gz"))]
def summarize(stage,arms,whole=False,expected=None):
    sets={};summary={};sources={}
    for arm in arms:
        by=blocks(stage,arm);assert by and all(d["native_verified"] for d in by)
        rows=[r for d in by for r in d["rows"]]
        sets[arm]={(r["world"],r.get("entry_step",0)):r for r in rows}
        assert len(sets[arm])==len(rows)
        sources[arm]=dict(completed=len(rows),shards=len(by),seconds=sum(d["seconds"] for d in by),audit_seconds=sum(d["audit_seconds"] for d in by))
        clock=LOG/stage/(arm+"-clock.json")
        if clock.exists():
            measured=read(clock);sources[arm].update(wall_s=measured["wall_s"],cpu_s=measured["cpu_s"])
    common=set.intersection(*(set(rr) for rr in sets.values()))
    if whole:
        start=expected[0] if expected else min(common)[0];n=0
        while (start+n,0) in common:n+=1
        common={(i,0) for i in range(start,start+n)}
    ks=sorted(common);assert ks
    if not whole:assert all(len(s)==len(ks) for s in sets.values())
    groups={"all":ks}
    if not whole:
        for group in ("ordinary","Elite","Boss"):
            keys=[k for k in ks if (sets[arms[0]][k]["room"] if sets[arms[0]][k]["room"] in ("Elite","Boss") else "ordinary")==group]
            if keys:groups[group]=keys
    for arm in arms:
        rs=[sets[arm][k] for k in ks];cost=Counter()
        for r in rs:cost.update(r["cost"])
        armstats={}
        for group,keys in groups.items():
            vals=[sets[arm][k] for k in keys]
            if whole:
                reaches=[r for r in vals if r["reached"]]
                armstats[group]=dict(n=len(vals),clear=sum(r["clear"] for r in vals),clear_rate=mean(r["clear"] for r in vals),reached=len(reaches),boss_rate=len(reaches)/len(vals),
                    conditional=sum(r["clear"] for r in vals)/len(reaches) if reaches else None,boss_hp=mean(r["boss_hp"] for r in reaches) if reaches else None,
                    elites=mean(r["elites"] for r in vals),loss=mean(r["loss"] for r in vals),potions=mean(r["potions"] for r in vals),statuses=Counter(r["status"] for r in vals))
            else:
                armstats[group]=dict(n=len(vals),worlds=len({r["world"] for r in vals}),hp=mean(r["hp"] for r in vals),loss=mean(r["entry"]-r["hp"] for r in vals),
                    wins=sum(r["win"] for r in vals),deaths=sum(not r["win"] for r in vals),death_rate=mean(not r["win"] for r in vals),potions=mean(r["potions"] for r in vals))
        summary[arm]=dict(metrics=armstats,cost=dict(cost),clock=sources[arm])
    pairs={}
    for a,b in itertools.combinations(arms,2):
        pair={}
        for k,keys in groups.items():
            left=[sets[b][w] for w in keys];right=[sets[a][w] for w in keys]
            metrics=["clear","reached","elites","loss","potions"] if whole else ["hp","win","potions"]
            d={m:clustered([w[0] for w in keys],[l[m]-r[m] for l,r in zip(left,right)]) for m in metrics}
            field="clear" if whole else "win"
            d.update(rescues=sum(l[field]>r[field] for l,r in zip(left,right)),extra_deaths=sum(l[field]<r[field] for l,r in zip(left,right)))
            if whole:
                unresolved=lambda r:r["status"] not in ("Boss1Clear","Death")
                d["censor_bounds"]=[mean(l["clear"]-r["clear"]-int(unresolved(r)) for l,r in zip(left,right)),mean(l["clear"]-r["clear"]+int(unresolved(l)) for l,r in zip(left,right))]
            pair[k]=d
        pairs[b+"-"+a]=pair
    result=dict(stage=stage,arms=summary,pairs=pairs,matched=len(ks),source_worlds=len(set(k[0] for k in ks)),all_native=True,bootstrap=3000)
    write(OUT/(stage+"-metrics.json"),result);return result
def choose():
    result=summarize("dev",["A","0.1","0.25","0.5","H"])
    pos=["0.1","0.25","0.5"]
    def key(a):
        row=result["arms"][a]["metrics"]["all"];return (row["hp"],row["wins"],-float(a))
    best=max(pos,key=key);delta=result["pairs"][best+"-A"]["all"]["hp"]
    accepted=result["arms"][best]["cost"].get("changes",0)>0 and delta["ci95"][1]>-1
    write(OUT/"dev-choice.json",dict(chosen=best,alpha=float(best),gate=accepted,comparison=delta,zero_best=result["arms"]["A"]["metrics"]["all"]["hp"]>=key(best)[0]))
    return best,accepted
def seal():
    choice=read(OUT/"dev-choice.json");gate=read(OUT/"native-gate.json");assert gate["new_exe"]==sha(EXE)
    s=read(OUT/"calibration.json");remaining=END-time.time()
    dev=read(OUT/"dev-metrics.json");bworld=48 if remaining>2400 else 32
    case_cost=sum((dev["arms"][a]["clock"]["seconds"]+dev["arms"][a]["clock"]["audit_seconds"])/2 for a in ("A",choice["chosen"],"H"))
    reserve=360+max(65,case_cost*bworld/48*1.15)+80
    sec_per_world=s["wall"]/s["worlds"]
    # Same gate calibration / development timing only. Preserve the 1,024-world target first.
    def per_fight(k):
        t=dev["arms"][k]["clock"];return t["seconds"]/t["completed"]
    factor=per_fight(choice["chosen"])/per_fight("H")
    near_limit=max(48,min(256,16*round(4*factor)))
    near_cost=1.20*16*dev["matched"]/48*per_fight(choice["chosen"])/2
    spare=remaining-reserve-1024*sec_per_world*1.10
    near_enabled=near_limit!=64 and (spare>near_cost+30 or spare<0 and near_cost<75)
    if near_enabled: reserve+=near_cost+30
    affordable=max(0,(remaining-reserve)/max(.01,sec_per_world*1.10))
    targets=[4096,2048,1024]
    n=next((t for t in targets if t<=affordable),max(0,int(affordable)//16*16))
    if not choice["gate"]:n=0
    seal=dict(epoch=time.time(),alpha=choice["alpha"],open_budget=32,high_budget=64,type_cap=4,actions_cap=8,
              new_exe=sha(EXE),original=sha(BASE_EXE),gate=sha(OUT/"native-gate.json"),protocol=sha(OUT/"protocol.json"),
              code={f.name:sha(f) for f in [HERE/"probe.rs",HERE/"runtime.py",HERE/"panels.py",HERE/"build_probe.py"]},
              frozen=read(OUT/"protocol.json")["frozen"],battle_worlds=bworld,run_worlds=n,battle_arms=["A","B","H"],run_arms=["A","B"],
              selection=choice,measured_paired_seconds_per_world=sec_per_world,remaining=remaining,reserved_s=reserve,affordable=affordable,splits=SPLITS)
    seal["near_cost"]=dict(enabled=near_enabled,worlds=16,limit=near_limit,dev_probe_to_H_seconds=factor,projected_seconds=near_cost)
    seal["secondary_contract"]=sha(OUT/"cost-control-contract.json")
    p=OUT/"formal-seal.json"
    if p.exists(): raise FileExistsError(p)
    write(p,seal)
def pipeline():
    best,accepted=choose()
    # Isolated full-world throughput measurement includes native replay, both policies, and all scoring.
    t=time.time();run_worlds("calibration",SPLITS["gate"][0],16,["A",best])
    write(OUT/"calibration.json",dict(worlds=16,wall=time.time()-t,arms=["A",best],verified=True))
    seal()
    conf=read(OUT/"formal-seal.json")
    print("sealed",conf["alpha"],conf["battle_worlds"],conf["run_worlds"],flush=True)
    prepare("battle",conf["battle_worlds"])
    run_battles("formal-battle","battle",conf["battle_worlds"],conf["battle_arms"])
    summarize("formal-battle",conf["battle_arms"])
    finish_confirm(conf)
def finish_confirm(conf):
    assert conf["new_exe"]==sha(EXE) and all(sha(HERE/name)==v for name,v in conf["code"].items())
    if conf["near_cost"]["enabled"] and not (OUT/"near-cost-control.json").exists():
        from matched_control import measure
        measure(conf)
    if conf["run_worlds"]:
        run_worlds("formal-run",SPLITS["run"][0],conf["run_worlds"],conf["run_arms"])
        summarize("formal-run",conf["run_arms"],True,SPLITS["run"])
if __name__=="__main__":
    if sys.argv[1]=="pipeline":pipeline()
    elif sys.argv[1]=="resume":finish_confirm(read(OUT/"formal-seal.json"))
    elif sys.argv[1]=="summarize":
        conf=read(OUT/"formal-seal.json")
        if sys.argv[2]=="run":summarize("formal-run",conf["run_arms"],True,SPLITS["run"])
        else:summarize("formal-battle",conf["battle_arms"])

