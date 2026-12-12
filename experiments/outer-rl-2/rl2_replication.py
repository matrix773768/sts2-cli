"""Independent post-primary sampling replication and non-base ranking ablations."""
from rl2_env import HERE,JOB,END,read,save,pin,open_pin,active
from math import log
from datetime import datetime
import sys
import numpy as np
import cohort

OUT=JOB/"replication"
LABELS=("legacy","A0","B0","A","B","C","D","flatA","flatD")
PAIRS=[("A0","A"),("B0","B"),("B0","C"),("B0","D"),("A","B"),("B","C"),("C","D"),
       ("flatA","A"),("flatD","D"),("legacy","A"),("legacy","D")]


def uniform_others(req,p,draw):
    ids=[o["id"] for o in req["decision"]["candidates"]]
    b=ids.index(req["decision"]["base"])
    q=np.full(len(p),(1-p[b])/(len(p)-1))
    q[b]=p[b]
    assert np.all(q>0) and abs(q.sum()-1)<1e-12
    i=min(len(q)-1,int(np.searchsorted(q.cumsum(),draw,side="right")))
    return ids[i],i,q


def flat(raw,policy,intervention):
    from rl2_rollout import decide
    a,r=decide(raw,policy,intervention)
    if r["reason"]=="sample":
        a,i,q=uniform_others(raw,r["probs"],r["uniform"])
        r.update(index=i,choice=a,unmodified=r["probs"],probs=q.tolist(),
                 behavior_p=float(q[i]),logp=log(float(q[i])),readout="uniform_others")
    return a,r


def initialize(spec):
    import rl2_rollout
    rl2_rollout.initialize(spec)
    if "-flat" in spec["name"]:
        rl2_rollout.native.decide=flat


def freeze():
    assert (JOB/"natural.done").exists()
    proof=read(JOB/"seal.json")
    for file in proof["models"].values():
        open_pin(file)
    checked=0
    for item in list((JOB/"panels/sample-D").glob("*.json.gz"))[:12]:
        w=read(item)["worlds"][0]
        menus={m["step"]:m for m in w["menus"]}
        for d in w["decisions"]:
            if d["reason"]!="sample":
                continue
            req=menus[d["step"]]
            _,_,q=uniform_others(req,d["probs"],d["uniform"])
            ids=[o["id"] for o in req["decision"]["candidates"]]
            b=ids.index(d["base"])
            assert d["probs"][b]==q[b] and np.ptp(np.delete(q,b))==0
            checked+=1
    assert checked>40
    dest=OUT/"schedule.json"
    if not dest.exists():
        save(dest,dict(start=datetime.now().astimezone().isoformat(),starts=[4260200000,4260210000],
            n=1024,labels=LABELS,diagnostic_pairs=PAIRS,checks=checked,primary=pin(JOB/"audit/paired.json"),
            original=pin(JOB/"seal.json"),last_start_min_remaining=115,
            goal="separate empirical replication, plus same P(base) with uniform remaining probabilities"))


def run():
    cohort.HERE=HERE/"replica"
    plan=read(OUT/"schedule.json")
    for num,first in enumerate(plan["starts"]):
        lock=OUT/f"block-{num}.json"
        if not lock.exists():
            active()
            seconds=END.timestamp()-datetime.now().timestamp()
            if seconds<60*plan["last_start_min_remaining"]:
                break
            save(lock,dict(time=datetime.now().astimezone().isoformat(),first=first,remaining=seconds))
        for label in LABELS:
            active()
            model=label if label in ("A0","B0") else label[-1]+"3" if label!="legacy" else None
            cohort.supervise(f"rep{num}-"+label,first,plan["n"],"sample" if model else "legacy",model)
    save(OUT/"done.json",dict(when=datetime.now().astimezone().isoformat()))


def report():
    from rl2_audit import OUT as AUD,analyze,paired,summarize
    from time import sleep
    while True:
        complete=(OUT/"done.json").exists()
        for path in sorted((JOB/"panels").glob("rep*-*/result.json")):
            name=path.parent.name
            if not (AUD/(name+".json")).exists():
                analyze(name)
        if complete:
            break
        active()
        sleep(60)
    blocks=len(list(OUT.glob("block-*.json")))
    assert blocks>0
    raw={label:[r for i in range(blocks) for r in read(AUD/f"rep{i}-{label}.json.gz")] for label in LABELS}
    results={}
    for a,b in PAIRS:
        c=paired(raw[a],raw[b])
        results[b+"~"+a]=c
        print(b,a,c["differences"]["clear2"],c["exact_mcnemar_two_sided"],flush=True)
    save(OUT/"paired.json",results)
    save(OUT/"summary.json",{k:summarize(v) for k,v in raw.items()})


if __name__=="__main__":
    {"plan":freeze,"run":run,"report":report}[sys.argv[1]]()
