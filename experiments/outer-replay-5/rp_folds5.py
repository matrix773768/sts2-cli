"""Equal-dose evaluation after new H-only supplemental archives or the conditional H/M deployment."""
from rp_expand5 import *
from rp_pick5 import top
from rp_select3 import blind,promote,stable
from rp_features3 import metrics
from rp_harvest5 import candidate
from rp_batch5 import run_chains
from rp_tables5 import *
from concurrent.futures import ProcessPoolExecutor

HOME=JOB/"future"
PANEL=HOME/"panel.json.gz"
STUDY=HOME/"complete.json.gz"
ENDPOINT=HOME/"endpoint.json.gz"


def panels():
    launch=assignment()
    log=read(STUDY)
    cfg=read(open_pin(log["study"]))
    witness=read(open_pin(log["cold"]))
    assert cfg["plan"]==read(LOCKED)["plan"] and witness["source"]==log["study"]
    roster={}
    support={}
    origins={}
    ordered=[]
    candidates={}
    budget=[]
    if launch["tag"]=="supplement":
        from rp_net5 import Joint,forward,pack,features,torch,ENEMIES
        from rp_vector4 import Estimator,vector
        test=Joint(read(open_pin(launch["weights"]))["weights"]["joint"])
        previous=Estimator(read(open_pin(launch["previous"])))
    for j,ref in enumerate(cfg["files"]):
        fold=read(open_pin(ref))
        arm=fold["method"]
        seed=fold["seed"]
        assert launch["assign"][j]==dict(seed=seed,arm=arm)
        assert launch["cap"]==fold["cap"]==1680
        gate(200000000)
        rows=[read(open_pin(t)) for t in fold["receipts"]]
        assert all(t["index"]==i and t["seed"]==seed and t["arm"]==arm for i,t in enumerate(rows))
        assert all(t["inside"]==(t["cpu"]<=1680) for t in rows)
        paid=[t for t in rows if t["inside"]]
        live=[t for t in paid if t.get("marks") and t["status"] in ("Death","Victory")]
        for t in live:
            t["key"]=f"f-{arm}-{seed}-{t['index']:05d}"
            spec=candidate(t,arm,f"f-{seed}")
            spec["key"]=t["key"]
            candidates[t["key"]]=spec
        by_id={r["index"]:r["key"] for r in live}
        spec=[by_id[x["index"]] for x in blind(paid,1680)]
        slates=roster.setdefault(str(seed),{})
        slates[arm]=spec
        if launch["tag"]=="supplement":
            assert arm=="H" and not any(t["advice"] for t in paid)
            scores={}
            if live:
                rr,bb=[np.stack(z) for z in zip(*(vector(t) for t in live),strict=True)]
                base=previous.forward(rr,bb,"small")[0]
                data=pack([features(t["public"]) for t in live])
                enemy=torch.tensor([ENEMIES.index(t["marks"][0]["enemy"]) for t in live],dtype=torch.long)
                estimate=forward(test.models,data,enemy)["joint"]
                for i,t in enumerate(live):
                    scores[t["key"]]=dict(resource=float(base[i]),joint=.90*float(estimate[i,0])+.10*float(estimate[i,1]))
            for name in ("resource","joint"):
                slates[name]=top(live,name,scores,len(spec))
            support[str(seed)]=scores
        adv=[t["advice"] for t in paid if t.get("advice")]
        active=[s for s in adv if "prior" in s]
        victories=[t for t in rows if t["status"]=="Victory"]
        confirmed=[read(open_pin(r)) for r in witness["rows"]]
        seen=[t["index"] for t in confirmed if t["seed"]==seed and t["arm"]==arm]
        assert sorted(seen)==[t["index"] for t in victories]
        budget.append(dict(seed=seed,arm=arm,limit=fold["cap"],reason=fold["reason"],paid=len(paid),
              spent=fold["spent"],right_censored=len(rows)-len(paid),attempts=len(rows),entrances=len(live),
              depth=sum(len(t["marks"])>1 for t in live),mechanisms=len({t["mechanism"] for t in live}),
              first=live[0]["marks"][0]["enemy"] if live else None,delivered=int(bool(live)),width=len(spec),
              technical=sum(t["status"] not in ("Victory","Death") for t in paid),cold=len(seen),
              eligible_won=sum(t["inside"] for t in victories),first_won=min((t["cpu"] for t in victories if t["inside"]),default=None),
              won_seeds=int(any(t["inside"] for t in victories)),advisable=len(active),
              active=sum(t["enabled"] for t in active),changed=sum(t["changed"] for t in active),
              revised_sd=sum(t["changed"] and t["channel"]=="sd" for t in active),advice_cpu=fold["stats"]["proposal_cpu"]))
        root=read(open_pin(rows[0]["file"]))
        ordered.append(root["seed"])
        origins.setdefault(str(seed),{})[arm]=[root["status"],rows[0]["trace"]]
    if launch["enabled"]:
        assert all(t["H"]==t["M"] for t in origins.values())
    assert len(roster)==len(launch["pool"]) and all(set(s)==set(launch["channels"]) for s in roster.values())
    print("new slates",len(roster),len(candidates),len(set(k for vs in roster.values() for ks in vs.values() for k in ks)))
    print(put5(PANEL,dict(source=pin(STUDY),roster=roster,candidates=candidates,support=support,cold=origins,
            budget=budget,created=now().isoformat(),gate=launch["decision"])))


def step(phase,n,limit,plan,last,workers,pool):
    gate(680000000)
    path=HOME/phase
    saved=path/"complete.json.gz"
    if saved.exists():
        assert read(saved)["previous"]==pin(last)
        return saved
    cfg=assignment()
    choices=read(last)["next"] if phase!="qualify" else plan["roster"]
    selected=sorted({x for vs in choices.values() for nominations in vs.values() for x in nominations},key=lambda x:sig([phase,x]))
    tag=f'rp5-{cfg["tag"]}-{phase}'
    publication=dict(choices=choices,tag=tag,n=n,panel=pin(PANEL),previous=pin(last))
    preset=path/"plan.json.gz"
    if not preset.exists():
        put5(preset,publication)
    assert read(preset)==publication
    tasks=[(path/"runs",plan["candidates"][key],tag,range(i,i+4)) for i in range(0,n,4) for key in selected]
    print(phase,len(tasks),flush=True)
    by=defaultdict(list)
    if tasks:
        results=collect(run_chains,tasks,workers,"fresh-"+phase,pool,new_search=True)
        for task,refs in zip(tasks,results,strict=True):
            by[task[1]["key"]].extend(refs)
    scores={}
    for key,refs in by.items():
        rs=[read(open_pin(p)) for p in refs]
        assert [r["index"] for r in rs]==list(range(n))
        assert all(r["tag"]==tag and r["origin"]==plan["candidates"][key]["ref"] for r in rs)
        scores[key]=dict(refs=refs,metrics=metrics(rs),cost=dict(chains=n,cpu=sum(t["cpu"] for t in rs),
                 fights=sum(len(t["bouts"]) for t in rs),proof=sum(t["proof"] for t in rs)))
    carry={}
    cost=defaultdict(Counter)
    for seed,channels in choices.items():
        for mode,keys in channels.items():
            assert len(keys)<=limit
            for k in keys:
                cost[mode].update(scores[k]["cost"])
            options={plan["candidates"][k]["index"]:k for k in keys}
            chosen=promote({i:scores[k]["metrics"] for i,k in options.items()},2 if phase=="qualify" else 1)
            carry.setdefault(seed,{})[mode]=[options[i] for i in chosen]
    for v in scores.values():
        cost["physical"].update(v["cost"])
    print(put5(saved,dict(previous=pin(last),plan=pin(preset),results=scores,next=carry,cost=dict(cost))),flush=True)
    return saved


def report():
    setting=assignment()
    plan=read(PANEL)
    summaries=[]
    costs=[]
    receipts=[]
    for p,n,count in PHASES:
        f=HOME/p/"complete.json.gz"
        t=read(f)
        receipts.append(pin(f))
        costs.extend(dict(stage=p,arm=a,**v) for a,v in t["cost"].items())
    for seed,channels in read(HOME/"screen/complete.json.gz")["next"].items():
        for arm,keys in channels.items():
            row=dict(seed=int(seed),arm=arm,width=len(plan["roster"][seed][arm]),arrived=int(bool(keys)),
                     id=None,screen=None,p12=0.,z12=0.,z1=None,p1=0.,stable=0,win_any=0,wins=0,n=0,first=0,z2=None)
            if keys:
                k,=keys
                a,b=[read(HOME/folder/"complete.json.gz")["results"][k]["metrics"] for folder in ("screen","confirm")]
                row.update(id=k,stable=int(stable(a,b)),screen=a["wins"],win_any=int(b["wins"]>0),**b)
            summaries.append(row)
    deltas=[]
    sums=[]
    keys=("arrived","z1","p1","z2","z12","p12","stable","win_any")
    for arm in setting["channels"]:
        for subset in ("all","reached"):
            group=[q for q in summaries if q["arm"]==arm and (subset=="all" or q["arrived"])]
            sums.extend(trend(group,keys,subset=subset,arm=arm))
        if arm=="H":
            continue
        diff=paired(summaries,keys,arm,"H")
        deltas.extend(trend(diff,keys,arm=arm,base="H"))
        table("fresh/"+arm+"-H",diff)
    table("fresh/search",plan["budget"])
    table("fresh/confirm",summaries)
    table("fresh/summary",sums)
    table("fresh/differences",deltas)
    if costs:
        table("fresh/cost",costs)
    print([r for r in sums if r["subset"]=="all" and r["metric"]=="p12"],flush=True)
    print(put5(ENDPOINT,dict(mode=setting["tag"],panel=pin(PANEL),sources=receipts,design=pin(LOCKED),rows=summaries)))


if __name__=="__main__":
    count=int(sys.argv[1])
    gate(1600000000)
    verify_backend()
    if not PANEL.exists():
        panels()
    last=PANEL
    with ProcessPoolExecutor(max_workers=count) as pool:
        for p,n,w in PHASES:
            last=step(p,n,w,read(PANEL),last,count,pool)
    report()
