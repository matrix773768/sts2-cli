"""Freeze the four disjoint source panels before any formal optimization."""
from collections import Counter
from json import dumps
from math import ceil
from argparse import ArgumentParser
from time import time

from bv_paths import DOMAINS, DOSES, OUT, deadline, native_lab, open_pin, read, save, sha
from labels20 import chosen_query, next_upgrade
from importlib.util import module_from_spec,spec_from_file_location
from bv_paths import HERE

_spec=spec_from_file_location("bv_production",HERE/"produce.py")
_production=module_from_spec(_spec)
_spec.loader.exec_module(_production)
condition,freeze_natural=_production.condition,_production.freeze_natural
from sources20 import options, order


def source_manifest(role):
    return [(p,read(p)) for p in sorted(OUT.glob(f"sources-{role}-*.json.gz"))]


def allocation():
    pilot=read(OUT/"labels-train-pilot.json.gz")["summary"]
    sources=read(OUT/"sources-train-0.json.gz")
    assert pilot["received"]==pilot["assigned"]==256 and sources["count"]==256
    rate=pilot["verified"]/pilot["wall_s"]
    source_speed=256/sources["wall_s"]
    available=deadline("distribution")-time()
    # Concurrent preparation and evaluation are budgeted by their full
    # measured costs, plus slack for heavier late builds and 32K optimization.
    estimates={}
    for n in (4096,2048):
        seconds=(n-256+128+128+256)/source_speed+(8*n+4096+8192+4096-pilot["verified"])/rate
        estimates[n]=seconds*1.25+50*60
    chosen=4096 if estimates[4096]<=available else 2048
    receipt=dict(train=chosen,dev=128,confirm=128,marginal_card=32,marginal_upgrade=32,
                 train_reserved=chosen+64,dev_reserved=160,confirm_reserved=160,marginal_reserved=256,
                 forecasts_seconds=estimates,source_worlds_s=source_speed,verified_battles_s=rate,
                 available_seconds=available,reserve_minutes=50,
                 source_rule="ordered source admission; absent or noncertified prefix becomes a recorded gap",
                 dose=DOSES,pilot=sha(OUT/"pilot-lock.json.gz"),
                 previous="OUTER-0 allowed for diagnostics only")
    assert not (OUT/"allocation.json").exists()
    save(OUT/"allocation.json",receipt)
    print("frozen allocation",receipt,flush=True)


def natural_plan(role,limit):
    found=source_manifest(role)
    by={r["seed"]:r for p,d in found for r in d["rows"]}
    assert all("error" not in r for r in by.values())
    admitted=[r for _,r in sorted(by.items()) if r.get("build") is not None][:limit]
    assert len(admitted)==limit,(role,len(admitted),limit)
    if role=="train":
        pilot=read(OUT/"pilot-lock.json.gz")["rows"]
        previous={r["seed"] for r in pilot}
        assert previous<={r["seed"] for r in admitted}
        rows=pilot+freeze_natural(role,[r for r in admitted if r["seed"] not in previous])
    else:
        rows=freeze_natural(role,admitted)
    save(OUT/f"plan-{role}.json.gz",dict(role=role,rows=rows,dose=DOSES[role],
        admitted=len(rows),source_files={p.name:sha(p) for p,_ in found},
        missing=[r["seed"] for r in by.values() if not r.get("build")],
        rule="hash-assigned stage; nearest reachable when target stage absent; first eligible seed",
        reserved=[DOMAINS[role][0],DOMAINS[role][1]]))
    targets=Counter((q["mode"],q["room"]) for r in rows for v in r["views"] for q in v["queries"])
    print(role,len(rows),targets,flush=True)


def card_paths(lab,seed,prefix,row):
    menu={i:a for i,a in enumerate(row["menu"]) if i!=row["mask"] and a.startswith("PickCardReward {")}
    skip=[i for i,a in menu.items() if "idx: None" in a]
    take=[i for i in menu if i not in skip]
    if len(skip)!=1 or not take:
        return []
    deployed=row["action"]
    pick=deployed if deployed in take else min(take,key=lambda i: order("card-contrast",seed,row["step"],i))
    return [(prefix+[i],menu[i]) for i in (skip[0],pick)]


def smith_paths(lab,seed,prefix,row):
    smith=[i for i,a in enumerate(row["menu"]) if i!=row["mask"] and a.startswith("RestOption {") and
           row["offers"]["rest"][int(a.split("idx: ")[1].split()[0])]=="Smith { enabled: true }"]
    if len(smith)!=1:
        return []
    prefix=[*prefix,smith[0]]
    menu=lab.inspect(seed,prefix)["public"]
    targets=sorted((i for i,a in enumerate(menu["legal"]) if i!=menu["mask"] and
                    a.startswith(("SmithCard {","UpgradeDeckCard {"))),
                   key=lambda i:order("upgrade-contrast",seed,row["step"],i))
    fingerprints=set()
    paths=[]
    for i in targets:
        path=next_upgrade(lab,seed,prefix,first=i)
        after=lab.inspect(seed,path)["source"]
        fp=tuple(sorted(dumps(c,sort_keys=True) for c in after["deck"]))
        if fp in fingerprints:
            continue
        fingerprints.add(fp)
        paths.append((path,menu["legal"][i]))
        if len(paths)==2:
            break
    return paths


def marginal():
    source_files=source_manifest("marginal")
    recs=[r for _,run in source_files for r in run["rows"] if r.get("build")]
    selected=set()
    rows=[]
    excluded=[]
    lab=native_lab()
    try:
        for kind,quota,pathfun in (("upgrade",32,smith_paths),("card",32,card_paths)):
            admitted=0
            for r in sorted(recs,key=lambda r:order("marginal-roots",kind,r["seed"])):
                seed=r["seed"]
                if seed in selected:
                    continue
                packet=read(open_pin(r["source"]))
                world=packet["world"]
                wanted="rest" if kind=="upgrade" else "card"
                available=[row for row in world["rows"] if 2<=row["pre"]["floor"]<=14
                           and (p:=options(row)) and p["kind"]==wanted]
                for row in sorted(available,key=lambda x:order("marginal-step",seed,x["step"])):
                    step=row["step"]
                    prefix=world["tape"][:step]
                    try:
                        paths=pathfun(lab,seed,prefix,row)
                        if len(paths)!=2:
                            continue
                        views=[]
                        ident=f"marginal/{seed}-{step}"
                        for path,name in paths:
                            inspected=lab.inspect(seed,path)
                            current=dict(prefix=path,public=inspected["source"],name=name,
                                         query_pool=inspected["pool"],encounters=chosen_query(inspected,ident,0))
                            views.append(current)
                        assert views[0]["encounters"]==views[1]["encounters"]
                        assert sorted(dumps(x,sort_keys=True) for x in views[0]["public"]["deck"]) != sorted(
                            dumps(x,sort_keys=True) for x in views[1]["public"]["deck"])
                    except (ValueError, KeyError, AssertionError) as e:
                        excluded.append(dict(seed=seed,step=step,kind=kind,error=repr(e)))
                        continue
                    rooms=("ordinary","elite" if admitted%2==0 else "boss") if admitted%4==0 else ("elite","boss")
                    for v in views:
                        v["queries"]=[dict(room=k,enc=v["encounters"][k],mode="full",
                                           keys=[condition("marginal",seed,i) for i in range(16)]) for k in rooms]
                    rows.append(dict(seed=seed,identity=ident,group=ident,kind=kind,views=views,source=r["source"],
                                     root=dict(step=step,floor=row["pre"]["floor"],hp=row["pre"]["hp"],
                                               menu=row["menu"],action=row["action"])))
                    selected.add(seed)
                    admitted+=1
                    break
                if admitted>=quota:
                    break
            assert admitted==quota,(kind,admitted)
    finally:
        lab.close()
    save(OUT/"plan-marginal.json.gz",dict(role="marginal",source_files={p.name:sha(p) for p,_ in source_files},
         rows=rows,excluded=excluded,dose=16,folds=[list(range(8)),list(range(8,16))]))
    print("marginal roots",len(rows),flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("role",choices=("allocation",*DOMAINS))
    args=cli.parse_args()
    if args.role=="allocation":
        allocation()
    elif args.role=="marginal":
        marginal()
    else:
        natural_plan(args.role,read(OUT/"allocation.json")[args.role])
