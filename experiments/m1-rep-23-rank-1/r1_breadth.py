"""Freeze an optional independent panel for spare production capacity."""
from argparse import ArgumentParser
from collections import Counter

from r1_entry import RANK0, ROOT, open_pin, output, pin, read, save
from r1_plan import DOSES, MECHANISMS, REGIONS, STAGES, coverage, order, region
from rank_inventory import read_gzip


def identities(menu):
    deck={x["kind"] for x in menu["public"]["deck"]}
    return sorted(name for name,group in MECHANISMS.items() if deck&group)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    args=parser.parse_args()
    source=ROOT/args.plan/"plan.json"
    main_plan=read(source)
    old=read(RANK0/"plans-v1/result.json")
    used={ancestor for group in main_plan["ancestor_membership"].values() for ancestor in group}
    for role,reference in old["plan"].items():
        if role in ("train","dev","confirm","pilot","witness"):
            used.update(m["seed"] for m in read_gzip(reference))
    corpus=read(open_pin(main_plan["source"]))
    used.update(corpus["review_seeds"])
    candidate=[m for shard in corpus["shards"] for m in read_gzip(shard["path"])["rows"] if m["seed"] not in used]
    balance=Counter()
    active=[]
    for pick in range(3):
        for area in REGIONS:
            for stage in STAGES:
                possible=[m for m in candidate if m["seed"] not in used and (region(m),m["stage"])==(area,stage)]
                assert possible,(area,stage,pick)
                def merit(menu):
                    bucket=coverage(menu)
                    coverage_label=(area,stage,min(bucket["defense"]//3,3),min(bucket["size"]//7,5))
                    mechanisms=identities(menu)
                    select_defense=(pick%2==0)
                    return (any(menu["defense"])==select_defense,
                            -balance[coverage_label],sum(1/(1+balance[name]) for name in mechanisms),
                            order("breadth",menu["id"]))
                menu=max(possible,key=merit)
                used.add(menu["seed"])
                bucket=coverage(menu)
                mechanisms=identities(menu)
                balance[area,stage,min(bucket["defense"]//3,3),min(bucket["size"]//7,5)]+=1
                balance.update(mechanisms)
                active.append(dict(menu=menu,coverage=bucket,mechanisms=mechanisms,index=len(active)))
    save(output()/"plan.json",dict(base=main_plan["base"],identity=main_plan["identity"],source=main_plan["source"],
         parent=pin(source),sources=dict(train=active),widths=dict(breadth=DOSES["breadth"]),
         binary=main_plan["binary"],proof=main_plan["proof"],retained_separately=True))
    print("optional independent roots",len(active),dict(Counter(m for r in active for m in r["mechanisms"])),flush=True)


if __name__=="__main__":
    main()
