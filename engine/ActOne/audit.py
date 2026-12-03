"""Frozen-action prefix parity, candidate alignment, and file-level genealogy index."""
import collections
from produce import DATA, OUT, START, assets, produce, save, split, zipped
def frozen_parity():
    start=4110100000
    produce("parity",start,16)
    result=zipped(DATA/"parity"/f"{start}.json.gz")["rows"]
    checks=[]
    for i,r in enumerate(result):
        original=zipped(assets.resolve(f"experiment-logs/rep10a1-v1/dev-observed/u5313/{i:03}.json.gz"))
        detail=original["detail"][:r["steps"]]
        h=0
        for x in detail:h=((h<<7)|(h>>57))%(1<<64)^x["native"]
        passed=1 in original["pass"]
        assert len(detail)==r["steps"] and h==r["hash"] and (r["status"]=="Boss1Clear")==passed
        assert r["status"]==("Boss1Clear" if passed else original["status"])
        if passed:assert detail[-1]["enc"][2]==1 and detail[-1]["after"]["phase"]!="Combat"
        checks.append(dict(world=r["world"],steps=r["steps"],fingerprint=f"{h:016x}",status=r["status"]))
    save(OUT/"frozen-parity.json",checks)
def index():
    entries=[];groups=[];worlds=set();dist=collections.defaultdict(collections.Counter);stats=collections.Counter()
    for p in sorted((DATA/"natural").glob("*.gz")):
        data=zipped(p);entry=assets.entry(p);c=collections.Counter()
        for r in data["rows"]:
            w=r["world"];part=r["split"];is_cf=r["fork"] is not None
            assert part==split(w)
            c["branches" if is_cf else "worlds"]+=1
            dist[part]["CF/"+r["status"] if is_cf else r["status"]]+=1
            if not is_cf:
                assert w not in worlds;worlds.add(w);menus={z["step"]:z for z in r["rows"]}
                c["decisions"]+=len(menus);stats["unsupported"]+=r["unsupported"]
                stats["eligible"]+=len(r["picks"]);stats["missing_post"]+=sum("post" not in z for z in menus.values())
                actual=r;root=None
            else:
                step,i,b=r["fork"];z=menus[step]
                assert w==actual["world"] and b["base"]==z["action"]
                if root is None:
                    root=dict(world=w,ancestor_world=w,step=step,floor=z["pre"]["floor"],boss=z["pre"]["boss"],split=part,
                              actions=z["menu"],baseline=z["action"],outcomes={},source=p.name)
                    c["groups"]+=1;groups.append(root)
                assert str(i) not in root["outcomes"]
                root["outcomes"][str(i)]=r["status"]
                if i==z["action"]:assert (r["status"],r["end"],step+r["steps"])==(actual["status"],actual["end"],actual["steps"])
        entries.append(entry|dict(c,seconds=data["seconds"],first=data["start"],last=data["start"]+data["n"]-1))
    assert worlds==set(range(START,START+16384))
    assert len({g["world"] for g in groups})==len(groups)
    assert all(len(g["outcomes"])==len(g["actions"]) for g in groups)
    save(OUT/"data-index.json",dict(shards=entries,partition_counts=dist,decisions=sum(x["decisions"] for x in entries),
        projection=stats,groups=len(groups),worlds=len(worlds),branches=sum(x.get("branches",0) for x in entries)))
    gp=DATA/"counterfactual-index.json.gz";save(gp,groups);save(OUT/"counterfactual-index.json",assets.entry(gp))
if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True);frozen_parity();index()
