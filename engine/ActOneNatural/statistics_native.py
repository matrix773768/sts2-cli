"""All-attempt and world-paired summaries of the two independent native panels."""
from itertools import combinations
from settings import *
from live_stats import flags,differences
def summarize(kind):
    seal=read(OUT/"sealed.json")
    names=["A",*seal[kind]]
    paths=sorted((DATA/kind).glob("*.json.gz"))
    data={a:{} for a in names};shards=[]
    seconds=0;first_start=float("inf");last_end=0
    for path in paths:
        shard=zipped(path);shards.append(assets.entry(path));seconds+=shard["seconds"]
        end=path.stat().st_mtime;first_start=min(first_start,end-shard["seconds"]);last_end=max(last_end,end)
        expected={(a,w) for a in names for w in range(shard["start"],shard["start"]+shard["n"])}
        for r in shard["rows"]:
            name,w=r["arm"],r["world"]
            expected.remove((name,w))
            assert w not in data[name] and r["fork"] is None
            assert r["split"]==("confirm" if kind=="confirm" else "milestone-development")
            picks=r["all_card_picks"]
            data[name][w]=dict(world=w,status=r["status"],boss=r["boss"],reached=r["reached"],
                steps=r["steps"],hash=r["hash"],end=r["end"],choices=len(picks),eligible=len(r["picks"]),
                changed=sum(a[1]!=a[2] for a in picks),skipped=sum(a[3] for a in picks),
                inference_ns=r["inference_ns"],unsupported=r["unsupported"])
        assert not expected
    worlds=sorted(data["A"]);assert worlds
    if kind=="confirm":
        assert len(worlds)>=8192 and set(range(CONF,CONF+8192))<=set(worlds)
        assert min(worlds)==CONF and max(worlds)<CONF+16384
    else:assert worlds==list(range(MILE,MILE+1024))
    groups={}
    for w in worlds:groups.setdefault(data["A"][w]["boss"],[]).append(w)
    results={}
    for a in names:
        assert sorted(data[a])==worlds
        rows=list(data[a].values())
        for w,row in data[a].items():
            base=data["A"][w]
            assert row["boss"]==base["boss"]
            if row["changed"]==0:
                assert all(row[k]==base[k] for k in ("hash","steps","end","status"))
        sums={k:sum(r[k] for r in rows) for k in ("choices","eligible","changed","skipped","inference_ns","unsupported")}
        total=sums["choices"]
        results[a]=dict(flags(rows),boss={b:flags([data[a][w] for w in ws]) for b,ws in groups.items()},
              decisions=sums,change_rate=sums["changed"]/total,skip_rate=sums["skipped"]/total,
              fallback_rate=1-sums["eligible"]/total,inference_ms_per_menu=sums["inference_ns"]/max(1,sums["eligible"])/1e6,
              inference_ms_per_world=sums["inference_ns"]/len(rows)/1e6,
              technical=[r for r in rows if r["status"] not in ("Boss1Clear","Death")])
    paired={}
    for b,a in combinations(names,2):
        def compare(ws):
            return differences([int(data[a][w]["status"]=="Boss1Clear")-int(data[b][w]["status"]=="Boss1Clear") for w in ws])
        paired[a+" minus "+b]=dict(compare(worlds),by_boss={k:compare(v) for k,v in groups.items()})
    index=DATA/(kind+"-index.json.gz");save(index,shards)
    save(OUT/(kind+".json"),dict(n=len(worlds),range=[worlds[0],worlds[-1]],contiguous=worlds[-1]-worlds[0]+1==len(worlds),
        index=assets.entry(index),worker_seconds=seconds,first_start_estimate=first_start,last_shard_write=last_end,arms=results,paired=paired))
if __name__=="__main__":summarize(sys.argv[1])
