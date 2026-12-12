"""Reconcile frozen manifests, actual progression, interventions and all accepted tapes."""
from collections import Counter
from hashlib import sha256
from orl_job import JOB, open_pin, pin, read, verify_backend
from fit_contrasts import families
from orl_measure import write


def audit_panel(name):
    path = JOB/"panels"/name
    result = read(path/"result.json")
    plan = read(path/"plan.json")
    spec = plan["spec"]
    if spec["model"]:
        open_pin(spec["model"])
    counts = Counter()
    statuses = Counter()
    rejected = Counter()
    examples = []
    changed = Counter()
    tech = []
    hashes = sha256()
    sources = []
    for family,key in families(name):
        hashes.update(bytes.fromhex(key))
        seed = family["seed"]
        sources.append(seed)
        records = family["worlds"]
        base = records[0]
        usable = all(w["resolved"] and w["full"] for w in records)
        for record in records:
            status = record["status"]
            statuses[status] += 1
            assert record["resolved"]==(status in ("Death","Boss2Clear"))
            if not record["resolved"]:
                tech.append(dict(seed=seed,status=status,full=record["full"],fork=record["intervention"]))
            if not record["full"]:
                assert status=="NativeCMismatch"
                continue
            counts["full"] += 1
            if record["resolved"]:
                counts["effective"] += 1
                assert record["metrics"]["clear2"]==int(status=="Boss2Clear")
                assert record["ledger"]["B"]==record["metrics"]["clear1"]+record["metrics"]["clear2"]
                assert 0<=record["ledger"]["F"]<=2
            proof = record["verified"]
            for kind,quotes in proof["tapes"].items():
                n = sum(len(q[2]) for q in quotes)
                assert n==proof["counts"].get(kind[0]+"_passed",0)
                assert n==proof["counts"].get(kind[0]+"_submitted",0)
                if record["resolved"]:
                    assert n==record["metrics_search"].get(kind[0]+"_verified",0)
                counts[kind] += n
            for k,t,rejection in proof.get("rejected",[]):
                rejected[k+"/"+str(rejection["failure"])] += 1
            intervention = record["intervention"]
            for decision in record["decisions"]:
                assert decision["choice"]==record["tape"][decision["step"]]
            if not intervention:
                assert record is base
                continue
            t = intervention["step"]
            assert record["tape"][:t]==base["tape"][:t]
            assert record["tape"][t]!=base["tape"][t]
            if usable:
                counts["contrasts"] += 1
                kind = intervention["kind"]
                changed[kind] += record["metrics"]["clear2"]!=base["metrics"]["clear2"]
                if len(examples)<3 and record["status"]!=base["status"]:
                    req = family["inputs"][str(t)]
                    examples.append(dict(seed=seed,step=t,kind=kind,act=intervention["act"],
                        floor=req["public"]["floor"],actions=[req["legal"][w["tape"][t]] for w in (base,record)],
                        outcomes=[base["status"],record["status"]],root=intervention["root"]))
    assert counts["full"]==result["full"] and counts["effective"]==result["effective"]
    assert sources==plan["seeds"] and statuses==result["status"]
    return dict(spec=spec,first=sources[0],last=sources[-1],families=len(sources),counts=counts,
                technical=tech,status=statuses,changed_winner=changed,examples=examples,
                digest=hashes.hexdigest(),rejected=rejected,result=pin(path/"result.json"))


def run():
    verify_backend()
    for path in sorted((JOB/"panels").glob("*/result.json")):
        name = path.parent.name
        out = JOB/"audit"/(name+".json")
        if out.exists():
            assert read(out)["result"]==pin(path)
            continue
        stats = audit_panel(name)
        write(out,stats)
        print(name,stats["counts"],flush=True)


if __name__=="__main__":
    run()
