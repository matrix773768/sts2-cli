"""Run a frozen first-act arm or the latest Old arm and retain FULL evidence."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing.util import Finalize
from time import perf_counter
import traceback

from audit_entry import ACT2, ASSET, OUTER4, PANELS, POLICY, RANK1, REPO, ROOT, open_pin, output, pin, read, save, sha
import op_play
from act2_play import ARMS, Lab as Act2Lab
from act2_proof import verify
from native22 import p
from official20 import ARM
from prod_paths import read as read_shard

VARIANTS={"official":("Official","off","W"),"ov1":("OV1","route","W"),"growth":("Growth","route","W")}
LAB=None
BACKEND=None
ARTIFACT=None


def get_lab():
    global LAB
    if LAB is None:
        if BACKEND=="historical":
            op_play.RAW=output()/"native"
            LAB=op_play.Lab()
        elif BACKEND=="latest":
            from r1_play import Natural
            LAB=Natural(output()/"native",ARTIFACT)
        else:
            LAB=Act2Lab(output()/"native",open_pin(ARTIFACT["binary"]),open_pin(ARTIFACT["proof"]))
    return LAB


def close():
    global LAB
    if LAB is not None:
        current,LAB=LAB,None
        current.close()


def initialize(backend,artifact):
    global BACKEND,ARTIFACT
    BACKEND,ARTIFACT=backend,artifact
    Finalize(None,close,exitpriority=100)


def actual(seed,arm):
    lab=get_lab()
    variant=VARIANTS[arm]
    if BACKEND=="historical":
        return lab.actual(seed,variant)
    if BACKEND in ("latest","cross-stock"):
        assert BACKEND!="latest" or arm=="official"
        if BACKEND=="cross-stock":
            variant=ARMS[{"official":"Legacy-A2","ov1":"OV1-A2","growth":"Growth-A2"}[arm]]
        return lab.cross_act(seed,variant,chance=True,match_legacy=False)
    variant=ARMS[{"official":"Legacy-A2","ov1":"OV1-A2","growth":"Growth-A2"}[arm]]
    label,scope,readout=variant
    job=p.full(seed,infer=True,extended=True,record=True,ov_record=True,ov_epsilon=0,
               ov_control=scope!="off",act2_run=True,act2_chance=True,audit_stop_after_act1=True)
    lab.bridge.controller=lab.controller(label,scope,readout)
    world,info=lab.run(job,ARM)
    assert len(world["tape"])==world["steps"] and world["status"] in ("Boss1Clear","Death")
    proof=verify(lab,seed,world,info,scope,lambda *_:True,act2=True)
    assert not info["invalid"]
    if world["status"]=="Boss1Clear":
        mark=world["act2_milestones"]["boss1"]
        assert mark["step"]==world["steps"] and mark["state"]==world["ov_end"]
    assert world["act2_milestones"]["act2_ready"] is None
    info.pop("world",None)
    return dict(variant=variant,seed=seed,world=world,result=info,verified=True,proof=proof,
                model_requests=list(lab.bridge.requests),verification="FULL")


def summarize_part(path, rows, task):
    i,seeds,arms=task
    assert [r["seed"] for r in rows]==seeds
    counts=Counter()
    for row in rows:
        assert set(row["arms"])==set(arms)
        for arm,entry in row["arms"].items():
            if entry["verified"]:
                w=entry["world"]
                good=(w["act2_milestones"]["boss1"] is not None) if "act2_milestones" in w else w["status"]=="Boss1Clear"
                counts[f"{arm}/{'clear' if good else 'death'}"]+=1
            else:
                counts[f"{arm}/error"]+=1
    return dict(index=i,seeds=seeds,raw=pin(path),counts=dict(counts))


def piece(task):
    i,seeds,arms=task
    rows=[]
    for s in seeds:
        found={}
        for a in arms:
            try:
                entry=actual(s,a)
            except Exception:
                entry=dict(verified=False,error=traceback.format_exc())
                close()
            found[a]=entry
        rows.append(dict(seed=s,arms=found))
    path=output()/"worlds"/f"{i:04}.json.gz"
    save(path,rows)
    return summarize_part(path,rows,task)


def recover(folder,cfg,tasks):
    plan=read(folder/"plan.json")
    for key in ("panel","backend","arms","seeds","artifact","policy","validation"):
        assert plan[key]==cfg[key],key
    receipts=sorted((folder/"jobs").glob("*.json"))
    assert len(receipts)==1 and read(receipts[0])["active_after"]==0
    source=folder/"result.json"
    previous={part["index"]:part for part in read(source)["parts"]} if source.exists() else {}
    retained=[]
    for task in tasks:
        i=task[0]
        path=folder/"worlds"/f"{i:04}.json.gz"
        if i in previous:
            path=open_pin(previous[i]["raw"])
        if path.is_file():
            part=summarize_part(path,read_shard(path),task)
            if not any(key.endswith("/error") for key in part["counts"]):
                retained.append(part)
    return retained


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("backend",choices=("historical","cross","cross-stock","latest"))
    cli.add_argument("panel",choices=PANELS)
    cli.add_argument("--workers",type=int,default=10)
    cli.add_argument("--count",type=int)
    cli.add_argument("--stride",type=int,default=1)
    cli.add_argument("--wire",default="wire-v1")
    cli.add_argument("--reuse",help="Reuse FULL shards from this stopped job with the same frozen plan")
    args=cli.parse_args()
    ref={"historical":OUTER4/"native.json","cross":ROOT/args.wire/"artifact.json",
         "cross-stock":ACT2/"native-v3/artifact.json","latest":RANK1/"wire-v1/artifact.json"}[args.backend]
    aft=read(ref)
    if args.backend=="cross-stock":
        aft=dict(binary=aft["binary"],proof=aft["act2_proof"]["binary"])
    for key in ("collector","binary","proof"):
        if key in aft:
            open_pin(aft[key])
    a,n=PANELS[args.panel]
    chosen=list(range(a,a+n,args.stride))[:args.count]
    arms=["official"] if args.backend=="latest" else list(VARIANTS)
    assert chosen and len(chosen)==len(set(chosen))
    tasks=[(i//4,chosen[i:i+4],arms) for i in range(0,len(chosen),4)]
    (output()/"worlds").mkdir()
    artifact=pin(ref) if ref.is_relative_to(ASSET) else dict(repo_path=ref.relative_to(REPO).as_posix(),sha256=sha(ref))
    cfg=dict(panel=args.panel,backend=args.backend,arms=arms,seeds=chosen,work=tasks,
             artifact=artifact,policy=sha(POLICY),validation="FULL",workers=args.workers)
    if args.reuse:
        assert args.reuse.isascii() and args.reuse.replace("-","").isalnum()
        cfg["reuse"]=args.reuse
    save(output()/"plan.json",cfg)
    out,counts=[],Counter()
    start=perf_counter()
    if args.reuse:
        out=recover(ROOT/args.reuse,cfg,tasks)
        for part in out:
            counts.update(part["counts"])
        retained={part["index"] for part in out}
        tasks=[task for task in tasks if task[0] not in retained]
        print("reused shards",len(out),"remaining",len(tasks),flush=True)
    total=len(out)+len(tasks)
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(args.backend,aft)) as pool:
        results=[pool.submit(piece,t) for t in tasks]
        for future in as_completed(results):
            done=future.result()
            out.append(done)
            counts.update(done["counts"])
            if len(out)<=3 or len(out)%8==0 or any(k.endswith("/error") for k in done["counts"]):
                print("completed shards",len(out),total,dict(counts),round(perf_counter()-start,2),flush=True)
    save(output()/"result.json",dict(plan=pin(output()/"plan.json"),parts=sorted(out,key=lambda r:r["index"]),
                                    counts=dict(counts),elapsed=perf_counter()-start))


if __name__=="__main__":
    main()
