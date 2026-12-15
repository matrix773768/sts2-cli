"""Locked historical omission probe with cold, A/B/A and FULL controls."""
from domain4 import *
from rp_assess3 import spec,run_fold,read,put,pin,ProcessPoolExecutor
from rp_chain import Lab2,old_record,trace_state,execute,FIX
from rp_probe import fixed
from rp_catalog4 import catalog
from rp_counts import accounted


def control():
    h=JOB/"pilot"
    t=old("neighbors/owners/H-1813772708.json.gz")["rows"][88]
    d=old_record(t["file"])
    lab=Lab2(h/"runtime",FIX,chain=True)
    rows=[]
    try:
        for k in [0,1,0]:
            v=execute(lab,t["file"],FIX,"rp4-control",k,h/str(len(rows)),d)
            accounted(v["profile"],old_record(v["ref"]))
            rows.append(v)
        assert rows[0]["trace"]==rows[2]["trace"]!=rows[1]["trace"]
        assert rows[0]["bouts"]==rows[2]["bouts"]
        assert all(y["before"]==t["state"] for y in rows) and lab.draw is None
        replay=fixed(lab,d["seed"],d["world"])
        assert replay["verified"] and replay["status"]=="Victory"
        assert trace_state(d["world"])==trace_state(replay["world"])
        accounted(replay["search"],replay)
        print(put(h/"passed.json",dict(rows=rows,cold=put(h/"cold.json.gz",replay),origin=t["file"])),flush=True)
    finally:
        lab.close()


def probe(count):
    name="omission"
    root=JOB/"chain"/name
    cohort=root/"cohort.json"
    if not cohort.exists():
        owners={p.name.split(".")[0]:old("main/owners/"+p.name) for p in sorted((HIST/"main/owners").glob("H-*.gz"))}
        audit=catalog(owners)
        entries={k:dict(candidates=[spec(owners[k]["rows"][v["index"]]) for v in t["omitted"]])
                 for k,t in audit["worlds"].items()}
        print(put(cohort,dict(entries=entries,audit=audit,time=now().isoformat(),n=8,
              source=sha(HERE/"rp_catalog4.py"),policy="hash sample four per world, no selection privilege")),flush=True)
    if not (JOB/"pilot/passed.json").exists():
        control()
    start=time.time()
    subjects={k:v["candidates"] for k,v in read(cohort)["entries"].items()}
    with ProcessPoolExecutor(max_workers=count) as pool:
        data=run_fold(pool,name,"rp4-audit","omission",8,subjects,root)
    measured=[t for table in data.values() for v in table.values() for t in v["rows"]]
    print(put(root/"complete.json",dict(cohort=pin(cohort),folds=[pin(root/"omission.json.gz")],
        elapsed=time.time()-start,count=len(measured),cpu=sum(v["cpu"] for v in measured),
        workers=count)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    probe(int(sys.argv[1]))
