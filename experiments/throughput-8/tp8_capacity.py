"""Freeze ready-made qualified capacity rosters from the archived X campaign."""
from argparse import ArgumentParser
from collections import Counter

from tp8_build import ASSET, ROOT, pin, read, save
from tp8_panel import CAPACITY


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("kind",choices=("ordinary","mixed"))
    args=cli.parse_args()
    discharge=ASSET/"experiment-logs/throughput-6/full-audit-output/capacity-x.json.gz"
    labels={data["id"]:data for data in read(discharge)["labels"]}
    roster=read(CAPACITY)
    cases=[r for menu in roster["menus"] for r in menu["group"] if r["id"] in labels]
    assert len(cases)==len(labels)==5760
    if args.kind=="ordinary":
        cases=[r for r in cases if (r["act"],r["tier"])==(2,"N")]
        assert len(cases)==1152
    destination=ROOT/args.name
    destination.mkdir(exist_ok=False)
    save(destination/"panel.json.gz",{k:roster[k] for k in ("binary","proof","policy")}|dict(cases=cases,
         previous=pin(discharge),source=pin(CAPACITY),kind=args.kind,roster=dict(Counter(str((r["act"],r["tier"])) for r in cases))))
    print(len(cases),"frozen",args.kind,"capacity cases",flush=True)
