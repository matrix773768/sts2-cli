"""Independent common-key comparisons. No read path back into the owner loop."""
from domain3 import *
from rp_chains import block, ProcessPoolExecutor, read,put,pin,open_pin
from rp_features3 import metrics
from rp_select3 import blind,promote,stable,PASSES


def name(row):
    return f'{row["arm"]}-{row["seed"]}-{row["index"]:05}'


def spec(row):
    return dict(key=name(row),ref=row["file"],seed=row["seed"],id="O96-SF8",cut=row["cut"],
                state=row["state"],owner=row["arm"],index=row["index"],original=row["status"])


def tasks(folder,tag,part):
    cfg=read(folder/"plan.json")
    assert cfg["identity"]=="O96-SF8"
    if "selector" in cfg["details"]:
        assert sha(HERE/"rp_select3.py")==cfg["details"]["selector"]
    ids=[q["seed"] for q in cfg["pool"]]
    if part=="first":
        ids=ids[:6]
    if part=="second":
        ids=ids[6:]
    if part.startswith("subset"):
        ids=[ids[int(k)] for k in part[6:].split("-")]
    entries={}
    for s in cfg["assign"]:
        if s["seed"] not in ids:
            continue
        arm=s["arm"]
        seed=s["seed"]
        home=folder/arm/str(seed)
        done=read(home/"complete.json")
        rows=[read(open_pin(p)) for p in done["receipts"]]
        selected=blind(rows,cfg["cap"])
        subjects=[dict(spec(rows[t["index"]]),kind=t["kind"]) for t in selected]
        entries[f"{arm}-{seed}"]=dict(origin=pin(home/"complete.json"),candidates=subjects)
    return entries

def run_fold(pool,name3,tag,stage,n,subjects,root):
    fold="rp3-"+stage+"-"+tag
    plan=root/(stage+"-plan.json")
    if not plan.exists():
        print(put(plan,dict(time=now().isoformat(),fold=fold,n=n,subjects=subjects)),flush=True)
    pre=read(plan)
    assert pre["subjects"]==subjects and pre["n"]==n and pre["fold"]==fold
    dst=root/(stage+".json.gz")
    if dst.exists():
        return read(dst)
    out={owner:{} for owner in subjects}
    jobs=[(name3,(fold,entry,range(j,min(n,j+4)))) for j in range(0,n,4)
          for items in subjects.values() for entry in items]
    results={}
    for (batch,(label,entry,indices)),block_refs in zip(jobs,pool.map(block,jobs),strict=True):
        results.setdefault(entry["key"],[]).extend(block_refs)
    for owner,items in subjects.items():
        for entry in items:
            key=entry["key"]
            refs=results[key]
            rows=[read(open_pin(p)) for p in refs]
            assert len(rows)==n and [t["index"] for t in rows]==list(range(n))
            assert all(t["origin"]==entry["ref"] and t["before"]==entry["state"] and t["tag"]==fold
                       and t["seed"]==entry["seed"] and t["who"]==entry["id"] for t in rows)
            out[owner][key]=dict(metrics=metrics(rows),rows=rows,refs=refs,entry=entry)
    print(put(dst,out),flush=True)
    return out


def promoted(data,limit):
    answer={}
    for owner,table in data.items():
        lookup={v["entry"]["index"]:v for v in table.values()}
        keys=promote({i:v["metrics"] for i,v in lookup.items()},limit)
        answer[owner]=[lookup[k]["entry"] for k in keys]
    return answer


def evaluate(tag,part,count):
    folder=JOB/"study"/tag
    name3=tag+"-"+part
    root=JOB/"chain"/name3
    plan=root/"cohort.json"
    if not plan.exists():
        entries=tasks(folder,tag,part)
        print(put(plan,dict(entries=entries,protocol=PASSES,time=now().isoformat(),
              selector=sha(HERE/"rp_select3.py"),code=sha(HERE/"rp_assess3.py"),
              study=pin(folder/"plan.json"))),flush=True)
    settings=read(plan)
    assert settings["selector"]==sha(HERE/"rp_select3.py")
    subjects={owner:specs["candidates"] for owner,specs in settings["entries"].items()}
    done=[]
    with ProcessPoolExecutor(max_workers=count) as pool:
        for phase,n,k in PASSES:
            if done:
                subjects=promoted(result,k)
            result=run_fold(pool,name3,tag,phase,n,subjects,root)
            done.append(pin(root/(phase+".json.gz")))
    print(put(root/"complete.json",dict(cohort=pin(plan),folds=done)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    evaluate(sys.argv[1],sys.argv[2],int(sys.argv[3]))
