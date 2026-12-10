"""Recheck compact versus inline native settlement cards against their dictionaries."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gc
import hashlib
from time import sleep
import zlib

import orjson

from audit_analysis import ORIGINS, ORDER, compare, read_shard, settled_contents
from audit_entry import ASSET, ROOT, output, pin, read, save
from audit_stats import ARM, LABELS, SEED, TERMINAL


REFERENCES={"forward-v1":ORIGINS["outer4"], "reverse-v2":ORIGINS["act2"],
            "latest-outer4":ORIGINS["outer4"], "latest-act2":ORIGINS["act2"],
            "stock-smoke":ROOT/"forward-v1/result.json"}


def unpack(ref):
    path=ASSET/ref["path"]
    packed=path.read_bytes()
    assert hashlib.sha256(packed).hexdigest()==ref["sha256"],path
    data=zlib.decompress(packed,31)
    bounds={}
    seeds=list(SEED.finditer(data))
    for i,s in enumerate(seeds):
        end=seeds[i+1].start()-2 if i+1<len(seeds) else len(data)-1
        assert data[end-2:end]==b"}}"
        arms=list(ARM.finditer(data,s.end(),end))
        for j,a in enumerate(arms):
            stop=arms[j+1].start()-1 if j+1<len(arms) else end-2
            bounds[int(s[1]),LABELS[a[1]]]=(a.end()-1,stop)
    return data,bounds


def settlements(data, bounds, stop):
    start,end=bounds
    field=data.index(b'"cards":',start,end)
    cards=orjson.loads(data[field+len(b'"cards":'):data.index(b',"end":',field,end)])
    field=data.index(b'"settled":',field,end)
    boundary=TERMINAL.search(data,field,end)
    assert boundary is not None
    fights=orjson.loads(data[field+len(b'"settled":'):boundary.start()])
    return settled_contents(dict(cards=cards,settled=fights),stop)


def validate_block(work):
    old_pin,parts=work
    original,old_bounds=unpack(old_pin)
    rows=[]
    for _,(raw,tasks) in parts.items():
        updated,new_bounds=unpack(raw)
        for row in tasks:
            key=(row["seed"],row["arm"])
            left=settlements(original,old_bounds[key],row["old_steps"])
            right=settlements(updated,new_bounds[key],row["new_steps"])
            if left==right:
                other={k:v for k,v in row["differences"].items() if k!="settlement"}
                first=min(other,key=lambda k:(other[k]["step"],ORDER.index(k))) if other else None
                rows.append(row | dict(differences=other,first=first,equal=not other,settlement_representation=True))
            else:
                a,b=old_bounds[key]
                c,d=new_bounds[key]
                recalculated=compare(orjson.loads(original[a:b]),orjson.loads(updated[c:d]))
                assert "settlement" in recalculated["differences"]
                rows.append(dict(seed=row["seed"],arm=row["arm"],**recalculated))
    return rows


def index(path):
    return {s:p["raw"] for p in read(path)["parts"] for s in p["seeds"]}


def normalize(label, rows, pool):
    old=index(REFERENCES[label])
    new=index(ROOT/label/"result.json")
    groups={}
    for row in rows:
        if row["resolved"] and "settlement" in row["differences"]:
            a,b=old[row["seed"]],new[row["seed"]]
            _,parts=groups.setdefault(a["path"],(a,{}))
            _,items=parts.setdefault(b["path"],(b,[]))
            items.append(row)
    results={(r["seed"],r["arm"]):r for xs in pool.map(validate_block,groups.values()) for r in xs}
    return [results.get((r["seed"],r["arm"]),r) for r in rows]


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("sources",nargs="+")
    cli.add_argument("--workers",type=int,default=4)
    args=cli.parse_args()
    final={}
    with ProcessPoolExecutor(max_workers=args.workers,initializer=gc.disable) as pool:
        for source in args.sources:
            path=ROOT/source/"summary.json"
            while not path.is_file():
                if list((path.parent/"jobs").glob("*.json")):
                    raise FileNotFoundError(path)
                sleep(1)
            for label,result in read(path)["compares"].items():
                ref=result["pairs"]
                rows=normalize(label,read_shard(ASSET/ref["path"],ref["sha256"]),pool)
                counts=Counter()
                for r in rows:
                    arm=r["arm"]
                    outcome=("equal" if r["equal"] else "different") if r["resolved"] else "unresolved"
                    counts[f"{arm}/{outcome}"]+=1
                    if r["resolved"]:
                        counts[f'{arm}/{int(r["old_clear"])}->{int(r["new_clear"])}']+=1
                    if r.get("settlement_representation"):
                        counts[f"{arm}/settlement_representation"]+=1
                    if r.get("first"):
                        counts[f'{arm}/first/{r["first"]}']+=1
                target=output()/f"{label}-pairs.json.gz"
                save(target,rows)
                final[label]=dict(counts=dict(counts),evidence=result.get("evidence",{}),
                                  pairs=pin(target),preliminary=ref)
                print(label,dict(counts),flush=True)
    save(output()/"summary.json",dict(compares=final))


if __name__=="__main__":
    main()
