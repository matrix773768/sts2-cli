"""First estimate on closed root shards. Unchecked duplicates are not counted as B."""
from rp_classify5 import *


def forecast():
    gate(500000000)
    protected=read(SOURCE)
    hold=set(protected["paths"])|set(protected["checks"])
    rebuilt=read(CACHE_PROOF)["files"]
    roots=sorted(DEST.glob("*.done.json"))
    cuts={}
    totals=Counter()
    groups=Counter()
    levels=Counter()
    sample={}
    reasons=Counter()
    sections=Counter()
    for p in roots:
        meta=read(p)
        root=p.name.removesuffix(".done.json")
        path=DEST/(root+".jsonl.gz")
        assert sha(path)==meta["sha256"]
        cuts[root]=pin(p)
        with gzip.open(path,"rb") as f:
            for b in f:
                x=orjson.loads(b)
                loc,v,i,n,l,alloc,attr,t=x
                if n>1:
                    totals["excluded_names"]+=1
                    continue
                key,depth=buckets(loc)
                typ=kind(loc)
                grade,why=reason(x,key,depth,typ,hold,set(),{},set(),set(),rebuilt)
                if meta["gaps"]:
                    grade,why="P","unresolved"
                tag="/".join((grade,why,key,typ))
                levels[grade]+=alloc
                totals.update(dict(logical=l,physical=alloc,files=1))
                groups[key]+=alloc
                sections[tag]+=alloc
                reasons[why]+=alloc
                if tag not in sample or sample[tag][0]<alloc:
                    sample[tag]=(alloc,loc)
        gate(210000000)
    print(len(cuts),levels,totals,flush=True)
    print(put5(CONTROL/"preliminary.json.gz",dict(at=now().isoformat(),shards=cuts,
             levels=levels,totals=totals,rules=sha(HERE/"rp_classify5.py"),groups=groups,reasons=reasons,
             sample=sample,sections=sections)))


if __name__=="__main__":
    forecast()
