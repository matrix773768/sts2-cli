"""Paired same-opponent Act III assays. No single-world marks enter the targets."""
from rp_sample import *
from rp_assay import measure
from rp_native_reject import signature
from collections import defaultdict

ENGINE=None
ROOT=JOB/"segments"


def historical():
    seen=set()
    for item in read(OLD/"lessons/archive/plan.json")["items"]:
        seed=item["seed"]
        if seed in seen:
            continue
        ref=item["ref"] if item["panel"]=="hot" else read(open_pin(item["ref"]))["file"]
        s=old_record(ref)
        if s["verified"] and s["status"] in ("Death","Victory") and any(f["boss"]==3 for f in s["world"]["settled"]):
            yield dict(seed=seed,ref=ref,source="archive-"+item["panel"])
            seen.add(seed)
    groups=read(ONE/"results/search/groups.json.gz")
    for arm in ("C","G"):
        for g in groups:
            if g["arm"]!=arm or g["seed"] in seen:
                continue
            for t in g["rows"]:
                if t.get("marks") and t["inside"]:
                    yield dict(seed=g["seed"],ref=t["file"],source="rp1-"+arm)
                    seen.add(g["seed"])
                    break
    for tag,d in sorted(freeze_roots().items()):
        for role in ("positive","neighbor"):
            yield dict(seed=d["seed"],ref=d[role],source=tag+"-"+role)


def freeze(tag):
    train=tag=="train"
    if tag=="smoke":
        items=[dict(seed=1813772708,ref=freeze_roots()["second"]["positive"],source="probe")]
        dose,fold=1,"rp2-standard/probe"
    elif train:
        items=list(historical())
        dose,fold=3,"rp2-standard/fit"
    else:
        items=list(new_growth(int(tag[-1])))
        dose,fold=4,TEST_FOLD
    held={x["seed"] for x in read(PANEL/"plan.json")["pool"]}
    seeds={a["seed"] for a in items}
    if train:
        assert not seeds&held
        dev=sorted(seeds,key=lambda s:sig(["rp2-validate",s]))[::5]
    else:
        assert tag=="smoke" or seeds<=held
        dev=[]
    rows=[]
    for t in items:
        r=old_record(t["ref"])
        assert t["seed"]==r["seed"] and r["verified"]
        f,pts=anchors(r["world"])
        assert len(set(p["step"] for p in pts))==4
        rows.append(dict(**t,steps=[p["step"] for p in pts],original=r["status"],
                         enemies=[[e["boss"],e["enc"]] for e in f],
                         split=("dev" if t["seed"] in dev else "fit") if train else tag))
    print(len(rows),len(seeds),dose*4*sum(len(x["enemies"]) for x in rows),flush=True)
    print(put(ROOT/tag/"plan.json",dict(items=rows,dose=dose,fold=fold,identity=STOCK,
         protocol="Act3 standard full HP; paired by seed, enemy, index and fold. All resource counts at map state.",
         created=now().isoformat(),sources=pin(SELECT),source=sha(HERE/"rp_segments.py"))),flush=True)


def experiment(task):
    global ENGINE
    tag,i,case,dose,fold=task
    home=ROOT/tag/str(i)
    if ENGINE is None:
        ENGINE=Lab2(ROOT/"workers"/f"{os.getpid()}-{time.time_ns()}",STOCK)
        Finalize(None,ENGINE.close,exitpriority=5)
    lab=ENGINE
    seed=case["seed"]
    w=old_record(case["ref"])["world"]
    f,points=anchors(w)
    links=[]
    for k,row in enumerate(points):
        target=home/f"{k}.json.gz"
        assert row["step"]==case["steps"][k]
        if target.exists():
            links.append(pin(target))
            continue
        records=[]
        for enemy in f:
            for m in range(dose):
                check()
                stage=enemy["boss"]
                path=home/f"{k}-{stage}-{m}.json.gz"
                if not path.exists():
                    try:
                        v=measure(lab,seed,w,row,enemy["enc"],m,fold,stage=stage)
                    except RuntimeError:
                        if lab.bridge.proc is None or lab.bridge.proc.poll() is None:
                            raise
                        msg=(lab.bridge.work/"stderr").read_text(errors="replace")
                        if not signature(msg):
                            raise
                        v=dict(denial=signature(msg),stage=stage,index=m)
                        lab.replace_collector()
                    put(path,v)
                else:
                    v=read(path)
                if "denial" in v:
                    records.append(dict(ref=pin(path),**v))
                else:
                    board=v["proof"]["entry"]["initial"]["board"]
                    records.append(dict(ref=pin(path),label=v["label"],energy=board.get("energy")))
        links.append(put(target,dict(case=i,point=k,state=row["ov_pre"],records=records,seed=seed)))
    print(tag,i,seed,len(f),flush=True)
    return links


def run_segments(tag,count):
    p=ROOT/tag/"plan.json"
    if not p.exists():
        freeze(tag)
    if count<=0:
        return
    plan=read(p)
    assert plan["source"]==sha(HERE/"rp_segments.py")
    todo=[(tag,i,c,plan["dose"],plan["fold"]) for i,c in enumerate(plan["items"])]
    with ProcessPoolExecutor(max_workers=count) as pool:
        files=list(pool.map(experiment,todo))
    print(put(p.parent/"complete.json",dict(plan=pin(p),files=files)))


if __name__=="__main__":
    check()
    verify_backend()
    run_segments(sys.argv[1],int(sys.argv[2]))
