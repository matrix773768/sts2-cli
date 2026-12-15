"""Blind, predeclared, independently keyed assessment, never feed scores back to search."""
from domain4 import *
from rp_assess3 import tasks,run_fold,promoted,ProcessPoolExecutor,pin,put
from rp_chain import stream


def run(tag,count):
    h=JOB/"study"/tag
    cfg=read(h/"plan.json")
    assert cfg["source"]["rp_finish4.py"]==sha(HERE/"rp_finish4.py")
    assert cfg["old_code"]["rp_select3.py"]==sha(THREE/"rp_select3.py")
    root=JOB/"chain"/tag
    path=root/"cohort.json"
    passes=cfg["details"]["passes"]
    if not path.exists():
        entries=tasks(h,tag,"all")
        for v in entries.values():
            v["candidates"]=v["candidates"][:passes[0][-1]]
        keys=[stream("rp3-"+phase+"-rp4-"+tag,t["seed"],i)
              for t in cfg["pool"] for phase,n,_ in passes for i in range(n)]
        assert all(len(set(k))==len(keys) for k in zip(*keys))
        print(put(path,dict(entries=entries,study=pin(h/"done.json"),time=now().isoformat(),passes=passes)),flush=True)
    subjects={k:v["candidates"] for k,v in read(path)["entries"].items()}
    refs=[]
    with ProcessPoolExecutor(max_workers=count) as pool:
        for phase,n,limit in passes:
            if refs:
                subjects=promoted(panel,limit)
                if tag=="branch":
                    subjects.update({"H-"+s:[x["parent"]] for s,x in cfg["details"]["anchors"].items()})
            panel=run_fold(pool,tag,"rp4-"+tag,phase,n,subjects,root)
            refs.append(pin(root/(phase+".json.gz")))
    print(put(root/"complete.json",dict(cohort=pin(path),folds=refs)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(sys.argv[1],int(sys.argv[2]))
