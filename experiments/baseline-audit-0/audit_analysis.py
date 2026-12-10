"""Compare independently FULL first-act tapes, then stratify the historical panels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
import gc
import hashlib
import math
from time import sleep
import zlib

import orjson

from audit_entry import ACT2, ASSET, OUTER4, PANELS, ROOT, output, pin, read, save


ARMS = {
    "official": ("Official", "Legacy-A2", "official"),
    "ov1": ("OV1", "OV1-A2", "ov1"),
    "growth": ("Growth", "Growth-A2", "growth"),
}
EXPECTED = {"outer4": (799, 862, 863), "act2": (798, 827, 821)}
ORIGINS = {"outer4": OUTER4 / "play-confirm.json", "act2": ACT2 / "confirm-v1/result.json"}
ORDER = ("map", "public", "outside", "route_model", "combat_entry", "search", "b", "c",
         "action", "settlement", "terminal")


def without_times(value):
    if isinstance(value, dict):
        return {k:without_times(v) for k,v in value.items()
                if not k.endswith(("_ns","_s","_us")) and k not in {"seconds","timing","native_profile"}}
    if isinstance(value, list):
        return [without_times(x) for x in value]
    return value


def same_ignoring_times(left, right):
    if left==right:
        return True
    if isinstance(left,dict) and isinstance(right,dict):
        keys={k for k in left.keys() | right.keys()
              if not k.endswith(("_ns","_s","_us")) and k not in {"seconds","timing","native_profile"}}
        return all(k in left and k in right and same_ignoring_times(left[k],right[k]) for k in keys)
    if isinstance(left,list) and isinstance(right,list):
        return len(left)==len(right) and all(same_ignoring_times(a,b) for a,b in zip(left,right))
    return False


def settled_contents(world, stop):
    cards=world["cards"]

    def card(value):
        return cards[value] if isinstance(value,int) else value

    def board(state):
        zones={key:[card(c) for c in state[key]]
               for key in ("hand","play","discard","exhaust","top","bottom")}
        return state | zones | {"bag":[[card(c),n] for c,n in state["bag"]]}

    return [r | {"deck":[card(c) for c in r["deck"]],"cs":[[k,board(s)] for k,s in r["cs"]]}
            for r in by_first_act(world["settled"],stop,"entry_step")]


def read_shard(path, expected=None):
    packed=path.read_bytes()
    if expected is not None:
        assert hashlib.sha256(packed).hexdigest()==expected, path
    return orjson.loads(zlib.decompress(packed,31))


def by_first_act(rows, stop, key="step"):
    return [row for row in rows if row[key] < stop]


def boundary(world):
    mark = world.get("act2_milestones", {}).get("boss1")
    if mark:
        return mark["step"], mark["state"], True
    assert world["status"] in {"Boss1Clear","Death"},world["status"]
    return world["steps"], world["ov_end"], world["status"] == "Boss1Clear"


def get_arm(row, name):
    return next(row["arms"][key] for key in ARMS[name] if key in row["arms"])


def quote_rows(data, kind, stop):
    rows = by_first_act(data["result"][f"{kind}_receipts"], stop)
    return [row | {"samples": [{k:v for k,v in sample.items() if k not in {"verified", "proof"}}
                                for sample in row["samples"]]} for row in rows]


def trace(entry, materialize):
    world = entry["world"]
    stop, end, won = boundary(world)
    rows = by_first_act(world["rows"], stop)
    outside = [{k:r[k] for k in ("step", "menu", "mask", "base", "action", "offers", "opts", "pre", "post")}
               for r in rows]
    maps = world["maps"]
    def map_at(row):
        value = row["pre"].get("map")
        return maps[value] if isinstance(value, int) else value

    maps_timeline=[]
    previous=object()
    for row in rows:
        value=row["pre"].get("map")
        if value!=previous:
            maps_timeline.append(dict(step=row["step"],map=map_at(row)))
            previous=value
    return dict(
        map=maps_timeline,
        public=[{k:r[k] for k in ("step", "ov_pre", "ov_post", "ov")} for r in rows],
        outside=outside,
        route_model=by_first_act(entry["model_requests"], stop),
        combat_entry=by_first_act(world["ov_fights"], stop),
        search=by_first_act(world["search_log"], stop),
        b=quote_rows(entry, "b", stop),
        c=quote_rows(entry, "c", stop),
        action=world["tape"][:stop],
        settlement=settled_contents(world, stop) if materialize else by_first_act(world["settled"],stop,"entry_step"),
        terminal=[dict(step=stop, state=end, clear=won)],
    )


def first_delta(old, new, path=()):
    if type(old) is type(new):
        if isinstance(old, dict):
            for key in sorted(old.keys() | new.keys()):
                if key not in old or key not in new:
                    return list((*path,key)), old.get(key), new.get(key)
                if old[key] != new[key]:
                    return first_delta(old[key], new[key], (*path,key))
        elif isinstance(old, list):
            for i, (a,b) in enumerate(zip(old, new)):
                if a != b:
                    return first_delta(a, b, (*path,i))
            if len(old) != len(new):
                i = min(len(old),len(new))
                return list((*path,i)),old[i:i+1],new[i:i+1]
    return list(path), old, new


def step_at(row, idx, category, field):
    if row is None:
        return math.inf
    if category == "action":
        return idx
    if category == "settlement":
        if field and field[0] in {"actions","cs"} and len(field)>1 and isinstance(field[1],int):
            events=row[field[0]]
            return events[field[1]][0] if field[1]<len(events) else math.inf
        if field and field[0] not in {"entry_step","entry","enc","room","boss","deck","floor"}:
            return row["actions"][-1][0]+1 if row["actions"] else row["entry_step"]
        return row["entry_step"]
    return row["step"]


def compare(old, new):
    if not old["verified"] or not new["verified"]:
        return dict(resolved=False, old_error=old.get("error"), new_error=new.get("error"))
    cards1,cards2=(row["world"]["cards"] for row in (old,new))
    overlap=min(len(cards1),len(cards2))
    materialize=cards1[:overlap]!=cards2[:overlap]
    left, right = trace(old,materialize), trace(new,materialize)
    if all("act2_milestones" in entry["world"] for entry in (old,new)):
        for inputs,entry in zip((left,right),(old,new)):
            inputs["terminal"][0]["boss_milestone"]=entry["world"]["act2_milestones"]["boss1"]
    gaps = {}
    for category in ORDER:
        a,b=left[category],right[category]
        if category=="settlement" and not materialize and a!=b:
            a,b=(settled_contents(entry["world"],trace_data["terminal"][0]["step"])
                 for entry,trace_data in ((old,left),(new,right)))
        timestamps=category in {"search","b","c","route_model"}
        equal=same_ignoring_times if timestamps else lambda x,y:x==y
        if equal(a,b):
            continue
        i=next((i for i,(x,y) in enumerate(zip(a,b)) if not equal(x,y)),min(len(a),len(b)))
        x=a[i] if i<len(a) else None
        y=b[i] if i<len(b) else None
        field,v1,v2=first_delta(*(without_times(v) for v in (x,y))) if timestamps else first_delta(x,y)
        step=min(step_at(x,i,category,field),step_at(y,i,category,field))
        def excerpt(value):
            text=repr(value)
            return value if len(text)<=512 else text[:512]
        gaps[category]=dict(step=step, field=field, old=excerpt(v1), new=excerpt(v2))
    old_exit,new_exit=left["terminal"][0],right["terminal"][0]
    first=min(gaps,key=lambda k:(gaps[k]["step"],ORDER.index(k))) if gaps else None
    return dict(resolved=True, equal=not gaps, first=first, differences=gaps,
                old_clear=old_exit["clear"], new_clear=new_exit["clear"],
                old_hp=old_exit["state"]["hp"], new_hp=new_exit["state"]["hp"],
                old_steps=old_exit["step"], new_steps=new_exit["step"],
                evidence={category:len(left[category]) for category in ORDER})


def seed_stats(entry):
    assert entry["verified"]
    w=entry["world"]
    stop,end,won=boundary(w)
    start=next(r["ov_pre"] for r in w["rows"] if r["ov_pre"]["boss"])
    boss_rows=[r["entry"] for r in w["ov_fights"] if r["step"] < stop and r["room"] in ("Boss","boss")]
    assert len(boss_rows)<=1 and (not won or boss_rows)
    boss=boss_rows[0] if boss_rows else None
    resources=None
    if boss:
        resources={k:boss[k] for k in ("hp","max","gold")}
        for field in ("deck","relics","potions"):
            resources[field]=sum(x is not None for x in boss[field])
    return dict(region=start["region"], boss=start["boss"], reached=bool(boss), clear=won,
                boss_resources=resources, final_hp=end["hp"])


def shards(manifest, start, snapshot=None, width=8, follow=False):
    if manifest.exists():
        records=read(manifest)["parts"]
    elif follow:
        records=[dict(raw={"path":(manifest.parent/"worlds"/f"{i:04}.json.gz").relative_to(ASSET).as_posix()},
                      seeds=seeds) for i,seeds,_ in read(manifest.parent/"plan.json")["work"]]
    else:
        assert snapshot is not None, f"Missing final manifest {manifest}"
        paths=sorted((manifest.parent/"worlds").glob("*.json.gz"))[:snapshot]
        records=[dict(raw=pin(p),seeds=[r["seed"] for r in read_shard(p)]) for p in paths]
    grouped={}
    for part in records:
        seeds=part["seeds"]
        name=(seeds[0]-start)//width
        if any((s-start)//width != name for s in seeds):
            # Strided latest samples may straddle block boundaries. Reuse their pins.
            for offset in {((s-start)//width) for s in seeds}:
                grouped.setdefault(offset,[]).append(part["raw"])
        else:
            grouped.setdefault(name,[]).append(part["raw"])
    return grouped


def load_block(parts, start, block, width):
    entries={}
    seen={}
    for ref in parts:
        path=ASSET/ref["path"]
        digest=ref.get("sha256")
        if digest is None:
            while not path.is_file():
                if list((path.parent.parent/"jobs").glob("*.json")):
                    raise FileNotFoundError(f"Stopped job did not produce {path}")
                sleep(1)
            packed=path.read_bytes()
            digest=hashlib.sha256(packed).hexdigest()
            seen[ref["path"]]=digest
            rows=orjson.loads(zlib.decompress(packed,31))
        else:
            rows=read_shard(path,digest)
        for row in rows:
            seed=row["seed"]
            if (seed-start)//width==block:
                assert seed not in entries
                entries[seed]=row
    return entries,seen


def task(arg):
    start, block, original, reruns, do_stats, *sizes=arg
    width=sizes[0] if sizes else 32
    base,seen=load_block(original,start,block,width)
    stats={}
    if do_stats:
        stats={s:{a:seed_stats(get_arm(row,a)) for a in ARMS} for s,row in base.items()}
        assert all(len({(r["region"],r["boss"]) for r in rows.values()})==1 for rows in stats.values())
    pairs={}
    for label, pins, arms in reruns:
        current,computed=load_block(pins,start,block,width)
        seen.update(computed)
        assert current.keys() <= base.keys()
        pairs[label]=[dict(seed=s,arm=a,**compare(get_arm(base[s],a),get_arm(row,a)))
                      for s,row in sorted(current.items()) for a in arms]
    return stats,pairs,seen


def grouped_stats(rows):
    grouped=defaultdict(list)
    for arms in rows.values():
        r=arms["official"]
        grouped["all"].append(arms)
        grouped[r["region"]].append(arms)
        grouped[f'{r["region"]}/{r["boss"]}'].append(arms)
    result={}
    for group, rows in grouped.items():
        outcome={}
        for a in ARMS:
            worlds=[row[a] for row in rows]
            reached=[w["boss_resources"] for w in worlds if w["reached"]]
            wins=sum(w["clear"] for w in worlds)
            plus=sum(row[a]["clear"] and not row["official"]["clear"] for row in rows)
            minus=sum(not row[a]["clear"] and row["official"]["clear"] for row in rows)
            n=len(rows)
            delta=(plus-minus)/n
            se=math.sqrt(((plus+minus)/n-delta**2)/n)
            outcome[a]=dict(clear=wins,reached=len(reached),gains=plus,losses=minus,
                            paired_ci=[delta-1.96*se,delta+1.96*se],
                            boss_entry={key:sum(r[key] for r in reached)/len(reached)
                                        for key in reached[0]} if reached else {})
        result[group]=dict(n=len(rows),arms=outcome)
    return result


def decomposition(a,b):
    strata={key for key in a if "/" in key} | {key for key in b if "/" in key}
    assert strata <= a.keys() & b.keys()
    result={}
    for arm in ARMS:
        w=[(left[key]["n"]/left["all"]["n"],right[key]["n"]/right["all"]["n"])
           for key in sorted(strata) for left,right in [(a,b)]]
        r=[(a[key]["arms"][arm]["clear"]/a[key]["n"],b[key]["arms"][arm]["clear"]/b[key]["n"])
           for key in sorted(strata)]
        composition=sum((w2-w1)*(r1+r2)/2 for (w1,w2),(r1,r2) in zip(w,r))
        within=sum((w2+w1)*(r2-r1)/2 for (w1,w2),(r1,r2) in zip(w,r))
        p=[v["arms"][arm]["reached"]/v["n"] for v in (a["all"],b["all"])]
        q=[v["arms"][arm]["clear"]/v["arms"][arm]["reached"] for v in (a["all"],b["all"])]
        result[arm]=dict(composition=composition,within=within,
                         boss_reach=(p[1]-p[0])*sum(q)/2,
                         boss_conversion=(q[1]-q[0])*sum(p)/2)
    return result


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--compare", action="append", default=[], metavar="PANEL:RUN[:REFERENCE]")
    cli.add_argument("--historical-stats", action="store_true")
    cli.add_argument("--snapshot",type=int,help="Compare at most this many completed shards if a run is still active")
    cli.add_argument("--follow",action="store_true",help="Read published shards while the frozen run finishes")
    cli.add_argument("--workers",type=int,default=4)
    args=cli.parse_args()
    if not args.workers:
        gc.disable()
    runs=defaultdict(list)
    for spec in args.compare:
        panel, name, *ref=spec.split(":")
        reference=ROOT/ref[0]/"result.json" if ref else ORIGINS[panel]
        runs[panel,reference].append(name)
    if args.historical_stats:
        for panel, ref in ORIGINS.items():
            runs.setdefault((panel,ref),[])
    stats, results, checked={}, defaultdict(list), {}
    for (panel,reference), names in runs.items():
        start,count=PANELS[panel]
        original=shards(reference,start,args.snapshot,follow=args.follow)
        do_stats=args.historical_stats and reference==ORIGINS[panel]
        lists={}
        for name in names:
            folder=ROOT/name
            manifest=folder/"result.json"
            arms=read(folder/"plan.json")["arms"]
            lists[name]=(shards(manifest,start,args.snapshot,follow=args.follow),arms)
        blocks=set(original) if do_stats else {block for chunks,_ in lists.values() for block in chunks}
        tasks=[(start,block,original[block],[(name,chunks[block],arms)
                for name,(chunks,arms) in lists.items() if block in chunks],do_stats,8)
                for block in sorted(blocks)]
        if do_stats:
            stats[panel]={}
        with (ProcessPoolExecutor(max_workers=args.workers,initializer=gc.disable) if args.workers else nullcontext()) as pool:
            mapper=pool.map if pool else map
            for num,(metrics,pairs,seen) in enumerate(mapper(task,tasks),1):
                checked.update(seen)
                if do_stats:
                    stats[panel].update(metrics)
                for name, rows in pairs.items():
                    results[name].extend(rows)
                if num%8==0 or num==len(tasks):
                    print(panel,reference.parent.name,num,len(tasks),flush=True)
    summary={}
    if checked:
        manifested={}
        for filename in checked:
            path=ASSET/filename
            manifest=path.parent.parent/"result.json"
            if manifest not in manifested:
                while not manifest.is_file():
                    if list((manifest.parent/"jobs").glob("*.json")):
                        raise FileNotFoundError(f"Stopped job did not publish {manifest}")
                    sleep(1)
                manifested[manifest]={r["raw"]["path"]:r["raw"]["sha256"] for r in read(manifest)["parts"]}
            assert manifested[manifest][filename]==checked[filename],filename
        summary["live_shards_checked"]=len(checked)
    if stats:
        assert all(len(stats[panel])==PANELS[panel][1] for panel in stats)
        groups={panel:grouped_stats(rows) for panel,rows in stats.items()}
        for panel,g in groups.items():
            assert tuple(g["all"]["arms"][a]["clear"] for a in ARMS)==EXPECTED[panel]
        save(output()/"historical-seeds.json.gz",stats)
        summary["historical"]=groups
        summary["panel_decomposition"]=decomposition(groups["outer4"],groups["act2"])
    summary["compares"]={}
    for name,rows in results.items():
        counts=Counter()
        evidence=Counter()
        for r in rows:
            arm=r["arm"]
            category=("equal" if r["equal"] else "different") if r["resolved"] else "unresolved"
            counts[f"{arm}/{category}"]+=1
            if r["resolved"]:
                counts[f'{arm}/{int(r["old_clear"])}->{int(r["new_clear"])}']+=1
                evidence.update(r["evidence"])
                if r["first"]:
                    counts[f'{arm}/first/{r["first"]}']+=1
        save(output()/f"{name}-pairs.json.gz",rows)
        summary["compares"][name]=dict(counts=dict(counts),evidence=dict(evidence),
                                        pairs=pin(output()/f"{name}-pairs.json.gz"))
    save(output()/"summary.json",summary)


if __name__=="__main__":
    main()
