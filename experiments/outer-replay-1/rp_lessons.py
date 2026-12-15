"""Retrospective terminal supervision only. The sealed new roster is never a fit source."""
from cradle import *
from rp_run import *
from rp_marks import progress
from rp_probe import world
from rp_readback import decode


def population():
    for panel in ("development4","holdout","progress","frontier"):
        data=decode(read(PREV/"results"/panel/"sources.json")["results"])
        for g in data["groups"]:
            links=decode(g["summary"])["receipts"]
            for r in g["rows"]:
                if (r["inside"] and r["status"]=="Death" and len(r["stages"])>=2 and
                        r["terminal"].endswith("_BOSS")):
                    yield dict(panel=panel,seed=g["seed"],arm=g["arm"],index=r["index"],ref=links[r["index"]])
    for f in sorted((JOB/"pursuit/last1").glob("*.receipt.json")):
        t=read(f)
        if t["status"] in ("Victory","Death"):
            yield dict(panel="hot",seed=1692417282,arm="H",index=t["trial"],ref=t["ref"])


def samples(w,seed,echo):
    for f in w["settled"]:
        if f["boss"] not in (3,4):
            continue
        trail=[v for v in echo["rr_trail"] if v[2]==f["boss"]]
        assert trail[0][:3]==[f["entry_step"],f["enc"],f["boss"]]
        state=next(x["ov_pre"] for x in w["rows"] if x["step"]==f["entry_step"]-1)
        res=progress(f["enc"],trail[0][6],echo.get("rr_dead"),f["win"])
        yield dict(seed=seed,step=f["entry_step"],enemy=f["enc"],boss=f["boss"],z=res["z"],
            win=f["win"],hp=f["entry"],end=f["hp"],rounds=trail[-1][3],
            source={k:state[k] for k in ("deck","hp","max","relics","potions","native_counters","floor")},
            lethal=res["live"],raw=trail[0][6])


def extract(tag):
    check()
    verify_backend()
    h=JOB/"lessons"/tag
    h.mkdir(exist_ok=False,parents=True)
    rows=list(population())
    assert not {t["seed"] for t in rows}&{t["seed"] for t in read(JOB/"roster.json")["pool"]}
    plan=put(h/"plan.json",dict(items=rows,backend=pin(JOB/VERSION/"backend.json"),code=sha(HERE/"rp_lessons.py")))
    lab=ReplayLab(VERSION,h/"runtime")
    start=lab.cpu()
    data=[]
    keys=set()
    try:
        for i,item in enumerate(rows):
            if i%25==0:
                check()
                print(i,len(data),round(lab.cpu()-start),flush=True)
            w=decode(item["ref"])["world"] if item["panel"]=="hot" else world(item)
            seed=item["seed"]
            key=sig([seed,w["tape"]])
            if key in keys:
                continue
            keys.add(key)
            echo,=lab.audit_extra.check([dict(seed=seed,act2_replay=w["tape"])])
            assert echo["rp_stamps"]==[[t["step"],t["rp_rng"]] for t in w["rows"]]
            assert echo["end"]==w["ov_end"] and echo["death"]==(w["status"]=="Death")
            assert echo["victory"]==(w["status"]=="Victory")
            labels=list(samples(w,seed,echo))
            assert len(labels) in (1,2)
            data.extend(dict(index=i,key=key,**v) for v in labels)
            if i%250==249:
                put(h/f"checkpoint-{i}.json.gz",dict(plan=plan,rows=data))
        print(put(h/"summary.json.gz",dict(rows=data,plan=plan,cpu=lab.cpu()-start)))
    finally:
        lab.close()


if __name__=="__main__":
    extract(sys.argv[1])
