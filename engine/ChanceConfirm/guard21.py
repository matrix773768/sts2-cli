"""Replay no-benefit loops, valuable delays and native passive resource spending."""
from collections import Counter
from argparse import ArgumentParser
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from time import perf_counter,time
import traceback

from paths21 import OUT,RAW,REPO,SPANS,check_domains,cutoff,open_pin,pin,read,save,sha
from chance_analyze import clustered
from chance_design import rank
from chance_runtime import Proof,p
from metrics21 import longest
from native21 import Session

HIST=REPO/"experiments/m1-rep-17-capacity-review"
LOOP=REPO/"experiments/m1-rep-14-loop-2-large/failure-witness.json"
WORKER=None
CASES=(
    ("heal-5","terminal-resource-route-heal","A"),
    ("heal-18","terminal-resource-route-same-potions","B-Hard"),
    ("fairy-JB","terminal-resource-route-refined","A"),
    ("fairy-B40","terminal-resource-route-refined","B-Hard"),
    ("tail-JB","terminal-resource-route","A"),
    ("tail-B40","terminal-resource-route","B-Hard"),
)


def tape(fight):
    return [r[1] for r in fight["actions"]]


def resources(verify):
    old=verify["before_resources"]
    new=verify["after"]
    prev=dict(old[2])
    end=dict(new[2])
    fairy=(Counter(old[3])-Counter(new[3]))["FairyInABottle"]
    tail=[prev.get("LizardTail"),end.get("LizardTail")]
    return dict(hp=verify["hp"],win=verify["win"],before=old,after=new,potions=verify["potions"],
                fairy_consumed=fairy,lizard_counter=tail,steps=len(verify["actions"]))


def replay(audit,compile_audit,job,actions):
    req=dict(job,open=True,search=False,audit_root=False,paired_audit=actions)
    native,=audit.check([req])
    check,=compile_audit.check([req])
    assert native["status"]=="verified" and check["status"]=="verified"
    assert all(native[k]==check[k] for k in ("hp","win","entry","potions","actions")),"audit projection changed physics"
    # The projected state of Lizard Tail is the only new field in the existing inventory receipt.
    aa=check["after"]
    unmasked=[aa[0],aa[1],[[k,None if k=="LizardTail" else v] for k,v in aa[2]],aa[3]]
    assert native["after"]==unmasked
    return check


def at_fight(w,f,step):
    return p.full(w["world"],task="C",prefix=w["tape"][:step],floor=f["floor"],
                  act=1,enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)


def guard_trace(result):
    acted=[]
    executed=result["actions"]
    for decision in result["recorded_queries"]:
        mark=decision.get("ending_recovery")
        if not mark:
            continue
        s=decision["step"]
        path=decision["options"][mark["executed"]]["actions"]
        assert [a[1] for a in executed[s:s+len(path)]]==path
        assert decision["options"][mark["executed"]]["end"]["terminal"] and mark["win_hp"]>0
        board=result["public_steps"][s]["board"]
        acted.append(dict(step=s,mark=mark,actions=path,public_hp=board["hp"],
                          public_maxhp=board["max_hp"],public_potions=board.get("potion_slots"),
                          public_relics=board["relics"],round=board["round"],
                          score_premium=decision["scores"][mark["planned"]]-mark["win_hp"]))
    return acted


def pair(runtime,audit,entry,arms):
    x,y=[runtime.battle(entry,a,trace=True) for a in arms]
    assert x["verified"] and y["verified"],(x.get("failure"),y.get("failure"))
    checks=[]
    for item in (x,y):
        r=replay(runtime.proof,audit,entry,tape(item["fight"]))
        checks.append(resources(r))
    return dict(arms=list(arms),base=x,guarded=y,resources=checks,
                before_long=longest(x),after_long=longest(y),recovery=guard_trace(y),
                hp_delta=y["hp"]-x["hp"],same_actions=x["actions"]==y["actions"])


def stress(runtime,audit,folder):
    cases=[]
    old=read(LOOP)["cases"][0]
    trace=read(open_pin(old["record"]))
    assert trace["entry"]["job"]["seed"]==4254803293
    case=pair(runtime,audit,trace["entry"]["job"],("D40","GD40"))
    case2=pair(runtime,audit,trace["entry"]["job"],("D2","GD2"))
    pre=read(HIST/"terminal-resource-loop.json")["B40@98304-O96"]
    assert case["before_long"]==41 and pre["same_postfight_resource"]
    rows=case["base"]["recorded_queries"]
    event=next(x for q in case["base"]["terminal"] for x in q["events"])
    q=next(m for m in rows if m["step"]==event["step"])
    early=max((o for o in q["options"] if o["end"].get("terminal") and o["end"]["hp"]>0),
              key=lambda o:o["end"]["hp"])
    root=dict(trace["entry"]["job"],prefix=trace["entry"]["job"]["prefix"]+
              tape(case["base"]["fight"])[:event["step"]])
    now=resources(replay(runtime.proof,audit,root,early["actions"]))
    assert now["hp"]==pre["terminal_now"]["hp"]
    file=folder/"loop-4254803293.json.gz"
    save(file,dict(source=old["record"],historic_evidence=pre["raw"],immediate=now,baseline_guard=case,
                   B_class_guard=case2))
    cases.append(dict(name="loop-4254803293",file=pin(file),before=case["before_long"],after=case["after_long"],
        immediate=now["hp"],baseline=case["base"]["hp"],guarded=case["guarded"]["hp"],
        steps=[case["base"]["steps"],case["guarded"]["steps"]],
        k2=[case2["before_long"],case2["after_long"],case2["base"]["hp"],case2["guarded"]["hp"]]))
    w,base=runtime.world(3986242719,"J0")
    assert base["verified"]
    target=max(base["terminal"],key=lambda r:r["longest"])
    assert target["longest"]==89
    f=next(f for f in w["settled"] if f["entry_step"]==target["entry"])
    job=at_fight(w,f,f["entry_step"])
    case=pair(runtime,audit,job,("A","GJ"))
    assert [x[1:] for x in case["base"]["actions"]]==[x[1:] for x in f["actions"]]
    file=folder/"loop-3986242719.json.gz"
    save(file,dict(source=sha(HIST/"route-terminal-witnesses.json"),case=case))
    cases.append(dict(name="loop-3986242719",file=pin(file),before=case["before_long"],after=case["after_long"],
                      baseline=case["base"]["hp"],guarded=case["guarded"]["hp"],
                      steps=[case["base"]["steps"],case["guarded"]["steps"]]))
    return cases


def historic(runtime,audit,folder,label,manifest,identity):
    saved=read(HIST/(manifest+".json"))["evidence"][identity]
    raw=read(open_pin(saved["raw"]))
    base="J0" if identity=="A" else "B0"
    w,r=runtime.world(saved["seed"],base)
    assert r["verified"]
    f=next(f for f in w["settled"] if f["floor"]==raw["actual_fight"]["floor"]
           and f["enc"]==raw["actual_fight"]["enc"])
    assert f["entry_step"]==raw["actual_fight"]["entry_step"] and f["actions"]==raw["actual_fight"]["actions"]
    entry=at_fight(w,f,f["entry_step"])
    root=at_fight(w,f,saved["decline"]["step"])
    proof=[]
    for name in ("terminal_proof","delayed_proof"):
        e,=raw[name]["settled"]
        r=replay(runtime.proof,audit,root,tape(e))
        assert r["actions"]==[q[2] for q in e["actions"]] and r["hp"]==e["hp"]
        proof.append(r)
    a,b=map(resources,proof)
    result=pair(runtime,audit,entry,("A","GJ") if base=="J0" else ("B0","GB0"))
    assert [x[1:] for x in result["base"]["actions"]]==[x[1:] for x in f["actions"]]
    file=folder/(label+".json.gz")
    save(file,dict(historic=saved["raw"],before=proof[0],after=proof[1],execution=result))
    return dict(name=label,file=pin(file),immediate=a,delayed=b,guarded=result["resources"][1],
        before_long=result["before_long"],after_long=result["after_long"],triggers=len(result["recovery"]),
        same_route=result["same_actions"],HP_delta=result["hp_delta"])


def run(attempt):
    started=perf_counter()
    folder=RAW/("terminal" if attempt==1 else f"terminal-r{attempt}")
    runtime=Session()
    proof=Proof(open_pin(read(OUT/"resource-build.json")["binary"]),False)
    cases,errors=[],[]
    try:
        try:
            cases.extend(stress(runtime,proof,folder))
        except Exception:
            errors.append(dict(section="stress",error=traceback.format_exc()))
            print(errors[-1]["error"],flush=True)
            runtime.reset()
        for args in CASES:
            try:
                result=historic(runtime,proof,folder,*args)
                cases.append(result)
                print(args[0],result["immediate"]["hp"],result["delayed"]["hp"],result["same_route"],flush=True)
            except Exception:
                errors.append(dict(section=args[0],error=traceback.format_exc()))
                print(errors[-1]["error"],flush=True)
                runtime.reset()
    finally:
        proof.close()
        runtime.close()
    file=OUT/("terminal-witnesses.json" if attempt==1 else f"terminal-witnesses-r{attempt}.json")
    save(file,dict(policy="isolated deterministic ending after a finite refusal budget",
        limit=32,theoretical_dominance=False,replayed=cases,errors=errors,wall_s=perf_counter()-started))


def g3():
    old=read(LOOP)["cases"][0]
    d=read(open_pin(old["record"]))
    original=d["result"]
    job=d["entry"]["job"]
    budget=d["policy"]["roll"]
    runtime=Session()
    try:
        weight=d["policy"]["weight"]
        state=p.torch.load(open_pin(weight),map_location="cpu",weights_only=False)
        runtime.lanes["B40"].sc.model.load_state_dict(state["model"],strict=True)
        baseline,record=runtime.run(job,"D40",trace=True,budget=budget)
        exact=(baseline["hash"],baseline["status"],baseline["steps"])==(
            original["hash"],original["status"],original["steps"])
        archive_fields=("step","actor","chosen","score_only","count","scores")
        def plan(w):
            return [{k:m[k] for k in archive_fields if k in m} for m in w["search_log"]]
        quote_parity=plan(baseline)==plan(original)
        stopped=runtime.battle(job,"GD40",trace=True,budget=budget)
        guards=guard_trace(stopped) if stopped["verified"] else []
        raw=RAW/"terminal-r2"/"loop-g3-original-cap.json.gz"
        save(raw,dict(source=old["record"],weight=weight,budget=budget,exact=exact,
             quote_parity=quote_parity,baseline=baseline,summary=record,guarded=stopped,guard=guards))
        summary=dict(file=pin(raw),source=old["record"],weight=weight,budget=budget,original_identity=d["policy"],
                     exact_cap_reproduction=exact,quote_parity=quote_parity,baseline=baseline["status"],
                     baseline_steps=baseline["steps"],guarded=stopped["status"],guarded_steps=stopped["steps"],
                     guarded_hp=stopped.get("hp"),guarded_verified=stopped["verified"],guards=guards)
        save(OUT/"g3-native-cap.json",summary)
        print("original G3 cap",exact,quote_parity,"bounded",stopped["status"],stopped["steps"],stopped.get("hp"),flush=True)
    finally:
        runtime.close()


def natural_init():
    global WORKER
    WORKER=Session()
    Finalize(None,WORKER.close,exitpriority=20)


def natural_world(seed):
    version={}
    order=("B2","GB2") if rank("chance21-guard-act-order",seed)[0]%2 else ("GB2","B2")
    for name in order:
        try:
            w,r=WORKER.world(seed,name)
            version[name]=r
        except Exception:
            version[name]=dict(status="EngineeringFailure",verified=False,failure=traceback.format_exc())
            WORKER.reset()
    x,y=version["B2"],version["GB2"]
    both=x["verified"] and y["verified"]
    first=None
    if both:
        for i,(a,b) in enumerate(zip(x["world"]["tape"],y["world"]["tape"])):
            if a!=b:
                first=dict(step=i,base=a,guarded=b)
                break
        if first is None:
            assert x["world"]["tape"]==y["world"]["tape"]
        else:
            assert any(t["step"]==first["step"] and t["guard"] for f in y["terminal"] for t in f["events"])
    file=RAW/"safety-act"/f"{seed}.json.gz"
    save(file,dict(seed=seed,arms=version,first=first))
    return pin(file),dict(seed=seed,verified=both,different=first is not None,
         clear=[x["verified"] and x["status"]=="Boss1Clear",y["verified"] and y["status"]=="Boss1Clear"],
         outcomes=[x["status"],y["status"]],
         triggered=sum(f["forced"] for f in y.get("terminal",[])),
         long=[longest(x),longest(y)])


def natural_act(lanes):
    source=check_domains()
    start=perf_counter()
    first,count=SPANS["safety-act"]
    seeds=sorted(range(first,first+count),key=lambda s:rank("chance21-guard-act",s))
    save(OUT/"safety-act-lock.json",dict(source=source,seeds=seeds,pair=["B2","GB2"],threshold=32,
                                        status="separate safety research only"))
    queue=iter(seeds)
    pending={}
    files=[]
    results=[]

    def send(pool):
        if time()+85<cutoff("assignment"):
            seed=next(queue,None)
            if seed is not None:
                pending[pool.submit(natural_world,seed)]=seed

    with ProcessPoolExecutor(lanes,initializer=natural_init) as pool:
        for _ in range(lanes):
            send(pool)
        while pending:
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                seed=pending.pop(f)
                ref,r=f.result()
                assert seed==r["seed"]
                files.append(ref)
                results.append(r)
                if len(results)%32==0:
                    print("safety-act",len(results),len(seeds),sum(x["triggered"] for x in results),flush=True)
                send(pool)
    save(OUT/"safety-act-results.json",dict(files=files,planned=len(seeds),completed=len(results),
        certified=sum(r["verified"] for r in results),changed=sum(r["different"] for r in results),
        triggers=sum(r["triggered"] for r in results),triggered_worlds=sum(bool(r["triggered"]) for r in results),
        longest=[max((r["long"][i] for r in results),default=0) for i in (0,1)],
        outcomes=[Counter(r["outcomes"][i] for r in results) for i in (0,1)],
        clear_difference=clustered([(r["seed"],int(r["clear"][1])-int(r["clear"][0])) for r in results]),
        changed_details=[r for r in results if r["different"]],failures=[r for r in results if not r["verified"]],
        wall_s=perf_counter()-start))


def common_cap(seed):
    """Audit a shared Act cap without changing the frozen ability panel."""
    prior=read(OUT/"act-progress.json")
    wave=next(w for w in prior["waves"] if seed in w["seeds"])
    primary=None
    for ref in wave["execution"]["B2"]:
        primary=next((row for row in read(open_pin(ref))["rows"] if row["seed"]==seed),None)
        if primary is not None:
            break
    assert primary is not None and primary["result"]["status"]=="Truncated"
    runtime=Session()
    records={}
    stats={}
    try:
        for arm in ("B2","GB2"):
            world,result=runtime.world(seed,arm,trace=True)
            assert result["verified"],result.get("failure")
            if arm=="B2":
                assert world["tape"]==primary["world"]["tape"] and world["hash"]==primary["world"]["hash"]
            settled_end=max((f["entry_step"]+len(f["actions"]) for f in world["settled"]),default=0)
            after=[q for q in world["search_log"] if q["step"]>=settled_end]
            certified=[]
            guards=[]
            for q in after:
                if q.get("ending_recovery"):
                    guards.append(q["step"])
                wins=[x["end"]["hp"] for x in q["options"] if x["end"].get("terminal") and x["end"]["hp"]>0]
                if wins and q.get("chosen") is not None:
                    certified.append(dict(step=q["step"],turn=q["turn"],hp=max(wins)))
            stats[arm]=dict(status=world["status"],verified=True,physical=world["steps"],last_settled=settled_end,
                            later_queries=len(after),certified_win_queries=certified,guard_roots=guards,
                            final_rows=world["rows"][-3:])
            records[arm]=result
        same=records["B2"]["world"]["tape"]==records["GB2"]["world"]["tape"]
    finally:
        runtime.close()
    file=RAW/"terminal-common-cap"/f"{seed}.json.gz"
    save(file,dict(seed=seed,arms=records))
    save(OUT/"terminal-common-cap.json",dict(seed=seed,original_tape_match=True,same_tape=same,
         original_source=sha(OUT/"act-results.json"),arms=stats,file=pin(file)))


def common_cap_detail():
    common=read(OUT/"terminal-common-cap.json")
    seed=common["seed"]
    replay=read(open_pin(common["file"]))["arms"]
    assert all(r["verified"] for r in replay.values())
    before,after=(replay[a]["world"]["tape"] for a in ("B2","GB2"))
    first=next(i for i,(x,y) in enumerate(zip(before,after)) if x!=y)
    wave=next(w for w in read(OUT/"act-progress.json")["waves"] if seed in w["seeds"])
    primary={}
    for arm,files in wave["execution"].items():
        for f in files:
            packet=read(open_pin(f))
            if seed not in packet["seeds"]:
                continue
            row=next(r for r in packet["rows"] if r["seed"]==seed)
            assert row["world"]["tape"]==before and row["result"]["status"]=="Truncated"
            primary[arm]=f
            break
    assert set(primary)=={"J0","B0","B2"}
    base=replay["B2"]
    guarded=replay["GB2"]
    guarded_query,=[q for q in guarded["recorded_queries"] if q.get("ending_recovery")]
    assert base["status"]=="Truncated" and guarded["status"]=="Boss1Clear"
    assert before[:guarded_query["step"]]==after[:guarded_query["step"]]
    streak=peak=0
    last=common["arms"]["B2"]["last_settled"]
    for q in base["recorded_queries"]:
        if q["step"]<last:
            continue
        choice=q.get("chosen")
        wins={i for i,x in enumerate(q["options"]) if x["end"].get("terminal") and x["end"]["hp"]>0}
        streak=streak+1 if choice is not None and wins and choice not in wins else 0
        peak=max(peak,streak)
    assert peak>=32
    fight=next(f for f in guarded["world"]["settled"] if f["entry_step"]<=guarded_query["step"]<
               f["entry_step"]+len(f["actions"]))
    final=base["public_steps"][-1]["board"]
    save(OUT/"terminal-common-cap-detail.json",dict(seed=seed,primary=primary,source=common["file"],
        scope="shared primary cap traced under B2 plus isolated guarded replay", first_tape_difference=first,
        unguarded_refusal_streak=peak,unguarded_final_round=final["round"],unguarded_final_hp=final["hp"],
        enemy_hp=[e["hp"] for e in final["enemies"]],guard_step=guarded_query["step"],
        guard=guarded_query["ending_recovery"],encounter=fight["enc"],fight_hp=fight["hp"],
        fight_before=fight["before"],fight_after=fight["after"],guarded_act_hp=guarded["world"]["settled"][-1]["hp"],
        advantage=guarded_query["scores"][guarded_query["ending_recovery"]["planned"]]-fight["hp"]))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--attempt",type=int,default=1)
    cli.add_argument("--g3",action="store_true")
    cli.add_argument("--natural-act",action="store_true")
    cli.add_argument("--common-cap",type=int)
    cli.add_argument("--common-cap-detail",action="store_true")
    cli.add_argument("--lanes",type=int,default=8)
    args=cli.parse_args()
    if args.g3:
        g3()
    elif args.natural_act:
        natural_act(args.lanes)
    elif args.common_cap is not None:
        common_cap(args.common_cap)
    elif args.common_cap_detail:
        common_cap_detail()
    else:
        run(args.attempt)
