"""Isolated FULL/TRACE/SAMPLE timing and out-of-window shadow audit."""
import atexit
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys
from time import perf_counter
import traceback

from act2_entry import BASE, POLICY, REPO, named_run, open_pin, pin, read, save, sha
from act2_play import ARMS, DOMAINS, Lab, without_times
from act2_proof import verify
from official20 import ARM
from runtime20 import crosscheck_query

MODES = ("FULL", "TRACE10", "SAMPLE5", "TRACE5", "SAMPLE10", "FULL-repeat")
NAMESPACE = "rep22-act2-0.audit.v1"
RESOLVED = {"Death", "Boss1Clear", "BattleVictory"}
RARE_RESOURCES = {"SneckoEye", "StrangeSpoon", "UnceasingTop", "TinyMailbox", "FresnelLens"}
LAB = None


def key(*parts):
    return int.from_bytes(sha256(json.dumps([NAMESPACE, *parts], separators=(",", ":")).encode()).digest()[:8], "big")


def random_groups(families, phase, percentage):
    unique=set(families)
    return sorted(sorted(unique,key=lambda n: key(phase,n))[:ceil(len(unique)*percentage/100)])


def high_risk(world, data):
    reasons=[]
    if world["status"] not in RESOLVED or data["invalid"]:
        reasons.append("technical or native alert")
    if any(f["entry"]<=3 for f in world["settled"]):
        reasons.append("entry HP at most 3")
    if any("FairyInABottle" in str(f["before"]) or "LizardTail" in str(f["before"]) for f in world["settled"]):
        reasons.append("revival resource")
    if any(RARE_RESOURCES & {item[0] for item in f["before"][2]} for f in world["settled"]):
        reasons.append("rare resource interaction")
    if any(f["room"] not in {"Weak","Normal","Ordinary","Elite","Boss"} for f in world["settled"]):
        reasons.append("noncatalogued battle room")
    if any(len(f["actions"])>=180 for f in world["settled"]):
        reasons.append("long settled battle")
    if any(s.get("failure") for kind in ("b_receipts","c_receipts") for q in data[kind] for s in q["samples"]):
        reasons.append("online rejected condition")
    return reasons


def choose_level(panel, mode, seed, selected, reasons):
    if mode.startswith("FULL") or reasons or (mode.startswith("SAMPLE") and seed in selected):
        return "FULL", None
    if mode.startswith("TRACE"):
        percent=int(mode.removeprefix("TRACE"))
        return "TRACE", lambda kind,quote: key("quote",panel,seed,kind,quote["step"]) % 100 < percent
    return "ONLINE", None


def contract_fields(world):
    fields=("status","tape","settled","search_log","outer_root","outer_after","ov_end","rows")
    sem=without_times({k:world[k] for k in fields if k in world})
    return sha256(json.dumps(sem,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def init(output, exe, panel):
    global LAB
    if panel=="run":
        LAB=Lab(output,exe)
    else:
        import bs_collect
        bs_collect.RAW=output
        LAB=bs_collect.StandardLab()
        sys.path.append(str(Path(__file__).resolve().parent.with_name("m1-rep-21-perf-1")))
        from proof_adapter import NativeBuildProof
        from native22 import Proof
        artifact=read(REPO.parent/"sts2-assets/experiment-logs/rep21-perf-1/proof-v1/artifact.json")
        original=LAB.check
        assert isinstance(original,Proof)
        original.close()
        LAB.check=NativeBuildProof(open_pin(artifact["binary"]))
    atexit.register(close)


def close():
    LAB.close()


def produce(panel, item):
    seed=item["seed"]
    if panel=="run":
        world,data=LAB.produce(seed,ARMS["Legacy-A2"],act2=False,chance=False)
        return world,data,None
    query=dict(prefix=item["prefix"],hp=item["h"],enc=item["enc"],key=item["key"],bs_progress=item["boss"])
    world,data=LAB.collect_battle(seed,query,ARM)
    crosscheck_query(world["outer_root"],query)
    assert world["outer_root"]["source"]["hp"]==item["public"]["hp"]
    return world,data,query


def prove(panel, seed, world, data, query, level, keep_quote):
    if level=="ONLINE":
        return dict(actual=False,passed=0,skipped=sum(not s.get("failure") for kind in ("b_receipts","c_receipts")
                                                     for q in data[kind] for s in q["samples"]))
    if panel=="run":
        if level=="FULL":
            keep_quote=lambda _k,_q: True
        receipt=verify(LAB,seed,world,data,"off",keep_quote,act2=False)
        counts=receipt["counts"]
        return dict(actual=True,passed=counts.get("b_passed",0)+counts.get("c_passed",0),
                    skipped=counts.get("b_skipped",0)+counts.get("c_skipped",0),
                    actual_s=receipt["actual_s"],outside_s=receipt["outside_s"],
                    conditional_s=receipt["b_proof_s"]+receipt["c_proof_s"])
    if keep_quote is not None:
        selector=keep_quote
        keep_quote=lambda kind,quote: selector(kind.removeprefix("conditional_").lower(),quote)
    tracked=LAB.prove_battle(seed,query,ARM,world,data,keep_quote)
    passed=tracked.get("short_verified",0)
    available=sum(not s.get("failure") for key in ("conditional_B","conditional_C")
                  for q in tracked[key] for s in q["samples"])
    return dict(actual=True,passed=passed,skipped=available-passed)


def measured(request):
    panel,mode,items,selected,output,part=request
    rows=[]
    records=[]
    for item in items:
        seed=item["seed"]
        start=perf_counter()
        world=data=query=None
        try:
            world,data,query=produce(panel,item)
            produced=perf_counter()-start
            reasons=high_risk(world,data)
            level,choose=choose_level(panel,mode,seed,selected,reasons)
            tick=perf_counter()
            proof=prove(panel,seed,world,data,query,level,choose)
            result=dict(id=item["id"],seed=seed,status=world["status"],live_s=produced,
                        proof_s=perf_counter()-tick,proof=proof,level=level,random_selected=seed in selected,
                        directed=reasons,signature=contract_fields(world))
            records.append(dict(result=result,world=world,data=data,query=query))
        except Exception:
            result=dict(id=item["id"],seed=seed,error=traceback.format_exc(),level="QUARANTINED")
            if world is not None:
                records.append(dict(result=result,world=world,data=data,query=query))
        rows.append(result)
    raw=output/panel/mode/f"{part:05d}.json.gz"
    save(raw,records)
    return dict(raw=pin(raw),rows=rows)


def shadow(request):
    panel,ref,selection,expected=request
    rows=[]
    for record in read(open_pin(ref)):
        r=record["result"]
        if r["seed"] not in selection and not r["directed"]:
            continue
        row=dict(id=r["id"],seed=r["seed"],random=r["seed"] in selection, directed=bool(r["directed"]))
        try:
            proof=prove(panel,r["seed"],record["world"],record["data"],record["query"],"FULL",None)
            assert contract_fields(record["world"])==expected[r["id"]]
            row["passed"]=proof
        except Exception:
            row["error"]=traceback.format_exc()
        rows.append(row)
    return rows


def fault_probe(request):
    panel,ref=request
    records=read(open_pin(ref))
    example=next(r for r in records if r["world"]["settled"] and r["data"]["b_receipts"])
    cases=("settlement_hp","outside_gold","conditional_key","false_death")
    evidence={}
    for kind in cases:
        evidence[kind]={}
        for level in ("FULL","TRACE","ONLINE"):
            r=deepcopy(example)
            world,data=r["world"],r["data"]
            if kind=="settlement_hp":
                world["settled"][0]["hp"]+=1
            elif kind=="outside_gold":
                world["rows"][0]["ov_post"]["gold"]+=1
            elif kind=="conditional_key":
                data["b_receipts"][0]["samples"][0]["key"]^=1
            else:
                world["status"]= "Death" if world["status"]!="Death" else "Truncated"
                if example["world"]["status"]=="Death":
                    world["ov_end"]["hp"]+=1
            verdict={"rejected":False}
            try:
                prove(panel,r["result"]["seed"],world,data,None,level,
                      (lambda _k,_q: False) if level=="TRACE" else None)
            except Exception as exc:
                verdict=dict(rejected=True,reason=str(exc))
            evidence[kind][level]=verdict
    return evidence


def fixed_panels(name, limit):
    old=read(REPO/"experiments/m1-rep-21-perf-0/panels.json")
    if name=="run":
        old_seeds=[r["seed"] for r in old["run"][:limit]]
        new_seeds=list(range(DOMAINS["verification"][0], DOMAINS["verification"][0]+max(4,limit//4)))
        return [dict(id=str(seed),seed=seed,cohort=cohort) for group,cohort in ((old_seeds,"PERF-0"),(new_seeds,"fresh")) for seed in group]
    groups=defaultdict(list)
    for item in old["build"][:limit]:
        groups[item["source"]["path"]].append(item)
    index={}
    for group in groups.values():
        archive={r["job"]["id"]: r["job"] for r in read(open_pin(group[0]["source"]))}
        for item in group:
            index[item["id"]]=archive[item["id"]] | {"boss":item["tier"]=="boss"}
    return [index[r["id"]] for r in old["build"][:limit]]


def run(output, native, panel, count="32", workers="6"):
    assert panel in ("run","build")
    exe=open_pin(read(named_run(native)/"artifact.json")["binary"])
    began=perf_counter()
    workers=int(workers)
    items=fixed_panels(panel,int(count))
    families=[item["seed"] for item in items]
    selected={f"SAMPLE{p}":random_groups(families,panel+f"-random{p}",p) for p in (10,5)}
    shadow_families=random_groups(families,panel+"-shadow",25)
    save(output/"plan.json",dict(base=BASE,policy=sha(POLICY),namespace=NAMESPACE, panel=panel,
        worker_count=workers,modes=MODES,items=items,random=selected,shadow=shadow_families,
        directed=["new or unresolved path", "entry HP <= 3", "revival resource", "noncatalogued battle room",
                  "long encounter", "online rejected condition"],rare_resources=sorted(RARE_RESOURCES)))
    phases={}
    reference=None
    with ProcessPoolExecutor(max_workers=workers,initializer=init,initargs=(output,exe,panel)) as pool:
        for mode in MODES:
            batches=[(panel,mode,items[i:i+3],selected.get(mode,[]),output,i//3) for i in range(0,len(items),3)]
            tick=perf_counter()
            parts=[]
            stop_allocation=False
            for start in range(0,len(batches),workers):
                wave=list(pool.map(measured,batches[start:start+workers]))
                parts.extend(wave)
                stop_allocation=any("error" in r or (reference is not None and r["signature"]!=reference[r["id"]])
                                    for part in wave for r in part["rows"])
                if stop_allocation:
                    break
            phases[mode]=dict(wall_s=perf_counter()-tick,parts=parts)
            print(panel,mode,round(phases[mode]["wall_s"],2),flush=True)
            measured_rows=[r for part in parts for r in part["rows"]]
            failures=[r for r in measured_rows if "error" in r]
            signatures={r["id"]:r["signature"] for r in measured_rows if "signature" in r}
            if stop_allocation or failures or (reference is not None and signatures!=reference):
                save(output/"result.json",dict(panel=panel,rows=len(items),phases=phases,errors=failures,
                     quality="quarantined",recovery="Suspend affected allocation. Restore FULL and requalify the identity."))
                raise RuntimeError("Mode mismatch. Allocation stopped and related batches quarantined.")
            if reference is None:
                reference=signatures
        measurements={mode:[r for p in val["parts"] for r in p["rows"]] for mode,val in phases.items()}
        errors={mode:[r for r in rows if "error" in r] for mode,rows in measurements.items()}
        equality={mode:sum(r.get("signature")==b.get("signature") and "signature" in r for r,b in zip(rows,measurements["FULL"],strict=True))
                  for mode,rows in measurements.items()}
        expected={r["id"]:r["signature"] for r in measurements["FULL"] if "signature" in r}
        shadows={}
        tick=perf_counter()
        for mode in MODES[1:-1]:
            records=list(pool.map(shadow,[(panel,p["raw"],shadow_families,expected) for p in phases[mode]["parts"]]))
            shadows[mode]=[r for group in records for r in group]
        shadow_s=perf_counter()-tick
        faults={}
        if panel=="run" and not errors["FULL"]:
            first=phases["FULL"]["parts"][0]["raw"]
            faults=pool.submit(fault_probe,(panel,first)).result()
    bad=[r for rows in shadows.values() for r in rows if r.get("error")]
    quality="quarantined" if any(errors.values()) or bad or min(equality.values())!=len(items) else "research-audited-hold"
    save(output/"result.json",dict(panel=panel,rows=len(items),families=len(set(families)),phases=phases,equality=equality,
        shadow=shadows,shadow_s=shadow_s,quality=quality,errors=errors,faults=faults,whole_s=perf_counter()-began))
    if quality=="quarantined":
        raise RuntimeError("At least one mismatch. Keep all related output quarantined and restore FULL before reuse.")
