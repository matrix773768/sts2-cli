"""Recover public candidate inputs from original, FULL-verified card prefixes."""
from rl2_env import OLD,ONE,PREV,JOB,read,save,pin,open_pin,ASSET,active
from rl_backend import JOB as ZERO
from rl_natural import request_for
from rl_policy import public_request
from native22 import p,Proof
from paths22 import configure
from collections import Counter
from time import perf_counter
from hashlib import sha256
import gzip
import orjson

ROOT=JOB/"long"
HIVE=read(ASSET/"experiment-logs/rep23-rank-1/plan-v1/plan.json")["proof"]
COLUMNS=("gold","belt","deck","hp","max","potions","relics","act","floor","monster_visits","elite_visits")
OUTCOMES=("reach2","clear2","progress")


def natural(record):
    w=record["world"]
    assert record["verified"] and record["reward_replayed"]
    y=[int(any(f["boss"]==2 for f in w["settled"])),int(record["status"]=="Boss2Clear"),record["reward"]["R"][0]]
    steps={r["step"]:r for r in record["model_requests"] if r["kind"]=="card" and r["reason"]=="sample"}
    for row in w["rows"]:
        if row["step"] in steps:
            d=steps[row["step"]]
            yield public_request(request_for(w,row)),w["tape"],[dict(action=row["action"],y=y,prob=d["behavior_p"])]


def roots(record):
    ws=record["worlds"]
    w=ws[0]
    if not w["resolved"]:
        return
    for k,req in record["inputs"].items():
        if req["decision"]["kind"]!="card":
            continue
        step=int(k)
        alt=[a for a in ws[1:] if a["intervention"]["step"]==step]
        if not alt or any(not a["resolved"] for a in alt):
            continue
        options=[]
        for a in [w,*alt]:
            assert a["full"] and a["tape"][:step]==w["tape"][:step]
            y=[a["metrics"].get("reach2",0),a["metrics"]["clear2"],a["ledger"]["F"]+a["ledger"]["B"]]
            options.append(dict(action=a["tape"][step],y=y))
        assert len({o["action"] for o in options})==len(options)
        yield req,w["tape"],options


def collect(lab,folder,dest,manifest,version):
    if dest.exists():
        return read(dest)["stats"]
    stats=Counter()
    samples=[]
    plan=read(folder/"plan.json")
    for j,seed in enumerate(plan["seeds"]):
        if j%128==0:
            active()
            print(folder.name,j,len(samples),flush=True)
        ref=read(folder/f"{seed}.receipt.json")["file"]
        assert ref["sha256"]==manifest[ref["path"]]
        record=orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))
        assert record["seed"]==seed and record["spec"]==plan["spec"]
        stats["seeds"]+=1
        if version==0 and not record.get("reward_replayed"):
            stats["unresolved"]+=1
            continue
        for req,tape,options in (natural(record) if version==0 else roots(record)):
            s=req["public"]
            opts=req["decision"]["candidates"]
            if (len(opts)!=4 or [o["id"] for o in opts]!=[0,1,2,3] or
                    "None" not in req["legal"][3] or opts[3]["projection"]["deck"]!=s["deck"]):
                stats["nonstandard"]+=1
                continue
            if any(o["projection"]["deck"][:-1]!=s["deck"] for o in opts[:3]):
                stats["impure"]+=1
                continue
            step=req["step"]
            hit,=lab.check([p.full(seed,outer_inspect=tape[:step])])
            inspected=hit["outer_inspect"]
            assert "source" in inspected,(list(inspected),str(inspected)[:320])
            src=inspected["source"]
            assert inspected["public"]["legal"]==req["legal"]
            assert all(src[k]==s[k] for k in COLUMNS)
            assert src["ascension"]==10 and (s["act"]==1 or (src["region"]=="HIVE" and src["weak_limit"]==2))
            if any(any(o["projection"][field]!=src[field] for field in ("belt","hp","max","gold","potions","potion_slots","relics")) for o in opts):
                stats["resource_change"]+=1
                continue
            assert options[0]["action"]==tape[step]
            samples.append(dict(seed=seed,request=req,outcomes=options,pool=inspected["pool"],
                region=src["region"],origin=ref["sha256"]))
            stats["act"+str(s["act"])]+=1
    save(dest,dict(plan=pin(folder/"plan.json"),version=version,stats=stats,rows=samples))
    return stats


def main():
    started=perf_counter()
    configure(ROOT/"prefix")
    verifier=Proof(open_pin(HIVE),False)
    totals={}
    try:
        for version,origin,code,blocks in [(1,PREV,ONE,[f"wave{g}-{b}" for g in (1,2) for b in range(4)]),
                                          (0,ZERO,OLD,["train-1"])]:
            manifest={r["path"]:r["sha256"] for r in read(code/"external-index.json.gz")}
            for name in blocks:
                dest=ROOT/f"{name}.json.gz"
                stats=collect(verifier,origin/"panels"/name,dest,manifest,version)
                totals[name]=dict(stats=stats,file=pin(dest))
                print(name,stats,flush=True)
    finally:
        verifier.close()
    save(ROOT/"data.json",dict(sources=totals,inspection=HIVE,outcomes=OUTCOMES,wall_s=perf_counter()-started))


if __name__=="__main__":
    main()
