"""Regress the strided RANK-1 Old worlds, decoding only their historical arm."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gc
import hashlib
import zlib

import orjson

from audit_analysis import ORIGINS, compare, get_arm, read_shard
from audit_entry import ASSET, ROOT, output, pin, read, save
from audit_stats import ARM, LABELS, SEED


def old_entry(ref,seed):
    path=ASSET/ref["path"]
    packed=path.read_bytes()
    assert hashlib.sha256(packed).hexdigest()==ref["sha256"],path
    data=zlib.decompress(packed,31)
    rows=list(SEED.finditer(data))
    i=next(i for i,r in enumerate(rows) if int(r[1])==seed)
    until=rows[i+1].start()-2 if i+1<len(rows) else len(data)-1
    assert data[until-2:until]==b"}}"
    arms=list(ARM.finditer(data,rows[i].end(),until))
    j=next(j for j,a in enumerate(arms) if LABELS[a[1]]=="official")
    end=arms[j+1].start()-1 if j+1<len(arms) else until-2
    return orjson.loads(data[arms[j].end()-1:end])


def part(task):
    ref,by_seed,check=task
    results=[]
    for row in read_shard(ASSET/ref["path"],ref["sha256"]):
        seed=row["seed"]
        original=by_seed[seed]
        old=old_entry(original,seed)
        if check:
            full=read_shard(ASSET/original["path"],original["sha256"])
            assert old==get_arm(next(r for r in full if r["seed"]==seed),"official")
        results.append(dict(seed=seed,arm="official",**compare(old,get_arm(row,"official"))))
    return results


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--workers",type=int,default=3)
    cli.add_argument("--outer4-run",default="latest-outer4")
    cli.add_argument("--act2-run",default="latest-act2")
    args=cli.parse_args()
    runs={"outer4":args.outer4_run,"act2":args.act2_run}
    final={}
    with ProcessPoolExecutor(max_workers=args.workers,initializer=gc.disable) as pool:
        for panel in ORIGINS:
            label=runs[panel]
            candidate=ROOT/label/"result.json"
            original={s:p["raw"] for p in read(ORIGINS[panel])["parts"] for s in p["seeds"]}
            tasks=[(p["raw"],{s:original[s] for s in p["seeds"]},i in {0,31})
                   for i,p in enumerate(read(candidate)["parts"])]
            results=[]
            for n,found in enumerate(pool.map(part,tasks),1):
                results.extend(found)
                if n%8==0 or n==len(tasks):
                    print(label,n,len(tasks),flush=True)
            assert len(results)==128 and len({r["seed"] for r in results})==128
            counts,evidence=Counter(),Counter()
            for r in results:
                category=("equal" if r["equal"] else "different") if r["resolved"] else "unresolved"
                counts[f"official/{category}"]+=1
                if r["resolved"]:
                    counts[f'official/{int(r["old_clear"])}->{int(r["new_clear"])}']+=1
                    evidence.update(r["evidence"])
                    if r["first"]:
                        counts[f'official/first/{r["first"]}']+=1
            path=output()/f"{label}-pairs.json.gz"
            save(path,results)
            final[label]=dict(counts=dict(counts),evidence=dict(evidence),pairs=pin(path))
    save(output()/"summary.json",dict(compares=final))


if __name__=="__main__":
    main()
