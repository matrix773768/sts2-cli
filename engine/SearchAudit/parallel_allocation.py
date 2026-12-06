"""Set formal size using a timed parallel replay of fixed pilot jobs."""
from collections import Counter, defaultdict
from statistics import median
from time import time

from runtime_audit import digest
from search_study import OUT, cutoff, open_pin, read, save, sha


def freeze():
    initial=read(OUT/"formal-contract.json")
    speed=read(OUT/"speed.json")
    pilot=read(OUT/"pilot.json")
    assert speed["complete"]==8 and speed["failed"]==0
    model=defaultdict(list)
    by_id={}
    for ref in pilot["files"]:
        result=read(open_pin(ref))
        if "results" in result:
            by_id[result["id"]]=result
            row=result["census"]
            b=not row["has_reference"] and row["count"]>0
            model[(result["room"],b)].append(len(result["results"]["select"])//8 - (row["count"] if b else 0))
    # The speed probe uses exactly the original paired seeds and candidate decisions.
    for ref in speed["files"]:
        current=read(open_pin(ref))
        old=by_id[current["id"]]
        for split in ("select","holdout"):
            evidence=lambda r:[{k:z[k] for k in ("candidate","i","sample","verified","status","fight","proof") if k in z}
                               for z in r["results"][split]]
            assert digest(evidence(current)) == digest(evidence(old)),current["id"]
    plan=read(OUT/"reference-design.json")
    routes_per_s=speed["verified"]/speed["wall"]
    deadline=cutoff()
    limit=max(0,int((deadline-time()-100)*routes_per_s*.85))
    def estimate(q):
        row=q["census"]
        b=not row["has_reference"] and row["count"]>0
        other=median(model.get((q["job"]["room"],b),[11]))
        return int(16*max(2.,(row["count"] if b else 0)+other+2))
    selected_ref=[]
    selected_other=[]
    cost=0
    def take_pairs(src, dest):
        nonlocal cost
        for i in range(0,len(src),2):
            group=src[i:i+2]
            delta=sum(estimate(x) for x in group)
            if cost+delta>limit:
                break
            dest.extend(group)
            cost+=delta
    take_pairs(plan["reference_remainder"],selected_ref)
    take_pairs(plan["remainder"],selected_other)
    # An early wave always covers multiple sources. B can be completed even under limited time.
    tasks=[]
    for i in range(0,max((len(selected_ref)+7)//8,(len(selected_other)+3)//4)):
        tasks += selected_ref[i*8:(i+1)*8]+selected_other[i*4:(i+1)*4]
    result=dict(candidate_contract=initial["candidate_contract"],
                ids=[x["id"] for x in tasks], counts=Counter(x["panel"] for x in tasks),
                pilot_gate=sha(OUT/"formal-contract.json"), timing_probe=sha(OUT/"speed.json"),
                parallel_replay_exact=True, measured_verified_per_s=routes_per_s,
                safety_fraction=.85, estimated_route_capacity=limit, estimated_allocation_routes=cost,
                freeze_epoch=time(), safe_epoch=deadline)
    save(OUT/"parallel-allocation.json",result)
    print("parallel formal allocation", result["counts"], limit, cost, flush=True)


if __name__ == "__main__":
    freeze()
