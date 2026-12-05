"""Produce source-disjoint, independently replayed settled ordinary O96 experience."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter, time

from act_native import ActWorkers, ORDINARY_QUOTA, WORLDS, freeze_worlds, run_shards, source_pins
from night_paths import OUT, RAW, cutoff, save, seal, sha


def project(world, _used, proof):
    rows = []
    for f in world["settled"]:
        if f["room"] in ("Elite","Boss"):
            continue
        deck = [world["cards"][i] for i in f["deck"]]
        assert all(b["phase"]=="PlayerTurnStart" and b["terminal"] is not True for _,b in f["cs"])
        rows.append(dict(room=f["room"],enc=f["enc"],floor=f["floor"],offset=f["entry_step"],
                         hp=int(f["hp"]),entry=f["entry"],win=f["win"],potions=f["potions"],deck=deck,
                         steps=f["actions"],C=f["cs"],verified=True))
    return dict(ordinary=rows, tape=world["tape"], proof=proof)


def run(quota, lanes, pilot):
    freeze_worlds()
    assets=source_pins()
    start, worlds=WORLDS["N4-ordinary"]
    if pilot:
        start += worlds-16
        worlds=16
    title = "ordinary-pilot" if pilot else "ordinary"
    folder=RAW/"value"/title
    output=OUT/"value"/title
    identity=seal(output/"contract.json",dict(
        split="train", start=start, max_worlds=worlds, quota=quota,
        selection="naturally settled non-Elite non-Boss fights, seed then physical order, includes deaths",
        asset=assets, labels="entry C HP minus real settled HP; independent whole tape proof", budget=96))
    accepted=[]
    count=Counter()
    encountered=set()
    begin=perf_counter()
    for a in range(start,start+worlds,192):
        if time()+55 >= cutoff("value_safe"):
            break
        workers=ActWorkers("old-O96",assets)
        block=list(range(a,min(a+192,start+worlds)))
        for ref, shard in run_shards(workers,block,folder,lanes=lanes,stop=cutoff("value_safe"),project=project):
            selection=[]
            for root in shard["rows"]:
                count["assigned"]+=1
                count[root["status"]]+=1
                for i,f in enumerate(root.get("ordinary",[])):
                    if count["verified"]==quota:
                        count["beyond_quota"]+=1
                        continue
                    count["verified"]+=1
                    count["C"]+=len(f["C"])
                    count["deaths"]+=not f["win"]
                    count[f["room"]]+=1
                    encountered.add(root["seed"])
                    selection.append([root["seed"],i])
            if selection:
                accepted.append(dict(path=ref.relative_to(RAW).as_posix(),sha256=sha(ref),positions=selection))
        record=dict(contract=identity,files=accepted,counts=dict(count),worlds=len(encountered),
                    seconds=perf_counter()-begin, quota=quota, reached=count["verified"]==quota)
        save(output/"index.json",record)
        print("Ordinary", count["verified"], "C", count["C"], "worlds",len(encountered),flush=True)
        if count["verified"]==quota:
            return


if __name__ == "__main__":
    parser=ArgumentParser()
    parser.add_argument("--pilot",action="store_true")
    parser.add_argument("--lanes",type=int,default=9)
    args=parser.parse_args()
    run(32 if args.pilot else ORDINARY_QUOTA,args.lanes,args.pilot)
