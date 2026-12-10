"""Freeze phase decisions from durable, published execution records."""
from argparse import ArgumentParser
from collections import Counter
from state import ROOT, pin, read, receipt
from summarize import load_rows


def load(name):
    folder = ROOT/name
    launch = read(folder/"launch.json")
    result = read(folder/"result.json")
    records = load_rows(folder)[0]
    assert len(records)==len({row["id"] for row in records})==result["completed"]==launch["cases"]
    (job,) = (folder/"jobs").glob("*.json")
    closed = read(job)
    assert closed["exit"]==0 and not closed["forced"] and closed["active_after"]==0
    return folder,result,records


def identity(records):
    return {row["id"]:row["digest"] for row in records}


def pool_gate(names, direct, blocking):
    a,b,c = map(load,names)
    assert a[1]["panel"]==b[1]["panel"]==c[1]["panel"]
    assert b[1]["pool_binary"]==c[1]["pool_binary"]
    assert len(a[2])==144 and identity(a[2])==identity(b[2])==identity(c[2])
    if direct:
        assert b[1]["transport"]==c[1]["transport"]==("direct-blocking" if blocking else "direct")
    positive=Counter()
    for row in c[2]:
        stats=row["pool"]
        assert stats["polls"]==stats["migrations"]+1
        positive.update(polls=stats["polls"],migrations=stats["migrations"],
                        actor_checks=stats.get("actor_checks",0),actor_logits=stats.get("actor_logits",0))
    assert positive["migrations"]>0
    faults=ROOT/("pool-faults-direct" if direct else "pool-faults-v1")/"result.json"
    assert read(faults)["count"]>=7
    name="pool-blocking-stage" if blocking else "pool-direct-stage" if direct else "pool-stage"
    receipt(name,phase="admitted to isolated scoring trials", evidence=[pin(path/"result.json") for path,_,_ in (a,b,c)],
            fault_evidence=pin(faults), fixed=144, forced_migration=dict(positive), artifact=b[1]["pool_binary"],
            remaining=["shared exact", "compact exact", "holdout", "capacity", "archive"])


def score_gate(names):
    reference, *alternatives = map(load,names)
    compared = []
    for path,result,rows in alternatives:
        assert result["panel"]==reference[1]["panel"]
        assert all(identity(reference[2])[k]==v for k,v in identity(rows).items())
        service = read(path/"score-service.json")
        assert not service["errors"] and not service["outstanding"] and service["models"]["JB"]["requests"]>0
        assert service["models"]["B40"]["requests"]>0
        compared.append(dict(job=path.name, result=pin(path/"result.json"), score=pin(path/"score-service.json")))
    receipt("score-stage",phase="single-menu pipeline validated on fixed cases", evidence=compared,
            reference=pin(reference[0]/"result.json"), remaining=["holdout", "sustained", "archive"])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("phase",choices=("pool","score"))
    cli.add_argument("jobs",nargs="+")
    cli.add_argument("--direct",action="store_true")
    cli.add_argument("--blocking",action="store_true")
    args=cli.parse_args()
    for name in args.jobs:
        assert name.isascii() and name.replace("-", "").isalnum()
    if args.phase=="pool":
        assert not args.blocking or args.direct
        pool_gate(args.jobs,args.direct,args.blocking)
    else:
        score_gate(args.jobs)
