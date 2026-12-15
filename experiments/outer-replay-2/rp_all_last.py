"""A census, without picking by progress. Rerun every reached final, even outside cap."""
from rp_follow import *
from rp_tables import avg
from collections import defaultdict

FOLDER=JOB/"census"
POOL=JOB/"study/paired"
LAB=None
DOSE=4
FOLLOW=16


def configure():
    return put(FOLDER/"plan.json",dict(time=now().isoformat(),source=pin(POOL/"plan.json"),
        code=sha(HERE/"rp_all_last.py"),proof=pin(JOB/"credit/probe1/passed.json"),identity=FIX,
        cohort="Every actual last boss Death or Victory in paired; report outside separately.",
        draw="SHUFFLE only from actual pre-last Move, fixed original actor and paired across routes of the same seed.",
        screen=DOSE,confirmation=FOLLOW,
        rule="After close: highest (#wins, mean z, earliest) failed route per seed, only if won a screen draw."))


def add_new(pos,items):
    for method in ("A","C","H"):
        for folder in sorted((POOL/method).glob("*")):
            if not folder.is_dir():
                continue
            while True:
                i=pos[folder]
                path=folder/f"{i:05}.receipt.json"
                if not path.exists():
                    break
                t=read(path)
                if t["status"] in ("Death","Victory") and len(t.get("marks",[]))==2:
                    m=t["marks"][-1]
                    items.append(dict(key=f"{method}-{t['seed']}-{i:05}",arm=method,seed=t["seed"],
                        index=i,ref=t["file"],status=t["status"],inside=t["inside"],cpu=t["cpu"],
                        z=m["z"],hp=m["hp"],enemy=m["enemy"],receipt=pin(path)))
                pos[folder]+=1


def block(task):
    global LAB
    tag,item,n=task
    if LAB is None:
        LAB=FixedArm(FOLDER/f"workers/{os.getpid()}-{time.time_ns()}",chain=True,version=ISOLATED)
        LAB.variant=FIX
        rp_shuffle.CACHE=LAB
        Finalize(None,LAB.close,exitpriority=5)
    root=FOLDER/tag/item["key"]
    raw=old_record(item["ref"])
    assert raw["identity"]==FIX and raw["status"]==item["status"]
    records=[]
    for k in range(n):
        check()
        path=root/f"{k}.json"
        if not path.exists():
            rp_shuffle.draw(item,raw,"census-"+tag,k,root)
        records.append(pin(path))
    values=[read(open_pin(p)) for p in records]
    assert all(v["origin"]==item["ref"] and v["mark"]["hp"]==item["hp"] for v in values)
    summary=dict(item,fold=tag,n=n,wins=sum(v["win"]for v in values),mean=avg(v["mark"]["z"] for v in values),
                 cost=sum(v["cpu"]for v in values),steps=sum(v["steps"]for v in values),records=records)
    print(tag,item["key"],summary["wins"],flush=True)
    return put(root/"done.json",summary)


def run_all(count):
    if not (FOLDER/"plan.json").exists():
        print(configure(),flush=True)
    assert read(FOLDER/"plan.json")["code"]==sha(HERE/"rp_all_last.py")
    pos=defaultdict(int)
    items=[]
    with ProcessPoolExecutor(max_workers=count) as executor:
        while True:
            check()
            finished=(POOL/"done.json").exists()
            add_new(pos,items)
            pending=[t for t in items if not (FOLDER/"trial"/t["key"]/"done.json").exists()]
            if pending:
                list(executor.map(block,[("trial",t,DOSE)for t in pending]))
            elif finished:
                break
            else:
                time.sleep(40)
        assert len(pos)==36
        assert all(len(read(p/"complete.json")["receipts"])==n for p,n in pos.items())
        all_refs=[pin(FOLDER/"trial"/t["key"]/"done.json") for t in items]
        candidates=defaultdict(list)
        for ref in all_refs:
            row=read(open_pin(ref))
            if row["status"]=="Death" and row["wins"] and row["inside"]:
                candidates[row["seed"]].append(row)
        keys=[max(v,key=lambda t:(t["wins"],t["mean"],-t["index"],t["arm"]))["key"] for v in candidates.values()]
        if not (FOLDER/"selected.json").exists():
            print(put(FOLDER/"selected.json",dict(keys=sorted(keys),plan=pin(FOLDER/"plan.json"),
                panel=pin(POOL/"done.json"),items=items,all=all_refs)),flush=True)
        confirm=[]
        tasks=[("holdout",t,FOLLOW) for t in items if t["key"] in keys]
        tasks=[q for q in tasks if not (FOLDER/"holdout"/q[1]["key"]/"done.json").exists()]
        if tasks:
            list(executor.map(block,tasks))
        confirm=[pin(FOLDER/"holdout"/k/"done.json") for k in sorted(keys)]
    print(put(FOLDER/"complete.json",dict(selected=pin(FOLDER/"selected.json"),confirmation=confirm)))


if __name__=="__main__":
    check()
    verify_backend()
    run_all(int(sys.argv[1]))
