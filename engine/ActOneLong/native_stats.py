"""Summarize complete common worlds. Public labels may point to a single set of native rollouts."""
from itertools import combinations
from contract import *
from live_stats import flags,differences
def summarize(kind):
    seal=read(OUT/"sealed.json");aliases=seal["groups"][kind];unique=set(aliases.values())
    data={k:{} for k in unique};shards=[];seconds=0;start=float("inf")
    first,n=(CONF,16384) if kind=="confirm" else (MILE,1024)
    worlds=list(range(first,first+n))
    for p in sorted((DATA/kind).glob("*.json.gz")):
        d=zipped(p);shards.append(assets.entry(p));seconds+=d["seconds"]
        start=min(start,p.stat().st_mtime-d["seconds"])
        expected={(w,k) for w in range(d["start"],d["start"]+d["n"]) for k in unique}
        for r in d["rows"]:
            uid,w=r["arm"],r["world"];expected.remove((w,uid))
            assert w not in data[uid] and r["fork"] is None
            assert r["split"]==("confirm" if kind=="confirm" else "milestone-development")
            pick=r["all_card_picks"];eligible=r["picks"]
            data[uid][w]=dict(world=w,boss=r["boss"],status=r["status"],reached=r["reached"],steps=r["steps"],
                hash=r["hash"],end=r["end"],choices=len(pick),eligible=len(eligible),changed=sum(x[1]!=x[2] for x in pick),
                skipped=sum(x[3] for x in pick),unsupported=r["unsupported"],inference_ns=r["inference_ns"])
        assert not expected
    assert len(shards)==n//8 and all(sorted(v)==worlds for v in data.values())
    reference=data[next(iter(aliases.values()))];bosses={}
    for w in worlds:bosses.setdefault(reference[w]["boss"],[]).append(w)
    assert len(bosses)==6
    summaries={}
    for uid,by_world in data.items():
        rows=list(by_world.values())
        for w,r in by_world.items():
            assert r["boss"]==reference[w]["boss"]
            if not r["changed"] and not reference[w]["changed"]:
                assert all(r[k]==reference[w][k] for k in ("status","end","steps","hash"))
        totals={k:sum(v[k] for v in rows) for k in ("choices","eligible","changed","skipped","inference_ns","unsupported")}
        count=totals["choices"];eligible=totals["eligible"]
        summaries[uid]=dict(flags(rows),decisions=totals,boss={b:flags([by_world[w] for w in ws]) for b,ws in bosses.items()},
            reach_rate=sum(r["reached"] for r in rows)/n,change_rate=totals["changed"]/count,skip_rate=totals["skipped"]/count,
            fallback_rate=(count-eligible)/count,inference_ms_menu=totals["inference_ns"]/max(1,eligible)/1e6,
            inference_ms_world=totals["inference_ns"]/n/1e6,technical=[r for r in rows if r["status"] not in ("Death","Boss1Clear")])
    def contrast(a,b,ws):
        l=data[aliases[a]];r=data[aliases[b]]
        return differences([int(l[w]["status"]=="Boss1Clear")-int(r[w]["status"]=="Boss1Clear") for w in ws])
    pairs={f"{a} minus {b}":dict(contrast(a,b,worlds),by_boss={z:contrast(a,b,ws) for z,ws in bosses.items()})
           for b,a in combinations(aliases,2)}
    index=DATA/(kind+"-index.json.gz");save(index,shards)
    save(OUT/(kind+".json"),dict(n=n,range=[first,first+n-1],aliases=aliases,actual_runs=n*len(unique),
        arms={a:summaries[k] for a,k in aliases.items()},paired=pairs,index=assets.entry(index),
        worker_seconds=seconds,earliest_estimated_start=start))
if __name__=="__main__":summarize(sys.argv[1])
