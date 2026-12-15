"""A frozen follow-up to the first wave's one successful R confirmation. No reselection."""
from domain3 import *
from rp_assess3 import pin,read,put,open_pin,ProcessPoolExecutor,spec,run_fold


def run(count):
    name="candidate-main"
    root=JOB/"chain"/name
    original=JOB/"chain/main-first"
    line=JOB/"chain/descent-main-first"
    base=JOB/"study/main"
    cohort=root/"cohort.json"
    if not cohort.exists():
        docs=read(original/"confirm.json.gz")
        study=read(line/"cohort.json")
        entries={}
        for arm,indices in [("R",[28,70,75,214]),("H",[9])]:
            label=arm+"-2034571963"
            selected,=docs[label].values()
            assert selected["entry"]["index"]==indices[-1]
            assert not set(indices)&set(study["entries"].get(label,{}).get("eligible",[]))
            owner=base/arm/"2034571963"/"complete.json"
            refs=read(owner)["receipts"]
            data=[read(open_pin(refs[i])) for i in indices]
            assert all(q["inside"] and q["marks"] and q["status"]=="Death" for q in data)
            assert all(t["origin"]==p for t,p in zip(data[1:],indices))
            entries[label]=dict(source=pin(owner),candidates=[spec(v) for v in data])
        print(put(cohort,dict(entries=entries,n=64,code=sha(HERE/"rp_candidate3.py"),
            origin=pin(original/"complete.json"),line=pin(line/"cohort.json"),time=now().isoformat(),
            note="Post-hoc first-wave R #214. No change to main results. Diagnostic 0:12 shared with other H "
                 "routes only. Primary fresh support indices 12..63. Use all 64 only as a descriptive check.")),flush=True)
    subjects={label:entry["candidates"] for label,entry in read(cohort)["entries"].items()}
    with ProcessPoolExecutor(max_workers=count) as pool:
        run_fold(pool,name,"main","diagnostic",64,subjects,root)
    print(put(root/"complete.json",dict(cohort=pin(cohort),folds=[pin(root/"diagnostic.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(int(sys.argv[1]))
