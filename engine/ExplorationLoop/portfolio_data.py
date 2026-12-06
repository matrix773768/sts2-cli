"""Restore policy identities and exact physical-entry histories from opened ledgers."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from time import perf_counter, time
import gzip
import json

from portfolio_paths import ASSET, EXP, OUT, RAW, checked, cutoff, digest, pin, read, save
from pipeline import digest as native_digest

HARD=EXP/"m1-rep-12i-hard"
LEARN=EXP/"m1-rep-12j-hard-learn/first"
LOOP=EXP/"m1-rep-14-loop-1"
DOSE=EXP/"m1-rep-14-loop-1.1"
LARGE=EXP/"m1-rep-14-loop-2-large"
JOINT=EXP/"m1-rep-13-search-3"
HIST=EXP/"m1-rep-12h-night"
LEGACY="CombatValue/154673"
DEFS=read(HIST/"protocol.json")["assets"]
FILES={}
GAPS=[]
LEDGERS={}
POLICIES={}


def tracked(path):
    LEDGERS[path.relative_to(EXP.parent).as_posix()]=sha256(path.read_bytes()).hexdigest()
    return read(path)


def payload(ref):
    path,data=checked(ref)
    return ref,json.loads(gzip.decompress(data) if path.suffix==".gz" else data)


def raw_key(row):
    return row["seed"],row["offset"]


def weight_ref(ref,base=None):
    if base is not None:
        path=base/ref["path"]
        ref=dict(ref,path=path.relative_to(ASSET).as_posix())
    FILES[ref["path"]]=ref
    return ref


@lru_cache
def tensor_fingerprint(path,sha,joint):
    import torch
    loc,_=checked(dict(path=path,sha256=sha))
    state=torch.load(loc,map_location="cpu",weights_only=False)
    state=state.get("model",state.get("weights"))
    assert isinstance(state,dict) and state
    if joint:
        state={k[2:]:v for k,v in state.items() if k.startswith("c.")}
    tag=sha256()
    for key,t in sorted(state.items()):
        assert torch.is_tensor(t)
        tag.update(digest([key,str(t.dtype),list(t.size())]).encode())
        tag.update(t.detach().contiguous().numpy().tobytes())
    return tag.hexdigest(),sum(t.numel() for t in state.values())


def register(name,weight,budget,architecture=LEGACY,mechanism="open-greedy",*,joint=False,extra=None):
    if name in POLICIES:
        assert POLICIES[name]["weight"]==weight and POLICIES[name]["budget"]==budget
        return
    pins={"actor":DEFS["combat"],"outside":DEFS["outside"],"original_replayer":DEFS["greedy"]}
    for ref in pins.values():
        FILES[ref["path"]]=ref
    compatible=budget=="O96" and mechanism=="open-greedy"
    extra=extra or {}
    for obj in extra.values():
        if isinstance(obj,dict) and "path" in obj and "sha256" in obj:
            FILES[obj["path"]]=obj
    restoration=dict(actor="U5313",environment="v0.113.0 Ironclad A10 NoSL Act 1",
                     search=mechanism,budget=budget,r_admission=mechanism=="legacy-R",arch=architecture,
                     native_exact_deploy=mechanism=="open-greedy",engine_pins=pins,implementation=extra,
                     entrance="12I-opened-developer")
    weights=None
    restorable=False
    if weight:
        weight_ref(weight)
        try:
            weights=tensor_fingerprint(weight["path"],weight["sha256"],joint)
            restorable=True
        except (OSError,ValueError,AssertionError,RuntimeError,TypeError) as exc:
            GAPS.append(dict(policy=name,weight=weight,error=f"{type(exc).__name__}: {exc}"))
    if not weight and extra.get("native"):
        try:
            checked(extra["native"])
            restorable=True
        except (OSError,ValueError) as exc:
            GAPS.append(dict(policy=name,error=str(exc)))
    equivalence=dict(budget=budget,mechanism=mechanism,arch=architecture,
                     weights=weights[0] if weights else weight and weight["sha256"],
                     variant=extra if not compatible else {})
    if weights is None and not extra:
        equivalence["name"]=name
    POLICIES[name]=dict(weight=weight,tensor_sha=weights[0] if weights else None,
                        tensor_parameters=weights[1] if weights else None,
                        strategy_sha=digest(equivalence),budget=budget,contract=restoration,
                        compatible=compatible,restorable=restorable,known_termination=name=="K16-LARGE-G3",
                        performance={},expected={},provenance=[],certification=[])


def rosters():
    result={}
    manifests={}
    room_ids={}
    all_entries={}
    for panel,fn in (("Hard","panel.json"),("Natural","natural-panel.json")):
        obj=tracked(HARD/fn)
        manifests[panel]=LEDGERS[(HARD/fn).relative_to(EXP.parent).as_posix()]
        entries={}
        sources={Path(ref["path"]).name:ref for ref in obj["sources"]}
        for each in obj["panels"].values():
            for case in each:
                q=case["job"]
                key=q["seed"],len(q["prefix"])
                assert key not in entries
                assert case["source"] in sources
                source=sources[case["source"]]
                FILES[source["path"]]=source
                pid=f'{q["seed"]}:{digest(q["prefix"])}'
                e=dict(physical_id=pid,job=q,entry=case["entry"],before=case["before"],deck=case["deck"],
                       source_name=case["source"],source=source)
                entries[key]=(pid,case)
                assert all_entries.setdefault(pid,e)==e
        result[panel]=entries
    screens=tracked(LOOP/"evaluation-plan.json")["screen"]
    room_ids={p+"Screen":[result[p][tuple(k)][0] for k in keys] for p,keys in screens.items()}
    for p,items in result.items():
        room_ids[p]=[pid for pid,_ in items.values()]
    return result,manifests,room_ids,all_entries


def finish_rows(name,panel,rows,roster,ref,ledger):
    policy=POLICIES[name]
    for row in rows:
        key=raw_key(row)
        assert key in roster,(name,panel,key)
        pid,case=roster[key]
        q=case["job"]
        actual=row.get("fight",row)
        status=row.get("status")
        result=dict(asset=ref["path"],receipt=ledger,proof=row.get("proof"),
                    prefix_sha=pid.split(":")[1],floor=q["floor"],enc=q["enc"],room=q["room"],
                    entry=case["entry"])
        if row.get("verified") and status not in ("Truncated","Unresolved","Unsupported","EnginePanic","Illegal"):
            assert (actual["floor"],actual["enc"],actual["room"],row["entry"])==(q["floor"],q["enc"],q["room"],case["entry"])
            # Compact local fights index from the restored battle, whereas row.offset indexes the Act tape.
            assert actual.get("entry_step",key[1]) in (0,key[1])
            if "before" in actual:
                assert actual["before"]==case["before"]
            if "deck" in row:
                assert row["deck"]==case["deck"]
            if not row["win"]:
                assert row["hp"]==0
            result.update(status="victory" if row["win"] else "death", hp=row["hp"],win=row["win"],
                          loss=row["entry"]-row["hp"],potions=row["potions"],tape=native_digest(row["actions"]),
                          actions=len(row["actions"]),search=row.get("search",row.get("cost",row.get("aux"))))
            if result["search"] and "r" in result["search"]:
                result["search"]={k:v for k,v in result["search"].items() if k!="r"}
        else:
            reason=status or row.get("error") or "native replay missing or mismatched"
            code="truncated" if "Truncated" in reason else "unresolved" if "Unresolved" in reason else "native_anomaly"
            result.update(status=code,error=reason)
        data=policy["performance"].setdefault(panel,{})
        prior=data.setdefault(pid,result)
        if prior is not result:
            assert all(prior.get(k)==result.get(k) for k in ("status","hp","win","potions","tape")),(name,panel,pid,prior,result)


def load_runs(name,panel,files,roster,ledger,binding,expected):
    data=POLICIES[name]
    file_id=ledger.relative_to(EXP.parent).as_posix()
    data["provenance"].append(dict(panel=panel,receipt=file_id,binding=binding["type"],expected=len(expected)))
    for key in expected:
        pid=roster[tuple(key)][0]
        data["expected"].setdefault(panel,{})[pid]=file_id
    with ThreadPoolExecutor(6) as pool:
        def safely(ref):
            try:
                return payload(ref)
            except (OSError,ValueError) as exc:
                return ref,exc
        for ref,part in pool.map(safely,files):
            FILES[ref["path"]]=ref
            if isinstance(part,Exception):
                GAPS.append(dict(policy=name,panel=panel,asset=ref,error=str(part)))
                continue
            if time()+20>=cutoff("safe"):
                raise TimeoutError("asset intake cutoff")
            if binding["type"]=="hard":
                assert part["panel"]==binding["hash"] and part["definition"]==binding["definition"]
                rows=part["records"]
            elif binding["type"]=="learn":
                assert part["identity"]==binding["identity"]
                rows=part["records"]
            elif binding["type"]=="loop":
                assert part["policy"]==binding["policy"]
                rows=part["rows"]
                assert part["entrances"]==native_digest([roster[raw_key(r)][1] for r in rows])
            elif binding["type"]=="joint":
                assert part["job"]==binding["policy"] and part["panel"]==panel
                rows=part["rows"]
            else:
                rows=part
                assert [list(raw_key(r)) for r in rows]==expected
            data["certification"].append(dict(asset=ref["path"],entries=len(rows),
                                               verified=sum(r.get("verified") is True for r in rows)))
            finish_rows(name,panel,rows,roster,ref,file_id)


def historical(index,manifests):
    for panel,prefix in (("Hard","battle"),("Natural","natural")):
        roster=index[panel]
        for path in sorted(HARD.glob(f"{prefix}-*.json")):
            if path.name in ("natural-panel.json","natural-panel-policy.json"):
                continue
            x=tracked(path)
            if "arm" not in x:
                continue
            n=x["arm"]
            definition=x["definition"]
            assert x["panel"]==manifests[panel]
            native=definition.get("native",{})
            if "binary" in definition:
                b=definition["binary"]
                native=dict(path=b["binary"],sha256=b["sha256"])
            if n.startswith(("V","R")):
                native=DEFS["r64_engine"] if n.startswith("R") else DEFS["open"]
            base=definition.get("weight",DEFS["value"] if n in ("O96","O64","A32","12C","12D-F") else None)
            if n.startswith("R"):
                mechanism="legacy-R"
                arch=LEGACY+"+historicalR"
                cap="A32"
            elif n.startswith(("V","O","A32")):
                mechanism="open-greedy" if n.startswith("O") else "actor-root32"
                arch=LEGACY
                cap=n if n.startswith("O") else "A32"
            else:
                mechanism=n
                arch="historical/"+n
                cap="historical"
            extra=dict(native=native,historical=definition)
            register("12I-"+n,base,cap,arch,mechanism,extra=extra)
            load_runs("12I-"+n,panel,x["files"],roster,path,dict(type="hard",hash=x["panel"],definition=definition),list(roster))
        for path in sorted(LEARN.glob(f"dev-{panel}-*.json")):
            if path.stem.endswith(("-metrics","-controls")):
                continue
            x=tracked(path)
            ident=x["identity"]
            assert ident["panel"]==manifests[panel]
            n="J-B" if ident["name"]=="J-B-2048-O96" else ident["name"]
            cap=ident["budget"]
            register(n,ident["weight"],cap,mechanism="open-greedy" if cap=="O96" else "actor-root32")
            load_runs(n,panel,x["files"],roster,path,dict(type="learn",identity=ident),list(roster))


def loops(index):
    open_screen=read(LOOP/"evaluation-plan.json")["screen"]
    for directory in (LOOP, DOSE, LARGE):
        for path in sorted(directory.glob("*.json")):
            if not path.name.startswith(("screen-","final-")) or not path.stem.split("-")[-1].isdigit():
                continue
            if "screen-raw" in path.stem:
                continue
            item=tracked(path)
            obj=item.get("result",item)
            if "policy" not in obj or "panels" not in obj:
                continue
            p=obj["policy"]
            if "gen" not in p or "weight" not in p:
                continue
            name=f'{p["arm"]}-G{p["gen"]}'
            register(name,p["weight"],"O96")
            for panel,data in obj["panels"].items():
                keys=open_screen[panel] if path.name.startswith("screen") else list(index[panel])
                load_runs(name,panel,data["files"],index[panel],path,dict(type="loop",policy=p),keys)


def joined(index):
    for panel,roster in index.items():
        for model in ("F-Joint","R2"):
            path=JOINT/f"battle-{model}-{panel}-progress.json"
            x=tracked(path)
            p=x["model"]
            name=f'{model}-{p["step"]}-C-only'
            assert not p["release"]
            register(name,p["weight"],"O96",joint=True)
            load_runs(name,panel,x["files"],roster,path,dict(type="joint",policy=p),list(roster))


def temporals(index):
    root=EXP/"m1-rep-12-temp-2c-night/first/value"
    raw=ASSET/"experiment-logs/rep12-temp-2c-night/first/value"
    for arm in ("B","N1","N2","N4","T1"):
        for path in sorted((root/arm/"battle").glob("*/*/*/result.json")):
            x=tracked(path)
            if x["label"] not in index or x["stage"] not in ("full","screen"):
                continue
            step=x["step"]
            cp=tracked(root/arm/"points"/f"{step:05}.json")
            ref=weight_ref(cp["deployment"],raw.parent)
            name=f"TEMP-2C-{arm}-{step}"
            register(name,ref,"O96",LEGACY if arm=="B" else ("Temporal/T1-v2" if arm=="T1" else "Temporal/T0-v2"))
            ref=weight_ref(x["records"],raw/arm)
            load_runs(name,x["label"],[ref],index[x["label"]],path,dict(type="temporal"),x["keys"])
    root=EXP/"m1-rep-12-temp-2b/first"
    raw=ASSET/"experiment-logs/rep12-temp-2b/first"
    for path in sorted((root/"battle").glob("*/*/*/result.json")):
        x=tracked(path)
        if x["label"] not in index or x["stage"] not in ("full","screen"):
            continue
        step=x["step"]
        point=root/"points"/f"{step:05}.json"
        if not point.exists():
            GAPS.append(dict(policy=f"TEMP-2B-{step}",issue="checkpoint receipt path unresolved",
                             receipt=path.relative_to(EXP.parent).as_posix()))
            continue
        cp=tracked(point)
        ref=weight_ref(cp["deployment"],raw)
        name=f"TEMP-2B-{step}"
        register(name,ref,"O96","Temporal/T0-v2")
        ref=weight_ref(x["records"],raw)
        load_runs(name,x["label"],[ref],index[x["label"]],path,dict(type="temporal"),x["keys"])


def merged():
    representatives={}
    for name,p in POLICIES.items():
        h=p["strategy_sha"]
        stable=representatives.setdefault(h,name)
        p["canonical"]=stable
        if stable==name:
            continue
        existing=POLICIES[stable]
        for panel,rows in p["performance"].items():
            dst=existing["performance"].setdefault(panel,{})
            for pid,r in rows.items():
                prior=dst.setdefault(pid,r)
                assert all(prior.get(k)==r.get(k) for k in ("status","hp","win","potions","tape")),(stable,name,pid)
        for panel,rows in p["expected"].items():
            existing["expected"].setdefault(panel,{}).update(rows)
    return representatives


def main():
    started=perf_counter()
    index,manifests,panels,entries=rosters()
    for loader,args in ((historical,(index,manifests)),(loops,(index,)),(joined,(index,)),(temporals,(index,))):
        loader(*args)
        print("verified source family",loader.__name__,"strategies",len(POLICIES),"assets",len(FILES),flush=True)
    identities=merged()
    raw=RAW/"portfolio-matrix.json.gz"
    save(raw,dict(panels=panels,entries=entries,policies=POLICIES))
    summary={}
    for k,p in POLICIES.items():
        summary[k]={j:v for j,v in p.items() if j not in ("performance","expected","certification")}
        summary[k].update(coverage={name:Counter(
            p["performance"].get("Hard" if name.startswith("Hard") else "Natural",{}).get(pid,{}).get("status",
                "asset_missing" if pid in p["expected"].get("Hard" if name.startswith("Hard") else "Natural",{}) else "not_evaluated")
            for pid in ids) for name,ids in panels.items()},certified_shards=len(p["certification"]))
    manifest=RAW/"portfolio-inputs.json.gz"
    save(manifest,dict(assets=list(FILES.values()),ledger=LEDGERS,gaps=GAPS))
    save(OUT/"catalog.json",dict(policies=summary,original=len(POLICIES),distinct=len(identities),
        elapsed=perf_counter()-started,panels={p:len(x) for p,x in panels.items()},matrix=pin(raw),
        fingerprint_manifest=pin(manifest),gaps=GAPS))
    print("matrix",len(POLICIES),len(identities),"gaps",len(GAPS),flush=True)


if __name__=="__main__":
    main()
