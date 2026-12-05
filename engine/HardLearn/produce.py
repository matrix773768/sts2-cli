"""Collect new balanced A32 or O96 experience with the frozen old C."""
import argparse
from collections import Counter

from design import protocol
from engine_eval import new_entries,pool_run
from learn_paths import OUT,RAW,ROOMS,clock,delta,pinned,read,save


def main(budget,n):
    assert n%8==0 and 8<=n<=8192
    plan=protocol()
    start=clock()
    entries,stamp=new_entries("train")
    by_room={r:[e for e in entries if e["job"]["room"]==r] for r in ROOMS}
    quota={r:{(x["seed"],x["offset"]) for x in read(OUT/"train-panel.json.gz")["panels"][r][:n]}
           for r in ROOMS}
    entries=[e for e in entries if (e["job"]["seed"],len(e["job"]["prefix"])) in quota[e["job"]["room"]]]
    assert len(entries)==2*n and all(len(x)==8192 for x in by_room.values())
    ledger=OUT/(f"train-{budget}.json" if n==8192 else f"train-{budget}-smoke-{n}.json")
    identity=dict(protocol=plan,panel=stamp,budget=budget,teacher="old C",n=n)
    if ledger.exists():
        assert read(ledger)["identity"]==identity
        return
    shards,cost=pool_run(RAW/"experience"/ledger.stem,identity,entries,budget)
    counts={r:Counter() for r in ROOMS}
    worlds={r:set() for r in ROOMS}
    for pin in shards:
        for row in read(pinned(pin))["records"]:
            room=row["room"]
            counts[room].update(attempted=1,verified=int(row["verified"]),pending=int(not row["verified"]))
            counts[room][row["status"]]+=1
            if row["verified"]:
                counts[room].update(fights=1,C=len(row["C"]),deaths=int(not row["win"]),
                                    net_loss=row["entry"]-row["hp"])
            worlds[room].add(row["seed"])
    assert all(counts[r]["attempted"]==n for r in ROOMS)
    save(ledger,dict(identity=identity,teacher_budget=budget,files=shards,blocks=len(shards),complete=True,cost=cost,
                     total=delta(start,clock()),counts={r:dict(counts[r],worlds=len(worlds[r])) for r in ROOMS}))
    print(budget,counts,cost,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("budget",choices=("A32","O96"))
    parser.add_argument("--per-room",type=int,default=8192)
    args=parser.parse_args()
    main(args.budget,args.per_room)
