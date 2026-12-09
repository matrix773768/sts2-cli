"""Optional full-HP Boss tests on a predeclared subset of confirmed losses."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from gzip import decompress
from hashlib import sha256
from statistics import fmean
from time import perf_counter,time
import atexit
import traceback

import orjson

from op_paths import OUT, RAW, deadline, open_pin, pin, read, save, sha
from bs_boss import recover_legacy_boss
from ov_collect import ARM, PERSISTENT

LAB=None


def key(*parts):
    return int.from_bytes(sha256(orjson.dumps(("OUTER-4/full-HP diagnostic",*parts))).digest()[:8],"little")


def setup():
    import ov_collect
    global LAB
    ov_collect.RAW=RAW/"assay-runtime"
    LAB=ov_collect.Research()


def initialize():
    setup()
    atexit.register(lambda:LAB.close())


def work(items):
    global LAB
    records=[]
    for spec in items:
        seed=spec["seed"]
        for i in range(spec["samples"]):
            if time()>=deadline("confirm_latest"):
                break
            query=dict(prefix=spec["tape"],enc=spec["boss"],hp="full",key=key(seed,spec["boss"],i),terminal=True)
            try:
                data=LAB.battle(seed,query,ARM)
                source=data["entry"]["source"]
                assert data["entry"]["entry_hp"]==spec["terminal"]["max"]
                assert all(source[k]==spec["terminal"][k] for k in PERSISTENT)
                value=recover_legacy_boss(data)
                records.append(dict(seed=seed,arm=spec["arm"],stratum=spec["stratum"],index=i,z=value,data=data))
            except Exception:
                records.append(dict(seed=seed,arm=spec["arm"],stratum=spec["stratum"],index=i,z=None,error=traceback.format_exc()))
                LAB.close()
                setup()
    return records


def run():
    started=perf_counter()
    if (OUT/"confirm-amendment.json").exists():
        print("Skipped optional full-HP assays to honor the reduced-duration confirmation",flush=True)
        return
    rule=read(OUT/"boss-assay-rule.json")
    confirmation=read(OUT/"analysis-confirm.json")
    if confirmation["assigned"]!=confirmation["processed"] or time()+rule["minimum_reserve_s"]>=deadline("confirm_latest"):
        print("No complete, time-qualified post-confirmation assay",flush=True)
        return
    raw=read(open_pin(confirmation["worlds"]))
    subsets=defaultdict(list)
    for row in raw:
        for arm,item in row["arms"].items():
            if item["status"]=="Death":
                target=(arm,"Boss" if item["reach"] else "pre-Boss")
                subsets[target].append(row["seed"])
    keys={}
    for (arm,stratum),cases in subsets.items():
        for seed in sorted(cases,key=lambda s:key("case",stratum,s))[:rule["per_arm_stratum"]]:
            keys[seed,arm]=stratum
    seeds={s for s,_ in keys}
    manifest=read(OUT/"play-confirm.json")
    plan=[]
    for part in manifest["parts"]:
        if not seeds.intersection(part["seeds"]):
            continue
        for r in orjson.loads(decompress(open_pin(part["raw"]).read_bytes())):
            for arm,row in r["arms"].items():
                if (r["seed"],arm) not in keys:
                    continue
                w=row["world"]
                assert w["status"]=="Death" and row["verified"]
                plan.append(dict(seed=r["seed"],arm=arm,stratum=keys[r["seed"],arm],tape=w["tape"],
                                 terminal=w["ov_end"],boss=w["boss"],samples=rule["keys"]))
    assert len(plan)==len(keys)
    plan_path=RAW/"analysis"/"terminal-assay-plan.json.gz"
    save(plan_path,plan)
    save(OUT/"boss-assay-lock.json",dict(rule=sha(OUT/"boss-assay-rule.json"),selected=pin(plan_path),
                                       confirmation=sha(OUT/"analysis-confirm.json"),cases=len(plan)))
    counts=Counter()
    values=defaultdict(list)
    data=[]
    with ProcessPoolExecutor(max_workers=6,initializer=initialize) as pool:
        for j in range(0,len(plan),24):
            nearby=plan[j:j+24]
            wave=[r for batch in pool.map(work,[nearby[i:i+2] for i in range(0,len(nearby),2)]) for r in batch]
            data.extend(wave)
            if sum("error" in r for r in wave)>=3:
                break
    for r in data:
        label=r["arm"]+"/"+r["stratum"]
        if r["z"] is None:
            counts["engine_error" if "error" in r else "unresolved"]+=1
        else:
            counts["verified"]+=1
            values[label].append((r["seed"],r["z"],r["data"]["win"]))
    path=RAW/"analysis"/"terminal-assay-receipts.json.gz"
    save(path,data)
    summary={k:dict(worlds=len({s for s,_,_ in x}),verified=len(x),progress=fmean(z for _,z,_ in x),
                    win=fmean(w for _,_,w in x)) for k,x in values.items()}
    save(OUT/"boss-assay-results.json",dict(lock=sha(OUT/"boss-assay-lock.json"),proof=pin(path),counts=counts,
          attempted=len(data),assigned=sum(s["samples"] for s in plan),summary=summary,wall_s=perf_counter()-started))
    print("terminal assays",dict(counts),flush=True)


if __name__=="__main__":
    run()
