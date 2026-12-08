"""Three matched first-act runs with alternating deployment batches and separate proofs."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from multiprocessing.util import Finalize
from time import perf_counter,time
import traceback

from paths21 import OUT,RAW,REPO,SPANS,check_domains,cutoff,open_pin,pin,read,save,sha
from chance_analyze import clustered
from chance_design import rank
from chance_runtime import p
from guard import cpu
from metrics21 import inventory,longest,mean
from native21 import ACT_TERMINAL,HARD,Session
from pipeline import Native

ARMS=("J0","B0","B2")
ORDERS=tuple(permutations(ARMS))
WORKER=None
CHUNK=12
WAVE=168


def init(warm):
    global WORKER
    WORKER=Session()
    Finalize(None,WORKER.close,exitpriority=25)
    if warm:
        for arm in ARMS:
            seed=SPANS["pilot"][0]
            world,result=WORKER.world(seed,arm,deferred=True)
            assert world["tape"] and not result["invalid"],arm


def old_route(seed,arm):
    policy=read(REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")
    exe=open_pin(policy["collector"])
    native=Native(exe,True)
    try:
        def score(q):
            model="B40" if arm=="B0" and q.get("act1_room") in HARD else "JB"
            return WORKER.lanes[model].score(q)
        lane=WORKER.lanes["JB"]
        w,_,_=native.run(p.full(seed,infer=True,extended=True,room_dispatch=True,open=True,
                                 search=True,transition_limit=96),score,lane.outer,lane.clock)
        return w
    finally:
        native.close()


def pilot_case(arg):
    seed,parity=arg
    t=perf_counter()
    arms={}
    for arm in ARMS:
        w,r=WORKER.world(seed,arm,trace=True)
        assert r["verified"] and not r["invalid"] and r["status"] in ACT_TERMINAL,(arm,r.get("failure"),r["status"])
        assert r["c_overrides"]==0 and not r["c_receipts"]
        if arm in ("J0","B0") and parity:
            old=old_route(seed,arm)
            assert all(w[k]==old[k] for k in ("world","status","boss","reached","steps","hash","tape",
                       "picks","all_card_picks","end","unsupported","terminal_inventory")),(seed,arm)
            assert [f["actions"] for f in w["settled"]]==[f["actions"] for f in old["settled"]]
            assert [{k:f[k] for k in ("entry","hp","potions","after")} for f in w["settled"]]==[
                    {k:f[k] for k in ("entry","hp","potions","after")} for f in old["settled"]]
        if arm=="B2":
            assert all(next(f for f in w["settled"] if f["entry_step"]==b["entry"])["room"] in HARD for b in r["b_receipts"])
        arms[arm]=r
    f=RAW/"act-pilot"/f"{seed}.json.gz"
    save(f,dict(seed=seed,matched_previous=parity,arms=arms))
    return dict(seed=seed,file=pin(f),statuses={a:r["status"] for a,r in arms.items()},
                seconds=perf_counter()-t,quotes=sum(r["b_label_verified"] for r in arms.values()))


def pilot(lanes):
    start=perf_counter()
    first,count=SPANS["pilot"]
    assert count==16
    with ProcessPoolExecutor(lanes,initializer=init,initargs=(False,)) as pool:
        files=list(pool.map(pilot_case,((s,i<4) for i,s in enumerate(range(first,first+count)))))
    out=dict(passed=True,checked=len(files)*len(ARMS),matched_old=8,states=files,wall_s=perf_counter()-start)
    save(OUT/"act-pilot.json",out)
    print("act pilot",out["checked"],"replays,",out["matched_old"],"prior-route parity checks",flush=True)


def engine(task):
    wave,arm,seeds=task
    path=RAW/"act"/f"{wave:03}"/arm/(str(seeds[0])+".json.gz")
    if path.exists():
        return pin(path)
    rows=[]
    begin=perf_counter()
    for seed in seeds:
        try:
            world,result=WORKER.world(seed,arm,deferred=True)
            assert not result["c_receipts"] and result["c_overrides"]==0 and not result["invalid"],result["status"]
            # Retain independent-proof inputs and the concrete override bindings.
            world["search_log"]=[q for q in world["search_log"] if "chance_override" in q]
            keep=("world","status","hash","cards","settled","tape","picks","unsupported","search_log")
            record=dict(seed=seed,result=result,world={k:world[k] for k in keep})
        except Exception:
            record=dict(seed=seed,result=dict(arm=arm,status="EngineeringFailure",verified=False,
                                             failure=traceback.format_exc()))
            WORKER.reset()
        rows.append(record)
    save(path,dict(wave=wave,arm=arm,seeds=seeds,rows=rows,worker_s=perf_counter()-begin))
    return pin(path)


def collect_summary(seed,r):
    if not r.get("verified"):
        return dict(seed=seed,arm=r["arm"],verified=False,clear=False,reached=False,status=r["status"],
                    error=r.get("failure"))
    compact=r["world"]
    longest_=longest(r)
    last=compact["settled"][-1] if compact["settled"] else None
    boss=next((f for f in compact["settled"] if f["boss"]==1),None)
    inv=[inventory(f) for f in compact["settled"]]
    resources=dict(hp=last["hp"] if last else None,
                   boss_entry_hp=boss["entry"] if boss else None,boss_after_hp=boss["hp"] if boss else None,
                   boss_before=boss["before"] if boss else None,boss_after=boss["after"] if boss else None,
                   run=r["terminal_inventory"])
    return dict(seed=seed,arm=r["arm"],verified=True,clear=r["status"]=="Boss1Clear",reached=bool(r["reached"] or boss),
        status=r["status"],death_room=last["room"] if last and not last["win"] else None,
        damage=r["proof"]["loss"],gross_loss=r["proof"]["gross_loss"],active_battle=sum(f["potions"] for f in compact["settled"]),
        active_potions=sum(r["proof"]["drinks"]),passive_fairy=sum(q["fairy_passive"] for q in inv),
        lizard_changes=sum(q["lizard_tail_state_changed"] for q in inv),
        seconds=r["wall_s"],queries=r["queries"],c_queries=r["c_queries"],actor_fallback=r["actor_fallback"],
        b_overrides=r["b_overrides"],b_quotes=r["b_label_verified"],b_samples=r["b_conditional_samples"],
        physical=r["steps"],search=r["search_steps"],longest=longest_,delays=sum(q["delays"] for q in r["terminal"]),
        invalid=r["invalid"],outside_fallbacks=r["outside_fallbacks"],boss_resources=resources)


def prove(ref):
    packet=read(open_pin(ref))
    out=RAW/"act-proof"/f'{packet["wave"]:03}'/packet["arm"]/(str(packet["seeds"][0])+".json.gz")
    if out.exists():
        saved=read(out)
        assert saved["source"]==ref
        return pin(out),saved["summary"]
    t=perf_counter()
    proof_data=[]
    stats=[]
    for row in packet["rows"]:
        r=row["result"]
        seed=row["seed"]
        if "world" in row:
            WORKER.verify_world(row["world"],p.full(seed,infer=True,extended=True),r)
        stats.append(collect_summary(seed,r))
        proof_data.append(dict(seed=seed,receipt=r.get("proof"),failure=r.get("failure"),
                               condition=r.get("b_receipts",[])))
    save(out,dict(source=ref,summary=stats,proofs=proof_data,seconds=perf_counter()-t))
    return pin(out),stats


def compare(rows,arms,waves):
    values={}
    for name in ARMS:
        a=[r.get(name,{}) for r in rows.values()]
        good=[r for r in a if r.get("verified")]
        values[name]=dict(assigned=len(a),attempted=sum(bool(x) for x in a),verified=len(good),
            status=Counter(x.get("status","Incomplete") for x in a),
            clear=sum(x.get("clear",False) for x in a),reached=sum(x.get("reached",False) for x in a),
            deaths=Counter(x["death_room"] for x in good if x["death_room"]),
            mean_boss_entry=mean(x["boss_resources"]["boss_entry_hp"] for x in good if x["boss_resources"]["boss_entry_hp"] is not None),
            mean_boss_final=mean(x["boss_resources"]["boss_after_hp"] for x in good if x["clear"]),
            long32=sum(x["longest"]>=32 for x in good),longest=max((x["longest"] for x in good),default=0),
            **{k:sum(r.get(k,0) for r in good) for k in ("damage","gross_loss","active_battle","active_potions",
             "passive_fairy","lizard_changes","seconds","queries","b_overrides","b_quotes","b_samples","outside_fallbacks",
             "physical","search","c_queries","actor_fallback","invalid")})
    checks={}
    finished=[w for w in waves if w["complete"]]
    for a,b in (("B0","J0"),("B2","B0"),("B2","J0")):
        outcome=lambda flag:clustered([(s,int(r.get(a,{}).get(flag,False))-int(r.get(b,{}).get(flag,False)))
                                      for s,r in rows.items()])
        both=[(s,r[a],r[b]) for s,r in rows.items() if r.get(a,{}).get("verified") and r.get(b,{}).get("verified")]
        delta=outcome("clear")
        cost=sum(w["deployment"][a] for w in finished)/max(.000001,sum(w["deployment"][b] for w in finished))-1
        abnormal=lambda x:values[x]["status"].get("PolicyNavigationLoop",0)+values[x]["status"].get("Truncated",0)
        new_delays=sum(x["longest"]>=32 and y["longest"]<32 for _,x,y in both)
        c=dict(effect_lower_positive=delta["ci"][0] is not None and delta["ci"][0]>0,
               all_verified=all(values[x]["verified"]==len(rows) and not values[x]["invalid"] for x in (a,b)),
               no_systematic_termination=abnormal(a)-abnormal(b)<2 and not new_delays,
               wall_increase_ok=cost<=.1 and bool(finished))
        checks[a+"-"+b]=dict(clear=delta,reached=outcome("reached"),rescues=sum(x["clear"] and not y["clear"] for _,x,y in both),
                added=sum(y["clear"] and not x["clear"] for _,x,y in both),
                death_rescues=sum(x["status"]!="Death" and y["status"]=="Death" for _,x,y in both),
                death_added=sum(y["status"]!="Death" and x["status"]=="Death" for _,x,y in both),
                paired_loss=clustered([(s,x["damage"]-y["damage"]) for s,x,y in both]),
                new_32_worlds=new_delays,net_navigation_or_cap=abnormal(a)-abnormal(b),deployment_wall_change=cost,
                promotion_checks=c,promotion_supported=all(c.values()))
    return dict(assigned=len(rows),common_complete=sum(all(r.get(a,{}).get("verified") and
                     r[a]["status"] in ACT_TERMINAL for a in ARMS) for r in rows.values()),
                arms=values,comparisons=checks)


def run(lanes):
    approval=read(OUT/"act-pilot.json")
    assert approval["passed"] and approval["checked"]==48
    phase=perf_counter()
    before=cpu()
    first,count=SPANS["act"]
    seeds=sorted(range(first,first+count),key=lambda s:rank("chance21-act-world",s))
    groups=[seeds[i:i+WAVE] for i in range(0,count,WAVE)]
    plan=dict(source=check_domains(),arms=ARMS,seeds=seeds,orders=[ORDERS[i%6] for i in range(len(groups))],
              pilot=sha(OUT/"act-pilot.json"),target=count,minimum=2048,batch=WAVE,
              hard_k=2,margin_exclusive=1,control="J-B frozen",ending_guard=False)
    save(OUT/"act-lock.json",plan)
    waves=[]
    stats={}
    work=OUT/"act-progress.json"
    with ProcessPoolExecutor(lanes,initializer=init,initargs=(True,)) as pool:
        list(pool.map(int,range(lanes*2)))
        for i,group in enumerate(groups):
            if time()+max(100,1.25*max([x["wall"] for x in waves[-3:]],default=60))>=cutoff("assignment"):
                break
            t=perf_counter()
            slices=[group[j:j+CHUNK] for j in range(0,len(group),CHUNK)]
            wave=dict(i=i,seeds=group,arms=plan["orders"][i],execution={},proof={},deployment={},complete=False)
            for s in group:
                stats[s]={}
            waves.append(wave)
            save(work,dict(waves=waves,assigned=len(stats)))
            for a in wave["arms"]:
                clock=perf_counter()
                wave["execution"][a]=list(pool.map(engine,((i,a,sl) for sl in slices)))
                wave["deployment"][a]=perf_counter()-clock
                print("act",i,len(groups),a,len(group),round(wave["deployment"][a],2),flush=True)
            clock=perf_counter()
            for a in wave["arms"]:
                proofs=list(pool.map(prove,wave["execution"][a]))
                wave["proof"][a]=[ref for ref,_ in proofs]
                for ref,rows in proofs:
                    for rt in rows:
                        stats[rt["seed"]][a]=rt
            wave["proof_s"]=perf_counter()-clock
            wave["wall"]=perf_counter()-t
            wave["complete"]=True
            save(work,dict(waves=waves,assigned=len(stats)))
            print("act end",i,len(stats),round(wave["wall"],2),flush=True)
    outcome=compare(stats,ARMS,waves)
    save(OUT/"act-results.json",dict(**outcome,planned=count,allocation=sha(work),wall_s=perf_counter()-phase,
                                    cpu_s=cpu()-before,lanes=lanes))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("pilot","run"))
    cli.add_argument("--lanes",type=int,default=12)
    args=cli.parse_args()
    (pilot if args.stage=="pilot" else run)(args.lanes)
