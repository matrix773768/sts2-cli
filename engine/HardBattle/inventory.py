"""Index the exact first 65,536 fights used by REP-12H V training, in recorded order."""
from collections import Counter, defaultdict

from hard_paths import ASSET, FIRST, MAX_WORLDS, OUT, RAW, REPO, bind, clock, delta, read, save, sha

COUNT = 65536
BATCH = 160
UPDATES = (2048,4096,8192,12288,16384)


def main():
    begin=clock()
    source=REPO/"experiments/m1-rep-12h-night/v-v_train-65536.json"
    dataset=read(source)
    protocol=read(REPO/"experiments/m1-rep-12h-night/protocol.json")
    assert dataset["complete"] and dataset["target"]==COUNT
    start,n=protocol["splits"]["v_train"]
    assert start+n<=FIRST
    inds=defaultdict(list)
    summaries={}
    assets=[]
    seen=0
    smaller=defaultdict(lambda:dict(fights=0,boundaries=0,worlds=set()))
    for part in dataset["files"]:
        asset=part["data"]
        assert part["verified"] and part["teacher"]==dataset["teacher"] and part["value"]==dataset["value"]
        assert sha(ASSET/asset["path"])==asset["sha256"]
        assets.append(asset)
        for world_idx,w in enumerate(read(ASSET/asset["path"])):
            seed=w["world"]
            assert start<=seed<start+n and not FIRST<=seed<FIRST+MAX_WORLDS
            for fight_idx,f in enumerate(w["settled"]):
                room=f["room"] if f["room"] in ("Elite","Boss") else "Ordinary"
                loss=f["entry"]-f["hp"]
                deck=[w["cards"][i] for i in f["deck"]]
                kinds=Counter(c["kind"] for c in deck)
                construction=dict(cards=dict(kinds),upgraded=sum(c["level"]>0 for c in deck),
                                  relics=f["before"][2],potions=f["before"][3])
                rounds=Counter()
                labels=Counter()
                for _,c in f["cs"]:
                    rounds[c["round"]]+=1
                    labels[c["hp"]-f["hp"]]+=1
                row=dict(world=seed,world_index=world_idx,fight_index=fight_idx,source=len(assets)-1,
                         room=f["room"],enc=f["enc"],floor=f["floor"],hp=f["hp"],entry=f["entry"],
                         entry_step=f["entry_step"],loss=loss,win=f["win"],potions=f["potions"],
                         deck_size=len(deck),construction=construction,rounds=dict(rounds),labels=dict(labels))
                inds[room].append(row)
                seen+=1
                if seen<=16384:
                    stats=smaller[room]
                    stats["fights"]+=1
                    stats["boundaries"]+=sum(rounds.values())
                    stats["worlds"].add(seed)
                if seen==COUNT:
                    break
            if seen==COUNT:
                break
        if seen==COUNT:
            break
    assert seen==COUNT
    volumes={}
    for room,rows in inds.items():
        hist=defaultdict(Counter)
        deaths=0
        worlds=set()
        for r in rows:
            deaths+=not r["win"]
            worlds.add(r["world"])
            hist["encounters"].update([r["enc"]])
            hist["floor"].update([r["floor"]])
            hist["entry_hp"].update([r["entry"]])
            hist["end_hp"].update([r["hp"]])
            hist["deck_size"].update([r["deck_size"]])
            hist["upgrade_count"].update([r["construction"]["upgraded"]])
            for name in ("cards","relics","potions"):
                v=r["construction"][name]
                if name=="cards":
                    hist["card_copies"].update(v)
                hist[name].update(set(map(str,v)))
            hist["loss"].update([r["loss"]])
            hist["rounds"].update(r["rounds"])
            hist["labels"].update(r["labels"])
        labels=hist["labels"]
        boundaries=sum(labels.values())
        index=RAW/"inventory"/f"{room}.json.gz"
        save(index,dict(manifest=sha(source),sources=assets,rows=rows))
        summaries[room]=dict(fights=len(rows),worlds=len(worlds),boundaries=boundaries,deaths=deaths,
                     mean_net_loss=sum(r["loss"] for r in rows)/len(rows),
                     mean_label=sum(k*v for k,v in labels.items())/boundaries,
                     mean_potions=sum(r["potions"] for r in rows)/len(rows),
                     histograms={k:dict(v) for k,v in hist.items()},index=bind(index),
                     historical_batch=BATCH,presentations=[dict(updates=n,draws=BATCH*n,passes=BATCH*n/boundaries)
                                                           for n in UPDATES])
        s=smaller[room]
        volumes[room]={"16384":dict(fights=s["fights"],worlds=len(s["worlds"]),boundaries=s["boundaries"],
                                   passes_4096=BATCH*4096/s["boundaries"]),
                       "65536":dict(fights=len(rows),worlds=len(worlds),boundaries=boundaries,
                                   passes_4096=BATCH*4096/boundaries)}
    world_count=len({r["world"] for z in inds.values() for r in z})
    boundary_count=sum(x["boundaries"] for x in summaries.values())
    fit=read(source.with_name("v-fit-65536.json"))
    assert (world_count,boundary_count)==(fit["worlds"],fit["C"])
    save(OUT/"inventory.json",dict(source=source.relative_to(REPO).as_posix(),source_sha256=sha(source),
          assets=len(assets),count=seen,source_worlds=world_count,
          boundary_count=boundary_count,rooms=summaries,
          volumes=volumes,cost=delta(begin,clock()),sample_rule="exact manifest prefix, identical to value_fit.load"))
    print({r:(x["fights"],x["boundaries"]) for r,x in summaries.items()},flush=True)


if __name__=="__main__":
    main()
