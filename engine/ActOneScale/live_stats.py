"""World-paired all-attempt statistics for sealed confirmation and update-matched panels."""
import collections
import itertools
import sys
import numpy as np

from scale import ARMS, CONF, DATA, OUT, assets, read, save, zipped
from evaluate import differences

def flags(rows):
    n=len(rows)
    outcomes=collections.Counter(r["status"] for r in rows)
    clear=outcomes["Boss1Clear"]
    before=sum(not r["reached"] for r in rows)
    return dict(n=n,clears=clear,rate=clear/n,statuses=outcomes,pre_boss=before,pre_boss_rate=before/n,
                pre_boss_death=sum(r["status"]=="Death" and not r["reached"] for r in rows),
                boss_reached=n-before,conditional_clear=clear/max(1,n-before))

def summarize(kind):
    if kind=="confirm":
        arms=["A","11A-C",*ARMS]
        worlds=range(CONF,CONF+8192)
    else:
        arms=["A",*[f"{arm}@{step}" for arm in ARMS for step in (2048,4096,8192)]]
        worlds=range(4150000000,4150001024)
    data={arm:{} for arm in arms}
    shards=[]
    for p in sorted((DATA/kind).glob("*.json.gz")):
        shard=zipped(p)
        shards.append(assets.entry(p))
        for r in shard["rows"]:
            w=r["world"]
            arm=r["arm"]
            assert arm in arms and w not in data[arm] and r["fork"] is None
            assert r["split"]==("confirm" if kind=="confirm" else "milestone-development")
            actions=r["all_card_picks"]
            data[arm][w]=dict(world=w,boss=r["boss"],status=r["status"],reached=r["reached"],steps=r["steps"],hash=r["hash"],
                end=r["end"],all_choices=len(actions),eligible=len(r["picks"]),changed=sum(a[1]!=a[2] for a in actions),
                skipped=sum(a[3] for a in actions),inference_ns=r["inference_ns"],unsupported=r["unsupported"])
    assert all(set(rows)==set(worlds) for rows in data.values())
    bosses=sorted({r["boss"] for r in data["A"].values()})
    summary={}
    for arm,by_world in data.items():
        rows=list(by_world.values())
        for w,r in by_world.items():
            ref=data["A"][w]
            assert r["boss"]==ref["boss"]
            if r["changed"]==0:
                assert (r["status"],r["steps"],r["hash"],r["end"])==(ref["status"],ref["steps"],ref["hash"],ref["end"])
        sums={k:sum(r[k] for r in rows) for k in ("all_choices","eligible","changed","skipped","inference_ns","unsupported")}
        total=sums["all_choices"]
        summary[arm]=dict(flags(rows),boss={b:flags([r for r in rows if r["boss"]==b]) for b in bosses},
            decisions=sums,change_rate=sums["changed"]/total,skip_rate=sums["skipped"]/total,
            fallback_rate=(total-sums["eligible"])/total,inference_ms_per_menu=sums["inference_ns"]/max(1,sums["eligible"])/1e6,
            per_world_inference_ms=float(np.mean([r["inference_ns"]/1e6 for r in rows])),
            technical=[r for r in rows if r["status"] not in ("Death","Boss1Clear")])
    def contrast(a,b,world_set):
        return differences([int(data[a][w]["status"]=="Boss1Clear")-int(data[b][w]["status"]=="Boss1Clear") for w in world_set])
    if kind=="confirm":
        comparisons=[(b,a) for a,b in itertools.combinations(arms,2)]
    else:
        comparisons=[]
        for step in (2048,4096,8192):
            s,b,c=[f"{name}@{step}" for name in ARMS]
            comparisons.extend([(s,"A"),(b,"A"),(c,"A"),(c,s),(c,b)])
    paired={}
    for a,b in comparisons:
        paired[a+" minus "+b]=dict(contrast(a,b,worlds),by_boss={boss:contrast(a,b,[w for w in worlds if data["A"][w]["boss"]==boss]) for boss in bosses})
    index=DATA/(kind+"-index.json.gz")
    save(index,shards)
    save(OUT/(kind+".json"),dict(range=[worlds.start,worlds.stop-1],n=len(worlds),arms=summary,paired=paired,index=assets.entry(index)))
if __name__=="__main__":summarize(sys.argv[1])
