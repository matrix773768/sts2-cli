"""Independent targeted repeat. Four preselected entries, no selection after measurement."""
from domain4 import *
from rp_assess3 import run_fold,spec,ProcessPoolExecutor,pin,put


def run(n):
    root=JOB/"chain/case"
    path=root/"cohort.json"
    if not path.exists():
        roster=JOB/"chain/branch/refresh-plan.json"
        chosen=read(roster)["subjects"]
        old_rows=old("neighbors/owners/H-1813772708.json.gz")["rows"]
        subjects={k:chosen[k+"-1813772708"] for k in ("X","Y")}
        subjects.update({str(i):[spec(old_rows[i])] for i in (73,88)})
        assert [subjects[k][0]["index"] for k in ("X","Y")]==[35,16]
        assert subjects["73"][0]==chosen["H-1813772708"][0]
        print(put(path,dict(source=pin(roster),subjects=subjects,code=sha(HERE/"rp_case4.py"),
            time=now().isoformat(),folds=[["screen",16],["confirm",48]],
            rule="all four retained regardless of screen, same threshold 1/16 and 5/48, descriptive only")),flush=True)
    if not n:
        return
    cfg=read(path)
    assert cfg["code"]==sha(HERE/"rp_case4.py")
    refs=[]
    with ProcessPoolExecutor(max_workers=n) as pool:
        for phase,dose in cfg["folds"]:
            run_fold(pool,"case","rp4-case",phase,dose,cfg["subjects"],root)
            refs.append(pin(root/(phase+".json.gz")))
    print(put(root/"complete.json",dict(cohort=pin(path),folds=refs)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(int(sys.argv[1]))
