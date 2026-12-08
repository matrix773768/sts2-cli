"""Verify provenance, source separation, native work accounting and reproducibility."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import fmean
from time import perf_counter,time

import numpy as np

from paths21 import ASSET,CLOCK,HERE,OUT,PREVIOUS,RAW,REPO,SPANS,check_domains,cutoff,open_pin,pin,read,save,sha
from chance_archive import references,verify
from chance_analyze import clustered
from chance_design import room
from chance_runtime import p
from guard import win

DOCS=("rep-18-chance-0-results","rep-18-chance-1-results","rep-18-chance-2-results",
      "rep-18-chance-2-contract","rep-17-capacity-1e-results","rep-17-capacity-review-results",
      "rep-15-portfolio-5c-contract","rep-14-loop-2-large-results")


def provenance():
    docs={s:sha(REPO/"docs"/f"m1-{s}.md") for s in DOCS}
    act=REPO/"experiments/m1-rep-17-capacity-1e/first"
    route=read(act/"act1-route-policy.json")
    for ref in references(route):
        open_pin(ref)
    model=route["outside"]
    assert sha(p.native.OUTSIDE/"capacity.bin")==model["outside"]["sha256"]
    assert sha(p.native.OUTSIDE/"capacity.json")==model["outside_metadata"]["sha256"]
    assert sha(p.native.W/"capacity.bin")==model["combat"]["sha256"]
    assert sha(p.native.W/"capacity.json")==model["combat_metadata"]["sha256"]
    assert p.native.PINS["frozen_best"]["sha256"]==model["card_rewards"]["sha256"] and model["card_rewards"]["step"]==32000
    prior=read(PREVIOUS/"archive.json")
    assert prior["training_updates"]==0 and prior["checks"]["precision"]["complete"]==256
    assert prior["checks"]["factor"]["completed"]==1024 and not prior["checks"]["online_C_opened"]
    gate=read(PREVIOUS/"online-gate.json")
    p32=read(PREVIOUS/"precision-analysis.json")["studies"]["short_gain"]
    fac=read(PREVIOUS/"factor-live.json")["results"]["Hard"]["pairs"]["B2-J0"]["gain"]
    assert not gate["passed"] and round(p32["mean"],3)==.440 and round(fac["mean"],3)==1.408
    for ref in references(read(PREVIOUS/"build-r2.json")):
        open_pin(ref)
    save(OUT/"provenance.json",dict(documents=docs,prior_archive=sha(PREVIOUS/"archive.json"),
         prior_gate=sha(PREVIOUS/"online-gate.json"),prior_state_unchanged=True,prior_C_held_HP=p32,
         prior_B2_HP=fac,policy=route,role_domains=check_domains()))


def source_overlap():
    check=check_domains()
    seen=set()
    old=set()
    history={}
    root=REPO/"experiments"

    def load(rel):
        f=root/rel
        history[rel]=sha(f)
        return read(f)

    def seeds(refs):
        return {int(Path(r["path"]).name.split(".")[0]) for r in refs}

    for file in ("development-plan.json.gz","independent-plan.json.gz","online-plan.json.gz","online-cost.json"):
        data=load("m1-rep-18-chance-0/"+file)
        old|=seeds(data.get("sources",[]))
        old|={r["job"]["seed"] for key in ("roots","entries","representative") for r in data.get(key,[])}
    old|=seeds(load("m1-rep-18-chance-1/source-pool.json.gz")["sources"])
    for file in ("panel.json","natural-panel.json"):
        a=load("m1-rep-12i-hard/"+file)
        old|={r["job"]["seed"] for rows in a["panels"].values() for r in rows}
    for first in seeds(load("m1-rep-12j-hard-learn/first/train-source-progress.json")["sources"]):
        old.update(range(first,first+8))
    old|=set(load("m1-rep-17-capacity-1e/first/act1-route-plan.json")["seeds"])
    ref=load("m1-rep-12-temp-2b/first/cache-index.json")
    for file in ref["files"]:
        with np.load(ASSET/"experiment-logs/rep12-temp-2b/first"/file["file"],allow_pickle=False) as z:
            old.update(np.unique(z["meta"][:,2]).tolist())
    for ref in load("m1-rep-17-capacity-1e/first/ordinary-freeze.json")["files"]:
        with np.load(open_pin(ref),allow_pickle=False) as z:
            old.update(np.unique(z["meta"][:,2]).tolist())
    for role,size in SPANS.values():
        assert old.isdisjoint(range(role,role+size))
    scopes={}
    for path in sorted(OUT.glob("*-sources.json.gz")):
        x=read(path)
        stage=x["stage"]
        worlds=seeds(x["files"])
        lo,n=SPANS[stage]
        assert seen.isdisjoint(worlds) and all(lo<=s<lo+n for s in worlds)
        tests=[r["job"]["seed"] for r in x["entries"]]
        assert set(tests)<=worlds and (stage!="single" or len(set(tests))==len(tests))
        seen|=worlds
        scopes[stage]=dict(source_worlds=len(worlds),trial_worlds=len(set(tests)),roots=len(tests),
                           source_sha=sha(path),failed=len(x["failed"]))
    for name,source in (("pilot","act-pilot.json"),("act","act-lock.json"),("safety-act","safety-act-lock.json")):
        path=OUT/source
        if path.exists():
            d=read(path)
            worlds={r["seed"] for r in d["states"]} if name=="pilot" else set(d["seeds"])
            lo,n=SPANS[name]
            assert worlds.isdisjoint(seen) and all(lo<=s<lo+n for s in worlds)
            seen|=worlds
            scopes[name]=dict(worlds=len(worlds),sha=sha(path))
    for role,late in (("late",OUT/"late-census-3.json.gz"),
                      ("late-extra",OUT/"later-extension"/"late-census-3.json.gz")):
        if not late.exists():
            continue
        l=read(late)
        new=seeds(l["sources"])
        lo,n=SPANS[role]
        assert seen.isdisjoint(new) and all(lo<=s<lo+n for s in new)
        seen|=new
        scopes[role]=dict(worlds=len(new),sha=sha(late))
    return dict(**check,exact_historical=len(old),historical_files=history,new_scopes=scopes,
                distinct_audited_worlds=len(seen))


def frequency():
    from sources21 import qualifies
    from sources2 import mechanism
    groups={}
    for role in ("online","single"):
        path=OUT/f"{role}-sources.json.gz"
        if not path.exists():
            continue
        source=read(path)
        totals={k:Counter() for k in ("Ordinary","Elite","Boss")}
        for ref in source["files"]:
            sample=read(open_pin(ref))
            for fight in sample.get("fights",[]):
                selected=totals[room(fight["job"])]
                selected["fights"]+=1
                selected["physical_actions"]+=len(fight["actions"])
                for q in fight["rows"]:
                    selected["queries"]+=1
                    if q["count"]==0 and q["fallback"]=="actor":
                        selected["C"]+=1
                        selected["C_"+mechanism(q)]+=1
                        selected["C_multiple_legal"]+=q["legal"]>1
                        selected["C_eligible"]+=qualifies(q)
        groups[role]=dict(worlds=len(source["files"]),source=sha(path),room=totals)
    save(OUT/"natural-frequency.json",groups)


def live_detail():
    result={}
    for role in ("single","online","online-extra"):
        file=OUT/f"{role}-battle.json"
        if not file.exists():
            continue
        plan=read(file)
        counter=defaultdict(Counter)
        trace=defaultdict(list)
        examples=Counter()
        for ref in plan["files"]:
            row=read(open_pin(ref))
            seed=row["entry"]["job"]["seed"]
            group=room(row["entry"]["job"])
            a,b=[row["arms"].get(k,{}) for k in ("B","once" if role=="single" else "C")]
            if not (a.get("verified") and b.get("verified")):
                continue
            first=row.get("first_divergence")
            for label in (group,"all"):
                s=counter[label]
                s["B_wall_s"]+=a["wall_s"]
                s["C_wall_s"]+=b["wall_s"]
                s["C_inline_proof_s"]+=b["c_inline_proof_s"]
                s["C_host_wire_bytes"]+=b["host"]["request_bytes"]
                s["n"]+=1
                for root in b["c_receipts"]:
                    for q in root["samples"]:
                        for k,v in q["native_profile"].items():
                            s["C_native_"+k]+=v
            if first is not None:
                q=next(r for r in b["c_receipts"] if r["applied"] and r["step"]==first["step"])
                action=next(c for c in q["candidates"] if c["path"][0]==q["chosen"])
                difference=q["estimates"][action["id"]]-q["estimates"]["F"]
                trace[q["mechanism"]].append((seed,b["hp"]-a["hp"],difference))
                examples[(q["mechanism"],first["baseline"][1],first["challenger"][1])]+=1
        result[role]=dict(source=sha(file),summary=counter,
             first_change={k:dict(n=len(v),gain=clustered([(s,g) for s,g,p_ in v]),
                                 mean_estimated_gap=fmean(p_ for _,_,p_ in v),large_loss=sum(g<=-5 for _,g,_ in v))
                           for k,v in trace.items()},
             bindings=[[list(k),n] for k,n in examples.most_common(24)])
    save(OUT/"live-diagnostics.json",result)


def act_detail():
    plan=read(OUT/"act-progress.json")
    fields=("actor_forward_ns","actor_encoding_ns","key_pipe_ns","sample_ns","query_serial_ns","query_write_ns","physics_ns")
    timings=defaultdict(Counter)
    resources=defaultdict(lambda:defaultdict(Counter))
    for wave in plan["waves"]:
        if not wave["complete"]:
            continue
        for arm,refs in wave["execution"].items():
            count=timings[arm]
            for ref in refs:
                for row in read(open_pin(ref))["rows"]:
                    data=row["result"]
                    native=data.get("native_profile")
                    if native is None:
                        continue
                    count["worlds"]+=1
                    count["wall_s"]+=data["wall_s"]
                    count["b_samples"]+=data["b_conditional_samples"]
                    count["wire_bytes"]+=data["host"]["request_bytes"]
                    count.update({k:native[k] for k in fields})
                    for b in data["b_receipts"]:
                        for sample in b["samples"]:
                            for k,v in sample["native_profile"].items():
                                count["B_"+k]+=v
        for arm,proofs in wave["proof"].items():
            for ref in proofs:
                for row in read(open_pin(ref))["summary"]:
                    r=row.get("boss_resources")
                    if r is None:
                        continue
                    if r["boss_before"] is not None:
                        x=r["boss_before"]
                        resources[arm]["entered"].update(n=1,hp=r["boss_entry_hp"],max_hp=x[0],
                            gold=x[1],relics=len(x[2]),potions=len(x[3]))
                    if row["clear"] and r["boss_after"] is not None:
                        x=r["boss_after"]
                        resources[arm]["cleared"].update(n=1,hp=r["boss_after_hp"],max_hp=x[0],
                            gold=x[1],relics=len(x[2]),potions=len(x[3]))
    average={a:{label:dict(**{k:v/t["n"] for k,v in t.items() if k!="n"},n=t["n"])
                for label,t in rows.items()} for a,rows in resources.items()}
    save(OUT/"act-performance.json",dict(source=sha(OUT/"act-progress.json"),arms=timings,
         public_boss_resources=average))


def archive():
    start=perf_counter()
    assert time()<cutoff("absolute")
    save(OUT/"source-isolation.json",source_overlap())
    receipts=[]
    ext=[]
    for file in sorted((OUT/"jobs").glob("*.json")):
        r=read(file)
        assert r["active_after"]==0 and win.process_identity(r["pid"])!=r["process_identity"],file
        assert r["deadline"]==cutoff("hard"),file
        fields=("module","args","pid","start","stop","exit","forced","active_after","active_before_drain",
                "process_identity","deadline_fired","peak_mb","cpu")
        receipts.append(dict(**{k:r[k] for k in fields},file=file.relative_to(REPO).as_posix(),sha256=sha(file),
                             log=pin(RAW/r["log"])))
        ext.append(receipts[-1]["log"])
    assert not list(RAW.glob("tmp*")),"scratch requires recovery"
    core={k:read(OUT/k) for k in ("single-battle.json","online-battle.json","act-results.json","terminal-witnesses-r2.json")}
    for x in core.values():
        ext.extend(references(x))
    local=[f for f in OUT.iterdir() if f.is_file() and f.name not in ("archive.json","external-index.json.gz")]
    local+=sorted(f for f in (OUT/"later-extension").glob("*") if f.is_file())
    for f in local:
        if f.name.endswith((".json",".json.gz")):
            ext.extend(references(read(f)))
    checked=verify(ext)
    for f in sorted(RAW.rglob("*")):
        if f.is_file() and not (f.name.endswith(".partial") or f.name.endswith(".writing")):
            ref=pin(f)
            assert ref["path"] not in checked or checked[ref["path"]]["sha256"]==ref["sha256"],ref["path"]
            checked[ref["path"]]=ref
    index=OUT/"external-index.json.gz"
    save(index,sorted(checked.values(),key=lambda r:r["path"]))
    docs=[REPO/"docs"/f"m1-rep-18-chance-2.1-{x}.md" for x in ("contract","results")]
    workspace=local+docs+[index]+list((OUT/"jobs").glob("*.json"))+[f for f in HERE.iterdir() if f.is_file()]
    outcomes={
        "single_roots":core["single-battle.json"]["completed"],
        "continuous_battles":core["online-battle.json"]["completed"],
        "act_assigned":core["act-results.json"]["assigned"],
        "act_common_terminal":core["act-results.json"]["common_complete"],
        "historical_ending_witnesses":len(core["terminal-witnesses-r2.json"]["replayed"]),
    }
    result=dict(clock=CLOCK,archived=datetime.now().astimezone().isoformat(),jobs=receipts,leftover_active=0,
        cpu_s=sum(r["cpu"] for r in receipts),peak_mb=max(r["peak_mb"] for r in receipts),network_updates=0,
        external_files=len(checked),external_bytes=sum(x.get("bytes",0) for x in checked.values()),
        external_sha256=sha(index),verified_scope=outcomes,
        workspace={f.relative_to(REPO).as_posix():sha(f) for f in workspace},
        workspace_lf={f.relative_to(REPO).as_posix():sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                      for f in workspace if f.suffix in (".md",".py",".rs",".json")},
        elapsed=perf_counter()-start)
    save(OUT/"archive.json",result)
    print(len(receipts),"drained Windows Jobs,",len(checked),"external pins, seconds",round(result["elapsed"],2),flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("mode",choices=("provenance","isolation","frequency","live-detail","act-detail","archive"))
    args=cli.parse_args()
    if args.mode=="provenance":
        provenance()
    elif args.mode=="isolation":
        save(OUT/"source-isolation.json",source_overlap())
    elif args.mode=="frequency":
        frequency()
    elif args.mode=="live-detail":
        live_detail()
    elif args.mode=="act-detail":
        act_detail()
    else:
        archive()
