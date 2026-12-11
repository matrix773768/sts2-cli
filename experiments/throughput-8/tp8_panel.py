"""Freeze natural Act II ordinary entries by ancestor without using outcomes."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from time import perf_counter, process_time

from tp8_build import ASSET, ROOT, open_pin, pin, read, save

LOG=ASSET/"experiment-logs"
FIXED=LOG/"throughput-0/panel/panel.json"
HELD=LOG/"throughput-1/holdout-panel/panel.json"
CAPACITY=LOG/"throughput-1.1/freeze-extension/panel.json.gz"
ACT2=LOG/"rep22-act2-0/confirm-v1"
PILOT=LOG/"rep22-act2-0/pilot-v2"
RANK1=LOG/"rep23-rank-1/natural-v1"
ORDINARY={"Weak","Normal","Ordinary"}
INVENTORY=("deck","instances","relics","native_counters","potions","potion_slots","belt","hp","max",
           "gold","act","floor","boss","ascension")


def ordering(namespace,*keys):
    return sha256("/".join(map(str,("tp8-v1",namespace,*keys))).encode()).digest()


def roster(shard):
    ref, arm = shard
    cpu=process_time()
    raw=read(open_pin(ref))
    result=[]
    exclusions=Counter()
    for record in (raw if isinstance(raw,list) else [raw]):
        packet=record["arms"][arm]
        assert packet["verified"] and packet["verification"]=="FULL", record["seed"]
        world=packet["world"]
        seed=record["seed"]
        steps={e["step"]:e for e in world["ov_fights"] if e["entry"]["act"]==2 and e["room"] in ORDINARY}
        outside={e["step"]:e for e in world["rows"] if e["step"]+1 in steps}
        available=[]
        for fight in world["settled"]:
            step=fight["entry_step"]
            if step not in steps or step-1 not in outside:
                continue
            e=steps[step]
            prev=outside[step-1]
            if not prev["menu"][prev["action"]].startswith("Move {"):
                continue
            current=e["entry"]
            if fight["enc"]!=e["enc"] or fight["room"]!=e["room"] or min(fight["entry"],current["hp"])<=0:
                exclusions["source_identity_or_entry_hp_disagrees"]+=1
                continue
            assert current["ascension"]==10 and len(world["tape"][:step])==step
            available.append((step,e,fight,current))
        if not available:
            continue
        # All eligible entries have equal priority under this prespecified hash.
        step,e,fight,current=min(available,key=lambda item:ordering("entry",seed,item[0]))
        prefix=world["tape"][:step]
        query=dict(tp8_natural=True,act2_standard=True,prefix=prefix,enc=e["enc"],floor=e["floor"],room=e["room"],hp="actual",rep22_progress=True)
        # Historical settlement is retained for provenance. It does not enter eligibility or ranking.
        historic={k:fight[k] for k in ("hp","win","entry","potions","before","after")}
        historic["actions"]=[step[1:] for step in fight["actions"]]
        result.append(dict(act=2,tier="N",kind="natural_actual_hp",option=None,scenario=dict(encounter=e["enc"],mode="actual",key=None),
            menu=dict(seed=seed,tape=prefix),source={k:current[k] for k in INVENTORY},study_query=query,
            historical=historic,provenance=dict(shard=ref,arm=arm,step=step),eligible_entries=len(available)))
    return result,exclusions,process_time()-cpu


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("--count",type=int,default=1024)
    cli.add_argument("--workers",type=int,default=8)
    cli.add_argument("--smoke",action="store_true")
    args=cli.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    assert (1<=args.count<=12) if args.smoke else args.count>=1024
    start=perf_counter()
    excluded={row["menu"]["seed"] for path in (FIXED,HELD) for row in read(path)["cases"]}
    excluded.update(r["menu"]["seed"] for menu in read(CAPACITY)["menus"] for r in menu["group"])
    a=read(ACT2/"result.json")
    b=read(RANK1/"result.json")
    spare=read(PILOT/"result.json")
    assert a["completed"]==1024 and b["completed"]==512 and b["passed"]
    assert spare["completed"]==64
    shards=[(x["raw"],"Legacy-A2") for x in a["parts"]]+[(x["world"],"Old") for x in b["records"]]
    shards+= [(x["raw"],"Legacy-A2") for x in spare["parts"]]
    if args.smoke:
        shards=shards[:16]
    cases=[]
    exclusions=Counter()
    worker_cpu=0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for index,(rows,rejected,cpu) in enumerate(pool.map(roster,shards,chunksize=4),1):
            cases.extend(rows)
            exclusions.update(rejected)
            worker_cpu+=cpu
            if index%128==0:
                print(index,"authenticated shards",len(cases),"candidate ancestors",flush=True)
    distinct={r["menu"]["seed"]:r for r in cases if r["menu"]["seed"] not in excluded}
    assert len(distinct)==sum(r["menu"]["seed"] not in excluded for r in cases)
    chosen=sorted(distinct.values(),key=lambda row:(row["historical"]["entry"]==row["source"]["hp"] if args.smoke else False,
                                                   "/pilot-v2/" in row["provenance"]["shard"]["path"],
                                                   ordering("panel",row["menu"]["seed"])))[:args.count]
    assert len(chosen)==args.count,(len(cases),len(distinct))
    for id,row in enumerate(chosen):
        row["id"]=id
    frozen=read(FIXED)
    study=ROOT/args.name
    study.mkdir(exist_ok=False)
    save(study/"panel.json.gz",dict(cases=chosen, policy=frozen["policy"],binary=frozen["binary"],proof=frozen["proof"],
        kind="natural_actual_hp",definition=dict(window="Act II ordinary map entries",frozen_limits=dict(hp=-0.5,death=0.01),
            risk="entry HP <=20; secondary <=35% of native max HP",rank_namespace="tp8-v1",one_per_seed=True),
        upstream=[pin(p) for p in (FIXED,HELD,CAPACITY,ACT2/"result.json",RANK1/"result.json",PILOT/"result.json")],
        eligible=len(distinct),excluded=len(excluded),sources=dict(Counter(r["provenance"]["arm"] for r in chosen)),
        encounters=dict(Counter(r["study_query"]["enc"] for r in chosen)),admission_exclusions=dict(exclusions),
        offline_cpu_s=worker_cpu,wall_s=perf_counter()-start))
    print(len(chosen),"natural actual-HP entries",len(distinct),"eligible distinct seeds",flush=True)


if __name__=="__main__":
    main()
