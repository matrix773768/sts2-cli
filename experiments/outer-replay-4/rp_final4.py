"""Read back the completed studies. Endpoint has only a complete, independently paid qualification fold."""
from domain4 import *
from rp_review3 import review
import rp_readback3 as audit
from rp_check4 import accounted,tests
from rp_publish4 import main_panel,pack_chain,write,pin
from rp_run import put
from rp_general4 import run as general


def secondary():
    h=JOB/"chain/endpoint"
    assert (h/"qualify.json.gz").exists() and not (h/"screen.json.gz").exists()
    reports=[read(f) for f in (JOB/"tasks").glob("rp_end4-*/jobs/*.json") if read(f)["args"]==["6"]]
    stopped,=reports
    assert stopped["exit"]!=0 and stopped["active_after"]==0 and not stopped["forced"]
    assert not list(h.glob("rp3-screen-*/*/*.json*"))
    note=dict(completed=["qualify"],unmeasured=["screen","confirm"],status="incomplete_time_limit",
          screen_plan=pin(h/"screen-plan.json"),cohort=pin(h/"cohort.json"),folds=[pin(h/"qualify.json.gz")],
          reason="slow throughput. Optional workers lowered to Idle and controller stopped. No screen receipt.")
    if not (h/"cutoff.json").exists():
        put(h/"cutoff.json",note)
    assert read(h/"cutoff.json")==note
    # Audit the single completed fold by its own immutable cutoff record.
    book=pin(h/"cutoff.json")
    from collections import Counter
    from rp_audit3 import load,metrics
    from rp_roster4 import cost
    table=load(note["folds"][0])
    proof=Counter()
    shared=0
    primary=read(JOB/"chain/main/qualify.json.gz")
    for label,tests in table.items():
        for key,v in tests.items():
            assert metrics(v["rows"])==v["metrics"] and len(v["rows"])==4
            for t,ref in zip(v["rows"],v["refs"],strict=True):
                assert load(ref)==t
                audit.inspect(t,proof,True)
                if key in primary[label]:
                    old_t=primary[label][key]["rows"][t["index"]]
                    assert all(old_t[k]==t[k] for k in ("before","actor","key","trace","win","origin"))
                    shared+=1
    data=dict(audit=dict(source=book,proof={"qualify.json.gz":dict(proof)}),ledger=note,cohort=load(note["cohort"]),
          folds=dict(qualify=table),plans=dict(qualify=read(h/"qualify-plan.json")))
    write("chains/endpoint.json.gz",data)
    write("main/endpoint.json",dict(status=note["status"],paid=cost(data["folds"]),
          repeated=shared,screen_plan=read(h/"screen-plan.json"),cutoff=book))
    print("endpoint",cost(data["folds"]),shared,flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    tests()
    audit.accounted=audit.ledger.accounted=accounted
    if sys.argv[1]=="secondary":
        secondary()
    elif sys.argv[1]=="primary":
        review(["main"])
        main_panel()
        general()
    else:
        raise ValueError(sys.argv[1])
