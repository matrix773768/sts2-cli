"""World-disjoint multiarms. Per-block receipts precede aggregation."""
from rollouts import *
from host import job_cpu
from statistics import mean
import itertools
sys.path.insert(0,str(HERE.parent/"CombatValue"))
from statistics_value import clustered

def ev_init(checkpoint,margin,order):
    global resources
    resources=threading.local()
    resources.model_path=checkpoint
    # A single frozen model serves two lanes in this process, with thread-local feature caches.
    global cached
    cached=Scorer(checkpoint,margin,order)
def dispatch(tasks):
    def run(task):
        kind,arm,first,n,stage,limit=task
        if kind=="run":run_block(arm,first,n,stage,cached,limit)
        else:battle_block(arm,first,n,stage,cached,limit)
    if len(tasks)==1:run(tasks[0])
    else:
        with ThreadPoolExecutor(len(tasks)) as ts:list(ts.map(run,tasks))

def run_panel(stage,arms,split,n,config,kind):
    first=SPLITS[split][0];assert n<=SPLITS[split][1]
    if kind=="battle":
        p.worlds.baseline(split,n);roots=p.worlds.roots(split,n);assert len({q["seed"] for q,_ in roots})>=n*.9
        units=[(roots[i:i+8],i//8) for i in range(0,len(roots),8)]
    else:units=[(i,min(4,first+n-i)) for i in range(first,first+n,4)]
    destination=RAW/stage;clocks={};epoch=time.time();total_cpu=job_cpu()
    checkpoint=ASSET/config["checkpoint"]["path"] if config.get("checkpoint") else None
    assert checkpoint is None or sha(checkpoint)==config["checkpoint"]["sha256"]
    ctx=multiprocessing.get_context("spawn")
    chunks=[units[i:i+64] for i in range(0,len(units),64)] if split=="formal_run" else [units]
    with ProcessPoolExecutor(min(8,max(2,len(units))),mp_context=ctx,initializer=ev_init,
         initargs=(checkpoint,config.get("reveal_margin",1.1),config.get("order_margin",.4))) as pool:
      for tranche,group in enumerate(chunks):
        for arm in arms:
            t=time.perf_counter();cpu0=job_cpu();pak=[]
            for x,y in group:
                path=destination/arm/(f"{x}.json.gz" if kind=="run" else f"{y:04}.json.gz")
                if not path.exists():pak.append((kind,arm,x,y,stage,config["limits"].get(arm,32)))
            list(pool.map(dispatch,[pak[i:i+2] for i in range(0,len(pak),2)]))
            prev=destination/(arm+"-clock.json")
            old=read(prev) if prev.exists() else dict(cpu=0,wall=0,blocks=0)
            st=dict(cpu=old["cpu"]+job_cpu()-cpu0,wall=old["wall"]+time.perf_counter()-t,blocks=old["blocks"]+len(pak))
            write(prev,st);clocks[arm]=st
            print(stage,tranche+1,len(chunks),arm,n,st,flush=True)
    return summarize(stage,arms,kind,config),dict(start=epoch,wall=time.time()-epoch,cpu=job_cpu()-total_cpu,n=n)

def summarize(stage,arms,kind,config):
    src=RAW/stage;whole=kind=="run";answers={};ar={}
    for arm in arms:
        files=sorted((src/arm).glob("*.json.gz"));assert files
        answers[arm]={};sim_seconds=audit_seconds=0;work=Counter()
        common_keys=("world","entry_step","cost","potions","room")
        fields=("clear","reached","boss_hp","status","loss","elites","resources_at_last_settlement","drinks","discarded") if whole else ("hp","entry","win")
        for path in files:
            data=p.load(path)
            assert data["native_verified"] and data["policy"]["arm"]==arm and data["policy"]["limit"]==config["limits"].get(arm,32)
            sim_seconds+=data["seconds"];audit_seconds+=data["audit_seconds"];work.update(data["clock"])
            for r in data["rows"]:
                key=(r["world"],r.get("entry_step",0));assert key not in answers[arm]
                answers[arm][key]={k:r[k] for k in (*common_keys,*fields) if k in r}
        ar[arm]=dict(clocks=read(src/(arm+"-clock.json")) if (src/(arm+"-clock.json")).exists() else {},
                     execute_worker_s=sim_seconds,audit_worker_s=audit_seconds,workload=dict(work))
    common=set.intersection(*(set(v) for v in answers.values()));assert common
    if not whole:assert all(len(r)==len(common) for r in answers.values())
    keys=sorted(common);groups={"all":keys}
    if not whole:
        for g in ("ordinary","Elite","Boss"):
            sub=[k for k in keys if (answers[arms[0]][k]["room"] if answers[arms[0]][k]["room"] in ("Elite","Boss") else "ordinary")==g]
            if sub:groups[g]=sub
    for arm,rows in answers.items():
        stats={}
        for group,k in groups.items():
            samples=[rows[i] for i in k];c=Counter();c.update(s["status"] for s in samples) if whole else None
            rates=dict(worlds=len({u[0] for u in k}),n=len(samples),potions=mean(s["potions"] for s in samples))
            if whole:
                reached=[s for s in samples if s["reached"]]
                rates.update(clear=mean(s["clear"] for s in samples),reached=mean(s["reached"] for s in samples),boss_clear=mean(s["clear"] for s in reached) if reached else 0,boss_hp=mean(s["boss_hp"] for s in reached) if reached else 0,loss=mean(s["loss"] for s in samples),elites=mean(s["elites"] for s in samples),statuses=dict(c))
                permanent=[s["resources_at_last_settlement"] for s in samples if s.get("resources_at_last_settlement")]
                rates["last_settlement_resources"]={k:mean(s[k] for s in permanent) for k in permanent[0]} if permanent else {}
                rates["combat_drinks"]=mean(s["drinks"][0] for s in samples)
                rates["outside_drinks"]=mean(s["drinks"][1] for s in samples)
                rates["discarded_potions"]=mean(sum(s["discarded"]) for s in samples)
            else:rates.update(win=mean(s["win"] for s in samples),hp=mean(s["hp"] for s in samples),loss=mean(s["entry"]-s["hp"] for s in samples),death=sum(not s["win"] for s in samples))
            stats[group]=rates
        ar[arm].update(metrics=stats,cost=dict(sum((Counter(rows[k]["cost"]) for k in keys),Counter())))
    pairs={}
    main="clear" if whole else "win"
    for a,b in itertools.combinations(arms,2):
        pairs[b+"-"+a]={}
        for name,g in groups.items():
            left=[answers[b][key] for key in g];right=[answers[a][key] for key in g]
            metrics=("clear","reached","loss","potions") if whole else ("hp","win","potions")
            s={k:clustered([r[0] for r in g],[x[k]-y[k] for x,y in zip(left,right)]) for k in metrics}
            resolved=lambda x:not whole or x["status"] in ("Boss1Clear","Death")
            s.update(rescues=sum(x[main]>y[main] and resolved(x) and resolved(y) for x,y in zip(left,right)),extra_deaths=sum(x[main]<y[main] and resolved(x) and resolved(y) for x,y in zip(left,right)))
            if whole:s["unresolved_clear_bounds"]=[mean(x["clear"]-y["clear"]-int(not resolved(y)) for x,y in zip(left,right)),mean(x["clear"]-y["clear"]+int(not resolved(x)) for x,y in zip(left,right))]
            pairs[b+"-"+a][name]=s
    data=dict(stage=stage,arms=ar,pairs=pairs,matched=len(keys),worlds=len({k[0] for k in keys}),min_seed=keys[0][0],max_seed=keys[-1][0],policy=config,
        all_replayed=True,world_disjoint_contract=SPLITS)
    write(OUT/(stage+".json"),data);return data
