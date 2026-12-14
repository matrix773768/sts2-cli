"""Use archived real same-menu one-switch rollouts, before/after labels never enter the actor."""
from resume_job import *
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip,orjson
from pairs import outcomes,PAST
from agent3 import initialize
import rl2_rollout as roll
from choice import digest
from audit3 import compare


def pair(ref):
    raw=(ASSET/ref["path"]).read_bytes()
    assert sha256(raw).hexdigest()==ref["sha256"]
    r=orjson.loads(gzip.decompress(raw))
    x,*others=r["worlds"]
    results=[]
    for y in others:
        if not x["resolved"] or not y["resolved"]:
            continue
        f=y["intervention"]
        t=f["step"]
        m=r["inputs"][str(t)]
        assert digest(m)==f["root"]
        assert x["tape"][:t]==y["tape"][:t] and x["tape"][t]==f["original"]!=f["action"]==y["tape"][t]
        def info(w):
            a=outcomes(w)
            return [a[2],a[1],a[0],w["metrics"]["upgrades"],w["metrics"].get("rest",0)]
        results.append((r["seed"],m,f,info(x),info(y)))
    return results


def evaluate():
    index=ONE/"external-index.json.gz"
    assert sha256(index.read_bytes()).hexdigest()==read(ONE/"archive.json")["index_sha256"]
    old={r["path"]:r for r in read(index)}
    initialize(dict(mode="greedy",model=pin(JOB/"models/raw.json")))
    groups=defaultdict(dict)
    for name in PAST:
        folder=base.PREV/"panels"/name
        plan=read(open_pin(old[(folder/"plan.json").relative_to(ASSET).as_posix()]))
        refs=[old[(folder/f"{s}.json.gz").relative_to(ASSET).as_posix()] for s in plan["seeds"]]
        with ThreadPoolExecutor(2) as pool:
            for rows in pool.map(pair,refs):
                for seed,m,f,x,y in rows:
                    roll.current_seed=seed
                    pick,d=roll.decide(m,roll.native.POLICY,None)
                    b=f["original"]
                    j=f["action"]
                    h=m["public"]["hp"]/m["public"]["max"]
                    k=f["kind"]
                    def add(label,u=x,v=y):
                        # Earliest eligible divergence per ancestor and label.
                        groups[label].setdefault(seed,(u,v))
                    if k=="rest" and len(m["legal"])==2:
                        assert f["act"]==m["public"]["act"]
                        if h==1. and b==1 and j==0:
                            assert d["probs"][0]==d["probs"][1] and pick==0
                            add("camp/full/waste")
                        if h<1.:
                            opts=m["decision"]["candidates"]
                            hp=[o["projection"]["hp"] for o in opts]
                            if hp[0]>hp[1]:
                                u,v=(x,y) if b==0 else (y,x)
                                region="low" if h<.6 else "middle" if h<.8 else "high"
                                add("camp/"+region+"/upgrade",u,v)
                                add("camp/"+region+"/upgrade-"+str(f["act"]),u,v)
                    if b!=m["decision"]["base"]:
                        continue
                    if k=="card":
                        if "None" in m["legal"][b] and "None" not in m["legal"][j]:
                            add("old-skip/any-take")
                            if pick==j:
                                add("old-skip/M3-take")
                        if "None" not in m["legal"][b] and "None" in m["legal"][j]:
                            add("old-take/skip")
                    if pick!=b and pick==j:
                        add(k+"/M3")
                        add(k+"/M3-"+str(f["act"]))
                        if k=="card" and "None" not in m["legal"][b]:
                            add("old-take/M3-take")
    out={}
    for k,data in sorted(groups.items()):
        def side(i):
            return dict(name=str(i),attempts=len(data),rows=[[s,r[i]] for s,r in data.items()])
        r=compare(side(0),side(1))
        out[k]=r
        print(k,r["pairs"],r["win"]["gained"],r["win"]["lost"],round(r["win"]["delta"],4),
              round(r["paired_means"]["rooms"],3),flush=True)
        a=r["paired_means"]
        r["paired_means"]=dict(act1=a["act1"],reach2=a["reach2"],win=a["win"],upgrades=a["rooms"],rest=a["elite"])
    fixed(JOB/"ties-paired.json",out)


if __name__=="__main__":
    evaluate()
