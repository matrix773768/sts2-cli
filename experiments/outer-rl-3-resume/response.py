"""Separate the residual, fallback and absolute probability prior on identical public menus."""
from resume_job import *
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from agent3 import initialize
import rl2_rollout as roll
from math import log
from time import sleep
import numpy as np
import orjson,gzip

GRID=(0.,.005,.01,.02,.03,.05,.10,.20,.30)


def label(m,j):
    o=m["decision"]["candidates"][j]
    k=m["decision"]["kind"]
    if k=="card":
        return "skip" if "None" in o["action"] else "take"
    if k=="route":
        return m["nodes"][o["node"]][1]
    if k=="rest":
        return "heal" if o["projection"]["hp"]>m["public"]["hp"] else "other"
    if k=="smith":
        if o["action"]=="ConfirmDeckSelection":
            return "confirm"
        before=m["public"]["deck"]
        after=o["projection"]["deck"]
        c=[x["kind"] for x,y in zip(before,after) if x!=y]
        return c[0] if len(c)==1 else "multi"
    return k


def source(ref):
    raw=(ASSET/ref["path"]).read_bytes()
    assert sha256(raw).hexdigest()==ref["sha256"]
    w,=orjson.loads(gzip.decompress(raw))["worlds"]
    return w["seed"],w["menus"] if w["resolved"] else None,w["tape"]


def main():
    folder=JOB/"panels/check-legacy"
    while not (folder/"result.json").exists():
        active()
        sleep(12)
    plan=read(folder/"plan.json")
    refs=[read(folder/f"{s}.receipt.json")["file"] for s in plan["seeds"]]
    tag=sys.argv[1] if len(sys.argv)>1 else "M3"
    assert tag in ("M3","W3","X3")
    path=JOB/"models/raw.json" if tag=="M3" else JOB/f"models/probe-{tag}.json"
    if tag!="M3":
        fixed(path,dict(read(JOB/f"models/{tag}.json"),alpha=0.))
    initialize(dict(mode="greedy",model=pin(path)))
    model=roll.native.POLICY
    assert model["alpha"]==0.
    menu=Counter()
    per=defaultdict(Counter)
    sets=defaultdict(Counter)
    actions=defaultdict(Counter)
    old=defaultdict(Counter)
    gaps=defaultdict(list)
    overall=Counter()
    effects=defaultdict(Counter)
    resolved=0
    with ThreadPoolExecutor(2) as pool:
        for s,(seed,ms,tape) in zip(plan["seeds"],pool.map(source,refs),strict=True):
            assert seed==s
            if ms is None:
                continue
            roll.current_seed=seed
            diff=defaultdict(set)
            resolved+=1
            for m in ms:
                pick,d=roll.decide(m,model,None)
                assert d["base"]==tape[d["step"]]
                if d["reason"]!="greedy":
                    continue
                k=d["kind"]
                ids=[o["id"] for o in m["decision"]["candidates"]]
                p=d["probs"]
                b=ids.index(d["base"])
                j=ids.index(pick)
                n=len(p)
                menu[k]+=1
                before=label(m,b)
                after=label(m,j)
                old[k][before]+=1
                actions[k][after]+=1
                if b==j:
                    continue
                ratio=p[j]/p[b]
                threshold=(ratio-1)/(n+ratio-1)
                gaps[k].append(threshold)
                effects[k][before+"->"+after]+=1
                for a in GRID:
                    if a==0. or threshold>a:
                        per[str(a)][k]+=1
                        diff[str(a)].add(k)
            for a,kinds in diff.items():
                sets[a].update(kinds)
                overall[a]+=1
    summary=dict(resolved=resolved,eligible=menu,changed=dict(per),trajectories=dict(sets),overall=overall,
        fallback=dict(old),without_prior=dict(actions),transitions=dict(effects),
        breakpoints={k:np.percentile(x,[10,25,50,75,90,99]).tolist() for k,x in gaps.items()})
    fixed(JOB/("response.json" if tag=="M3" else f"response-{tag}.json"),summary)
    print(resolved,menu,overall,flush=True)
    for k in menu:
        print(k,old[k].most_common(5),actions[k].most_common(5),round(summary["breakpoints"].get(k,[0]*3)[2],4))

if __name__=="__main__":
    main()
