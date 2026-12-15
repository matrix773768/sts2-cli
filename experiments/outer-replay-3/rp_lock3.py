"""Register the independent test and symmetric post-search evaluations before starting."""
from domain3 import *
from rp_cycle3 import fresh,lock,canonical
from rp_select3 import PASSES
from rp_chain import stream

def confirm():
    h=JOB/"study/pilotA"
    pilot=pin(h/"done.json")
    pool=fresh(12)
    # C is assigned by ordinal only. H and R schedules alternate submission order.
    arms=["A"+("HR" if i%2==0 else "RH")+("C" if i in (0,3,6,9) else "") for i in range(12)]
    seeds=[q["seed"] for q in pool]
    keys={}
    for seed in seeds:
        for tag,n in [("search-main",1024),("qualify-main",4),("screen-main",16),("confirm-main",48),
                      ("stages-main",12),("diagnostic-main",64)]:
            for k in range(n):
                keys[seed,tag,k]=stream("rp3-"+tag,seed,k)
    for j in (0,1):
        assert len({p[j] for p in keys.values()})==len(keys)
    assert not {p[1] for p in keys.values()}.intersection(seeds)
    details=dict(pilot=pilot,screen=PASSES,selector=sha(HERE/"rp_select3.py"),features=pin(JOB/"checks/features.json"),
                 registry=sha256(orjson.dumps(list(keys.values()))).hexdigest(),
                 subject="blind shortlist <=6, qualify 4, top two screen 16, top one confirm 48 regardless of wins",
                 score="lexicographic p12, z12, p1, z1, weighted carry; lower index on ties",
                 operation=">=1 screen and >=5 confirm. Always score selected, also when screen has zero wins.",
                 denominator="12 paired H/R, first and fourth of each six also C. A single natural reference.",
                 stage="first original boss entry and original best at half and full cap; 12 separate keys",
                 adjacent="post hoc lineage and paid champion analysis must not alter selection or confirmation",
                 common="one seed, fold and ordinal use same engine and actor; new domains at each fold")
    return lock("main",pool,arms,1680,END.timestamp()-990,.25,extra=details)


if __name__=="__main__":
    check()
    verify_backend()
    print(confirm(),flush=True)
