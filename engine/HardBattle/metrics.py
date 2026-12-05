"""Common-entry statistics; bootstrap by source world and keep room weights fixed."""
from collections import Counter, defaultdict
from statistics import mean

import numpy as np

from battle import ARMS
from hard_paths import OUT, ROOMS, pinned, read, sha

RESAMPLES = 3000


def paired(rows, reference, balanced=False):
    totals=defaultdict(lambda:[0.,0.,0.,0.])
    for a,b in zip(rows,reference,strict=True):
        keys=("seed","offset","room","entry")
        assert all(a[k]==b[k] for k in keys)
        col=2*ROOMS.index(a["room"]) if balanced else 0
        cell=totals[a["seed"]]
        cell[col]+=a["hp"]-b["hp"]
        cell[col+1]+=1
    a=np.asarray([totals[k] for k in sorted(totals)])
    rng=np.random.default_rng(12101)
    ix=rng.integers(len(a),size=(RESAMPLES,len(a)))
    simulated=a[ix].sum(axis=1)
    if balanced:
        simulated=simulated[(simulated[:,1]>0)&(simulated[:,3]>0)]
    total=a.sum(axis=0)
    point=total[0]/total[1]
    values=simulated[:,0]/simulated[:,1]
    if balanced:
        point=.5*(point+total[2]/total[3])
        values=.5*(values+simulated[:,2]/simulated[:,3])
    return dict(mean=float(point),ci95=np.quantile(values,[.025,.975]).tolist(),worlds=len(a),n=len(rows))


def measure(rows, base, balanced=False):
    y=paired(rows,base,balanced)
    outcome=Counter()
    intervention=Counter()
    for a,b in zip(rows,base,strict=True):
        assert a["verified"] and b["verified"]
        outcome["improved" if a["hp"]>b["hp"] else "degraded" if a["hp"]<b["hp"] else "unchanged"]+=1
        outcome["new_deaths"]+=b["win"] and not a["win"]
        outcome["rescued"]+=a["win"] and not b["win"]
        outcome["deaths"]+=not a["win"]
        outcome["changed_battles"]+=a["actions"]!=b["actions"]
        outcome["intervened_battles"]+=bool(a["reveals"])
        for v in a["reveals"]:
            label="end_turn" if v["action"]["kind"]=="end_turn" else "active_card"
            intervention[label]+=1
            intervention[f'{label}/{v["action"]["event"]}']+=1
    return dict(y,loss=mean(a["entry"]-a["hp"] for a in rows),mean_entry=mean(a["entry"] for a in rows),
                potion=mean(a["potions"] for a in rows),win=mean(a["win"] for a in rows),
                transitions=mean(a["cost"]["transitions"] for a in rows),
                outcome=dict(outcome),intervention=dict(intervention))


def data(stage,arm,panel):
    path=OUT/f"{stage}-{arm}.json"
    if not path.is_file():
        return None
    receipt=read(path)
    assert receipt["panel"]==panel
    records=[]
    worker=Counter()
    for pin in receipt["files"]:
        batch=read(pinned(pin))
        assert batch["panel"]==panel and batch["definition"]==receipt["definition"]
        records.extend(batch["records"])
        worker.update(play_s=batch["play_worker_s"],audit_s=batch["audit_worker_s"])
    assert len(records)==receipt["rows"] and len({(r["seed"],r["offset"]) for r in records})==len(records)
    return sorted(records,key=lambda r:(r["seed"],r["offset"])),dict(receipt["cost"],**worker)


def panels():
    points,cost,window,upgrades={},{},{},{}
    for stage,axis in (("battle",["Elite","Boss","Hard"]),("natural",["Natural"])):
        panel_path=OUT/("panel.json" if stage=="battle" else "natural-panel.json")
        if not panel_path.exists():
            continue
        pid=sha(panel_path)
        base=data(stage,"A32",pid)
        panel=read(panel_path)
        window[stage]=dict(sha256=pid,source_worlds=panel["counts"]["worlds"],counts=panel["counts"],
             source_status=panel["statuses"],rows=sum(map(len,panel["panels"].values())),source_cost=panel["cost"],
             encounters={r:dict(Counter(x["job"]["enc"] for x in v)) for r,v in panel["panels"].items()})
        if not base:
            continue
        by_arm={a:current for a in ARMS if (current:=data(stage,a,pid)) is not None}
        for room in axis:
            points[room],cost[room]={},{}
            if all(k in by_arm for k in ("O64","O96")):
                a,b=(by_arm[k][0] for k in ("O96","O64"))
                if room in ROOMS:
                    a,b=([r for r in v if r["room"]==room] for v in (a,b))
                upgrades[room]=measure(a,b,room=="Hard")
            for arm,(rows,timed_cost) in by_arm.items():
                baseline=base[0]
                if room in ROOMS:
                    rows=[r for r in rows if r["room"]==room]
                    baseline=[r for r in baseline if r["room"]==room]
                    timed=data(f"timing-{room}-32",arm,pid)
                    if timed is not None:
                        subset,timing=timed
                        full={(r["seed"],r["offset"]):r for r in rows}
                        for proof in subset:
                            ref=full[proof["seed"],proof["offset"]]
                            comparable=lambda r:{k:v for k,v in r.items() if k not in ("clock","cost")}
                            assert comparable(proof)==comparable(ref)
                        cost[room][arm]=dict(**timing,n=len(subset))
                else:
                    cost[room][arm]=dict(**timed_cost,n=len(rows))
                points[room][arm]=measure(rows,baseline,room=="Hard")
    return points,cost,window,upgrades


def prod_times():
    points={}
    for arm in ARMS[:3]:
        batches=[b for p in sorted(OUT.glob(f"production-{arm}-*.json")) for b in read(p)["batches"]]
        if not batches:
            continue
        measures={}
        for phase in ("cold","warm"):
            rows=[b for b in batches if b["state"]==phase]
            n=sum(b["rows"] for b in rows)
            wall=sum(b["wall"] for b in rows)
            measures[phase]=dict(rows=n,wall=wall,cpu_fight=sum(b["cpu"] for b in rows)/n,rate=n/wall,
                                 individual=[b["rows"]/b["wall"] for b in rows])
        points[arm]=measures
    return points


def diagnostic():
    path=OUT/"diagnostic.json"
    seal=OUT/"diagnostic-seal.json"
    if not path.is_file() or not seal.is_file():
        return None
    settled=read(path)
    stamp=read(seal)
    all_rows=[x for p in settled["finished"] for x in read(pinned(p))]
    menu=read(pinned(stamp["inventory"]))
    totals={}
    for room in ROOMS:
        population=[r for r in menu if r["root_kind"]==room]
        pairs=[r for r in all_rows if r["root_kind"]==room]
        tests={}
        for teacher in ("U5313","A32"):
            group=[r for r in pairs if r["labels"][teacher]["gain"] is not None]
            if not group:
                continue
            axis={}
            for method in ("trial","L1"):
                field="da" if method=="trial" else "delta"
                comparable=[r for r in group if r[method].get(field) is not None]
                if not comparable:
                    continue
                part=[dict(seed=r["job"]["seed"],offset=len(r["job"]["prefix"]),room=room,entry=0,
                           hp=r["labels"][teacher]["gain"] if r["flags"] and r[method][field]>.25 else 0.)
                      for r in comparable]
                test=paired(part,[dict(x,hp=0.) for x in part])
                axis[method]=dict(test,priced=len(comparable),
                                  choices=sum(bool(r["flags"] and r[method][field]>.25) for r in comparable))
            missed=[x["labels"][teacher]["gain"] for x in group if not x["flags"]]
            true=[[q[i]["entry"]-q[i]["hp"] for r in group for q in r["labels"][teacher]["samples"]] for i in (0,1)]
            tests[teacher]=dict(axis,missing_trigger=len(missed),missed_positive=sum(v>0 for v in missed),
                                  missed_positive_mean=mean(max(0.,v) for v in missed) if missed else None,
                                  reference_loss=mean(true[0]),alternate_loss=mean(true[1]))
        eligible=[r for r in population if r["status"]=="pair"]
        guarantees=[v for r in eligible for v in r["guarantee"] if v is not None]
        combo=[v for r in pairs for v in r["combination"] if v["status"]=="decision"]
        totals[room]=dict(scanned=len(population),eligible=len(eligible),flags=dict(Counter(s for r in eligible for s in r["flags"])),
            triggered=sum(bool(r["flags"]) for r in eligible),labeled=len(pairs),tests=tests,guarantees=len(guarantees),
            guaranteed_attack=sum(any(x["card"]["card_type"]=="Attack" for x in g) for g in guarantees),
            combo_decisions=len(combo),combo_any=sum(bool(r["shortest"]) for r in combo),
            combo_multi=sum(bool(r["shortest"] and len(r["shortest"])>=2) for r in combo))
    return dict(seal=stamp,rooms=totals,costs=settled["costs"],total_cost=settled["wall"])
