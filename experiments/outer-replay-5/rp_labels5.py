"""Read only registered training data. Never open assessment, engineering, or archived chain outcomes."""
from domain5 import *
from rp_pool5 import put5,owners,BOSS,CONTROL
from rp_design5 import DESIGN,MODES
from rp_features3 import tail,metrics,digest
from collections import defaultdict,Counter
from statistics import fmean

TRAIN=JOB/"batches"
LEARN=JOB/"learn"
FIT=LEARN/"tasks.json.gz"
MASTER=DESIGN/"training.json.gz"


def condensed(t):
    b=t["bouts"]
    b1=b[0]
    mark=b1["mark"]
    y=dict(win=int(t["win"]),first=int(len(b)==2),enemy=mark["enemy"],z1=mark["z"],
        hp=mark["hp"],cap=mark["cap"],a_hp=b1["after"]["hp"],a_pots=b1["after"]["potions"],
        a_tail=tail(b1["after"]),first_start=b1["actual"]["potions"],pre=b1["before"]["hp"])
    if len(b)>1:
        c=b[1]
        e=c["mark"]
        assert c["before"]==b1["after"] and e["enemy"]!=mark["enemy"] and e["hp"]==c["actual"]["hp"]
        y.update(hp2=e["hp"],cap2=e["cap"],potions=c["entry"]["potions"],actual_pots=c["actual"]["potions"],
          tail=tail(c["entry"]),second=e["enemy"],z2=e["z"],final=c["after"]["hp"],
          end_pots=c["after"]["potions"],end_tail=tail(c["after"]))
    return y


def pay(z,won,hp,cap,belt,tail):
    w=float(won)
    return [z,w,w*max(hp,0)/cap,w*len(belt)/4,w*float(tail),w*float("FairyInABottle" in belt)]


def tasks():
    gate(500000000)
    plan=read(MASTER)
    pubs={x["key"]:x for d in owners() for x in d["rows"] if x["key"] in plan["entries"]}
    assert len(pubs)==768
    tasks=[]
    paired={t["key"] for t in plan["parts"]["paired"]}
    recs=read(TRAIN/"standard-complete.json.gz")
    seen=set()
    for i,r in enumerate(recs["refs"]):
        t=read(open_pin(r))
        key=t["key"]
        es=t["enemy"]
        p=pubs[key]
        assert es in BOSS and (key,es) not in seen
        seen.add((key,es))
        assert t["source"]==p["file"] and p["seed"] not in CONTROL
        assert t["modes"]==list(MODES if key in paired else MODES[:1])
        for mode in t["modes"]:
            rows=[x for x in t["rows"] if x["mode"]==mode]
            assert len(rows)==4 and all(x["seed"]==p["seed"] and x["before"]==p["state"] for x in rows)
            assert len(set((x["key"],x["actor"]) for x in rows))==len(rows)
            for j,x in enumerate(rows):
                assert x["k"]==j and x["enemy"]==es and x["tag"]=="train-std"
            y=[pay(x["z"],x["won"],x["end"],x["max_hp"],x["after"],x["tail"]) for x in rows]
            tasks.append(dict(key=key,seed=p["seed"],enemy=es,mode=mode,phase=0,hp=rows[0]["hp"],
                target=list(map(fmean,zip(*y,strict=True))),w=4))
        if i%500==0:
            print(i,now(),flush=True)
    assert len(seen)==3*len(pubs)
    entries={p["file"]["sha256"]:p for p in pubs.values()}
    chains=read(TRAIN/"development-complete.json.gz")
    raw=defaultdict(list)
    for ref in chains["refs"]:
        x=read(open_pin(ref))
        p=entries[x["origin"]["sha256"]]
        assert x["before"]==p["state"] and x["seed"]==p["seed"] and x["tag"]=="rp5-chain-dev"
        raw[p["key"]].append(x)
    assert len(raw)==192
    empirical={}
    for key,rs in sorted(raw.items()):
        p=pubs[key]
        assert len(rs)==8 and sorted(x["index"] for x in rs)==list(range(8))
        m=metrics(rs)
        labels=[condensed(x) for x in rs]
        assert all(x["enemy"]==p["enemy"] and x["pre"]==p["public"]["hp"] for x in labels)
        ys=[pay(x["z1"],x["first"],x["a_hp"],x["cap"],x["a_pots"],x["a_tail"]) for x in labels]
        tasks.append(dict(key=key,seed=p["seed"],enemy=p["enemy"],mode="real",phase=1,hp=p["public"]["hp"],
                          target=list(map(fmean,zip(*ys,strict=True))),w=8))
        for x in labels:
            if x["first"]==0:
                assert not x["win"] and "z2" not in x
                continue
            # No observed inheritance in the inference table. These are conditional
            # training rows used only after a real win by a donor world.
            tasks.append(dict(key=key,seed=p["seed"],enemy=x["second"],mode="last",phase=2,
                  first=x["enemy"],hp=x["hp2"],cap=x["cap2"],belt=x["potions"],tail=x["tail"],
                  target=pay(x["z2"],x["win"],x["final"],x["cap2"],x["end_pots"],x["end_tail"]),w=1))
        empirical[key]=dict(labels=labels,metrics=m)
    totals=Counter(x["mode"] for x in tasks)
    assert totals["last"]==sum(v["metrics"]["first"] for v in empirical.values())
    print(totals,flush=True)
    print(put5(FIT,dict(tasks=tasks,counts=totals,empirical=empirical,sources=[pin(p) for p in
        [MASTER,TRAIN/"standard-complete.json.gz",TRAIN/"development-complete.json.gz"]])))


if __name__=="__main__":
    tasks()
