"""Audit objective HP changes, native default reward and public-only inference on observed roots."""
from collections import Counter,defaultdict
from common import *
from rewards import TARGETS
from events import EVENT_EXE

def main():
    natural=old("natural");roots={r["id"]:r for r in old("roots")}
    groups=defaultdict(Counter);examples={}
    for r in natural:
        enc=r["enc"];key=enc.removesuffix("_BOSS");stats=groups[key];stats["total"]+=1
        if r["status"]!="Death":continue
        stats["loss"]+=1
        healed=set();revived=set();partners=set();changed_roster=False;sentinel=False
        for (t,a),(u,b) in zip(r["trace"],r["trace"][1:]):
            # Objective species are unique within each supported encounter. Repeated KinFollower
            # instances have no public UID in old traces and are excluded from this HP test.
            before={k:(h,m) for k,h,m in a if k in TARGETS[key]}
            after={k:(h,m) for k,h,m in b if k in TARGETS[key]}
            changed_roster|=Counter(k for k,h,m in a)!=Counter(k for k,h,m in b)
            for k in before.keys()&after.keys():
                h,m=before[k];h2,m2=after[k]
                if m==m2 and h2>h:healed.add(k)
                if m!=m2:revived.add(k)
                if h>0>=h2:partners.add(k)
                if m2==999999999:sentinel=True
        stats["observed_net_heal"]+=bool(healed);stats["bar_change"]+=bool(revived)
        stats["target_down"]+=bool(partners);stats["roster_changed"]+=changed_roster;stats["sentinel"]+=sentinel
        if healed:examples.setdefault(key,r["id"])
    cases={}
    for r in natural:cases.setdefault((r["enc"],r["status"]),r)
    controls=list(cases.values())
    with pool("latest","default-reward",exe=EVENT_EXE) as w:
        tasks=[]
        for r in controls:
            job=fight(roots[r["id"]],0,r["rng"],True);job.pop("reward_version");tasks.append(job)
        for r,x in zip(controls,run(w,tasks)):
            assert (r["reward"],r["actions_hash"])==(x["reward"],x["actions_hash"])
    # Use the existing engine's public representation and Actor invariance test without
    # feeding either sampled hidden permutation or the oracle comparison back to decisions.
    cases=list(read(WORK/"witness-roots.json.gz").values())
    tests={}
    for model in ("latest","combat","R3"):
        with pool(model,"hidden-check") as w:
            rows=run(w,[fight(r,100,hidden_test=True) for r in cases])
            assert all(r["hidden_test"] for r in rows);tests[model]=len(rows)
    write(WORK/"mechanisms.json.gz",dict(counts=groups,examples=examples,default=len(controls),hidden=tests))
if __name__=="__main__":main()
