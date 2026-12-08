"""Optional uniform 32+32 labels. Keep the original 16+16 decision seal immutable."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from time import perf_counter,time
import traceback

from chance_analyze import endpoint_errors, quote_summary, reference_summary, stage_records
from chance_design import ROOMS, interleave, rank, room, sample
from chance_paths import OUT, RAW, cutoff, open_pin, pin, read, save, sha
from chance_run import matches
from chance_runtime import Runtime
from guard import cpu

WORKER=None


def init():
    global WORKER
    WORKER=Runtime()
    Finalize(None,WORKER.close,exitpriority=20)


def one(task):
    root,ref=task
    dst=RAW/"label-extension"/(root["id"].replace(":","-")+".json.gz")
    if dst.is_file():
        result=read(dst)
        return pin(dst),result
    t=perf_counter()
    try:
        before=read(open_pin(ref))
        menu=read(open_pin(before["data"]["menu"]))
        public,native,_=WORKER.fixed_menu(root)
        assert public==menu["public"] and native["options"]==menu["menu"]["options"]
        assert native["scores"]==menu["menu"]["scores"] and native["actor"]==menu["menu"]["actor"]
        outputs={}
        for key,kind in (("select","short-and-select"),("holdout","label-holdout")):
            buffer=[]
            for i in range(16,32):
                seed=sample(root,kind,i)
                for choice in menu["retain"]:
                    item,proof=WORKER.rollout(root,choice,seed,public,"P-H",short=False)
                    item["i"]=i
                    if proof is None:
                        item["verified"]=False
                    buffer.append((item,proof))
            verify_s=WORKER.verify(buffer)
            outputs[key]=dict(rows=[a for a,_ in buffer],proof_s=verify_s)
        short=read(open_pin(before["data"]["short"]))
        matching={r["i"]:r for r in short["rows"] if r["policy"]=="P-H"}
        match=[matches(matching[r["i"]],r) for r in outputs["select"]["rows"] if r["candidate"]=="F"]
        result=dict(id=root["id"],panel=root["panel"],before=ref,folds=outputs,matched_C=match,
                    verified=all(r.get("verified") for x in outputs.values() for r in x["rows"]) and all(match),
                    wall_s=perf_counter()-t)
    except Exception:
        result=dict(id=root["id"],panel=root["panel"],before=ref,verified=False,error=traceback.format_exc(),
                    wall_s=perf_counter()-t)
        WORKER.reset()
    save(dst,result)
    return pin(dst),result


def targets(total):
    panels=[]
    for plan_name,run_name in (("development","development"),("independent","independent-r2")):
        plan=read(OUT/f"{plan_name}-plan.json.gz")
        manifest=read(OUT/f"{run_name}-run.json")
        assert not manifest["failures"] and manifest["planned"]==len(manifest["results"])==len(plan["roots"])
        indexed={r["path"].split("/")[-1].split(".")[0]:r for r in manifest["results"]}
        pairs=[(r,indexed[r["id"].replace(":","-")]) for r in plan["roots"]]
        names=ROOMS
        per_room=[[p for p in pairs if room(p[0]["job"])==label] for label in names]
        ordered=interleave([sorted(group,key=lambda q:rank("uniform-extension",q[0]["id"]))
                            for group in per_room])
        if total is not None:
            ordered=ordered[:total//3 if plan_name=="development" else total*2//3]
        panels.append(ordered)
    return interleave(panels)


def run(workers, total):
    core=targets(total or 144)
    primary={pair[0]["id"] for pair in core}
    wanted=targets(total)
    plan=core+[pair for pair in wanted if pair[0]["id"] not in primary]
    lock=OUT/"label-extension-lock.json"
    if lock.is_file():
        raise FileExistsError(lock)
    save(lock,dict(target=[dict(id=x["id"],primary=y) for x,y in plan],base_draws=16,target_draws=32,
                   decision_gate=sha(OUT/"online-gate.json"),core=[r["id"] for r,_ in core],
                   scope="all if measured pace permits, otherwise preregistered sensitivity subset",
                   selection="Keys 16 through 31; first tranche is room-stratified public hash. Extra allocation uses measured throughput only."))
    start=perf_counter()
    job_cpu=cpu()
    complete=[]
    valid=Counter()
    pending={}
    verified_ids=set()
    observed=0.
    assigned=0
    tail=None
    def send(pool):
        nonlocal assigned,tail
        if assigned>=len(plan) or time()+max(85,observed*1.6)>=cutoff("assignment"):
            return
        if assigned>=len(core):
            if tail is None:
                elapsed=perf_counter()-start
                throughput=len(complete)/max(1,elapsed)
                cost=(len(plan)-len(complete))/throughput if throughput else float("inf")
                budget=cutoff("assignment")-time()
                tail=dict(expected_s=cost,remaining_s=budget,assign=cost*1.12+90<budget)
                print("32+32 tail allocation",tail,flush=True)
            if not tail["assign"]:
                return
        r=plan[assigned]
        assigned+=1
        pending[pool.submit(one,r)]=r[0]["id"]
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for _ in range(workers):
            send(pool)
        while pending:
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for item in done:
                ident=pending.pop(item)
                ref,result=item.result()
                assert result["id"]==ident
                complete.append(ref)
                if result["verified"]:
                    valid[result["panel"]]+=1
                    verified_ids.add(result["id"])
                observed=observed*.88+result["wall_s"]*.12 if observed else result["wall_s"]
                if len(complete)%8==0 or "error" in result:
                    print("32+32",len(complete),len(plan),round(perf_counter()-start,1),
                          round(observed,1),dict(valid),result.get("error","")[-550:],flush=True)
                send(pool)
    count=sum(valid.values())
    save(OUT/"label-extension.json",dict(files=complete,verified=valid,planned=len(plan),core=len(core),
         complete_uniform=count==len(plan),complete_core=primary<=verified_ids,allocation=tail,
         wall_s=perf_counter()-start,cpu_s=cpu()-job_cpu))


def analyze():
    data=read(OUT/"label-extension.json")
    if not (data["complete_uniform"] or data["complete_core"]):
        return
    plan=read(OUT/"label-extension-lock.json")
    included=None if data["complete_uniform"] else set(plan["core"])
    extra={}
    for ref in data["files"]:
        item=read(open_pin(ref))
        if included is None or item["id"] in included:
            assert item["verified"]
            extra[item["id"]]=item
    out={"scope":"all" if data["complete_uniform"] else "sensitivity subset"}
    for stage in ("development","independent"):
        records=[r for r in stage_records(stage) if r["id"] in extra]
        before=reference_summary(records)
        for r in records:
            addition=extra[r["id"]]
            for fold,part in addition["folds"].items():
                store=r["full"][fold]
                for row in part["rows"]:
                    store[row["candidate"]].append(row)
                assert all(len(rows)==32 and [a["i"] for a in rows]==list(range(32)) for rows in store.values())
            r["paired_ph"]+=addition["matched_C"]
            r["draws"]=32
        out[stage]=dict(reference_16=before,reference=reference_summary(records),endpoints=endpoint_errors(records),
                        quotes={p:{str(k):quote_summary(records,p,k) for k in (2,4,8,16,32)}
                                for p in ("P-A","P-S","P-H")})
    save(OUT/"label-extension-analysis.json",out)
    print("Uniform 32+32 summarized",len(extra),flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("step",choices=("run","analyze"))
    cli.add_argument("--workers",type=int,default=8)
    cli.add_argument("--subset",type=int,choices=(72,96,144))
    args=cli.parse_args()
    if args.step=="run":
        run(args.workers,args.subset)
    else:
        analyze()
