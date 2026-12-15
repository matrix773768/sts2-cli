"""Extra paired full chains for every original last-boss arrival, including losses."""
from rp_chains import *

TAG="all-arrivals"
N=8


def arrivals():
    groups=read(HERE/"results/paired/groups.json.gz")
    for g in sorted(groups,key=lambda q:(q["seed"],q["arm"])):
        for row in g["rows"]:
            if row["status"] not in ("Death","Victory") or len(row.get("marks",[]))!=2:
                continue
            d=old_record(row["file"])
            assert d["verified"] and d["identity"]==FIX and d["seed"]==g["seed"]
            q=point(d["world"])
            key=f'{g["arm"]}-{g["seed"]}-{row["index"]:05d}'
            yield dict(key=key,seed=g["seed"],ref=row["file"],id=FIX,cut=q["step"],
                       state=sig(q["ov_pre"]),arm=g["arm"],inside=row["inside"],original=row["status"],
                       hp=row["marks"][-1]["hp"])


if __name__=="__main__":
    check()
    verify_backend()
    home=JOB/"chain"/TAG
    if not (home/"plan.json").exists():
        items=list(arrivals())
        census=read(HERE/"results/census/ledger.json.gz")["records"]
        assert sorted(t["ref"]["sha256"] for t in items)==sorted(
            p["item"]["ref"]["sha256"] for p in census if p["item"]["fold"]=="trial")
        print(locked(TAG,items,[(TAG,N)]),flush=True)
    run(TAG,int(sys.argv[1]))
