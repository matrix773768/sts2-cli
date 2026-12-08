"""Run frozen one-shot and repeated C interventions on separate natural panels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from statistics import median
from time import perf_counter,sleep,time
import traceback

from paths21 import DOSE,MARGIN,OUT,PREVIOUS,RAW,SEVERE_STREAK,cutoff,pin,read,save,sha
from chance_design import rank,room
from guard import cpu
from metrics21 import first_divergence,longest,pair,panel
from native21 import Session
from sources2 import phase

SESSION=None


def init():
    global SESSION
    SESSION=Session()
    Finalize(None,SESSION.close,exitpriority=20)


def case(item):
    entry,stage,arms=item
    tick=perf_counter()
    values={}
    suffix=entry["key"].replace(":","-")
    file=RAW/"battles"/stage/(suffix+".json.gz")
    if file.exists():
        return pin(file),read(file)
    order=list(arms)
    shift=rank("chance21-order",stage,entry["key"])[0]%len(arms)
    for a in order[shift:]+order[:shift]:
        try:
            values[a]=SESSION.battle(entry["job"],a)
        except Exception:
            values[a]=dict(arm=a,verified=False,status="EngineeringFailure",failure=traceback.format_exc())
            SESSION.reset()
    result=dict(entry=entry,arms=values,elapsed=perf_counter()-tick)
    if stage.startswith("online") and values["A"]["verified"]:
        assert [q[1] for q in values["A"]["actions"]]==entry["baseline_actions"]
    if (stage=="single" or stage.startswith("pilot")) and values["B"]["verified"] and values["once"]["verified"]:
        base,test=values["B"],values["once"]
        receipt,=test["c_receipts"]
        assert receipt["step"]==0 and base["actions"][0][1]==receipt["actor"]
        if stage=="single":
            assert receipt["actor"]==entry["census"]["actor"]
            assert [q[1] for q in base["actions"]]==entry["tape"],"restored B continuation mismatch"
        first=first_divergence(base,test)
        assert (first is not None)==receipt["applied"]
        if first:
            assert first["step"]==0
        result["first_divergence"]=first
    if stage.startswith("online") and values["B"]["verified"] and values["C"]["verified"]:
        first=first_divergence(values["B"],values["C"])
        if first:
            assert any(q["step"]==first["step"] and q["applied"] for q in values["C"]["c_receipts"])
        result["first_divergence"]=first
    save(file,result)
    return pin(file),result


def severe(r,ch,base):
    x=r["arms"][ch]
    y=r["arms"][base]
    if not x["verified"]:
        return dict(policy=ch,status=x["status"],failure=x.get("failure"))
    if longest(x)>=SEVERE_STREAK and longest(y)<SEVERE_STREAK:
        return dict(policy=ch,status="new-known-win-refusal-streak",streak=longest(x))
    return None


def freeze(stage):
    gate=read(PREVIOUS/"online-gate.json")
    assert gate["chosen"]=="P-A/K2/m1" and not gate["passed"]
    assert gate["config"]==dict(policy="P-A",k=DOSE,margin=MARGIN)
    if stage.startswith("pilot"):
        pool=read(PREVIOUS/"dev-menus.json")["frozen"]
        old=read(PREVIOUS/"dev-analysis.json")["configurations"]["P-A/K2/m1"]["trials"]
        anchors={r["id"] for r in old if r["picked"]!="F"}
        eligible=[d for d in pool if len(d["ranked"])>1]
        rows=sorted(eligible,key=lambda d:(d["id"] not in anchors,rank("chance21-engineering",d["id"])))[:16]
        rows=[dict(d["root"],key=d["root"]["id"]) for d in rows]
        source=PREVIOUS/"dev-menus.json"
        arms=("B","once","C")
    else:
        source=OUT/f"{stage}-sources.json.gz"
        rows=read(source)["entries"]
        if stage=="single":
            rows=[dict(r,key=r["id"]) for r in rows]
        arms=("B","once") if stage=="single" else ("A","B","C") if stage.startswith("online") else ("B2","GB2")
    assert len({e["key"] for e in rows})==len(rows)
    lock=dict(stage=stage,source=sha(source),predecessor_gate=sha(PREVIOUS/"online-gate.json"),
        retrospective_gate_passed=False, authorization="separate CHANCE-2.1 protocol",
        selection_commit="25b41729f70f63ed26686d2145075f35509eb580",
        planned=len(rows),rooms=Counter(room(x["job"]) for x in rows),arms=arms,
        policy=dict(k=DOSE,continuation="P-A",margin_exclusive=MARGIN,menu_limit=4),
        ordered=[r["key"] for r in rows])
    save(OUT/f"{stage}-lock.json",lock)
    return rows,arms


def run(stage,workers):
    rows,arms=freeze(stage)
    start=perf_counter()
    work_cpu=cpu()
    log=[]
    warnings=[]
    pending={}
    queue=iter(rows)
    dispatched=[]

    def send(pool):
        if warnings or time()+75>=cutoff("assignment"):
            return
        r=next(queue,None)
        if r is not None:
            dispatched.append(r["key"])
            pending[pool.submit(case,(r,stage,arms))]=r

    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for _ in range(workers):
            send(pool)
        while pending:
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                r=pending.pop(f)
                try:
                    ref,out=f.result()
                except Exception:
                    out=dict(entry=r,arms={a:dict(status="EngineeringFailure",verified=False,
                             failure=traceback.format_exc()) for a in arms})
                    failed=RAW/"battles"/stage/(r["key"].replace(":","-")+"-failure.json.gz")
                    save(failed,out)
                    ref=pin(failed)
                assert out["entry"]["key"]==r["key"]
                log.append((ref,out))
                if stage.startswith("online") or stage=="single":
                    bad=severe(out,arms[-1],"B")
                    if bad:
                        warnings.append(dict(key=r["key"],**bad))
                if len(log)%32==0 or stage.startswith("pilot") or warnings and len(warnings)<=len(pending)+1:
                    print(stage,len(log),len(rows),len(warnings),round(perf_counter()-start),flush=True)
                send(pool)
    records=[r for _,r in log]
    if stage.startswith("pilot"):
        accepted=[r for r in records if all(r["arms"][a]["verified"] for a in arms)]
        pilot=dict(passed=len(accepted)==len(rows) and any(r["arms"]["once"]["c_overrides"] for r in accepted)
                   and any(r["arms"]["C"]["c_overrides"] for r in accepted),
                   planned=len(rows),passed_rows=len(accepted),
                   one_changes=sum(r["arms"]["once"]["c_overrides"] for r in accepted),
                   continual_changes=sum(r["arms"]["C"]["c_overrides"] for r in accepted),
                   failures=[r for r in records if r not in accepted])
    else:
        pilot=None
    contrasts=(("C","B"),("B","A"),("C","A")) if stage.startswith("online") else ((arms[-1],arms[0]),)
    stats=panel(records,rows,arms,contrasts)
    description=defaultdict(list)
    if stage=="single":
        for r in records:
            if all(r["arms"][a]["verified"] for a in arms):
                description["mechanism/"+r["entry"]["stratum"]].append(r)
                description["phase/"+phase(r["entry"]["census"])].append(r)
    elif stage.startswith("online"):
        for r in records:
            if all(r["arms"][a]["verified"] for a in arms):
                c=r["arms"]["C"]
                for m in sorted({q["mechanism"] for q in c["c_receipts"]}):
                    description["conditional_exposure/"+m].append(r)
    save(OUT/f"{stage}-battle.json",dict(stage=stage,planned=len(rows),completed=len(records),
        allocated=dispatched,files=[ref for ref,_ in log],severe=warnings,arm_stopped=bool(warnings),
        statistics=stats,pilot=pilot,details={k:pair(a,arms[-1],arms[0] if stage=="single" else "B","all")
                                             for k,a in description.items()},
        elapsed=perf_counter()-start,cpu_s=cpu()-work_cpu))


def extra_budget():
    # Supplementary trials cannot displace the frozen 4,096-world primary run.
    trace=[]
    while time()+660<cutoff("assignment"):
        state=read(OUT/"act-progress.json")
        completed=[r for r in state["waves"] if r["complete"]]
        finished=sum(len(r["seeds"]) for r in completed)
        recent=median(r["wall"]/len(r["seeds"]) for r in completed[-3:])
        estimate=(4096-finished)*recent
        remaining=cutoff("assignment")-time()
        trace.append(dict(time=time(),completed=finished,estimated_act_remaining_s=estimate,
                          remaining_assignment_s=remaining))
        if remaining>estimate+600 or (OUT/"act-results.json").exists():
            save(OUT/"online-extra-budget.json",dict(passed=True,checks=trace))
            return True
        print("extra Hard held for primary Act budget",finished,int(estimate),int(remaining),flush=True)
        sleep(40)
    save(OUT/"online-extra-budget.json",dict(passed=False,checks=trace))
    return False


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("pilot","pilot-r2","single","online","online-extra","safety"))
    cli.add_argument("--workers",type=int,default=8)
    args=cli.parse_args()
    if args.stage in ("single","online","online-extra"):
        assert read(OUT/"pilot-r2-battle.json")["pilot"]["passed"]
    if args.stage!="online-extra" or extra_budget():
        run(args.stage,args.workers)
