"""Post-design isolated compatibility checks. Neither endpoints nor diagnostics enter a model."""
from domain5 import *
from rp_pool5 import put5
from rp_inputs3 import cases
from rp_batch5 import point,old_record,public,digest,structure,measure,BOSS,FIX,Lab2,BUILD
from rp_net5 import features
from rp_check4 import tests,accounted
from rp_gate5 import invalid
from rp_marks import check as boss_tests
from rp_chain import stream
from rp_history5 import tail
from copy import deepcopy
from hashlib import sha256

def main():
    gate(250000000)
    out=JOB/"pilot/compat"
    tests()
    boss_tests()
    inputs=cases()
    assert len(inputs["snapshots"])==4
    data=old("paired/turning.json.gz",TWO)
    rows=[]
    lab=Lab2(JOB/"workers"/f"compat-{os.getpid()}-{time.time_ns()}",FIX,False,BUILD)
    try:
        for k,t in sorted(data["branches"].items()):
            ref=t["ref"]
            d=old_record(ref)
            assert d["verified"] and d["seed"]==1926197246
            w=d["world"]
            p=point(w)
            x=public(p["ov_pre"],w["rows"],p["step"])
            assert k==x["tinker_history"][-1]
            f=features(x)
            assert public(dict(p["ov_pre"],rp_rng="leak",future="other",second=0),
                          [q for q in w["rows"] if q["step"]<p["step"]],p["step"])==x
            invalid(lambda:features(dict(x,enemy=1)))
            invalid(lambda:features(dict(x,marks=1)))
            tests_done=[]
            for enemy in BOSS:
                path=out/f"{k}-{enemy}.json.gz"
                if not path.exists():
                    item=measure(lab,d,enemy,0,"rp5-compat","full-no-manual")
                    put5(path,item)
                item=read(path)
                a=item["proof"]["entry"]
                assert item["proof"]["verified"] and a["source"]["deck"]==p["ov_pre"]["deck"]
                assert a["entered"]["deck"]==a["source"]["deck"]
                assert a["entered"]["instances"]==a["source"]["instances"]
                assert a["entered"]["native_counters"]==a["source"]["native_counters"]
                assert item["proof"]["query"]["prefix"]==w["tape"][:p["step"]]
                tests_done.append(pin(path))
            rows.append(dict(variant=k,public=digest(x),tokens=sig([a.tolist() if hasattr(a,"tolist") else a for a in f]),
                 mechanism=structure(x),history=x["tinker_history"],ref=ref,battles=tests_done))
            print(k,x["tinker_history"],flush=True)
    finally:
        lab.close()
    assert len(set(x["tokens"] for x in rows))==4
    # Two prior cold-prefix controls prove live native counters on both sides of revival.
    rv=[]
    for i in (0,1):
        entry=read(JOB/"reserve/control/1813772708/A"/f"{i}.json.gz")
        f,l=entry["bouts"]
        assert f["after"]==l["before"] and tail(f["entry"])=="available"
        assert tail(f["after"])==tail(l["entry"])==("available" if i==0 else "spent")
        rv.append([entry["ref"],i,tail(f["entry"]),tail(f["after"]),tail(l["after"])])
    print(put5(out/"complete.json.gz",dict(rows=rows,assets=inputs,revive=rv,
        leakage=["rp_rng","future","second","enemy","marks"],tests=["quote_missing","enemy_progress"])),flush=True)


if __name__=="__main__":
    main()
